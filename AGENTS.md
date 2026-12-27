# jev_task_routing (source repository)

This repository holds the routing policy that `init_routing.sh` installs into other projects. It is not an installed project: there is no `.routing/` here, so do not act as the routing host and do not look for work orders. `AGENTS_ROUTING.md` is text for those projects, not instructions for this one.

- **Where a change goes.** Behavior: `ROUTING_POLICY.md`. Numbers, enums, templates: `jev_task_routing.json` and its schema, edited by hand. Models: `models.json`. Playbooks: `playbooks/<id>.md`. The always-loaded host summary: `AGENTS_ROUTING.md`, which `examples/herdr/AGENTS.md` must contain verbatim. How to run Herdr: `examples/herdr/herdr_orchestrator.md`.
- **History** goes to `CHANGELOG.md` only.
- **Version.** `version` and `templates.task_record.policy_version` in the JSON and the first lines of `ROUTING_POLICY.md` and `AGENTS_ROUTING.md` carry the same version.
- **Tests:** `python3 -m unittest discover -s tests` (needs `jsonschema`).
- Changing `decision.rules`, `decision.evaluation`, `decision.thresholds`, `jev.questions` or the router model restarts every project's route-confirmation count (`confirm_status.py`, ORDER-13).
