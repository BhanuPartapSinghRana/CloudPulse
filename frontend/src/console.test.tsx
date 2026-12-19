import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Inventory, Findings, Notices } from "./pages";
import { KPIs } from "./charts";
import { type Dashboard, type Resource, pct, usd } from "./data";

const asset: Resource = {
  tags: {},
  size: null,
  storage: null,
  bytes_used: null,
  observed: "2026-05-20T00:00:00Z",
  avg: null,
  peak: null,
  name: "gateway",
  rid: "i-test",
  provider: "AWS",
  region: "us-east-1",
  status: "Healthy",
  service: "EC2",
  memory: null,
  cpu: 0,
  cost: 9,
};
const data: Dashboard = {
  mode: "demo",
  start: "2026-05-19",
  end: "2026-05-19",
  provider: "All",
  sync: [],
  billingDays: 1,
  estimated: false,
  monthly: [],
  services: [],
  providers: [],
  breakdown: [],
  budget: {
    month: "2026-05",
    spent: 9,
    limit: null,
    forecast: null,
    threshold: 80,
    days: 1,
  },
  inventory: [
    asset,
    { ...asset, rid: "other", name: "store", service: "S3", cpu: null },
  ],
  total: 9,
  series: [],
  cpu: 0,
  savings: null,
  change: null,
  advice: [
    {
      name: "gateway",
      title: "Missing required tags",
      reason: "Add allocation tags",
      evidence: "Missing Owner",
      memory: null,
      provider: "AWS",
      priority: "Low",
      rid: asset.rid,
      savings: null,
      cpu: 0,
    },
  ],
};
afterEach(cleanup);
it("distinguishes absent observations from zero", () => {
  expect(pct(null)).toBe("—");
  expect(pct(0)).toBe("0.0%");
  expect(usd(0)).toBe("$0.00");
  expect(usd(null)).toBe("—");
});
it("filters inventory and opens the resource", async () => {
  const open = vi.fn(),
    user = userEvent.setup();
  render(<Inventory d={data} open={open} />);
  await user.selectOptions(screen.getByLabelText("Service"), "EC2");
  expect(screen.queryByText("store")).toBeNull();
  await user.click(screen.getByText("gateway"));
  expect(open).toHaveBeenCalledWith(asset);
  await user.type(screen.getByRole("textbox"), "west");
  expect(screen.getByText(/No resources/)).toBeTruthy();
});
it("filters evidence by priority", async () => {
  const user = userEvent.setup(),
    open = vi.fn();
  render(<Findings d={data} open={open} />);
  await user.click(screen.getByText("Missing required tags"));
  expect(open).toHaveBeenCalledWith(data.advice[0]);
  await user.selectOptions(screen.getByLabelText("Filter priority"), "High");
  expect(screen.getByText(/No findings/)).toBeTruthy();
});
it("navigates from the spend card", async () => {
  const user = userEvent.setup(),
    go = vi.fn();
  render(<KPIs d={data} go={go} />);
  await user.click(screen.getByText("Total spend"));
  expect(go).toHaveBeenCalledWith("Cost analytics");
});
it("marks notifications by id", async () => {
  const user = userEvent.setup(),
    read = vi.fn();
  render(
    <Notices
      rows={[
        {
          id: 22,
          title: "Threshold",
          provider: "Azure",
          detail: "test",
          severity: "Critical",
          read: false,
          resolved: false,
          created: "2026-05-20T00:00:00Z",
        },
      ]}
      read={read}
    />,
  );
  await user.click(screen.getByText("Mark all as read"));
  expect(read).toHaveBeenCalledWith([22]);
});
