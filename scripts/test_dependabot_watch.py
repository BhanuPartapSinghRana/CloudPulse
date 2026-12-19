"""Deterministic tests for the hosted monitor. No external requests."""

import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

import dependabot_watch as watch

NOW = "2026-12-21T11:00:00Z"
FIX = "2026-12-21T10:00:00Z"
OLD = "2026-12-18T05:00:00Z"
HEAD = "a" * 40
RUN = dict(
    id=10,
    run_attempt=2,
    status="completed",
    name="Graph Update: pip in /backend #1",
    head_sha=HEAD,
    head_branch="main",
    run_started_at=NOW,
    conclusion="success",
    event="dynamic",
)
OK = watch.Audit(1, 0, 0, True)
WORKFLOWS = {p: dict(id=i, path=p) for i, p in enumerate((watch.GRAPH, watch.CI, watch.WATCH), 1)}
MONITOR = dict(id=3, path=watch.WATCH, state="active", updated_at=OLD)
OPEN = dict(state="open", user=dict(login=watch.OWNER))


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(watch, "status"))
        self.api = self.enterContext(patch.object(watch, "api"))
        self.api.return_value = []
        self.tracker = watch.Tracker(live=True)
        self.api.reset_mock()

    def test_upstream_filter_and_privacy(self):
        def fake_api(endpoint):
            if endpoint == watch.UPSTREAM:
                return dict(state="open")
            if "/comments" in endpoint:
                return [
                    dict(id=i, author_association=a, updated_at=t, body=b)
                    for i, a, t, b in [
                        (1, "MEMBER", OLD, "released"),
                        (2, "NONE", NOW, "released"),
                        (3, "MEMBER", NOW, "Not released yet @other"),
                        (4, "OWNER", NOW, "Fix deployed. @other"),
                    ]
                ]
            if watch.CORE in endpoint:
                return [
                    dict(
                        id=9,
                        published_at=NOW,
                        draft=False,
                        prerelease=False,
                        name="rehash",
                        tag_name="v2.1.1",
                        body="private details",
                    )
                ]
            return []

        self.api.side_effect = fake_api
        events = list(watch.upstream_events())
        self.assertEqual([e.candidate for e in events], [False, True, True])
        self.assertNotIn("@other", str(events))
        self.assertNotIn("private details", str(events))

    def test_only_actions_bot_can_acknowledge_events(self):
        self.tracker.queue("online", "message")
        self.tracker.queue("online", "duplicate")
        self.tracker.send()
        body = self.api.call_args.kwargs["post"]["body"]
        self.assertEqual(body.count("@" + watch.OWNER), 1)
        self.assertNotIn("duplicate", body)
        for account in ("unrelated", "github-actions[bot]"):
            self.api.return_value = [dict(user=dict(login=account), body=body)]
            self.assertEqual(watch.Tracker(False).known("online"), account == "github-actions[bot]")

    def test_dry_run_has_no_writes(self):
        tracker = watch.Tracker(live=False)
        self.api.reset_mock()
        watch.ensure_ci(tracker, None, HEAD, FIX)
        tracker.send()
        self.api.assert_not_called()

    @patch.dict(watch.os.environ, GITHUB_RUN_ID="123")
    def test_activation_checks_schedule_and_dispatches_once_without_claiming_fix(self):
        self.api.side_effect = [MONITOR, None, dict(MONITOR, updated_at=NOW), {"sha": HEAD}, None]
        probe = watch.renew_monitor(self.tracker, datetime.fromisoformat(NOW))
        self.assertEqual(probe, NOW)
        with patch.object(watch, "latest", side_effect=[None, dict(RUN, run_started_at=OLD)]):
            watch.check_after_fix(self.tracker, WORKFLOWS, "", 123, probe)
        self.assertEqual(self.api.call_args_list[1].args, (watch.WATCH_API + "/enable",))
        self.assertEqual(self.api.call_args_list[1].kwargs, {"method": "PUT"})
        self.assertEqual(
            self.api.call_args.args, (watch.ROOT + "/actions/workflows/ci.yml/dispatches",)
        )
        self.assertEqual(self.api.call_args.kwargs, {"post": {"ref": "main"}})
        self.assertFalse(self.tracker.known("verified"))
        self.assertTrue(self.tracker.known(watch.RENEWED))
        self.assertEqual(len(self.tracker.messages), 2)

    def test_no_pushes_for_180_days(self):
        start = datetime.fromisoformat(NOW)
        schedule = dict(MONITOR, updated_at=NOW)
        renewals = []

        def github(endpoint, **kwargs):
            if endpoint == watch.WATCH_API:
                return dict(schedule)
            self.assertEqual(endpoint, watch.WATCH_API + "/enable")
            self.assertEqual(kwargs, {"method": "PUT"})
            renewals.append(day)
            schedule["updated_at"] = now.isoformat()

        self.api.side_effect = github
        self.tracker.seen.add(watch.key_for(watch.RENEWED))
        for day in range(181):
            now = start + timedelta(days=day)
            self.assertIsNone(watch.renew_monitor(self.tracker, now))
            self.assertLess(
                now - datetime.fromisoformat(schedule["updated_at"]), timedelta(days=60)
            )
        self.assertEqual(renewals, [28, 56, 84, 112, 140, 168])
        self.assertFalse(self.tracker.messages)

    def test_disabled_or_different_workflow_and_dry_run_never_write(self):
        for change in (dict(state="disabled_manually"), dict(path=watch.CI)):
            self.api.reset_mock()
            self.api.return_value = dict(MONITOR, **change)
            with self.assertRaises(RuntimeError):
                watch.renew_monitor(self.tracker, datetime.fromisoformat(NOW))
            self.api.assert_called_once_with(watch.WATCH_API)
        self.tracker.live = False
        self.api.reset_mock()
        self.api.return_value = MONITOR
        watch.renew_monitor(self.tracker, datetime.fromisoformat(NOW))
        self.api.assert_called_once_with(watch.WATCH_API)

    @patch.dict(watch.os.environ, GITHUB_RUN_ID="123")
    def test_verify_readback_and_retry_after_transient_failure(self):
        now = datetime.fromisoformat(NOW)
        for invalid in [
            MONITOR,
            dict(MONITOR, updated_at=NOW, state="disabled_manually"),
            dict(MONITOR, id=12, updated_at=NOW),
            dict(MONITOR, updated_at=FIX),
        ]:
            self.api.side_effect = [MONITOR, None, invalid]
            with self.assertRaises(RuntimeError):
                watch.renew_monitor(self.tracker, now)
            self.assertFalse(self.tracker.known(watch.RENEWED))
        self.api.side_effect = [
            MONITOR,
            RuntimeError("unavailable"),
            MONITOR,
            None,
            dict(MONITOR, updated_at=NOW),
        ]
        with self.assertRaises(RuntimeError):
            watch.renew_monitor(self.tracker, now - timedelta(hours=1))
        self.assertEqual(watch.renew_monitor(self.tracker, now), NOW)

    def test_renewal_failure_still_delivers_real_alerts(self):
        self.api.side_effect = [OPEN, [], RuntimeError("unavailable"), {"workflows": []}, None]
        event = watch.Event("reply", "Maintainer update", watch.ISSUE_URL, NOW)
        with (
            patch.object(watch, "upstream_events", return_value=[event]),
            patch.object(watch, "check_after_fix") as verify,
            self.assertRaises(RuntimeError),
        ):
            watch.watch(True)
        verify.assert_called_once()
        self.assertEqual(self.api.call_args.args, (watch.TRACKER + "/comments",))
        body = self.api.call_args.kwargs["post"]["body"]
        self.assertIn("Maintainer update", body)
        self.assertIn("Schedule renewal", body)
        self.assertNotIn("unavailable", body)

    def test_closed_or_verified_tracker_stops_renewal(self):
        self.api.return_value = dict(OPEN, state="closed")
        watch.watch(True)
        self.api.assert_called_once_with(watch.TRACKER)
        self.api.reset_mock()
        marker = f"<!-- {watch.MARK}:{watch.key_for('verified')} -->"
        self.api.side_effect = [OPEN, [dict(user=dict(login="github-actions[bot]"), body=marker)]]
        watch.watch(True)
        self.assertEqual(self.api.call_count, 2)

    def test_graph_and_self_selection(self):
        self.api.return_value = {
            "workflow_runs": [dict(RUN, id=21), dict(RUN, id=22, name="unrelated"), RUN]
        }
        self.assertEqual(watch.latest(WORKFLOWS[watch.GRAPH], 21), RUN)

    def test_log_evidence(self):
        submitted = "proxy | 204 /update_jobs/42/create_dependency_submission"
        job = dict(id=21, name="update-pip-graph", head_sha=HEAD, conclusion="success")
        check = dict(conclusion="success", output=dict(annotations_count=0))
        for output, clean, success in [
            (submitted, True, True),
            ("payload only", True, False),
            ("", False, False),
            ("rehash: warning: skipping ca-certificates.crt\n" + submitted, False, True),
            ("DeprecationWarning: obsolete", False, False),
            ("##[error]failure", False, False),
        ]:
            self.api.side_effect = [{"jobs": [job]}, check, output]
            report = watch.audit(RUN)
            self.assertEqual((report.clean, report.submitted), (clean, success))
        self.api.side_effect = [{"jobs": [dict(job, conclusion="skipped")]}]
        self.assertFalse(watch.audit(RUN).clean)
        self.api.side_effect = [
            {"jobs": [job]},
            dict(check, output=dict(annotations_count=1)),
            [dict(annotation_level="warning")],
            submitted,
        ]
        self.assertFalse(watch.audit(RUN).clean)

    def simulate(self, graph=RUN, ci=RUN, monitor=RUN, results=(OK, OK, OK), since=FIX):
        self.api.return_value = {"sha": HEAD}
        with (
            patch.object(watch, "latest", side_effect=[graph, ci, monitor]),
            patch.object(watch, "audit", side_effect=results),
        ):
            watch.check_after_fix(self.tracker, WORKFLOWS, since, 999)

    def test_before_fix_no_repeat_of_original_warning(self):
        self.simulate(graph=dict(RUN, run_started_at=OLD), since="")
        self.assertFalse(self.tracker.messages)
        self.api.assert_not_called()

    def test_dispatch_once_and_wait_for_managed_graph(self):
        for _ in range(2):
            self.simulate(graph=None, ci=dict(RUN, run_started_at=OLD))
        posts = [c for c in self.api.call_args_list if "post" in c.kwargs]
        self.assertEqual(len(posts), 1)
        self.assertTrue(posts[0].args[0].endswith("/ci.yml/dispatches"))
        self.assertEqual(posts[0].kwargs["post"], {"ref": "main"})
        self.assertFalse(self.tracker.known("verified"))

    def test_no_all_clear_for_stale_or_incomplete_evidence(self):
        self.simulate(graph=dict(RUN, run_started_at=OLD))
        self.simulate(results=[watch.Audit(1, 0, 0, False)])
        self.simulate(results=[OK, watch.Audit(5, 1, 0, False)])
        self.simulate(monitor=None)
        self.simulate(monitor=dict(RUN, head_sha="b" * 40))
        self.assertFalse(self.tracker.known("verified"))

    def test_all_workflows_verified(self):
        self.simulate(results=[OK, watch.Audit(5, 0, 0, False), OK])
        self.assertTrue(self.tracker.known("verified"))
        self.assertIn("7 jobs across 3 workflows", self.tracker.messages[-1])

    def test_delayed_graph_uses_fresh_ci_even_after_a_long_wait(self):
        delayed = dict(RUN, run_started_at="2027-05-20T10:00:00Z")
        for _ in range(2):
            self.simulate(graph=delayed, ci=RUN)
        posts = [c for c in self.api.call_args_list if "post" in c.kwargs]
        self.assertEqual(len(posts), 1)
        self.assertFalse(self.tracker.known("verified"))
        self.simulate(graph=delayed, ci=delayed, monitor=delayed)
        self.assertTrue(self.tracker.known("verified"))

    def test_clean_graph_without_announcement(self):
        self.simulate(since="")
        self.assertTrue(self.tracker.known("verified"))


if __name__ == "__main__":
    unittest.main()
