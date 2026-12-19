import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import {
  Bell,
  Boxes,
  CalendarDays,
  ChartNoAxesCombined,
  ChevronDown,
  ChevronRight,
  Cloud,
  Download,
  FileBarChart,
  FlaskConical,
  LayoutDashboard,
  Lightbulb,
  LogOut,
  Menu,
  Moon,
  PanelLeft,
  RefreshCw,
  Search,
  Settings2,
  Sun,
  X,
  Check,
  ArrowRight,
} from "lucide-react";
import {
  api,
  day,
  shortDate,
  stamp,
  type View,
  type Cloud as Scope,
  type User,
  type Resource,
  type Advice,
  type Archive,
  type Dashboard,
  type Notice,
} from "./data";
import { Brand, Select, Modal, Empty, Logo } from "./ui";
import { KPIs, Trend, Services } from "./charts";
import {
  Inventory,
  Findings,
  Inspect,
  Costs,
  Notices,
  Reports,
  Settings,
} from "./pages";
import "@fontsource-variable/inter";
import "./style.css";

const pages = {
  Overview: LayoutDashboard,
  Resources: Boxes,
  "Cost analytics": ChartNoAxesCombined,
  Optimization: Lightbulb,
  Alerts: Bell,
  Reports: FileBarChart,
  Settings: Settings2,
};
const views = Object.keys(pages) as View[];
function Login() {
  const [error, setError] = useState("");
  return (
    <div className="login">
      <form
        className="panel"
        onSubmit={async (e) => {
          e.preventDefault();
          try {
            await api(
              "login",
              Object.fromEntries(new FormData(e.currentTarget)),
            );
            location.reload();
          } catch (err) {
            setError((err as Error).message);
          }
        }}
      >
        <Brand />
        <h2>Sign in to your workspace</h2>
        <input
          aria-label="Username"
          name="name"
          autoComplete="username"
          placeholder="Username"
          required
        />
        <input
          aria-label="Password"
          type="password"
          name="password"
          autoComplete="current-password"
          placeholder="Password"
          required
        />
        {error && <p role="alert">{error}</p>}
        <button className="btn primary">
          Sign in <ArrowRight />
        </button>
      </form>
    </div>
  );
}

