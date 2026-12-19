"""CloudPulse's GitHub-hosted Dependabot #16738 watch. Read-only unless run with --live."""

import argparse
import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

OWNER = "BhanuPartapSinghRana"
REPO = f"{OWNER}/CloudPulse"
ROOT = f"repos/{REPO}"
WEB = f"https://github.com/{REPO}"
TRACKER = f"{ROOT}/issues/1"
CORE = "dependabot/dependabot-core"
UPSTREAM = f"repos/{CORE}/issues/16738"
ISSUE_URL = f"https://github.com/{CORE}/issues/16738"
BASELINE = "2026-12-19T11:10:44Z"
GRAPH = "dynamic/dependabot/update-graph"
CI = ".github/workflows/ci.yml"
WATCH = ".github/workflows/dependabot-watch.yml"
WATCH_API = f"{ROOT}/actions/workflows/dependabot-watch.yml"
RENEW_AFTER = timedelta(days=28)
RENEWED = "automatic-renewal-enabled"
REQUEST_ERRORS = (RuntimeError, subprocess.TimeoutExpired, ValueError, KeyError)
MARK = "cloudpulse-16738"
MAINTAINERS = {"MEMBER", "OWNER", "COLLABORATOR"}
TOPIC = re.compile(
    r"\b16738\b|\brehash\b|ca-certificates\.crt|update-ca-certificates", re.IGNORECASE
)
ROLLOUT = re.compile(
    r"\b(released|deployed|shipped|rolled out|live in production|fixed in)\b", re.IGNORECASE
)
NEGATIVE = re.compile(
    r"\b(not|never|isn't|hasn't|haven't|yet|will be|to be|when|once)\b", re.IGNORECASE
)
DIAGNOSTIC = re.compile(r"(?i)warn(?:ing|ings)?\b|deprecat|\[DEP\d+\]|##\[error\]|::error::|⚠")
SUBMISSION = re.compile(r"\b2\d\d /update_jobs/\d+/create_dependency_submission\b")
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def api(endpoint, *, post=None, raw=False, method="GET"):
    """Pass only fixed GitHub API paths to gh. Never echo log contents or auth data."""
    args = ["gh", "api", endpoint, "--method", "POST" if post is not None else method]
    if post is not None:
        args += ["--input", "-"]
    result = subprocess.run(
        args,
        input=json.dumps(post).encode() if post is not None else None,
        capture_output=True,
        timeout=90,
        check=False,
    )
    if result.returncode:
        status = re.search(rb"HTTP (\d{3})", result.stderr)
        code = status[1].decode() if status else "unknown status"
        raise RuntimeError(f"GitHub request failed ({code}) for {endpoint}")
    if raw:
        return result.stdout.decode("utf-8-sig", errors="replace")
    return json.loads(result.stdout) if result.stdout else None


def pages(endpoint, field=None):
    sep = "&" if "?" in endpoint else "?"
    page = 1
    while True:
        result = api(f"{endpoint}{sep}per_page=100&page={page}")
        rows = result[field] if field else result
        yield from rows
        if len(rows) < 100:
            return
        page += 1


@dataclass(frozen=True)
class Event:
    key: str
    label: str
    url: str
    at: str
    candidate: bool = False


def upstream_events():
    """Use upstream text only for classification. Never publish it or run commands from it."""
    issue = api(UPSTREAM)
    for item in pages(f"{UPSTREAM}/comments"):
        stamp = item["updated_at"]
        if stamp <= BASELINE or item["author_association"] not in MAINTAINERS:
            continue
        body = item["body"] or ""
        possible = any(
            ROLLOUT.search(s) and not NEGATIVE.search(s) for s in re.split(r"[.!?\n]", body)
        )
        ident = int(item["id"])
        yield Event(
            f"reply-{ident}-{stamp}",
            "Maintainer update",
            f"{ISSUE_URL}#issuecomment-{ident}",
            stamp,
            possible,
        )
    if issue["state"] == "closed" and issue["closed_at"] > BASELINE:
        yield Event(
            f"closed-{issue['closed_at']}",
            "Upstream issue closed",
            ISSUE_URL,
            issue["closed_at"],
            issue.get("state_reason") == "completed",
        )
    for project in (CORE, "github/dependabot-action"):
        for release in pages(f"repos/{project}/releases"):
            stamp = release["published_at"]
            if not stamp or release["draft"] or release["prerelease"]:
                continue
            # GitHub lists recent releases first. Stop after the pre-watch releases.
            if stamp <= BASELINE:
                break
            if TOPIC.search(f"{release.get('name') or ''}\n{release.get('body') or ''}"):
                url = f"https://github.com/{project}/releases/tag/{quote(release['tag_name'], safe='')}"
                yield Event(
                    f"release-{int(release['id'])}", "Relevant upstream release", url, stamp, True
                )


