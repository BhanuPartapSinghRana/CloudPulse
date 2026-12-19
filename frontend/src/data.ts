export type Provider = "AWS" | "Azure";
export type Cloud = Provider | "All";
export type View =
  | "Overview"
  | "Resources"
  | "Cost analytics"
  | "Optimization"
  | "Alerts"
  | "Reports"
  | "Settings";
export type Value = number | null;
export type User = {
  name: string;
  role: "analyst" | "admin" | "viewer";
  mode: "live" | "demo";
  providers: Provider[];
  tags: string[];
  interval: number;
  email: boolean;
  threshold: number;
  spike: number;
};
export type Resource = {
  name: string;
  rid: string;
  provider: Provider;
  service: string;
  region: string;
  status: string;
  tags: Record<string, string>;
  size: string | null;
  cpu: Value;
  memory: Value;
  storage: Value;
  bytes_used: Value;
  cost: Value;
  observed: string;
  avg: Value;
  peak: Value;
};
export type Advice = Pick<
  Resource,
  "provider" | "name" | "cpu" | "memory" | "rid"
> & {
  title: string;
  priority: string;
  reason: string;
  savings: Value;
  evidence: string;
};
export type Notice = {
  id: number;
  title: string;
  provider: Cloud;
  detail: string;
  severity: string;
  created: string;
  read: boolean;
  resolved: boolean;
};
export type Archive = {
  id: number;
  kind: string;
  start: string;
  end: string;
  generated: string;
};
export type Day = {
  day: string;
  total: Value;
  cpu: Value;
  AWS: Value;
  Azure: Value;
  avoidable: Value;
};
export type Cost = { name: string; cost: number };
export type Dashboard = {
  mode: string;
  start: string;
  end: string;
  provider: Cloud;
  sync: {
    provider: Provider;
    collected: string | null;
    billed: string | null;
    warnings: string[];
  }[];
  total: Value;
  change: Value;
  billingDays: number;
  estimated: boolean;
  series: Day[];
  monthly: { month: string; cost: number }[];
  services: Cost[];
  providers: Cost[];
  breakdown: (Cost & { rid: string; provider: Provider })[];
  inventory: Resource[];
  cpu: Value;
  advice: Advice[];
  savings: Value;
  budget: {
    month: string;
    spent: Value;
    limit: Value;
    forecast: Value;
    threshold: number;
    days: number;
  };
};
export const usd = (v: Value, digits = 2) =>
  v == null
    ? "—"
    : v.toLocaleString("en-US", {
        style: "currency",
        currency: "USD",
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      });
export const pct = (v: Value) => (v == null ? "—" : v.toFixed(1) + "%");
export const day = (n: number) =>
  new Date(Date.now() - 86400000 * n).toISOString().slice(0, 10);
export const shortDate = (date: string) =>
  new Date(date).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
export const stamp = (v: string) =>
  new Date(v).toLocaleString("en-US", {
    timeZone: "UTC",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }) + " UTC";
export const colors = [
  "#568cff",
  "#28ceba",
  "#ab88ff",
  "#ffae53",
  "#44beed",
  "#76869e",
];
export async function api<T>(
  url: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const res = await fetch("/api/" + url, {
    signal,
    ...(body === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-CloudPulse": "1" },
          body: JSON.stringify(body),
        }),
  });
  if (res.status === 401 && !url.startsWith("login")) throw Error("auth");
  if (!res.ok) {
    const msg = (await res.json().catch(() => ({}))).detail;
    throw Error(
      typeof msg === "string"
        ? msg
        : "Request failed (" +
            res.status +
            "). Check your selections and retry.",
    );
  }
  return res.json();
}
