import csv
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, TableStyle
from sqlalchemy import select

from .analytics import DAY, dashboard
from .db import Report


def table(data, kind):
    if kind == "Monthly cost" or kind == "Costs":
        return (
            [["Breakdown", "Name", "USD"]]
            + [
                [label, r[k], r["cost"]]
                for label, key, k in [
                    ("Provider", "providers", "name"),
                    ("Service", "services", "name"),
                    ("Month", "monthly", "month"),
                    ("Resource", "breakdown", "name"),
                ]
                for r in data[key]
            ]
            + [["Day", r["day"], r["total"]] for r in data["series"]]
        )
    if kind == "Recommendations":
        return [
            [
                "Resource",
                "Cloud",
                "CPU %",
                "Priority",
                "Finding",
                "Reason",
                "Evidence",
                "Max USD / 30d",
            ]
        ] + [
            [
                r[k]
                for k in (
                    "name",
                    "provider",
                    "cpu",
                    "priority",
                    "title",
                    "reason",
                    "evidence",
                    "savings",
                )
            ]
            for r in data["advice"]
        ]
    if kind == "Weekly utilization":
        return [["Resource", "Provider", "Region", "Mean CPU %", "Peak CPU %"]] + [
            [r[k] for k in ("name", "provider", "region", "avg", "peak")] for r in data["inventory"]
        ]
    return [
        [
            "Resource",
            "Provider",
            "Service",
            "Region",
            "State",
            "CPU %",
            "RAM %",
            "Disk %",
            "Used bytes",
            "Cost USD",
        ]
    ] + [
        [
            r[k]
            for k in (
                "name",
                "provider",
                "service",
                "region",
                "status",
                "cpu",
                "memory",
                "storage",
                "bytes_used",
                "cost",
            )
        ]
        for r in data["inventory"]
    ]


def schedule(db, cfg, today):
    end = today - DAY
    last = today.replace(day=1) - DAY
    for kind, a, b in [
        ("Daily infrastructure", end, end),
        ("Weekly utilization", end - 6 * DAY, end),
        ("Monthly cost", last.replace(day=1), last),
        ("Recommendations", end - 29 * DAY, end),
    ]:
        if (
            kind == "Weekly utilization"
            and today.weekday() != 0
            and db.scalar(select(Report.id).filter_by(mode=cfg.mode, kind=kind))
        ):
            continue
        existing = db.scalar(select(Report).filter_by(mode=cfg.mode, kind=kind, start=a, end=b))
        if existing:
            continue
        data = dashboard(db, cfg, a, b, "All", today)
        if kind == "Monthly cost" and not data["billingDays"]:
            continue
        db.add(Report(mode=cfg.mode, kind=kind, start=a, end=b, rows=table(data, kind)))
    db.commit()


def clean(value):
    text = "-" if value is None else str(value)
    if isinstance(value, str) and text.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


def render(kind, mode, start, end, rows, fmt):
    label = "DEMO - SYNTHETIC DATA" if mode == "demo" else "LIVE - PROVIDER DATA"
    subtitle = f"{label}    /    {start} to {end} UTC    /    Inventory at generation time. Missing values shown as a dash."
    if fmt == "csv":
        file = io.StringIO(newline="")
        writer = csv.writer(file)
        writer.writerow(["Source", "From UTC", "To UTC", "Report", *rows[0]])
        for row in rows[1:]:
            writer.writerow([label, start, end, kind, *map(clean, row)])
        return file.getvalue().encode("utf-8-sig")
    output = io.BytesIO()
    doc = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        leftMargin=32,
        rightMargin=32,
        topMargin=92,
        bottomMargin=42,
        title=f"CloudPulse | {kind}",
    )

    def header(c, doc):
        c.setFillColor(colors.HexColor("#101e34"))
        c.setFont("Helvetica-Bold", 18)
        c.drawString(38, 548, "CloudPulse   /   " + kind)
        c.setFillColor(colors.HexColor("#13675f"))
        c.setFont("Helvetica-Bold", 9)
        c.drawString(38, 523, subtitle)
        c.drawString(
            38,
            25,
            "Advisory only. Verify coverage, pricing and dependencies before acting.",
        )
        c.drawRightString(800, 25, f"Page {doc.page}")

    widths = {
        8: [96, 50, 40, 50, 98, 140, 210, 65],
        10: [120, 55, 95, 85, 75, 45, 45, 45, 120, 70],
    }.get(len(rows[0]))

    def cell(v, i):
        return Paragraph(
            escape(str(v) if v is not None else "-"),
            ParagraphStyle(
                "cell",
                fontName="Helvetica" if i else "Helvetica-Bold",
                fontSize=8.5,
                leading=11,
                textColor=colors.HexColor("#172b44") if i else colors.white,
            ),
        )

    grid = LongTable(
        [[cell(v, i) for v in row] for i, row in enumerate(rows)],
        colWidths=widths or [760 / len(rows[0])] * len(rows[0]),
        repeatRows=1,
        splitInRow=1,
    )
    grid.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#126f69")),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.white, colors.HexColor("#edf4f6")],
                ),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    doc.build([grid], onFirstPage=header, onLaterPages=header)
    return output.getvalue()
