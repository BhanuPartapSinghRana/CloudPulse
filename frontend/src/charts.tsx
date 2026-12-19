import { useState } from "react";
import {
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  ArrowDownRight,
  ArrowUpRight,
  Boxes,
  Cpu,
  DollarSign,
  Leaf,
} from "lucide-react";
import {
  colors,
  usd,
  pct,
  shortDate,
  type Dashboard,
  type Value,
  type View,
} from "./data";
import { Empty, Select } from "./ui";

function Spark({
  data,
  color,
  id,
}: {
  data: Value[];
  color: string;
  id: string;
}) {
  if (data.length < 2 || data.some((v) => v == null)) return null;
  const nums = data as number[];
  const lo = Math.min(...nums),
    hi = Math.max(...nums);
  const points = nums.map((n, i) => [
    (i * 100) / (nums.length - 1),
    32 - (27 * (n - lo)) / (hi - lo || 1),
  ]);
  const path = "M" + points.map((p) => p.join(",")).join(" L");
  return (
    <svg
      className="spark"
      viewBox="0 0 100 43"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id={id} x2="0" y2="1">
          <stop stopColor={color} stopOpacity=".32" />
          <stop offset="1" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={path + " V43 H0Z"} fill={"url(#" + id + ")"} />
      <path
        d={path}
        fill="none"
        stroke={color}
        strokeWidth="2"
        vectorEffect="non-scaling-stroke"
        strokeLinejoin="round"
      />
    </svg>
  );
}
export function KPIs({ d, go }: { d: Dashboard; go: (v: View) => void }) {
  const aws = d.inventory.filter((r) => r.provider === "AWS").length;

  const costs = d.series.map((s) => s.total);
  const diff = d.change;
  const cards = [
    {
      name: "Total spend",
      val: usd(d.total),
      icon: DollarSign,
      color: "blue",
      link: "Cost analytics",
      graphic: <Spark data={costs} color="var(--blue)" id="spend" />,
      hint:
        diff == null ? (
          "USD · Selected period"
        ) : (
          <>
            <b className={diff > 0 ? "red" : "green"}>
              {diff > 0 ? <ArrowUpRight /> : <ArrowDownRight />}
              {Math.abs(diff)}%
            </b>{" "}
            vs prior period
          </>
        ),
    },
    {
      name: "Total resources",
      val: d.inventory.length,
      icon: Boxes,
      color: "violet",
      link: "Resources",
      graphic: (
        <div className="mini-bars" title="Resource counts by service">
          {[...new Set(d.inventory.map((r) => r.service))].map((s) => (
            <i
              key={s}
              style={{
                height:
                  Math.min(
                    100,
                    10 +
                      90 *
                        Math.sqrt(
                          d.inventory.filter((r) => r.service === s).length /
                            (d.inventory.length || 1),
                        ) *
                        1.6,
                  ) + "%",
              }}
            />
          ))}
        </div>
      ),
      hint: (
        <>
          {aws} AWS <em>·</em> {d.inventory.length - aws} Azure
        </>
      ),
    },
    {
      name: "Avg. CPU usage",
      val: pct(d.cpu),
      icon: Cpu,
      color: "orange",
      link: "Resources",
      graphic: (
        <Spark
          data={d.series.map((s) => s.cpu)}
          color="var(--orange)"
          id="cpu"
        />
      ),
      hint: (
        <>
          {d.inventory.filter((r) => r.cpu != null).length} reporting resources
        </>
      ),
    },
    {
      name: "Potential savings",
      val: usd(d.savings),
      icon: Leaf,
      color: "green",
      link: "Optimization",
      graphic: (
        <Spark
          data={d.series.map((s) => s.avoidable)}
          color="var(--green)"
          id="saved"
        />
      ),
      hint: <>30-day upper bound</>,
    },
  ] as const;
  return (
    <div className="kpis">
      {cards.map((c) => (
        <button
          key={c.name}
          className={"panel kpi " + c.color}
          onClick={() => go(c.link)}
        >
          <span className="kpi-label">
            <span className="chip">
              <c.icon size={18} />
            </span>
            {c.name}
          </span>
          <strong>{c.val}</strong>
          {c.graphic}
          <small>{c.hint}</small>
        </button>
      ))}
    </div>
  );
}

