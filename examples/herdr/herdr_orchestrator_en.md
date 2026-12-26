# Herdr Operating Rules (harness operations document)

This document covers only **how** workers are launched, waited on and wound down. What to assign to whom, when, and how results are verified and accepted is set by `.routing/ROUTING_POLICY.md`; where this document disagrees with it, the policy wins (AUTH-7). Rule IDs below refer to that policy.

## 1. Before starting
- Check the workers, panes and working directories available in the current Herdr server and session.
- Resolve each role's harness/model/effort with `python3 .routing/resolve_models.py --role <id>` and set them explicitly when launching the pane (MODEL-1). For any field that resolves to nothing, omit the argument and let the harness default apply. The `opencode` harness must always be started in its TUI environment.
- **Every delegated role is launched as a Herdr pane.** Roles configured on the host's own harness (`claude`) are no exception. The host harness's Agent/subagent/background-execution tools are not a launch channel for roles (ORDER-9); use them only for the host's own read-only intake within the 8-file cap. Record `launch_channel=herdr_pane` in the order and fill `pane_id` right after launch.
- Confirm that the pane has the tools the role needs (file read/search; web access for researcher) — see `evidence_orders.tool_preflight`. If a tool is missing, that role is BLOCKED; the host does not answer the gap from memory instead (EVID-7).

## 1-1. Work location and branches (ORDER-11)
Every order states where it works in `workspace` (`location`, `worktree_path`, `branch`, `base_ref`, `commit`), chosen by its purpose.

| Order | Location | Branch |
|---|---|---|
| inspector · researcher · planner · advisor · post-deployment tester | host checkout (read-only) | none |
| implementer — even as the only writer | new worktree | `jev/<task_id>-<slug>` (from the latest default branch) |
| implementer — parallel streams | one new worktree per stream | `jev/<task_id>--<stream>` |
| repair · quota relaunch | the existing worktree (after the previous pane stopped) | same branch |
| prototype | new worktree | `proto/<task_id>-<slug>` — never merged, deleted after the decision |
| emergency | new worktree (from the actually deployed revision) | `hotfix/<task_id>-<slug>` |
| task-verifier · special-test tester | detached worktree at the target commit | none |
| integration (only with two or more streams) | integration worktree | `jev/<task_id>` |

- Nobody edits product files in the host checkout (AUTH-1). Two live writers never share a worktree (SAFE-4).
- A reviewer never reads the implementer's worktree; it checks out the fixed commit separately.
- Report paths (`.routing/evidence/<order_id>.json`) live in the host checkout; give them to the worker as absolute paths.

```bash
ROOT=~/.herdr/worktrees; REPO=$(basename "$(git rev-parse --show-toplevel)")
git worktree add -b jev/T-123-webhook-retry "$ROOT/$REPO/jev/T-123-webhook-retry" origin/main   # writer
git worktree add --detach "$ROOT/$REPO/O-7" <reviewed_sha>                                       # review / special test
```

## 1-2. Herdr tabs (ORDER-12)
- One workspace per repository. The host stays in its own tab; no worker pane opens there.
- **One group = one tab.** The default group is the task (`group_id = task_id`); tasks share a `group_id` only when the user explicitly groups them.
- The first order of a group creates the tab and runs the worker in its root pane; later orders split a pane inside that tab — never another tab or workspace.

```bash
herdr tab create --workspace <ws> --cwd <work location> --label "T-123 webhook retry" --no-focus   # .result.root_pane.pane_id
herdr pane split <a pane in that tab> --direction right --cwd <work location> --no-focus             # .result.pane.pane_id
```

- Do not use `herdr worktree create`: it opens the worktree as a separate workspace and scatters the group.
- When a tab gets crowded, close panes whose results were collected; never open a second tab for the same group. Never reuse a pane to review its own output (ROLE-7).
- Record `herdr_tab_id` (at issuance) and `pane_id` (right after launch) in the order, and `group_id` and `herdr_tab_id` in the task record.

## 2. Reusing and splitting workers
- An existing pane may be reused for new work. It is **never** reused to review its own output (ROLE-7).
- Split implementation work only into pieces that can move independently. If one implementer can finish the work, use one. This "minimum" applies to implementation workers only; it never reduces the reviewers and testers the workflow requires (WF-2, WF-3).
- Work location and branch follow §1-1. Every writer gets its own worktree, even a single one (ORDER-11, SAFE-4).