function App() {
  const [view, setView] = useState<View>(
    views.find((v) => encodeURIComponent(v) === location.hash.slice(1)) ||
      "Overview",
  );
  const [light, setLight] = useState(
    localStorage.getItem("cpTheme") === "light",
  );
  const [side, setSide] = useState(false),
    [mobile, setMobile] = useState(false);
  const [user, setUser] = useState<User>(),
    [login, setLogin] = useState(false),
    [d, set] = useState<Dashboard>();
  const [alerts, setAlerts] = useState<Notice[]>([]),
    [archive, setArchive] = useState<Archive[]>([]);
  const [loading, setLoading] = useState(false),
    [error, fail] = useState(""),
    [tick, reload] = useState(0);
  const [provider, setProvider] = useState<Scope>("All"),
    [days, range] = useState(30);
  const [dates, setDates] = useState([day(30), day(1)]);
  const [popup, show] = useState(""),
    [item, inspect] = useState<Resource | Advice>(),
    [q, search] = useState("");
  const [kind, choose] = useState("Inventory"),
    [toast, notify] = useState("");
  const filtered = [
    "Overview",
    "Resources",
    "Cost analytics",
    "Optimization",
  ].includes(view);
  const effective = filtered ? provider : "All";
  const start = days ? day(days) : dates[0],
    end = days ? day(1) : dates[1];
  const params = new URLSearchParams({
    provider: effective,
    start,
    end,
  }).toString();
  const go = (v: View) => {
    setView(v);
    location.hash = encodeURIComponent(v);
    setMobile(false);
    show("");
    window.scrollTo(0, 0);
  };
  const hide = () => show("");
  const handle = (e: Error) => {
    if (e.message === "auth") setLogin(true);
    else if (e.name !== "AbortError") fail(e.message);
  };
  useEffect(() => {
    localStorage.setItem("cpTheme", light ? "light" : "dark");
    document.documentElement.dataset.theme = light ? "light" : "dark";
  }, [light]);
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        search("");
        show("search");
      }
      if (e.key === "Escape") setMobile(false);
    };
    const change = () =>
      setView(
        views.find((v) => encodeURIComponent(v) === location.hash.slice(1)) ||
          "Overview",
      );
    window.addEventListener("keydown", key);
    window.addEventListener("hashchange", change);
    const timer = setInterval(() => reload((t) => t + 1), 60000);
    return () => {
      window.removeEventListener("keydown", key);
      window.removeEventListener("hashchange", change);
      clearInterval(timer);
    };
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    const get = <T,>(path: string) =>
      api<T>(path, undefined, controller.signal);
    setLoading(true);
    fail("");
    Promise.all([
      get<User>("me"),
      get<Dashboard>("dashboard?" + params),
      get<Notice[]>("alerts"),
      get<Archive[]>("reports"),
    ])
      .then(([u, data, a, r]) => {
        setUser(u);
        set(data);
        setAlerts(a);
        setArchive(r);
      })
      .catch(handle)
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [params, tick]);
  useEffect(() => {
    if (toast) {
      const id = setTimeout(() => notify(""), 2600);
      return () => clearTimeout(id);
    }
  }, [toast]);
  async function read(ids: number[]) {
    try {
      await api("alerts/read", ids);
      setAlerts(
        alerts.map((r) => (ids.includes(r.id) ? { ...r, read: true } : r)),
      );
    } catch (e) {
      handle(e as Error);
    }
  }
  async function collect() {
    try {
      notify("Collecting data…");
      await api("collect", {});
      reload((t) => t + 1);
      notify("Collection finished");
    } catch (e) {
      handle(e as Error);
    }
  }
  if (login) return <Login />;
  if (!user || !d)
    return (
      <div className="login">
        <Brand />
        {error ? (
          <>
            <p>{error}</p>
            <button className="btn" onClick={() => reload((t) => t + 1)}>
              Retry
            </button>
          </>
        ) : (
          <small>Loading workspace…</small>
        )}
      </div>
    );
  const unread = alerts.filter((a) => !a.read).length;
  const demo = user.mode === "demo";
  const current = d.sync
    .map((s) => s.collected)
    .filter(Boolean)
    .sort()[0];
  const found = d.inventory
    .filter((r) =>
      (r.name + " " + r.rid + " " + r.provider + " " + r.service)
        .toLowerCase()
        .includes(q.toLowerCase()),
    )
    .slice(0, 8);
  const initials = user.name
    .split(" ")
    .slice(0, 2)
    .map((w) => w[0])
    .join("")
    .toUpperCase();
  return (
    <div
      className={"shell " + (side ? "compact " : "") + (mobile ? "mobile" : "")}
    >
      {mobile && (
        <button
          className="shade"
          aria-label="Dismiss menu"
          onClick={() => setMobile(false)}
        />
      )}
      <aside>
        <Brand />
        <button
          className="close icon"
          onClick={() => setMobile(false)}
          aria-label="Close menu"
        >
          <X />
        </button>
        <nav>
          {views.map((v, i) => {
            const Icon = pages[v];
            return (
              <div key={v}>
                {[0, 4, 6].includes(i) && (
                  <div className="caption">
                    {i === 0 ? "Workspace" : i === 4 ? "Monitoring" : "System"}
                  </div>
                )}
                <button
                  title={v}
                  className={view === v ? "active" : ""}
                  onClick={() => go(v)}
                >
                  <Icon />
                  <span>{v}</span>
                  {v === "Alerts" && !!unread && <b>{unread}</b>}
                </button>
              </div>
            );
          })}
        </nav>
        <div className="sources">
          <div className="caption">Cloud providers</div>
          {user.providers.map((p) => (
            <button
              key={p}
              title={"Filter by " + p}
              onClick={() => {
                setProvider(p);
                go("Overview");
              }}
            >
              <Logo name={p} />
              <span>{p === "Azure" ? "Microsoft Azure" : "AWS"}</span>
              <i
                className={
                  d.sync.find((s) => s.provider === p)?.warnings.length
                    ? "issue"
                    : ""
                }
              />
            </button>
          ))}
        </div>
        <button
          className="account"
          title="Account"
          onClick={() => show("account")}
        >
          <span className="avatar">{initials}</span>
          <span className="grow">
            {user.name}
            <small>{user.role}</small>
          </span>
          <ChevronDown />
        </button>
      </aside>
      <main>
        <header>
          <button
            aria-label="Collapse sidebar"
            className="icon desktop"
            onClick={() => setSide(!side)}
          >
            <PanelLeft />
          </button>
          <button
            aria-label="Open menu"
            className="icon hamburger"
            onClick={() => setMobile(true)}
          >
            <Menu />
          </button>
          <span className="divider" />
          <div className="crumb">
            Workspace <ChevronRight /> <b>{view}</b>
          </div>
          <div className="spacer" />
          <button
            className="search"
            onClick={() => {
              search("");
              show("search");
            }}
            aria-label="Search resources"
          >
            <Search />
            <span>Search resources…</span>
            <kbd>Ctrl K</kbd>
          </button>
          <span className={"mode " + (demo ? "violet" : "green")}>
            {demo ? <FlaskConical /> : <Cloud />}
            {demo ? "Demo · Synthetic data" : "Live data"}
          </span>
          <span className="divider" />
          <button
            className="icon"
            aria-label={light ? "Dark mode" : "Light mode"}
            onClick={() => setLight(!light)}
          >
            {light ? <Moon /> : <Sun />}
          </button>
          <button
            className="icon bell"
            aria-label="Notifications"
            onClick={() => show("bell")}
          >
            <Bell />
            {unread > 0 && <i />}
          </button>
        </header>
        <div className="body">
          <div className="pagehead">
            <div>
              <h1>{view}</h1>
              <div className="fresh">
                <i />
                {current
                  ? "Last updated " + stamp(current)
                  : "Awaiting first collection"}
                <button
                  className={"icon " + (loading ? "spin" : "")}
                  title="Refresh dashboard"
                  aria-label="Refresh dashboard"
                  onClick={() => {
                    reload((t) => t + 1);
                    notify("Refreshing dashboard…");
                  }}
                >
                  <RefreshCw />
                </button>
              </div>
            </div>
            {filtered && (
              <div className="controls">
                <Select
                  icon={
                    provider === "All" ? <Cloud /> : <Logo name={provider} />
                  }
                  label="Provider"
                  value={provider === "All" ? "All providers" : provider}
                  options={["All providers", ...user.providers]}
                  set={(v) =>
                    setProvider(v === "All providers" ? "All" : (v as Scope))
                  }
                />
                <button className="btn" onClick={() => show("dates")}>
                  <CalendarDays />
                  {days
                    ? "Last " + days + " days"
                    : shortDate(start) + " – " + shortDate(end)}
                  <ChevronDown size={14} />
                </button>
                {user.role !== "viewer" && (
                  <button
                    className="btn primary"
                    onClick={() => {
                      choose(
                        view === "Optimization"
                          ? "Recommendations"
                          : view === "Resources"
                            ? "Inventory"
                            : "Costs",
                      );
                      show("export");
                    }}
                  >
                    <Download />
                    Export
                  </button>
                )}
              </div>
            )}
          </div>
          {error && (
            <div className="note" role="alert">
              {error}{" "}
              <button className="link" onClick={() => reload((t) => t + 1)}>
                Retry
              </button>
            </div>
          )}
          {d.sync.map((s) =>
            s.warnings.map((w) => (
              <div className="note" key={s.provider + w}>
                {s.provider} · {w}
              </div>
            )),
          )}
          {filtered && (d.estimated || d.billingDays < d.series.length) && (
            <div className="note">
              {d.estimated ? "Includes provider estimates. " : ""}
              {d.billingDays} of {d.series.length} days have billing records.
              Totals may be partial.
            </div>
          )}
          {view === "Overview" && (
            <>
              <KPIs d={d} go={go} />
              <div className="pair">
                <Trend d={d} />
                <Services d={d} />
              </div>
              <div className="pair lower">
                <Inventory d={d} open={inspect} more={() => go("Resources")} />
                <Findings
                  d={d}
                  open={inspect}
                  more={() => go("Optimization")}
                />
              </div>
            </>
          )}
          {view === "Resources" && (
            <Inventory key={provider} d={d} open={inspect} />
          )}
          {view === "Cost analytics" && <Costs d={d} />}
          {view === "Optimization" && <Findings d={d} open={inspect} />}
          {view === "Reports" && <Reports rows={archive} user={user} />}
          {view === "Alerts" && <Notices rows={alerts} read={read} />}
          {view === "Settings" && (
            <Settings user={user} d={d} collect={collect} />
          )}
          <footer>
            {demo ? "Synthetic demo data" : "Live provider data"} ·{" "}
            {filtered ? d.start + " – " + d.end + " UTC · " : ""}Read-only
            monitoring
          </footer>
        </div>
      </main>
      {item && <Inspect item={item} close={() => inspect(undefined)} />}
      {popup === "dates" && (
        <Modal title="Date range" close={hide}>
          <p>
            Costs and utilization use complete UTC days. Inventory shows the
            latest observations.
          </p>
          <div className="presets">
            {[7, 14, 30, 90].map((n) => (
              <button
                className={"btn " + (days === n ? "selected" : "")}
                key={n}
                onClick={() => {
                  range(n);
                  hide();
                }}
              >
                {n} days
              </button>
            ))}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const fd = new FormData(e.currentTarget);
              const a = String(fd.get("start")),
                b = String(fd.get("end"));
              if (a > b || Date.parse(b) - Date.parse(a) > 89 * 86400000) {
                const field =
                  e.currentTarget.querySelector<HTMLInputElement>(
                    "input[name=end]",
                  )!;
                field.setCustomValidity("Choose a range of 1–90 days.");
                field.reportValidity();
                field.setCustomValidity("");
                return;
              }
              setDates([a, b]);
              range(0);
              hide();
            }}
          >
            <div className="dateform">
              {[start, end].map((v, i) => (
                <label key={i}>
                  {i ? "End date" : "Start date"}
                  <input
                    required
                    type="date"
                    name={i ? "end" : "start"}
                    defaultValue={v}
                    min={day(180)}
                    max={day(1)}
                  />
                </label>
              ))}
            </div>
            <button className="btn primary">Apply custom range</button>
          </form>
        </Modal>
      )}
      {popup === "export" && (
        <Modal title="Export report" close={hide}>
          <p>
            {provider === "All" ? "All providers" : provider} · {start} – {end}{" "}
            UTC
          </p>
          {["Costs", "Inventory", "Weekly utilization", "Recommendations"].map(
            (k) => (
              <button key={k} className="option" onClick={() => choose(k)}>
                {k === "Weekly utilization" ? "Period utilization" : k}
                {kind === k && <Check />}
              </button>
            ),
          )}
          <div className="presets">
            {["CSV", "PDF"].map((f) => (
              <a
                key={f}
                className="btn primary"
                download
                href={
                  "/api/export?" +
                  params +
                  "&kind=" +
                  encodeURIComponent(kind) +
                  "&format=" +
                  f.toLowerCase()
                }
                onClick={hide}
              >
                <Download />
                Download {f}
              </a>
            ))}
          </div>
        </Modal>
      )}
      {popup === "bell" && (
        <Modal title="Notification center" close={hide}>
          <Notices rows={alerts.slice(0, 6)} read={read} />
          <button className="link" onClick={() => go("Alerts")}>
            View all alerts <ArrowRight />
          </button>
        </Modal>
      )}
      {popup === "search" && (
        <Modal title="Find a resource" close={hide}>
          <label className="input">
            <Search />
            <input
              autoFocus
              value={q}
              onChange={(e) => search(e.target.value)}
              placeholder="Name, provider, service, or ID"
            />
          </label>
          {found.map((r) => (
            <button
              key={r.provider + r.rid}
              className="option"
              onClick={() => {
                hide();
                inspect(r);
              }}
            >
              <Logo name={r.provider} />
              <span className="grow">{r.name}</span>
              <small>{r.service}</small>
            </button>
          ))}
          {!found.length && <Empty>No matching resources in this scope.</Empty>}
        </Modal>
      )}
      {popup === "account" && (
        <Modal title={user.name} close={hide}>
          <p>
            {user.role} · {demo ? "Demo workspace" : "Live workspace"}
          </p>
          <button className="option" onClick={() => go("Settings")}>
            Settings <Settings2 />
          </button>
          {demo && user.name === "Demo Analyst" ? (
            <button className="option" onClick={() => setLogin(true)}>
              Sign in with another account <ArrowRight />
            </button>
          ) : (
            <button
              className="option"
              onClick={async () => {
                await api("logout", {});
                location.reload();
              }}
            >
              Sign out <LogOut />
            </button>
          )}
        </Modal>
      )}
      {toast && !popup && (
        <div className="toast" role="status">
          {toast}
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
