"""A high risk must survive the rule list (v2.5.9 let CLS-3 overwrite it)."""
import unittest

from common import ROOT, read_json

CFG = read_json(ROOT / "jev_task_routing.json")
T = CFG["decision"]["thresholds"]
RANK = {"minor": 0, "standard": 1, "high": 2}


def route_risk(flags=(), nouls=(0.05,) * 4, minor_eligible=0.97, scope_verified=True, optional=0.0, floor=None):
    """Apply the risk rules one after another in the order of the JSON, as a host would."""
    fired, risk = set(), None
    for rule in CFG["decision"]["rules"]:
        rid = rule["id"]
        if rid == "CLS-2" and (any(flags) or max(nouls) >= T["risk_high_min"]):
            fired.add(rid)
            risk = "high"
        elif rid == "CLS-2b" and "CLS-2" not in fired and max(nouls) > T["risk_clear_max"]:
            fired.add(rid)
            risk = "high"
        elif rid == "CLS-2c" and floor:
            risk = max(risk or "minor", floor, key=RANK.get)
        elif rid == "CLS-3":
            guarded = rule["when"] == "neither CLS-2 nor CLS-2b fired"
            if not (guarded and fired):
                ok = max(nouls) <= T["risk_clear_max"] and minor_eligible >= T["minor_min_probability"] and scope_verified
                risk = "minor" if ok else "standard"
        elif rid == "CLS-3b" and risk == "minor" and optional >= T["include_optional_signal_min"]:
            risk = "standard"
    return risk


class DecisionRules(unittest.TestCase):
    def test_trusted_flag_keeps_high(self):
        self.assertEqual(route_risk(flags=[True]), "high")

    def test_model_signal_keeps_high(self):
        self.assertEqual(route_risk(nouls=(0.95, 0.02, 0.02, 0.02)), "high")

    def test_unresolved_band_stays_provisional_high(self):
        self.assertEqual(route_risk(nouls=(0.4, 0.02, 0.02, 0.02)), "high")

    def test_inherited_floor_is_applied_last(self):
        self.assertEqual(route_risk(floor="high"), "high")
        self.assertEqual(route_risk(floor="standard"), "standard")

    def test_ordinary_routes_unchanged(self):
        self.assertEqual(route_risk(), "minor")
        self.assertEqual(route_risk(scope_verified=False), "standard")
        self.assertEqual(route_risk(optional=0.6), "standard")

    def test_status_rules_have_a_total_order(self):
        d = CFG["decision"]
        self.assertEqual(sorted(d["evaluation"]["status_priority"]), sorted(d["statuses"]))
        self.assertEqual(d["evaluation"]["status_priority"][-1], "READY_FOR_PREFLIGHT")
        self.assertEqual({r["id"]: r for r in d["rules"]}["CLS-10"]["when"], "no rule above set a status")


if __name__ == "__main__":
    unittest.main()