## 3. Handing over instructions
- The message that starts a worker begins with its `order_id` and `role_id`. Worker harnesses load CLAUDE.md/AGENTS.md on their own, and these two values are what sends them past the host block (ENF-7).
- What goes to a pane is a single work order: the required fields of `templates.work_order` (objective, acceptance criteria, input refs and version, read/write scope, allowed actions, constraints and local discretion, stop conditions, deliverable, report route), the relevant verification-plan entries and shared constraints only (ORDER-2). Never send the full policy, this document or the host prompt (ENF-7).
- Evidence roles (inspector/researcher) use `evidence_orders.order_defaults`: read-only on the target repository, a single write path `.routing/evidence/<order_id>.json` (ORDER-7).
- Advisor uses `consultation_orders.order_defaults`: one `decision_question`, the trigger ID(s) that fired (ADV-n), the options under consideration and evidence refs; its only write is the report path (ORDER-10). Launch it in a session other than the plan's author, on a different model when possible (ROLE-8).
- An implementation order includes the `## Steps` and `report_evidence` of `.routing/playbooks/<id>.md` for its `playbook_ref`, and the `design_note` (QUAL-1, QUAL-2). Paste the steps as they are; never send the file's `## Notes` or the full policy.
- Never ask a worker to relay anything to another pane. All relaying is done by the host (AUTH-2).

## 4. Waiting and liveness (ORDER-8)
- After delegating, wait for a signal from the pane. There are four: `RESULT_SUBMITTED`, `NEEDS_DECISION`, `BLOCKED`, or a heartbeat timeout.
- If 600,000 ms pass with no signal, check the pane's state (still running, or exited). After two consecutive silent checks, record the order as BLOCKED and reissue it or escalate to the user.
- If a pane shows a usage/quota limit message (usage limit, quota exceeded, 429 and the like), do not wait for the heartbeat. Confirm the message in the pane, record it in `task_record.quota_exhaustions`, and reissue the order under a new revision in a **new pane** on the substitute that `python3 .routing/resolve_models.py --role <id> --exhausted <harness>` selects. An implementer continues from its last committed unit; uncommitted changes in the stopped pane are not accepted. If no candidate is left, or the mode is `ask`, escalate to the user (MODEL-6).
- A worker that exited without a report has **not** submitted a result. Do not accept whatever it left behind; inspect it only for diagnosis, then reissue under a new revision (AUTH-5).
- While waiting, the host may: answer a worker's `NEEDS_DECISION` (Q-2), issue read-only evidence or consultation orders, inspect reports and artifacts already returned, record state. The host may not: edit product code, put a second writer on the same resources, or accept the task.

## 5. Handling reports
- Worker reports are short and follow `templates.worker_report`: goal restated, changes, units with the check and result ref for each, the surface verified, self-review, open decisions. Every claim carries an evidence ref or the label measured/inferred/guess (QUAL-10). Full logs never go into the main conversation.
- Review reports follow `templates.review_report`. A blocking finding needs proof — a run, a failing check or a `file:line`; no repair order is issued for an unproven finding (QUAL-9).
- Right after a report arrives, and before issuing a repair order, evaluate the advisor triggers (ADV-1, ADV-2) and record them in `consultations_evaluated` (ROLE-9).
- After reading a report, always inspect the actual diff, screenshots or artifacts yourself. A completion message or a reviewer's PASS is an input to acceptance, not acceptance (AUTH-5, VER-7).
- When independent review is needed, have a worker in a **different session** — one that neither authored nor advocated the change — inspect a pinned commit or artifact version. A different model is better still, but is not by itself independence (ROLE-7).
- Resolve factual disagreements with tests or verifiable evidence. The judgement is the host's (Q-2).

## 6. Consolidation
- Gather accepted changes into one checkout and integrate there. Integration is a new target, so rerun the required current-head checks under the policy's revalidation rule (VER-10 `target_or_contract_change`). Evidence whose validity is established may be reused under VER-9, labelled `reused` / `revalidated_from_prior_revision`.
- Unless the user has explicitly authorized it, do not push, open a PR, merge, deploy, publish, touch production or send sensitive data outside (AUTH-4). Without authorization, report "ready to merge" and stop.

## 7. Cleanup and closing
- Release the panes, worktrees and temporary resources created for this task once they are no longer needed. Preserve existing work and any artifacts not yet delivered.
- Remove a worktree with `git worktree remove` once its work is accepted and merged, or abandoned; never while it has uncommitted changes — report it instead. Keep branches until merged; delete `proto/` branches after the decision. Push, PR, merge and remote branch deletion need authorization (AUTH-4).
- Close the group's tab once the group is accepted and cleaned up.
- Close with four items: what was completed / verification evidence (commands, target revision, result refs) / open or unverified items / panes and worktrees still held.
