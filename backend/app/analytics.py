from calendar import monthrange
from collections import defaultdict
from datetime import datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import Integer, func, select, tuple_

from .db import Charge, Resource, Sample, Sync

DAY = timedelta(days=1)
ZERO = Decimal(0)


def money(value):
    return (
        float(Decimal(value).quantize(Decimal(".01"), rounding=ROUND_HALF_UP))
        if value is not None
        else None
    )


def delta(value, previous):
    return (
        round(float((value - previous) * 100 / previous), 1)
        if previous and previous > 0 and value is not None
        else None
    )


def increase(values, end, threshold):
    baseline = [values.get(end - DAY * i) for i in range(1, 8)]
    if end not in values or None in baseline:
        return None
    mean = sum(baseline) / 7
    change = delta(values[end], mean)
    if change is not None and change >= threshold:
        return f"USD {money(values[end]):,.2f} on {end}, up {change}% against the prior 7-day average of USD {money(mean):,.2f}."


def recommendation(item, stats, amount, days, tags):
    findings = []

    def add(title, reason, priority, evidence, avoidable=False):
        saving = None
        if avoidable and amount is not None and amount > 0:
            saving = money(amount * 30 / days)
            evidence += f" Upper bound if all USD {money(amount):,.2f} billed over {days} days could be avoided, normalized to 30 days. Verify commitments and dependencies."
        findings.append(
            dict(
                name=item.name,
                rid=item.rid,
                provider=item.provider,
                cpu=item.cpu,
                memory=item.memory,
                title=title,
                reason=reason,
                priority=priority,
                evidence=evidence,
                savings=saving,
            )
        )

    if item.attached is False and item.service in (
        "Elastic IP",
        "Public IP",
        "EBS",
        "Managed Disks",
    ):
        ip = item.service in ("Elastic IP", "Public IP")
        add(
            "Unused public IP" if ip else "Unattached storage",
            "Confirm ownership and recovery requirements before considering release.",
            "Medium" if ip else "High",
            f"{item.service} has no reported attachment in {item.region}.",
            True,
        )
    if (
        item.service in ("EC2", "Virtual Machines")
        and stats
        and stats.days >= 7
        and item.cpu is not None
    ):
        evidence = (
            f"{stats.days} UTC days sampled. CPU mean {stats.avg:.1f}%, peak {stats.peak:.1f}%."
        )
        if stats.peak < 2:
            add(
                "Idle virtual machine",
                "Check for scheduled or standby workloads before considering a shutdown.",
                "High",
                evidence,
                True,
            )
        elif stats.avg < 10 and stats.peak < 30:
            add(
                "Underutilized VM",
                "Review the workload schedule and compare smaller instance sizes.",
                "Medium",
                evidence,
            )
        elif (
            stats.avg < 20
            and stats.peak < 40
            and stats.mem is not None
            and stats.mem < 40
            and stats.memdays >= 7
        ):
            add(
                "Potentially oversized VM",
                "Compare a smaller size against peak CPU, memory and service targets.",
                "Medium",
                evidence + f" Peak memory {stats.mem:.1f}%.",
            )
    missing = [t for t in tags if not item.tags.get(t)]
    if missing and "__unavailable__" not in item.tags:
        add(
            "Missing required tags",
            "Ask the resource owner to complete cost allocation tags.",
            "Low",
            "Missing: " + ", ".join(missing),
        )
    return findings


def scope(model, mode, provider):
    predicates = [model.mode == mode]
    if provider != "All":
        predicates.append(model.provider == provider)
    return predicates


def expected(cfg, provider="All"):
    if provider != "All":
        return [provider]
    return ["AWS", "Azure"] if cfg.mode == "demo" else cfg.providers


def budget(db, cfg, today):
    start = today.replace(day=1)
    rows = db.execute(
        select(Charge.provider, func.sum(Charge.amount), func.count(func.distinct(Charge.day)))
        .where(Charge.mode == cfg.mode, Charge.day >= start, Charge.day < today)
        .group_by(Charge.provider)
    ).all()
    amount = sum((r[1] for r in rows), ZERO) if rows else None
    counts = {r[0]: r[2] for r in rows}
    count = min(counts.get(p, 0) for p in expected(cfg))
    forecast = (
        amount * monthrange(today.year, today.month)[1] / count
        if count and count == today.day - 1
        else None
    )
    return dict(
        month=start.strftime("%Y-%m"),
        spent=money(amount),
        limit=money(cfg.limit),
        forecast=money(forecast),
        threshold=cfg.budget_limit,
        days=count,
    )


def resource(row):
    return dict(
        rid=row.rid,
        name=row.name,
        provider=row.provider,
        region=row.region,
        service=row.service,
        status=row.status,
        cpu=row.cpu,
        memory=row.memory,
        storage=row.storage,
        bytes_used=int(row.bytes_used) if row.bytes_used is not None else None,
        tags=row.tags,
        size=row.size,
        observed=row.observed.isoformat() + "Z",
    )