export function Trend({ d }: { d: Dashboard }) {
  const [interval, setInterval] = useState("Daily");
  const [hidden, setHidden] = useState<string[]>([]);
  const aws = "#ffab4d",
    azure = "#508fff";
  const clouds = d.providers.map((p) => p.name).sort();
  const period = interval === "Daily" ? 1 : 7;
  const rows = d.series
    .filter((_, i) => i % period === 0)
    .map((_, i) => {
      const slice = d.series.slice(i * period, i * period + period);
      function sum(key: "AWS" | "Azure") {
        return slice.some((x) => x[key] != null)
          ? slice.reduce((acc, x) => acc + (x[key] || 0), 0)
          : null;
      }
      return {
        day: slice[0].day,
        AWS: sum("AWS"),
        Azure: sum("Azure"),
        last: slice.at(-1)!.day,
      };
    });
  const toggle = (p: string) =>
    setHidden(
      hidden.includes(p) ? hidden.filter((x) => x !== p) : [...hidden, p],
    );
  const visible = clouds.filter((p) => !hidden.includes(p));
  return (
    <section className="panel trend">
      <div className="heading">
        <h2>Cost trend</h2>
        <Select
          label="Granularity"
          options={["Daily", "Weekly"]}
          value={interval}
          set={setInterval}
        />
      </div>
      <div className="legend">
        {clouds.map((p) => (
          <button
            key={p}
            aria-pressed={!hidden.includes(p)}
            onClick={() => toggle(p)}
          >
            <i style={{ background: p === "AWS" ? aws : azure }} />
            {p}
          </button>
        ))}
      </div>
      <div className="chart">
        {visible.length ? (
          <ResponsiveContainer width="100%" height="100%" minWidth={1}>
            <AreaChart
              data={rows}
              margin={{ left: 0, right: 15, bottom: 0, top: 8 }}
            >
              <defs>
                {[aws, azure].map((c, i) => (
                  <linearGradient key={c} id={"line" + i} x2="0" y2="1">
                    <stop stopColor={c} stopOpacity=".25" />
                    <stop offset="1" stopColor={c} stopOpacity=".012" />
                  </linearGradient>
                ))}
              </defs>
              <CartesianGrid
                stroke="var(--grid)"
                strokeDasharray="4 5"
                vertical={false}
              />
              <XAxis
                dataKey="day"
                tickFormatter={shortDate}
                minTickGap={26}
                tickLine={false}
                axisLine={false}
                tickMargin={13}
                height={34}
                tick={{ fontSize: 11, fill: "var(--dim)" }}
              />
              <YAxis
                tickFormatter={(v) =>
                  "$" + v.toLocaleString("en-US", { notation: "compact" })
                }
                width={48}
                axisLine={false}
                tickLine={false}
                tickMargin={9}
                tick={{ fontSize: 11, fill: "var(--dim)" }}
              />
              <Tooltip
                cursor={{ stroke: "var(--dim)", strokeDasharray: "3 4" }}
                content={({ active, payload }) =>
                  active && payload?.length ? (
                    <div className="tooltip">
                      <strong>
                        {shortDate(payload[0].payload.day)}
                        {period > 1
                          ? " – " + shortDate(payload[0].payload.last)
                          : ""}
                      </strong>
                      {payload.map((p) => (
                        <div key={String(p.name)}>
                          <i style={{ background: p.color }} />
                          {p.name} <b>{usd(Number(p.value))}</b>
                        </div>
                      ))}
                    </div>
                  ) : null
                }
              />
              {visible.map((p) => (
                <Area
                  key={p}
                  dataKey={p}
                  type="monotone"
                  stroke={p === "AWS" ? aws : azure}
                  strokeWidth={2.4}
                  dot={rows.length === 1}
                  activeDot={{ r: 4 }}
                  isAnimationActive={false}
                  fill={"url(#line" + (p === "AWS" ? 0 : 1) + ")"}
                />
              ))}
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <Empty>
            {clouds.length
              ? "Select a provider above to restore its series."
              : "No charges in this period."}
          </Empty>
        )}
      </div>
    </section>
  );
}
export function Services({ d }: { d: Dashboard }) {
  const [focus, setFocus] = useState<number | null>(null);
  const positive = d.services.filter((r) => r.cost > 0);
  const total = positive.reduce((a, x) => a + x.cost, 0);
  const rows =
    positive.length > 6
      ? [
          ...positive.slice(0, 5),
          {
            name: "Other",
            cost: positive.slice(5).reduce((a, x) => a + x.cost, 0),
          },
        ]
      : positive;
  const selected = focus != null ? rows[focus] : null;
  return (
    <section className="panel services">
      <div className="heading">
        <h2>Spend by service</h2>
        <span className="unit">USD</span>
      </div>
      {rows.length ? (
        <div className="allocation">
          <div className="donut">
            <ResponsiveContainer width="100%" height="100%" minWidth={1}>
              <PieChart>
                <Pie
                  data={rows}
                  dataKey="cost"
                  innerRadius="72%"
                  outerRadius="98%"
                  paddingAngle={2}
                  cornerRadius={3}
                  startAngle={90}
                  endAngle={-270}
                  stroke="none"
                  isAnimationActive={false}
                  onMouseEnter={(_, i) => setFocus(i)}
                  onMouseLeave={() => setFocus(null)}
                >
                  {rows.map((s, i) => (
                    <Cell
                      key={s.name}
                      fill={colors[i]}
                      opacity={focus == null || focus === i ? 1 : 0.35}
                    />
                  ))}
                </Pie>
              </PieChart>
            </ResponsiveContainer>
            <div className="center">
              <small>{selected?.name || "Total spend"}</small>
              <b>{usd(selected?.cost ?? total, 0)}</b>
            </div>
          </div>
          <div className="segments">
            {rows.map((s, i) => (
              <button
                key={s.name}
                onMouseEnter={() => setFocus(i)}
                onMouseLeave={() => setFocus(null)}
                onFocus={() => setFocus(i)}
                onBlur={() => setFocus(null)}
                onClick={() => setFocus(i)}
              >
                <i style={{ background: colors[i] }} />
                <span>{s.name}</span>
                <b>{((100 * s.cost) / total).toFixed(1)}%</b>
              </button>
            ))}
          </div>
        </div>
      ) : (
        <Empty>No positive charges available.</Empty>
      )}
      {positive.length !== d.services.length && (
        <small>Excludes credits and zero charges.</small>
      )}
    </section>
  );
}