def key_for(text):
    return hashlib.sha256(text.encode()).hexdigest()[:24]


class Tracker:
    """Persist deduplication keys in bot-authored tracker comments across hosted runners."""

    def __init__(self, live):
        self.live = live
        self.messages = []
        self.seen = set()
        for c in pages(f"{TRACKER}/comments"):
            if c["user"]["login"] == "github-actions[bot]":
                self.seen.update(re.findall(rf"<!-- {MARK}:([a-f0-9]{{24}}) -->", c["body"]))

    def known(self, event):
        return key_for(event) in self.seen

    def queue(self, event, message):
        if self.known(event):
            return
        key = key_for(event)
        self.messages.append(f"{message}\n<!-- {MARK}:{key} -->")
        self.seen.add(key)

    def send(self):
        if not self.messages:
            return
        body = f"@{OWNER}\n\n" + "\n\n".join(self.messages)
        if self.live:
            api(f"{TRACKER}/comments", post={"body": body})
        print(f"New tracked events: {len(self.messages)}")


def status(message):
    print(message)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as f:
            f.write(message + "\n\n")


def renew_monitor(tracker, now):
    """Refresh only this active schedule. GitHub stores the timestamp across runners."""
    workflow = api(WATCH_API)
    if workflow["path"] != WATCH or workflow["state"] != "active":
        raise RuntimeError("Monitor unavailable or intentionally disabled")
    previous = datetime.fromisoformat(workflow["updated_at"])
    first = not tracker.known(RENEWED)
    if not first and now - previous < RENEW_AFTER:
        status(f"Schedule active. Next renewal due {(previous + RENEW_AFTER).date()}.")
        return
    if not tracker.live:
        status("Schedule renewal due. Read-only check.")
        return

    api(f"{WATCH_API}/enable", method="PUT")
    refreshed = api(WATCH_API)
    updated = datetime.fromisoformat(refreshed["updated_at"])
    if (
        refreshed["id"] != workflow["id"]
        or refreshed["path"] != WATCH
        or refreshed["state"] != "active"
        or updated <= previous
        or abs(updated - now) > timedelta(minutes=5)
    ):
        raise RuntimeError("GitHub did not confirm a fresh, active monitor schedule")
    status(
        f"Schedule renewed at {updated.isoformat()}. Next renewal due {(updated + RENEW_AFTER).date()}."
    )
    if first:
        run_id = int(os.environ["GITHUB_RUN_ID"])
        tracker.queue(
            RENEWED,
            f"[Automatic schedule renewal]({WEB}/actions/runs/{run_id}) is active. "
            "The monitor will refresh its schedule every 28 days while verification is pending.",
        )
        return updated.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def latest(workflow, skip_id):
    path = f"{ROOT}/actions/workflows/{int(workflow['id'])}/runs?branch=main"
    for r in pages(path, "workflow_runs"):
        if r["id"] == skip_id or r["head_branch"] != "main":
            continue
        if workflow["path"] == GRAPH and not r["name"].startswith("Graph Update: pip in /backend "):
            continue
        if r["event"] in {"pull_request", "pull_request_target"}:
            continue
        return r
    return None


def link(run):
    return f"{WEB}/actions/runs/{int(run['id'])}/attempts/{int(run['run_attempt'])}"


