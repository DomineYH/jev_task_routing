"""ORDER-13: when a route needs the user's confirmation, and what verify_routing makes of the records."""
import copy
import json
import unittest

from common import ROOT, TempProject, read_json

CFG = read_json(ROOT / "jev_task_routing.json")
NEED = CFG["delegation"]["route_confirmation"]["auto_after_clean"]


class RouteConfirmation(TempProject):
    def setUp(self):
        super().setUp()
        code, out = self.install("--harness", "agents")
        self.assertEqual(code, 0, out)
        self.classifier = self.status()["classifier"]
        self.n = 0

    def status(self, risk=None):
        code, out = self.run_py("confirm_status.py", "--json", *(["--risk", risk] if risk else []))
        self.assertEqual(code, 0, out)
        return json.loads(out)

    def add(self, risk="standard", proposed=None, by="user", record=None, orders=None, **rc):
        self.n += 1
        final = {"task_type": "feature", "mode": "delivery", "risk": risk, "testing_mode": "test_with_change"}
        t = copy.deepcopy(CFG["templates"]["task_record"])
        t.update(final, task_id=f"T-{self.n}", revision=1, status="READY_FOR_PREFLIGHT", workflow_id=risk)
        t["route_confirmation"] = {"proposed": {**final, "risk": proposed or risk}, "final": final, "decided_by": by, "note": None,
                                   "confirmed_at": f"2026-12-27T{self.n // 60:02d}:{self.n % 60:02d}:00+09:00", "classifier": self.classifier, **rc}
        t["role_work_items"] = orders or {}
        t.update(record or {})
        self.write(f".routing/tasks/T-{self.n}.json", json.dumps(t))

    def verify(self):
        code, out = self.run_py("verify_routing.py")
        return code, [x.strip() for x in out.splitlines() if "[FAIL]" in x], out

    def planning_order(self):
        o = copy.deepcopy(CFG["templates"]["work_order"])
        o.update(task_id="T-1", order_id="O-1", order_revision=1, role_id="planner", purpose="planning", at_stage="brief_plan", objective="x",
                 acceptance_criteria=["x"], input_refs=["x"], input_version="abc", read_scope=["repository:read-only"], stop_conditions=["x"], deliverable="x")
        return {"O-1": o}

    def test_auto_only_after_enough_clean_confirmations(self):
        for _ in range(NEED - 1):
            self.add()
        self.assertEqual(self.status("standard")["decision"], "CONFIRM")
        self.add("high")
        self.assertEqual(self.status("standard")["decision"], "AUTO")
        self.assertEqual(self.status("high")["decision"], "AUTO")
        self.assertEqual(self.status("minor")["decision"], "CONFIRM")

    def test_a_correction_restarts_the_count(self):
        for _ in range(NEED):
            self.add()
        self.add("high", proposed="standard")
        st = self.status("standard")
        self.assertEqual((st["decision"], st["clean_in_a_row"], st["corrected"]), ("CONFIRM", 0, 1))
        self.add()
        self.assertEqual(self.status()["clean_in_a_row"], 1)

    def test_minor_automatic_and_other_classifier_records_do_not_count(self):
        self.add("minor")
        self.add(by="host")
        self.add(classifier="0" * 12)
        self.assertEqual(self.status()["clean_in_a_row"], 0)

    def test_count_restarts_when_thresholds_or_router_model_change(self):
        for _ in range(NEED):
            self.add()
        models = read_json(self.project / ".routing/models.json")
        models["router"]["model"] = "jev-next"
        self.write(".routing/models.json", json.dumps(models))
        st = self.status("standard")
        self.assertEqual((st["decision"], st["clean_in_a_row"]), ("CONFIRM", 0))
        self.assertNotEqual(st["classifier"], self.classifier)

    def test_broken_records_do_not_break_the_count(self):
        self.add()
        self.write(".routing/tasks/bad.json", "{not json")
        self.write(".routing/tasks/list.json", "[]")
        self.add(confirmed_at="yesterday")
        self.add(confirmed_at="2026-12-28T00:00:00Z")
        self.assertEqual(self.status()["clean_in_a_row"], 2)

    def test_verifier_accepts_a_confirmed_route(self):
        self.add("high", proposed="standard", orders=self.planning_order())
        code, fails, out = self.verify()
        self.assertEqual((code, fails), (0, []), out)
        self.assertIn("route confirmation: 1 by the user, 1 corrected", out)

    def test_verifier_rejects_violations(self):
        cases = {
            "without a route_confirmation record": dict(orders=self.planning_order(), record={"route_confirmation": None}),
            "a minor route was dispatched without": dict(risk="minor", by="host"),
            "only the user corrects a route": dict(risk="standard", proposed="high", by="host"),
            "differ from route_confirmation.final": dict(record={"risk": "minor"}),
        }
        for message, kwargs in cases.items():
            with self.subTest(message):
                self.n = 0
                self.add(**kwargs)
                code, fails, out = self.verify()
                self.assertEqual(code, 1, out)
                self.assertTrue(any(message in f for f in fails), out)

    def test_older_records_are_not_audited_for_confirmation(self):
        self.add(orders=self.planning_order(), record={"route_confirmation": None, "policy_version": "2.5.9-draft"})
        self.assertEqual(self.verify()[1], [])


if __name__ == "__main__":
    unittest.main()
