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
    if purpose == "implementation":
        o["workspace"].update(location="worktree", worktree_path="/w/jev/T-1", branch="jev/T-1", base_ref="main")
    if purpose == "independent_review":
        o["workspace"].update(location="detached_worktree", worktree_path="/w/T-1-rev", commit="abc")
    return o


PLAN = order("O-0", "planner", "planning", "w1:p2")
BUILD = order("O-1", "implementer", "implementation", "w1:p3")
REVIEW = order("O-2", "task-verifier", "independent_review", "w1:p4")


class IndependentReview(TempProject):
    def setUp(self):
        super().setUp()
        code, out = self.install("--harness", "agents")
        self.assertEqual(code, 0, out)

    def record(self, *orders, mode="delivery", risk="standard", rollout="merged", version=None):
        final = {"task_type": "feature", "mode": mode, "risk": risk, "testing_mode": "test_with_change"}
        t = copy.deepcopy(CFG["templates"]["task_record"])
        t.update(final, task_id="T-1", revision=1, status="READY_FOR_PREFLIGHT", workflow_id=risk if mode == "delivery" else mode, rollout_status=rollout,
                 role_work_items={o["order_id"]: o for o in orders})
        t["route_confirmation"] = {"proposed": final, "final": final, "decided_by": "user", "note": None,
                                   "confirmed_at": "2026-12-27T09:00:00+09:00", "classifier": "a" * 12}
        t["policy_version"] = version or t["policy_version"]
        self.write(".routing/tasks/T-1.json", json.dumps(t))

    def report(self, verdict):
        r = copy.deepcopy(CFG["templates"]["review_report"])
        finding = {"id": "F-1", "blocking": True, "claim": "x", "proof": {"kind": "run", "ref": "x"}}
        r.update(task_id="T-1", order_id="O-2", order_revision=1, reviewed_revision="abc", verdict=verdict, findings=[finding] if verdict == "FAIL" else [])
        self.write(".routing/evidence/O-2.json", json.dumps(r))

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

    def test_fails_when_the_writer_pane_reviews_itself(self):
        self.record(BUILD, {**REVIEW, "pane_id": BUILD["pane_id"]})
        self.assert_fails("its own session")

    def test_fails_when_the_review_was_never_launched(self):
        self.record(BUILD, {**REVIEW, "pane_id": None})
        self.assert_fails("its own session")

    def test_passes_with_a_review_from_another_pane(self):
        self.report("PASS")
        for kw in ({}, {"risk": "high"}, {"mode": "emergency", "risk": "high"}, {"rollout": "ready_to_merge"}):
            with self.subTest(**kw):
                self.record(PLAN, BUILD, REVIEW, **kw)
                self.assertEqual(self.verify(), (0, [], []))

    def test_warns_when_no_report_says_pass(self):
        self.record(BUILD, REVIEW, rollout="ready_to_merge")
        code, fails, warns = self.verify()
        self.assertEqual((code, fails, len(warns)), (0, [], 1))
        self.report("FAIL")
        self.record(BUILD, REVIEW)
        code, fails, warns = self.verify()
        self.assertEqual((code, fails, len(warns)), (0, [], 1))

    def test_leaves_other_records_alone(self):
        for kw in ({"risk": "minor"}, {"rollout": "not_performed"}, {"version": "2.5.10-draft"}):
            with self.subTest(**kw):
                self.record(BUILD, **kw)
                self.assertEqual(self.verify(), (0, [], []))


if __name__ == "__main__":
    unittest.main()