def dashboard(db, cfg, start, end, provider, today):
    days = (end - start).days + 1
    pred = scope(Charge, cfg.mode, provider)
    totals = defaultdict(dict)
    combined = defaultdict(Decimal)
    estimated = False
    for day, p, value, flag in db.execute(
        select(
            Charge.day,
            Charge.provider,
            func.sum(Charge.amount),
            func.max(Charge.estimated.cast(Integer)),
        )
        .where(*pred, Charge.day.between(start - days * DAY, end))
        .group_by(Charge.day, Charge.provider)
    ):
        totals[p][day] = value
        combined[day] += value
        estimated = estimated or (day >= start and bool(flag))
    services = defaultdict(Decimal)
    costs = defaultdict(Decimal)
    for p, s, rid, value in db.execute(
        select(Charge.provider, Charge.service, Charge.rid, func.sum(Charge.amount))
        .where(*pred, Charge.day.between(start, end))
        .group_by(Charge.provider, Charge.service, Charge.rid)
    ):
        services[s] += value
        costs[p, rid] += value
    active = [d for d in combined if d >= start]
    previous = [d for d in combined if d < start]

    def complete(day):
        return all(day in totals[p] for p in expected(cfg, provider))

    coverage = sum(complete(d) for d in active)
    total = sum(services.values(), ZERO) if active else None
    prior = (
        sum((combined[d] for d in previous), ZERO)
        if len(previous) == days and coverage == days and all(complete(d) for d in previous)
        else None
    )
    months = defaultdict(Decimal)
    for d in active:
        months[d.strftime("%Y-%m")] += combined[d]
    spred = scope(Sample, cfg.mode, provider) + [
        Sample.at >= datetime.combine(start, time.min),
        Sample.at < datetime.combine(end + DAY, time.min),
    ]
    day_expr = func.date(Sample.at)
    stats = {
        (p, r): row
        for row in db.execute(
            select(
                Sample.provider,
                Sample.rid,
                func.avg(Sample.cpu).label("avg"),
                func.max(Sample.cpu).label("peak"),
                func.max(Sample.memory).label("mem"),
                func.count(func.distinct(day_expr)).label("days"),
                func.count(func.distinct(day_expr))
                .filter(Sample.memory.is_not(None))
                .label("memdays"),
            )
            .where(*spred, Sample.cpu.is_not(None))
            .group_by(Sample.provider, Sample.rid)
        )
        for p, r in [(row.provider, row.rid)]
    }
    utilization = {
        str(d): round(v, 1)
        for d, v in db.execute(
            select(day_expr, func.avg(Sample.cpu))
            .where(*spred, Sample.cpu.is_not(None))
            .group_by(day_expr)
        )
    }
    series = []
    for i in range(days):
        d = start + DAY * i
        series.append(
            {
                "day": str(d),
                "total": money(combined.get(d)),
                "cpu": utilization.get(str(d)),
                **{p: money(totals[p].get(d)) for p in ("AWS", "Azure")},
            }
        )
    inventory = []
    advice = []
    names = {}
    for item in db.scalars(
        select(Resource).where(*scope(Resource, cfg.mode, provider)).order_by(Resource.name)
    ):
        key = (item.provider, item.rid)
        names[key] = item.name
        record = resource(item)
        data = stats.get(key)
        record.update(
            cost=money(costs.get(key)),
            avg=round(data.avg, 1) if data else None,
            peak=round(data.peak, 1) if data else None,
        )
        inventory.append(record)
        advice.extend(recommendation(item, data, costs.get(key), days, cfg.tags))
    for p, values in totals.items():
        evidence = increase(values, end, cfg.spike)
        if evidence:
            advice.append(
                dict(
                    name=f"{p} account",
                    rid="",
                    provider=p,
                    cpu=None,
                    memory=None,
                    title="Unexpected cost increase",
                    reason="Inspect recent deployments and daily charges.",
                    priority="High",
                    evidence=evidence,
                    savings=None,
                )
            )
    advice.sort(
        key=lambda x: (
            ["High", "Medium", "Low"].index(x["priority"]),
            -(x["savings"] or 0),
        )
    )
    savings = [r["savings"] for r in advice if r["savings"] is not None]
    candidates = [(r["provider"], r["rid"]) for r in advice if r["savings"] is not None]
    daily = (
        dict(
            db.execute(
                select(Charge.day, func.sum(Charge.amount))
                .where(
                    *pred,
                    Charge.day.between(start, end),
                    tuple_(Charge.provider, Charge.rid).in_(candidates),
                )
                .group_by(Charge.day)
            ).all()
        )
        if candidates
        else {}
    )
    for point in series:
        point["avoidable"] = money(daily.get(datetime.fromisoformat(point["day"]).date()))
    cpus = [i["cpu"] for i in inventory if i["cpu"] is not None]
    status = [
        dict(
            provider=s.provider,
            collected=s.collected.isoformat() + "Z" if s.collected else None,
            billed=s.billed.isoformat() + "Z" if s.billed else None,
            warnings=s.warnings,
        )
        for s in db.scalars(select(Sync).where(*scope(Sync, cfg.mode, provider)))
    ]
    return dict(
        mode=cfg.mode,
        start=str(start),
        end=str(end),
        provider=provider,
        sync=status,
        total=money(total),
        change=delta(total, prior),
        billingDays=coverage,
        estimated=estimated,
        series=series,
        monthly=[dict(month=k, cost=money(v)) for k, v in sorted(months.items())],
        services=[
            dict(name=k, cost=money(v)) for k, v in sorted(services.items(), key=lambda x: -x[1])
        ],
        providers=[
            dict(name=p, cost=money(sum(v for d, v in vals.items() if d >= start)))
            for p, vals in totals.items()
            if any(d >= start for d in vals)
        ],
        breakdown=[
            dict(
                provider=p,
                name=names.get((p, k), k or "Unattributed"),
                rid=k,
                cost=money(v),
            )
            for (p, k), v in sorted(costs.items(), key=lambda x: -x[1])
        ],
        inventory=inventory,
        cpu=round(sum(cpus) / len(cpus), 1) if cpus else None,
        advice=advice,
        savings=money(sum(Decimal(str(x)) for x in savings)) if savings else None,
        budget=budget(db, cfg, today),
    )
