"""ROLE-3 / ROLE-7: work that is ready to merge or further needs a review from a session that did not write it."""
import copy
import json
import unittest

from common import ROOT, TempProject, read_json

CFG = read_json(ROOT / "jev_task_routing.json")


def order(order_id, role, purpose, pane):
    o = copy.deepcopy(CFG["templates"]["work_order"])
    o.update(task_id="T-1", order_id=order_id, order_revision=1, role_id=role, purpose=purpose, at_stage="x", objective="x", pane_id=pane,
             acceptance_criteria=["x"], input_refs=["x"], input_version="abc", read_scope=["repository:read-only"], stop_conditions=["x"], deliverable="x")
    if purpose in ("implementation", "repair"):
        o["workspace"].update(location="worktree", worktree_path="/w/jev/T-1", branch="jev/T-1", base_ref="main")
    if purpose == "independent_review":
        o["workspace"].update(location="detached_worktree", worktree_path="/w/T-1-rev", commit="abc")
    return o


PLAN = order("O-0", "planner", "planning", "w1:p2")
BUILD = order("O-1", "implementer", "implementation", "w1:p3")
REVIEW = order("O-2", "task-verifier", "independent_review", "w1:p4")
REPAIR = order("O-3", "implementer", "repair", "w1:p5")


def review(order_id="O-2", revision=1, commit="abc", pane="w1:p4"):
    return {**REVIEW, "order_id": order_id, "order_revision": revision, "pane_id": pane, "workspace": {**REVIEW["workspace"], "commit": commit}}


class IndependentReview(TempProject):
    def setUp(self):
        super().setUp()
        code, out = self.install("--harness", "agents")
        self.assertEqual(code, 0, out)

    def record(self, *orders, mode="delivery", risk="standard", rollout="merged", version=None):
        final = {"task_type": "feature", "mode": mode, "risk": risk, "testing_mode": "test_with_change"}
        t = copy.deepcopy(CFG["templates"]["task_record"])
        t.update(final, task_id="T-1", revision=1, status="READY_FOR_PREFLIGHT", workflow_id=risk if mode == "delivery" else mode, rollout_status=rollout,
                 role_work_items={f"{o['order_id']} r{o['order_revision']}": o for o in orders})
        t["route_confirmation"] = {"proposed": final, "final": final, "decided_by": "user", "note": None,
                                   "confirmed_at": "2026-12-27T09:00:00+09:00", "classifier": "a" * 12}
        t["policy_version"] = version or t["policy_version"]
        self.write(".routing/tasks/T-1.json", json.dumps(t))

    def report(self, verdict, order_id="O-2", revision=1, commit="abc"):
        r = copy.deepcopy(CFG["templates"]["review_report"])
        finding = {"id": "F-1", "blocking": True, "claim": "x", "proof": {"kind": "run", "ref": "x"}}
        r.update(task_id="T-1", order_id=order_id, order_revision=revision, reviewed_revision=commit, verdict=verdict, findings=[finding] if verdict == "FAIL" else [])
        self.write(f".routing/evidence/{order_id}-r{revision}-{commit}.json", json.dumps(r))

    def verify(self):
        code, out = self.run_py("verify_routing.py")
        lines = [x.strip() for x in out.splitlines() if "T-1.json" in x]
        return code, [x for x in lines if "[FAIL]" in x], [x for x in lines if "[WARN]" in x]

    def assert_fails(self, text):
        code, fails, _ = self.verify()
        self.assertEqual((code, len(fails)), (1, 1), fails)
        self.assertIn(text, fails[0])

    def test_fails_without_a_review_order(self):
        for kw in ({"risk": "standard"}, {"risk": "standard", "rollout": "ready_to_merge"}, {"risk": "high"}, {"mode": "emergency", "risk": "high", "rollout": "deployed"}):
            with self.subTest(**kw):
                self.record(PLAN, BUILD, **kw)
                self.assert_fails("no task-verifier order")

    def assert_warns(self, text, *orders, **kw):
        self.record(*orders, **kw)
        code, fails, warns = self.verify()
        self.assertEqual((code, fails, len(warns)), (0, [], 1), warns)
        self.assertIn(text, warns[0])

    def test_fails_when_a_writer_pane_reviews(self):
        for writers, pane in (([BUILD], "w1:p3"), ([BUILD], " w1:p3 "), ([REPAIR], "w1:p5"), ([BUILD, REPAIR], "w1:p3"), ([BUILD, REPAIR], "w1:p5")):
            with self.subTest(writers=[o["order_id"] for o in writers], pane=pane):
                self.record(*writers, review(pane=pane))
                self.assert_fails("its own session")

    def test_fails_when_the_review_was_never_launched(self):
        for pane in (None, "", "  "):
            with self.subTest(pane=pane):
                self.record(BUILD, review(pane=pane))
                self.assert_fails("its own session")

    def test_fails_when_the_writer_pane_is_unknown(self):
        self.report("PASS")
        for pane in (None, "  "):
            with self.subTest(pane=pane):
                self.record(BUILD, {**REPAIR, "pane_id": pane}, REVIEW)
                self.assert_fails("write order(s) ['O-3 r1'] have no pane_id")

    def test_a_replaced_write_order_needs_no_pane(self):
        self.report("PASS")
        self.record({**BUILD, "pane_id": None}, {**BUILD, "order_revision": 2}, REVIEW)
        self.assertEqual(self.verify(), (0, [], []))

    def test_passes_with_a_review_from_another_pane(self):
        self.report("PASS")
        for kw in ({}, {"risk": "high"}, {"mode": "emergency", "risk": "high"}, {"rollout": "ready_to_merge"}):
            with self.subTest(**kw):
                self.record(PLAN, BUILD, REVIEW, **kw)
                self.assertEqual(self.verify(), (0, [], []))

    def test_warns_without_a_report_at_every_stage(self):
        for rollout in ("ready_to_merge", "merged", "deployed", "production_verified"):
            with self.subTest(rollout=rollout):
                self.assert_warns("no review report", BUILD, REVIEW, rollout=rollout)

    def test_a_pass_for_another_revision_commit_or_order_does_not_count(self):
        self.report("PASS")
        self.assert_warns("['O-2 r2']", BUILD, review(revision=2))
        self.assert_warns("['O-2 r2']", BUILD, REVIEW, review(revision=2))
        self.assert_warns("['O-2 r1']", BUILD, review(commit="def"))
        self.assert_warns("['O-4 r1']", BUILD, REVIEW, REPAIR, review("O-4", commit="def"))

    def test_the_last_review_decides(self):
        self.report("PASS")
        self.report("FAIL", "O-4", commit="def")
        self.assert_warns("order O-4 r1, ended FAIL", BUILD, REVIEW, REPAIR, review("O-4", commit="def"))
        self.report("PASS", "O-5", commit="fed")
        self.record(BUILD, REVIEW, review("O-4", commit="def"), REPAIR, review("O-5", commit="fed"))
        self.assertEqual(self.verify(), (0, [], []))

    def test_short_and_full_commit_ids_match(self):
        self.report("PASS", commit="9eec76f")
        self.record(BUILD, review(commit="9eec76f1f33546e7f4eaae0963f611de9ca4a2f2"))
        self.assertEqual(self.verify(), (0, [], []))

    def test_leaves_other_records_alone(self):
        for kw in ({"risk": "minor"}, {"rollout": "not_performed"}, {"version": "2.5.10-draft"}):
            with self.subTest(**kw):
                self.record(BUILD, **kw)
                self.assertEqual(self.verify(), (0, [], []))


if __name__ == "__main__":
    unittest.main()