@dataclass(frozen=True)
class Audit:
    jobs: int
    diagnostics: int
    incomplete: int
    submitted: bool

    @property
    def clean(self):
        return self.jobs > 0 and self.diagnostics == 0 and self.incomplete == 0


def audit(run):
    """Check the actual attempt, including logs for every job and all warning annotations."""
    url = f"{ROOT}/actions/runs/{int(run['id'])}/attempts/{int(run['run_attempt'])}/jobs"
    jobs = list(pages(url, "jobs"))
    diagnostics = 0
    incomplete = int(run["conclusion"] != "success")
    submitted = False
    for job in jobs:
        jid = int(job["id"])
        if job["conclusion"] != "success" or job["head_sha"] != run["head_sha"]:
            incomplete += 1
            continue
        check = api(f"{ROOT}/check-runs/{jid}")
        if check["conclusion"] != "success":
            incomplete += 1
        if check["output"]["annotations_count"]:
            diagnostics += sum(
                a["annotation_level"] in {"warning", "failure"}
                for a in pages(f"{ROOT}/check-runs/{jid}/annotations")
            )
        log = ANSI.sub("", api(f"{ROOT}/actions/jobs/{jid}/logs", raw=True))
        if not log.strip():
            incomplete += 1
        diagnostics += sum(bool(DIAGNOSTIC.search(line)) for line in log.splitlines())
        if job["name"] == "update-pip-graph" and SUBMISSION.search(log):
            submitted = True
    return Audit(len(jobs), diagnostics, incomplete, submitted)


def started(run):
    return (run.get("run_started_at") or run["created_at"]) if run else ""


def ensure_ci(tracker, ci, head, cutoff):
    """Dispatch at most once per main revision and fix signal."""
    if not ci or started(ci) < cutoff or ci["head_sha"] != head:
        dispatch = f"dispatch-{head}-{cutoff}"
        if ci and ci["status"] != "completed":
            return False
        if not tracker.known(dispatch):
            if tracker.live:
                api(f"{ROOT}/actions/workflows/ci.yml/dispatches", post={"ref": "main"})
            tracker.queue(
                dispatch,
                f"Requested [fresh CloudPulse checks]({WEB}/actions/workflows/ci.yml) "
                f"for [main at {head[:7]}]({WEB}/commit/{head}).",
            )
        return False
    return True


def check_after_fix(tracker, workflows, since, skip_id, startup_check=None):
    if not {GRAPH, CI, WATCH} <= workflows.keys():
        raise RuntimeError("Required CloudPulse workflows missing")
    graph = latest(workflows[GRAPH], skip_id)
    ready = graph and started(graph) >= max(since, BASELINE) and graph["status"] == "completed"
    result = audit(graph) if ready else None
    if not since and not (result and result.clean and result.submitted):
        # Exercise the real CI dispatch once on activation, without simulating a fix.
        if startup_check:
            head = api(f"{ROOT}/commits/main")["sha"]
            ensure_ci(tracker, latest(workflows[CI], skip_id), head, startup_check)
        return
    # The managed graph can arrive months after a release, when the original CI
    # logs have expired. Require fresh checks after a clean graph submission.
    cutoff = started(graph) if result and result.clean and result.submitted else since
    head = api(f"{ROOT}/commits/main")["sha"]
    ci = latest(workflows[CI], skip_id)
    ci_current = ensure_ci(tracker, ci, head, cutoff)
    if result is None:
        tracker.queue(
            f"pending-{since}",
            "Awaiting a fresh [managed pip graph job]"
            f"({WEB}/actions/workflows/dependabot/update-graph). GitHub controls its schedule.",
        )
        return
    if not result.clean or not result.submitted:
        tracker.queue(
            f"graph-{link(graph)}",
            f"[Graph verification]({link(graph)}) is incomplete. "
            f"Diagnostics: {result.diagnostics}. Unsuccessful or incomplete checks: "
            f"{result.incomplete}. Submission confirmed: {result.submitted}.",
        )
        return
    tracker.queue(
        f"graph-ok-{link(graph)}",
        f"[The pip graph job]({link(graph)}) submitted dependencies with clean logs.",
    )
    if not ci_current:
        return

    total = result.jobs
    summary = [f"[Dependency Graph]({link(graph)})"]
    for path, workflow in workflows.items():
        if path == GRAPH:
            continue
        run = ci if path == CI else latest(workflow, skip_id)
        if not run or started(run) < cutoff or run["head_sha"] != head:
            if path != WATCH:
                tracker.queue(
                    f"waiting-{workflow['id']}-{cutoff}",
                    f"Waiting for [workflow {workflow['id']}]({WEB}/actions) "
                    "to run on the current main revision.",
                )
            return
        if run["status"] != "completed":
            return
        report = audit(run)
        if not report.clean:
            tracker.queue(
                f"review-{link(run)}",
                f"[Workflow run]({link(run)}) needs review. "
                f"Diagnostics: {report.diagnostics}. Incomplete or unsuccessful checks: "
                f"{report.incomplete}.",
            )
            return
        title = {CI: "CloudPulse checks", WATCH: "Monitor"}.get(path, "Workflow")
        summary.append(f"[{title}]({link(run)})")
        total += report.jobs
    if api(f"{ROOT}/commits/main")["sha"] != head:
        return
    tracker.queue(
        "verified",
        f"**Verification complete.** {total} jobs across {len(workflows)} workflows "
        "passed with no warnings or deprecations in the reviewed attempts. "
        f"CI revision [{head[:7]}]({WEB}/commit/{head}), graph revision "
        f"[{graph['head_sha'][:7]}]({WEB}/commit/{graph['head_sha']}).\n\n" + " · ".join(summary),
    )


