import { useState } from "react";
import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Download,
  FileText,
  Search,
  Lightbulb,
  Server,
  TriangleAlert,
  Unplug,
  Tags,
  ArrowUpRight,
  ShieldCheck,
} from "lucide-react";
import {
  type Resource,
  type Dashboard,
  type Advice,
  type User,
  type Archive,
  type Notice,
  usd,
  pct,
  stamp,
  colors,
} from "./data";
import {
  ProviderLabel,
  Logo,
  Usage,
  Tag,
  Select,
  Modal,
  Detail,
  Empty,
} from "./ui";
import { Services, Trend } from "./charts";

export function Inventory({
  d,
  open,
  more,
}: {
  d: Dashboard;
  open: (r: Resource) => void;
  more?: () => void;
}) {
  const [q, search] = useState(""),
    [service, setService] = useState("All services"),
    [state, setState] = useState("All states"),
    [page, setPage] = useState(0),
    [sort, setSort] = useState("Highest CPU");
  const matches = d.inventory.filter(
    (r) =>
      [r.name, r.rid, r.region, r.provider, r.service]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()) &&
      (state === "All states" || r.status === state) &&
      (service === "All services" || r.service === service),
  );
  matches.sort((a, b) =>
    sort === "Highest CPU"
      ? (b.cpu ?? -1) - (a.cpu ?? -1)
      : sort === "Highest cost"
        ? (b.cost ?? -Infinity) - (a.cost ?? -Infinity)
        : a.name.localeCompare(b.name),
  );
  const rows = more
    ? matches.slice(0, 5)
    : matches.slice(page * 15, page * 15 + 15);
  return (
    <section className="panel inventory">
      <div className="heading">
        <h2>
          {more ? "Resource health" : "Resource inventory"}{" "}
          {!more && <small>{matches.length}</small>}
        </h2>
        {more ? (
          <button className="link" onClick={more}>
            View all <ArrowRight />
          </button>
        ) : (
          <Select
            options={["Highest CPU", "Highest cost", "Name"]}
            value={sort}
            set={(v) => {
              setPage(0);
              setSort(v);
            }}
            label="Sort resources"
          />
        )}
      </div>
      {!more && (
        <div className="filters">
          <label className="input">
            <Search />
            <input
              placeholder="Filter by name, ID, region…"
              value={q}
              onChange={(e) => {
                search(e.target.value);
                setPage(0);
              }}
            />
          </label>
          <Select
            value={service}
            set={(v) => {
              setService(v);
              setPage(0);
            }}
            label="Service"
            options={[
              "All services",
              ...new Set(d.inventory.map((r) => r.service)),
            ]}
          />
          <Select
            value={state}
            set={(v) => {
              setState(v);
              setPage(0);
            }}
            label="State"
            options={[
              "All states",
              ...new Set(d.inventory.map((r) => r.status)),
            ]}
          />
        </div>
      )}
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Resource name</th>
              <th>Provider</th>
              {!more && (
                <>
                  <th>Service</th>
                  <th>Region</th>
                </>
              )}
              <th>Status</th>
              <th>CPU usage</th>
              {!more && (
                <>
                  <th>Memory</th>
                  <th>Period cost</th>
                </>
              )}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.provider + r.rid} onClick={() => open(r)}>
                <td>
                  <button className="name">
                    <Server />
                    {r.name}
                  </button>
                </td>
                <td>
                  <ProviderLabel name={r.provider} />
                </td>
                {!more && (
                  <>
                    <td>{r.service}</td>
                    <td>{r.region}</td>
                  </>
                )}
                <td>
                  <Tag text={r.status} />
                </td>
                <td>
                  <Usage value={r.cpu} />
                </td>
                {!more && (
                  <>
                    <td>{pct(r.memory)}</td>
                    <td>{usd(r.cost)}</td>
                  </>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!rows.length && <Empty>No resources match the current filters.</Empty>}
      {!more && (
        <div className="pager">
          <small>Latest observations · {matches.length} resources</small>
          <button
            className="icon"
            aria-label="Previous"
            disabled={!page}
            onClick={() => setPage(page - 1)}
          >
            <ChevronLeft />
          </button>
          {page + 1} / {Math.ceil(matches.length / 15) || 1}
          <button
            className="icon"
            aria-label="Next"
            disabled={(page + 1) * 15 >= matches.length}
            onClick={() => setPage(page + 1)}
          >
            <ChevronRight />
          </button>
        </div>
      )}
    </section>
  );
}
export function Findings({
  d,
  open,
  more,
}: {
  d: Dashboard;
  open: (a: Advice) => void;
  more?: () => void;
}) {
  const [filter, setFilter] = useState("All priorities");
  const results = d.advice.filter(
    (r) => filter === "All priorities" || r.priority === filter,
  );
  const grouped = Object.values(
    results.reduce<Record<string, Advice[]>>((acc, a) => {
      (acc[a.title] ??= []).push(a);
      return acc;
    }, {}),
  );
  const rows = more ? grouped.slice(0, 4) : results.map((r) => [r]);
  return (
    <section className="panel findings">
      <div className="heading">
        <h2>{more ? "Optimization insights" : "Recommendations"}</h2>
        {more ? (
          <button className="link" onClick={more}>
            View all <ArrowRight />
          </button>
        ) : (
          <Select
            label="Filter priority"
            value={filter}
            options={["All priorities", "High", "Medium", "Low"]}
            set={setFilter}
          />
        )}
      </div>
      {!more && (
        <p>
          Advisory only. Estimated savings are 30-day upper bounds based on
          attributable costs. A dash means no estimate is available.
        </p>
      )}
      {rows.map((group) => {
        const a = group[0],
          price = group.reduce((v, r) => v + (r.savings ?? 0), 0),
          Icon = a.title.includes("storage")
            ? Unplug
            : a.title.includes("increase")
              ? TriangleAlert
              : a.title.includes("tags")
                ? Tags
                : Lightbulb;
        return (
          <button
            key={a.provider + a.rid + a.title}
            className="finding"
            onClick={() => (more && group.length > 1 ? more() : open(a))}
          >
            <span
              className={
                "chip " + (a.priority === "High" ? "orange" : "violet")
              }
            >
              <Icon />
            </span>
            <span className="grow">
              {a.title}
              <small>
                {more ? (
                  group.length +
                  " " +
                  (group.length === 1 ? "finding" : "findings")
                ) : (
                  <>
                    {a.provider} · {a.name} · CPU {pct(a.cpu)}
                  </>
                )}
              </small>
            </span>
            {!more && <Tag text={a.priority} />}
            <b className={price ? "green" : "muted"}>
              {price ? usd(price) : more ? a.priority : "—"}
            </b>
            <ChevronRight />
          </button>
        );
      })}
      {!rows.length && (
        <Empty>No findings with the current filters and evidence.</Empty>
      )}
    </section>
  );
}
export function Inspect({
  item,
  close,
}: {
  item: Resource | Advice;
  close: () => void;
}) {
  const a = "title" in item;
  return (
    <Modal title={a ? item.title : item.name} close={close}>
      <div className="context">
        <ProviderLabel name={item.provider} />
        <Tag text={a ? item.priority : item.status} />
      </div>
      {a ? (
        <>
          <h3>{item.name}</h3>
          <p>{item.reason}</p>
          <div className="note">{item.evidence}</div>
          <Detail
            items={[
              ["Current CPU", pct(item.cpu)],
              ["Current memory", pct(item.memory)],
              ["30-day savings ceiling", usd(item.savings)],
            ]}
          />
          <p>Advisory only. No cloud changes are performed.</p>
        </>
      ) : (
        <>
          <p className="wrap">{item.rid}</p>
          <Detail
            items={[
              ["Service", item.service],
              ["Region", item.region],
              ["Size", item.size],
              ["Observed", stamp(item.observed)],
              ["CPU / memory", pct(item.cpu) + " / " + pct(item.memory)],
              [
                "Storage used",
                item.bytes_used == null
                  ? pct(item.storage)
                  : (item.bytes_used / 1024 ** 3).toFixed(2) +
                    " GiB" +
                    (item.service === "S3" ? " (Standard)" : ""),
              ],
              ["Mean / peak CPU", pct(item.avg) + " / " + pct(item.peak)],
              ["Period cost", usd(item.cost)],
              [
                "Tags",
                Object.entries(item.tags)
                  .map(([k, v]) => k + "=" + v)
                  .join(", ") || "—",
              ],
            ]}
          />
          <small>
            Unavailable observations and unattributed charges appear as a dash.
          </small>
        </>
      )}
    </Modal>
  );
}
export function Costs({ d }: { d: Dashboard }) {
  const [tab, set] = useState("Services");
  const b = d.budget;
  const rows =
    tab === "Providers"
      ? d.providers
      : tab === "Services"
        ? d.services
        : tab === "Resources"
          ? d.breakdown.map((r) => ({
              ...r,
              name: r.provider + " · " + r.name,
            }))
          : d.monthly.map((r) => ({ name: r.month, cost: r.cost }));
  return (
    <>
      <div className="pair">
        <Trend d={d} />
        <Services d={d} />
      </div>
      <div className="pair">
        <section className="panel">
          <div className="heading">
            <h2>Cost breakdown</h2>
            <Select
              label="Breakdown"
              options={["Services", "Resources", "Providers", "Months"]}
              value={tab}
              set={set}
            />
          </div>
          <div className="scroll costrows">
            {rows.map((r, i) => (
              <div className="break" key={r.name + i}>
                <span>{r.name}</span>
                <span className="track">
                  <i
                    style={{
                      background: colors[i % 6],
                      width:
                        Math.max(
                          0,
                          Math.min(100, (r.cost / (rows[0].cost || 1)) * 100),
                        ) + "%",
                    }}
                  />
                </span>
                <b>{usd(r.cost)}</b>
              </div>
            ))}
          </div>
          {!rows.length && <Empty>No charges available.</Empty>}
          <div className="break">
            <b>Total</b>
            <b>{usd(d.total)}</b>
          </div>
        </section>
        <section className="panel">
          <div className="heading">
            <h2>Monthly budget</h2>
            <small>{b.month}</small>
          </div>
          <p>All providers · current UTC month</p>
          <div className="budget">
            {usd(b.spent)} <small>of {usd(b.limit)}</small>
          </div>
          {b.spent != null && b.limit != null && (
            <span className="track big">
              <i
                style={{
                  width: Math.min(100, (100 * b.spent) / b.limit) + "%",
                  background: b.spent > b.limit ? "var(--red)" : "var(--blue)",
                }}
              />
            </span>
          )}
          <Detail
            items={[
              ["Month-end forecast", usd(b.forecast)],
              ["Billing days", b.days],
              ["Alert threshold", b.threshold + "%"],
            ]}
          />
          <p>
            Forecast uses average daily spend across elapsed days. Missing days
            suppress the projection. Provider billing may be revised.
          </p>
        </section>
      </div>
    </>
  );
}
export function Notices({
  rows,
  read,
}: {
  rows: Notice[];
  read: (ids: number[]) => void;
}) {
  return (
    <section className="panel">
      <div className="heading">
        <h2>Notifications</h2>
        <button
          className="link"
          disabled={!rows.some((a) => !a.read)}
          onClick={() => read(rows.map((a) => a.id))}
        >
          Mark all as read
        </button>
      </div>
      {rows.map((a) => (
        <button
          key={a.id}
          className={"notice " + (a.read ? "seen" : "")}
          onClick={() => read([a.id])}
        >
          <Logo name={a.provider} />
          <span className="grow">
            {a.title}
            <small>{a.detail}</small>
            <small>
              {stamp(a.created)} {a.resolved ? "· Resolved" : ""}
            </small>
          </span>
          <Tag text={a.severity} />
        </button>
      ))}
      {!rows.length && <Empty>No notifications.</Empty>}
    </section>
  );
}
export function Reports({ rows, user }: { rows: Archive[]; user: User }) {
  return (
    <section className="panel">
      <div className="heading">
        <h2>Scheduled reports</h2>
      </div>
      <p>
        All providers · UTC windows ·{" "}
        {user.mode === "demo" ? "Synthetic data" : "Live data"}
        {user.role === "viewer" ? " · Downloads require analyst access" : ""}
      </p>
      {rows.map((r) => (
        <div className="finding" key={r.id}>
          <span className="chip blue">
            <FileText />
          </span>
          <span className="grow">
            {r.kind}
            <small>
              {r.start} – {r.end}
            </small>
          </span>
          {user.role !== "viewer" &&
            ["PDF", "CSV"].map((f) => (
              <a
                key={f}
                className="link"
                href={"/api/reports/" + r.id + "?format=" + f.toLowerCase()}
                download
              >
                <Download />
                {f}
              </a>
            ))}
        </div>
      ))}
      {!rows.length && (
        <Empty>Reports appear after the first successful collection.</Empty>
      )}
    </section>
  );
}
export function Settings({
  user,
  d,
  collect,
}: {
  user: User;
  d: Dashboard;
  collect: () => void;
}) {
  return (
    <div className="pair">
      <section className="panel">
        <div className="heading">
          <h2>Cloud connections</h2>
          {user.role === "admin" && (
            <button className="btn" onClick={collect}>
              Collect now
            </button>
          )}
        </div>
        {d.sync.map((s) => (
          <div key={s.provider}>
            <h3>
              <ProviderLabel name={s.provider} />
            </h3>
            <Detail
              items={[
                [
                  "Source",
                  user.mode === "demo" ? "Synthetic data" : "Live provider",
                ],
                [
                  "Last inventory",
                  s.collected ? stamp(s.collected) : "Pending",
                ],
                ["Billing refresh", s.billed ? stamp(s.billed) : "Pending"],
              ]}
            />
          </div>
        ))}
        <a className="link" href="/docs" target="_blank" rel="noreferrer">
          Open API documentation <ArrowUpRight />
        </a>
      </section>
      <section className="panel">
        <div className="heading">
          <h2>Monitoring policy</h2>
          <ShieldCheck />
        </div>
        <Detail
          items={[
            ["Role", user.role],
            ["Collection", user.interval + " min"],
            ["High CPU", user.threshold + "%"],
            ["Cost increase", user.spike + "%"],
            ["Required tags", user.tags.join(", ")],
            ["Email alerts", user.email ? "Configured" : "Off"],
          ]}
        />
        <p>
          Deployment settings are managed through environment variables.
          Monitoring is read-only.
        </p>
      </section>
    </div>
  );
}
