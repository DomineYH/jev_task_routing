#!/usr/bin/env python3
"""Does this route need the user's confirmation before workers start? (ORDER-13)

Usage:
  python3 .routing/confirm_status.py --risk standard   # CONFIRM or AUTO for a route of this risk
  python3 .routing/confirm_status.py                   # counts only
  python3 .routing/confirm_status.py --risk high --json

Reads task_record.route_confirmation from .routing/tasks/*.json. A route goes AUTO after
delegation.route_confirmation.auto_after_clean consecutive user-confirmed routes without a
correction. A correction restarts the count. Records made with another classifier (router model,
Jev questions, thresholds or decision rules) are not counted. Risks in always_confirm_risk
(minor) never go AUTO and do not add to the count.

Copy the printed classifier into task_record.route_confirmation.classifier. Exit 0; 2 on a
missing or unreadable policy.
"""
import argparse
import datetime
import hashlib
import json
import sys
from pathlib import Path

FIELDS = ("task_type", "mode", "risk", "testing_mode")


def classifier_id(cfg, models):
    """Changes whenever something changes that the confirmed routes were a test of (VAL-3)."""
    decision = cfg.get("decision", {})
    basis = {
        "router_model": models.get("router", {}).get("model"),
        "questions": cfg.get("jev", {}).get("questions"),
        "thresholds": decision.get("thresholds"),
        "rules": decision.get("rules"),
        "evaluation": decision.get("evaluation"),
    }
    raw = json.dumps(basis, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:12]


def parse_time(value):
    """ISO 8601 -> aware datetime, or None. Python 3.8 does not accept a trailing Z."""
    try:
        t = datetime.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def corrected(rc):
    return any(rc["proposed"].get(f) != rc["final"].get(f) for f in FIELDS)


def load_confirmations(routing):
    """Usable route_confirmation objects, oldest first. verify_routing reports the malformed ones."""
    out = []
    for path in (Path(routing) / "tasks").glob("*.json"):
        try:
            rc = json.loads(path.read_text(encoding="utf-8")).get("route_confirmation")
        except (OSError, ValueError, AttributeError):
            continue
        if not isinstance(rc, dict) or not all(isinstance(rc.get(k), dict) for k in ("proposed", "final")):
            continue
        when = parse_time(rc.get("confirmed_at"))
        if when is not None:
            out.append((when, path.name, rc))
    return [rc for _, _, rc in sorted(out, key=lambda x: x[:2])]


def status(routing, cfg, models):
    rule = cfg["delegation"]["route_confirmation"]
    always = set(rule["always_confirm_risk"])
    current = classifier_id(cfg, models)
    rows = [rc for rc in load_confirmations(routing) if rc.get("classifier") == current]
    streak = 0
    for rc in rows:
        if corrected(rc):
            streak = 0
        elif rc.get("decided_by") == "user" and rc["final"].get("risk") not in always:
            streak += 1
    return {
        "classifier": current,
        "clean_in_a_row": streak,
        "auto_after_clean": rule["auto_after_clean"],
        "always_confirm_risk": sorted(always),
        "confirmed_by_user": sum(rc.get("decided_by") == "user" for rc in rows),
        "corrected": sum(corrected(rc) for rc in rows),
        "automatic": sum(rc.get("decided_by") == "host" for rc in rows),
    }


def decide(risk, st):
    if risk in st["always_confirm_risk"]:
        return "CONFIRM", f"{risk} is always confirmed"
    if st["clean_in_a_row"] >= st["auto_after_clean"]:
        return "AUTO", f"{st['clean_in_a_row']} confirmed routes in a row without a correction"
    return "CONFIRM", f"{st['clean_in_a_row']} of {st['auto_after_clean']} confirmed routes in a row without a correction"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--risk", choices=("minor", "standard", "high"))
    ap.add_argument("--routing-dir", default=None, help="default: this script's directory")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    routing = Path(a.routing_dir) if a.routing_dir else Path(__file__).resolve().parent
    try:
        cfg = json.loads((routing / "jev_task_routing.json").read_text(encoding="utf-8"))
        models = json.loads((routing / "models.json").read_text(encoding="utf-8"))
        st = status(routing, cfg, models)
    except (OSError, ValueError, KeyError) as e:
        print(f"ERROR: cannot read the policy in {routing}: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    if a.risk:
        st["decision"], st["reason"] = decide(a.risk, st)
    if a.json:
        print(json.dumps(st, indent=2))
        return 0
    if a.risk:
        print(f"{st['decision']}  ({st['reason']})")
    print(f"classifier: {st['classifier']}")
    print(f"routes: {st['confirmed_by_user']} confirmed by the user, {st['corrected']} corrected, {st['automatic']} automatic; "
          f"clean in a row {st['clean_in_a_row']}/{st['auto_after_clean']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