def watch(live):
    issue = api(TRACKER)
    if issue["state"] != "open" or issue["user"]["login"] != OWNER or "pull_request" in issue:
        status("Tracker closed or unavailable. No action taken.")
        return
    tracker = Tracker(live)
    if tracker.known("verified"):
        status("Verification already reported. Monitoring complete.")
        return
    run_id = int(os.getenv("GITHUB_RUN_ID", "0"))
    now = datetime.now(UTC)
    startup_check = None
    renewal_error = None
    try:
        startup_check = renew_monitor(tracker, now)
    except REQUEST_ERRORS as exc:
        # A failed refresh must not block alerts or post-fix verification.
        renewal_error = exc
        tracker.queue(
            f"renewal-failed-{now:%Y-%m}",
            f"[Schedule renewal]({WEB}/actions/runs/{run_id}) could not be confirmed. "
            "The next hourly run will check again.",
        )

    since = ""
    try:
        for event in upstream_events():
            message = f"[{event.label}]({event.url})"
            if event.candidate:
                message += " · Checking for a deployed fix."
                since = max(since, event.at)
            tracker.queue(event.key, message)
        workflows = {
            w["path"]: w
            for w in pages(f"{ROOT}/actions/workflows", "workflows")
            if w["state"] == "active"
        }
        check_after_fix(tracker, workflows, since, run_id, startup_check)
        tracker.queue(
            "online",
            f"[Hourly cloud monitoring]({WEB}/actions/workflows/dependabot-watch.yml) "
            "is active. Updates and post-fix verification results will appear here.",
        )
    except REQUEST_ERRORS:
        tracker.queue(
            "inspection-failed",
            f"[Monitor run]({WEB}/actions/runs/{run_id}) could not complete all checks. "
            "Verification remains pending. The next scheduled check will retry.",
        )
        raise
    finally:
        tracker.send()
    if renewal_error:
        raise renewal_error
    status(
        "Monitor check complete. See the [CloudPulse tracker](" + WEB + "/issues/1) for changes."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.live and (
        os.getenv("GITHUB_REPOSITORY") != REPO
        or os.getenv("GITHUB_REF") != "refs/heads/main"
        or os.getenv("GITHUB_WORKFLOW_REF") != f"{REPO}/{WATCH}@refs/heads/main"
        or os.getenv("GITHUB_EVENT_NAME") not in {"schedule", "workflow_dispatch"}
    ):
        parser.error("Live updates require the hosted main-branch monitor.")
    watch(args.live)
