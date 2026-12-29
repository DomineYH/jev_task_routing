# 변경 이력

`ROUTING_POLICY.md`의 부록 A·B, `README.md`의 버전 설명과 버전별 업데이트 안내, `jev_task_routing.json`의 `provenance`·`sources`에 나뉘어 있던 이력을 v2.5.11에서 이 파일로 모았습니다. 버전마다 앞의 한국어는 요약이고 뒤의 영어는 상세입니다. 프로젝트에는 설치되지 않습니다.

## v2.5.12-draft (2026-12-29) — 일하는 워커는 무응답으로 세지 않음, 시간 상한, Herdr 운용 문서 보완

- **무응답 기준(ORDER-8).** 신호 없이 600,000 ms가 두 번 지나면 일하는 중인 워커도 BLOCKED였습니다. 이제 지난 확인 뒤로 새 출력, 파일 변경, 커밋이 하나라도 있으면 계속 기다리고 횟수를 다시 셉니다. 두 번 연속 진척이 없을 때만 BLOCKED입니다. 600,000 ms와 2회는 그대로입니다.
- **시간 상한(ORDER-8).** 신호 없이 확인이 여섯 번(한 시간) 쌓이면 진척이 있어도 계속할지 사용자에게 묻습니다. 묻는 동안 워커는 계속 일하고, 계속하라고 하면 다시 셉니다. 횟수는 `delegation.liveness.checks_before_asking_user`입니다.

아래는 `examples/herdr/herdr_orchestrator.md`를 정책과 Herdr 0.9.5 문서에 대조해 고친 것입니다.

- **워커 명령(§1-3).** 자리를 만드는 명령만 있던 문서에 띄우기·보내기·기다리기·읽기·닫기 명령을 넣었습니다.
- **상태와 신호(§4).** Herdr의 상태·오류를 지시서의 신호와 구분하는 표. Herdr의 `blocked`는 화면에 승인·질문 창이 떴다는 뜻이고, 항상 사용자에게 묻습니다.
- **재검토.** 있던 검토 worktree를 새 커밋으로 옮기고, `order_revision`·`reviewed_revision`이 지금 지시서와 같은 보고서만 새 결과로 봅니다. 앞의 명령은 재검토 때 `already exists`로 실패했습니다.
- **사용량 소진(MODEL-6).** 빠져 있던 15분 대기, `--author`, 프롬프트로 지정한 역할, 전환 두 번 제한, `model_fallbacks` 기록을 넣었습니다.
- **작성자 worktree.** `git fetch`와 `--no-track`을 더했습니다. 최신 기본 브랜치에서 시작하고, 새 브랜치가 `origin/main`을 추적하지 않습니다.
- **정책과 맞춤.** advisor 트리거는 ADV-1~5 모두(ROLE-9), playbook과 `design_note`는 해당할 때만(QUAL-11), 통합 worktree는 스트림이 둘 이상일 때만(ORDER-11), 병합 전 검증기 실행(ROLE-3). 되풀이하던 문장은 뺐습니다.

업데이트: `init_routing.sh`를 다시 실행하면 정책, 지시 블록, `.routing/herdr_orchestrator.md`가 바뀝니다. JSON은 버전과 `checks_before_asking_user`만 바뀌고, 모델 설정·결정 규칙·임계값·Jev 문항은 변경 없음. 설치된 JSON도 이때 새 파일로 바뀌므로, 직접 고친 값은 `.bak`에서 다시 옮겨야 합니다. `confirm_status.py`의 분류기 번호가 같아 확인 횟수가 이어집니다.

## v2.5.11-draft (2026-12-26) — 이력·사본 정리, 독립 검토 검사

- **독립 검토 검사 (ROLE-3, ROLE-7).** `verify_routing.py`가 `rollout_status`가 `ready_to_merge` 이상인 standard·high·emergency 기록에서 task-verifier의 검토 지시서가 없거나, 검토 지시서 가운데 하나라도 변경을 쓴 pane에서 돌았거나, 검토·쓰기 지시서의 `pane_id`가 비어 있거나, 고른 워크플로를 알 수 없으면 FAIL을 냅니다. 검토 지시서마다 `order_revision`·`workspace.commit`에 맞는 PASS 보고서가 없거나, 계획·자문을 한 pane이 검토했으면 WARN입니다. 재검토는 같은 지시서의 다음 `order_revision`으로 냅니다(ROLE-3). 띄우기 전에 취소한 지시서는 `role_work_items`에서 지웁니다(ORDER-6). 지시 블록은 병합 전에 검증기를 돌리라고 적고, Herdr 문서는 독립 검토가 필수인 과제를 밝힙니다.
- **이력은 이 파일에만.** 정책 부록 A·B, JSON의 `provenance`·`sources`와 필드 안의 버전 메모, README의 버전 절을 뺐습니다.
- **사본 삭제.** `build_config.py`(입력인 v2.4.0 원본이 저장소에 없음), `examples/herdr/herdr_orchestrator_en.md`, `hooks/settings.fragment.json`. 셋 다 설치 스크립트가 설치하지 않던 파일입니다. README의 모델 값과 규칙 표는 `models.json`과 정책 링크로 바꿨습니다.
- **낡은 설명 수정.** advisor와 planner가 같은 모델이라는 문장, codex가 소진된 implementer 예시, opencode의 `max` 메모, 없는 태그를 쓰는 `--ref v2.5.0`, 훅 판정 표의 `Plan` 타입과 예문(그 문장은 차단됨), researcher의 `target_access`(`none` → `read_only`, ROLE-5의 읽기 전용 지시서와 맞춤).
- 스테이지·역할·워크플로·임계값·결정 규칙·모델 설정·Jev 문항은 변경 없음. `confirm_status.py`의 분류기 번호가 같아 확인 횟수가 이어집니다.

업데이트: `init_routing.sh`를 다시 실행하면 됩니다. 새 검사는 v2.5.11 이후에 쓴 기록에만 적용됩니다.

## v2.5.10-draft (2026-12-26) — route confirmation replaces shadow mode; five defects

① 섀도 모드를 확인 모드로 교체(ORDER-13): 워커를 띄우기 전에 사용자가 경로를 확인하고, 수정 없이 20건 이어지면 standard·high는 자동, minor는 항상 확인. `confirm_status.py`, `task_record.route_confirmation`, `verify_routing` 검사. ② 결정 규칙 결합 방식 명시(`decision.evaluation`): CLS-3이 앞서 정한 high를 덮어쓰던 문제 수정. ③ 지시 블록이 워커 세션에게도 호스트라고 말하던 문제 수정(ENF-7). ④ 2.5.5~2.5.7에서 업그레이드하면 검증이 실패하던 마이그레이션 수정. ⑤ ORDER-9 훅: "수정해줘" 같은 한국어 지시와 `subagent_type` 생략을 놓치던 것, 읽기 전용 조사를 막던 것 수정. ⑥ `init_routing.sh`가 Herdr 운용 문서를 `.routing/herdr_orchestrator.md`로 설치하고 지시 블록이 그 경로를 가리킴. ⑦ `tests/` 회귀 테스트. 스테이지·역할·워크플로·임계값·모델 설정·Jev 문항은 변경 없음.

업데이트: `init_routing.sh`를 다시 실행하면 지시 블록의 `SHADOW MODE: ON`이 확인 모드로 바뀝니다 — **이때부터 호스트가 승인을 받은 뒤 워커를 실제로 띄웁니다.** `.routing/herdr_orchestrator.md`와 `confirm_status.py`가 새로 설치됩니다. `route_confirmation`은 선택 항목이고 검사는 v2.5.10 이후에 쓴 기록에만 적용됩니다.

Diagnosis: shadow mode forbade launching workers, but INS/RES triggers require an evidence order before the Jev call, so shadow classifications ran on unfilled packets and their calibration would not carry over; ADV-1 and ADV-2 could not fire; and reinstalling silently restored the removed `SHADOW MODE: ON` line. A review on 2026-12-26 also reproduced five defects, listed under 2-6.

1. New ORDER-13, `delegation.route_confirmation`, `task_record.route_confirmation`, `confirm_status.py`: the user confirms or corrects each route before workers start; standard and high go automatic after 20 clean confirmations in a row, minor never. VAL-1 and VAL-3 rewritten: confirmed routes are the calibration data, replay on records is the only shadow run left. `verify_routing` (records written under 2.5.10+): orders without a confirmation, minor dispatched by the host, a route changed by the host, record values that differ from the confirmed ones.
2. `decision.evaluation`: applied one after another, CLS-3 (`risk=minor else risk=standard`) overwrote a high set by CLS-2 or an inherited floor. CLS-3 now runs only when CLS-2/2b did not fire, CLS-2c comes last, statuses have a priority, and CLS-10 no longer depends on "no rule fired", which could never hold.
3. ENF-7: the routing block told every session that loads `CLAUDE.md`, workers in their worktrees included, that it is the host. It now opens with an exemption for sessions started with a work order.
4. `migrate_models.py` adds efforts used by fallback candidates to an existing adapter entry; upgrades from 2.5.5-2.5.7 failed verification.
5. ORDER-9 guard: Korean write verbs with endings (수정해줘) were missed, and an omitted `subagent_type` was allowed silently.
6. ORDER-9 guard: read-only types (`Explore`, `Plan`) are denied only on a direct write instruction, no longer because a search request mentions merge, edit or commit; "do not modify" is not a write signal for any type.
7. `init_routing.sh` installs the Herdr operations document as `.routing/herdr_orchestrator.md`, and the routing block names it.
8. Regression tests under `tests/`. No stage, role, workflow, threshold, model setting or Jev question changed.

## 2026-12-22 — Opus·Sonnet 5.6 전환 (정책은 v2.5.9-draft 그대로)

planner claude/claude-opus-5-6·xhigh, implementer claude/claude-opus-5-6·high, 대체 체인의 Opus·Sonnet을 5.6으로(Haiku는 5.5 유지), high_assurance의 task-verifier를 codex/gpt-6.3-astra·medium으로. 나머지 역할은 그대로.

대체 체인을 이렇게 고른 이유 (이 날짜의 값 기준, README에서 옮김):

| 역할 | 대체 모델 · effort | 이유 |
|---|---|---|
| planner | Opus 5.6 · high | 기본값(Opus 5.6 · xhigh)과 같은 모델에 effort만 낮춤 — 같은 claude 하네스라 사용량 소진 때는 함께 건너뛰어짐(검증 경고) |
| implementer | Sonnet 5.6 · high | 토큰을 가장 많이 쓰는 역할. 코딩 성능이 좋으면서 호스트와 같은 계정 한도를 덜 소모 |
| task-verifier | Opus 5.6 · high → Sonnet 5.6 · high | 미묘한 결함을 잡는 검토라 Opus. 기본 implementer가 Opus이므로 그 작업을 검토할 때는 Opus를 건너뛰고 Sonnet으로(ROLE-7) |
| inspector | Haiku 5.5 · high | 범위가 정해진 저장소 사실 조회(코드·호출자·테스트 위치) — 작은 모델로 충분, effort로 꼼꼼함 보강 |
| researcher | Sonnet 5.6 · medium | 공식 출처 판별과 요약 — 범용 모델이면 충분 |
| tester | Sonnet 5.6 · medium | 정해진 검사 실행과 실제 결과 보고 — 판단보다 실행 위주 |
| advisor | Opus 5.6 · xhigh → Sonnet 5.6 · high | 결정 하나에 대한 두 번째 의견, 호출 드묾. 기본 planner·implementer가 Opus 5.6이라 그 작업을 자문할 땐 Opus를 건너뛰고 Sonnet으로(ROLE-7) |

기본 체인은 모든 역할을 `claude` 하네스로 보냅니다. 토큰을 많이 쓰는 역할은 호스트와 같은 계정 한도를 덜 쓰도록 Sonnet·Haiku로 두었습니다. 문서에 Opus 별도 한도가 명시돼 있지 않아 `quota_scope`는 `harness`이고, Fable 5.2는 사용량 크레딧이 필요할 수 있어 기본 체인에서 뺐습니다.

## 2026-12-21 — 기본 모델 변경 (정책은 v2.5.9-draft 그대로)

planner claude/claude-fable-5-2·high, implementer claude/claude-opus-5-5·high, task-verifier agy/gemini-4-neon·high, inspector agy/gemini-4-helium·high, researcher agy/gemini-4-neon·medium, tester agy/gemini-4-helium·high, advisor codex/gpt-6.3-astra·high. advisor가 planner와 다른 모델이 되어 ROLE-8 경고 해소. planner·implementer는 대체 체인도 claude뿐이라 claude 소진 시 BLOCKED(검증 경고). 기존 설치의 `models.json` roles는 마이그레이션이 건드리지 않으므로 직접 바꿔야 함.

## v2.5.9-draft (2026-12-11) — work location and Herdr tabs

작업 위치(ORDER-11): 읽기 전용 지시서는 호스트 체크아웃, 쓰는 워커는 하나여도 전용 worktree·브랜치(`jev/`, 스트림 `--<stream>`, `proto/`, `hotfix/`), 수리·사용량 소진 재실행은 같은 worktree, 검토·특수 검사는 고정 커밋의 detached worktree, 정리 규칙. Herdr 배치(ORDER-12): 저장소당 workspace 하나, 호스트 전용 tab, 그룹(기본 과제)당 tab 하나, `herdr worktree create` 미사용. `delegation.work_location`·`herdr_layout`, `work_order.workspace`(객체)·`herdr_tab_id`, `task_record.group_id`·`herdr_tab_id`, `verify_routing` 검사 추가. 스테이지·역할·워크플로·임계값·모델 설정·Jev 문항은 변경 없음.

업데이트: `init_routing.sh`를 다시 실행하면 지시 블록에 작업 위치·tab 규칙이 들어갑니다. `models.json`은 바뀌지 않습니다. 새 필드(`work_order.workspace` 객체, `herdr_tab_id`, `task_record.group_id`)는 선택 항목이고, 작업 위치·tab 검사는 v2.5.9 이후에 쓴 기록에만 적용됩니다.

Diagnosis: SAFE-4 said only that concurrent writers use worktrees "or nonoverlapping edits", so a single writer, a repair, a reviewer, a tester and a prototype each had no stated place to work and no branch rule; reviewers could read a worktree that was still moving. ORDER-9 fixed the launch channel but not where a pane opens, so panes of one task scattered across tabs and workspaces — and `herdr worktree create` opens every worktree as its own workspace.

1. New ORDER-11: work location by purpose — host checkout (no branch) for evidence, planning, consultation and post-deployment orders; own worktree and branch for every writer (`jev/`, `jev/<task>--<stream>`, `proto/`, `hotfix/`); same worktree for repair and quota relaunch; detached worktree at a fixed commit for review and special tests; integration worktree only for several streams; removal rules.
2. New ORDER-12: one Herdr workspace per repository, host in its own tab, one tab per group (default group = task), later panes split inside that tab with `--cwd`, never `herdr worktree create`.
3. `delegation.work_location`, `delegation.herdr_layout`, `enums.work_location`; `work_order.workspace` becomes an object (a string or null stays valid) and gains `herdr_tab_id`; `task_record.group_id`, `task_record.herdr_tab_id`.
4. `verify_routing` (records written under 2.5.9+): writers need a worktree and branch, review/special-test orders a detached worktree with a commit and not a writer's path, one branch per worktree, one tab per task and per group; read-only orders with a branch are warned.
5. SAFE-4 points to ORDER-11. No stage, role, workflow, threshold, model setting or Jev question changed.

## v2.5.8-draft (2026-12-11) — quota fallback

사용량 소진 시 대체 모델(MODEL-6): `models.json`에 역할별 `fallback` 체인과 `adapters.*.quota_scope`, 정책 JSON에 `model_routing.fallback`(판단 신호·건너뛰기 규칙·재실행 방식), `task_record.quota_exhaustions`·`model_fallbacks` 추가. 모드 auto/ask/off, 검토자 독립성 유지, 모든 후보 소진 시 BLOCKED. `resolve_models.py --exhausted/--author/--fallbacks`, `verify_routing`의 후보 preflight와 미선언 대체 검출, `migrate_models.py`의 `fallback` 추가(ask 모드). 스테이지·역할·워크플로·임계값·Jev 문항은 변경 없음.

업데이트: `init_routing.sh`를 다시 실행하면 기존 `models.json`에 `fallback` 블록이 **`mode: "ask"`로** 추가됩니다(체인이 기본 모델 문자열을 가리키므로 검토 전에는 자동 전환하지 않음). `fallback.roles`를 실제 요금제에 맞게 고친 뒤 `mode`를 `auto`로 바꾸세요. 새 task_record 필드(`quota_exhaustions`, `model_fallbacks`)는 선택 항목이라 기존 기록은 그대로 통과합니다.

Diagnosis: when a worker's harness or model ran out of usage, nothing said what to do. MODEL-3 forbade any substitution, ORDER-8 only saw a silent pane after two 600 s checks, and a host that wanted to continue had to pick a model itself — the substitution MODEL-3 exists to prevent.

1. New MODEL-6: declared per-role fallback chains in `models.json#/fallback/roles`, quota signals, harness- or model-wide exhaustion (`adapters.<harness>.quota_scope`), candidate skipping (exhausted, preflight, reviewer independence), modes `auto` / `ask` / `off`, relaunch under a new revision from the last committed unit, BLOCKED when every candidate is exhausted. MODEL-3 names MODEL-6 as its only exception; ORDER-8 hands a quota signal to MODEL-6 at once.
2. `models.json` 1.2.0: `fallback` (mode, wait_if_reset_within_minutes, max_switches_per_order, roles) and `adapters.*.quota_scope`, both optional in the schema; shipped chains put every role on the `claude` harness (Claude Code, full model IDs): Opus 5.5 for planner, task-verifier and advisor, Sonnet 5.5 for implementer, researcher and tester, Haiku 5.5 for inspector; task-verifier and advisor carry a second model for the ROLE-7 skip. `adapters.claude.efforts` gains `xhigh` and `max`.
3. `model_routing.fallback` in the policy JSON (signals, non-signals, skip rules, relaunch, records); `task_record.quota_exhaustions` and `task_record.model_fallbacks` (optional in the schema).
4. `resolve_models.py --exhausted <harness>[:<model>] --author <harness>:<model>` prints the effective settings and the candidate list with skip reasons; `verify_routing` preflights every candidate, warns when a chain cannot leave an exhausted harness, and rejects a recorded `auto` switch to an undeclared candidate. `migrate_models.py` adds a missing `fallback` block in `ask` mode.
5. No stage, role, workflow, threshold, playbook or Jev question changed.

## v2.5.7-draft (2026-11-24) — playbooks as files

playbook을 파일로 분리: `playbooks/<id>.md`(Markdown + frontmatter)가 단계·보고 증거·노트의 유일한 출처가 되고, `playbooks.catalog`는 id → 경로만 남김. 설치 시 `.routing/playbooks/`로 복사·해시 기록, `verify_routing`이 파일 형식과 규칙 ID를 검사, `task_record.playbook_sha256` 추가. 유형별 참고 문서 9개를 지우고 새 검사 항목 5개는 `modifiers`로 옮김. 단계 문장·선택 규칙·스테이지·역할·Jev 문항은 변경 없음.

업데이트: `init_routing.sh`를 다시 실행하면 `.routing/playbooks/`가 생기고 `INSTALLED.json`에 해시가 기록됩니다. `task_record.playbook_sha256`은 선택 항목이라 기존 기록은 그대로 통과합니다. 설치 명령과 `models.json` 형식은 바뀌지 않았습니다.

Diagnosis: playbook steps and report evidence sat inside the generated `jev_task_routing.json`, so editing one playbook meant editing the generator and a 2,400-line config; a readable copy under `playbooks/` (PR #3) duplicated them with no check, and nine per-type notes there restated `modifiers` without reaching any order.

1. `playbooks/<id>.md` (Markdown + frontmatter: `id`, `title`, `rule_refs`, `report_evidence`, `adapted_from`; sections `## Steps`, `## Notes`) is the only source of a playbook. `playbooks.catalog` keeps id → path; new `playbooks.render` states what is sent. Step text is unchanged from v2.5.6.
2. QUAL-1: the host reads the file, sends `## Steps` verbatim and `report_evidence`, keeps `## Notes` host-side, records `task_record.playbook_sha256` (optional in the schema).
3. `init_routing.sh` installs `playbooks/` into `.routing/playbooks/` and records each file's sha256 in `INSTALLED.json#/playbooks_sha256`.
4. `verify_routing`: parses each catalog file (frontmatter keys and types, id = catalog key = file name, 1..6 numbered steps of at most 260 characters, non-empty `report_evidence`, every cited rule ID defined) and warns when an installed file differs from its install record.
5. Per-type notes removed; their new checks moved to `modifiers` (ui_ux, database, api_integration, security, dependency_update), where MOD-1/MOD-2 already bind them.
6. No stage, role, workflow, threshold, selection rule or Jev question changed.

## v2.5.6-draft (2026-11-24) — advisor actually dispatches; code quality

① advisor가 전혀 호출되지 않던 문제 수정: 긍정 발동 트리거(ADV-1..5), 평가 시점, 지시서 기본값·출력 계약, skip 기록 의무, `task_record.consultations_evaluated`, `needs_specialist`를 트리거로 승격(ROLE-8, ROLE-9, ORDER-10). ② 코드 품질 절 신설(QUAL-1..11): 작업 유형별 playbook, design_note, 최소 diff, 검증 가능한 단위, 근본 원인, 동작 기준 테스트, 실제 산출물 증명, diff 정리, 증명 있는 검토 지적, 보고서·PR 형식. `templates.worker_report`·`templates.review_report` 추가. 스테이지·역할·임계값·Jev 문항은 변경 없음.

업데이트: 새 task_record 필드(`playbook_id`, `design_note`, `consultations_evaluated`)는 선택 항목이라 기존 기록은 그대로 검증을 통과합니다. 설치 명령과 `models.json` 형식은 바뀌지 않았습니다.

Diagnosis (advisor): every sentence about the role was an exclusion. The single trigger, `explicit_host_consultation`, was circular; `needs_specialist` and `specialist_question` were declared "hints only"; advisor owned no stage and sat in no workflow; it had no order defaults, no output contract and no report path (the order schema forbade any write); the host instruction block named it only in the budget sentence; `task_record` had no slot for it and `verify_routing` checked nothing. The only positive route (Q-2) needed a worker `NEEDS_DECISION`, which cannot occur in shadow mode. Shipped `models.json` also resolves advisor to the same harness, model and effort as planner. This is the v2.5.1 inspector/researcher defect again.

Diagnosis (code quality): the policy governed who works and what counts as verified, but said nothing about how code is shaped, sized, sequenced or reviewed; implementer and task-verifier had no report contract, so "findings with evidence" was unenforceable.

1. ROLE-8 rewritten; new ROLE-9 and `consultation_orders`: triggers ADV-1..5 (repeated failed repair, disputed finding, undecided design fork, costly-to-reverse decision at high risk, specialist flag), evaluation points, order defaults, output contract, mandatory skip record, `task_record.consultations_evaluated`.
2. `needs_specialist` effect `triage_hint` → `consultation_trigger` (ADV-5).
3. ORDER-10: advisor and task-verifier orders may name one report path under `.routing/evidence/`; schema updated (was `maxItems: 0`).
4. New section 13 (QUAL-1..11) with `code_quality` and `playbooks` (bug_fix, feature, refactor, performance, investigation, prototype).
5. `templates.worker_report`, `templates.review_report`; `work_order.playbook_ref` / `design_note_ref`; `task_record.playbook_id` / `design_note` (all optional in the schema, so v2.5.5 records stay valid).
6. Stage summaries of `brief_plan`, `risk_design_recovery_plan`, `pre_change_risk_check`, `implement_and_verify`, `pr_if_authorized`, `independent_review_and_ci`, `conditional_repair` updated. No stage, role, workflow, threshold or Jev question added or changed.
7. `verify_routing`: audits fired advisor triggers (ROLE-9) and blocking findings without proof (QUAL-9) in recorded reports, prints advisor usage across task records, warns when advisor and planner resolve to the same model.

Not adopted from pstack, on purpose: parallel candidate runs (`arena`) and worker-side subagent fan-out (conflict with WF-2, AUTH-3, ORDER-9); "never block on the human" autonomy (conflicts with AUTH-4); fresh worker per repair round (pane reuse stays as in WF-2).

## v2.5.5-draft (2026-11-04) — launch channel

실행 채널 고정(ORDER-9): 모든 위임 역할은 하네스를 불문하고 Herdr pane으로 실행, 호스트의 Agent/서브에이전트 도구는 역할 실행 채널이 아님. `work_order`에 `launch_channel`·`pane_id`, `models.json` 어댑터에 `launch_channels`와 `claude` 항목 추가. 옵션 B(읽기 전용 역할의 제한 서브에이전트)는 전제 조건과 함께 비활성으로 문서화.

훅 추가: Claude Code PreToolUse 훅 `hooks/jev_order9_guard.py` 추가: Agent/Task 서브에이전트로 위임 역할을 돌리는 호출을 차단. `init_routing.sh --hooks user|project|local|none`(기본 user), `--uninstall-hooks`.

Observed: with a role configured on the host's own harness (`claude`), the host ran the role as a background subagent instead of a Herdr pane. Root cause: no document required a pane; `claude` had no adapter entry; the order did not record how a worker was launched.

1. ORDER-9 + `delegation.launch_channel`: every delegated role is a Herdr pane; host subagent tools are not a launch channel for roles. Option B (read-only roles on tool-restricted subagents) documented as disabled with its preconditions.
2. `work_order` gains `launch_channel` (schema: only `herdr_pane`) and `pane_id`.
3. `models.json` adapters gain `launch_channels`; new `claude` adapter entry.
4. ENF-2 clarified; `verify_routing` checks adapters, the order template and recorded orders.
5. Claude Code enforcement: `hooks/jev_order9_guard.py` (PreToolUse, matcher `Agent|Task`) with per-project `.routing/hooks.json` (`mode` deny|ask|log); registered at user (default), project or local scope by the installer; `verify_routing` warns when a Claude Code project has no registration.

## v2.5.4-draft (2026-11-03) — classification → work audit

분류→작업 매핑 감사 반영: ui_ux·database·security·api_integration modifier가 task_type으로도 활성화(MOD-1), analysis×delivery → NEEDS_CONTEXT(CLS-7b), `change_kind`에 `test_only` 추가(EVID-2a).

1. MOD-1: `ui_ux`, `database`, `security`, `api_integration` modifiers now also activate on their task type (v2.5.0 restructuring had kept only the flag route; v2.4.0 `activation_rules.modifiers` had both).
2. CLS-7b: `analysis` × `delivery` → `NEEDS_CONTEXT` explicitly.
3. `change_kind` gains `test_only` (EVID-2a); schema updated.

## v2.5.3-draft (2026-11-03) — reconciled with AGENTS.md / herdr_orchestrator.md

AGENTS.md·herdr_orchestrator.md와 대조해 상충 해소: 호스트는 제품 코드를 직접 쓰지 않음(AUTH-1), 문서 우선순위(AUTH-7), 검토 독립성은 '다른 세션 필수·다른 모델 권장'(ROLE-7), 워커 최소화는 구현 워커에만(WF-2), 대기·heartbeat·보고 없는 종료 처리(ORDER-8, `delegation.liveness`). `examples/herdr/` 추가.

Source: a review of the project's `AGENTS.md` and `herdr_orchestrator.md` against this policy found five conflicts and seven restatements. Resolved here so that the lower documents can shrink to mechanics plus pointers.

1. AUTH-1: the host never writes product code (the AGENTS.md sentence meant "have workers write it").
2. AUTH-7 + `precedence`: explicit order among user authorization, orders, this policy, the harness operations doc and project prose.
3. ROLE-7: a different review model is preferred, not sufficient; worker-pane reuse never extends to reviewing one's own output.
4. WF-2: "one worker when one can finish" scoped to implementation workers; review/tester floors unchanged.
5. ORDER-8 + `delegation.liveness`: completion signals include NEEDS_DECISION/BLOCKED/heartbeat timeout; 600 s heartbeat, two silent checks → BLOCKED; exit without report is not a result; allowed host actions while waiting.
6. Reference project files live in `examples/herdr/`.

## v2.5.2-draft (2026-11-03) — model settings in models.json

모델 설정을 `models.json`으로 분리(역할별 harness/model/effort, 기본값, 프로필, 라우터 연결, 어댑터 허용 effort). 정책 파일은 `settings: models.json#/roles/<id>`로 참조만 하며 스키마가 정책 안의 모델 설정을 거부. `resolve_models.py` 추가. 설치 시 `models.json`은 없을 때만 생성.

1. `models.json` (+ `models.schema.json`) holds `roles.*.{harness,model,effort}`, `default`, `active_profile`/`profiles`, `router` (Jev connection), `adapters` (allowed efforts per harness). Shipped values are identical to v2.4.0's role settings and Jev connection.
2. Policy `roles.<id>` lost harness/model/effort and gained `settings: models.json#/roles/<id>`; `jev.*` connection fields replaced by `connection: models.json#/router`; top-level `models_file` added. The schema now rejects model settings inside the policy.
3. `model_routing.field_priority` gains the profile layer (MODEL-1); new MODEL-5.
4. `resolve_models.py` prints the effective settings and source per field and runs the static adapter preflight.
5. Installer creates `.routing/models.json` only when absent (it is a user-edited file) and always refreshes `models.example.json`.

## v2.5.1-draft (2026-11-03) — evidence roles actually dispatch

inspector/researcher가 전혀 호출되지 않던 문제 수정: 긍정 발동 트리거(INS-1..7, RES-1..5), 호스트 자가 조사 상한(8파일), skip 기록 의무, 조사 지시서 기본값·출력 계약·도구 preflight 추가. Jev 호출 예산 2→5회(조사 지시서는 예산 미소모). 설정 파일명을 `jev_task_routing.json`으로 변경. Jev 14문항·임계값은 그대로.

Diagnosis: in v2.4.0 every sentence mentioning inspector or researcher was an exclusion ("only when…", "…alone is not a trigger"); there was no positive trigger, no output contract, orders required a `read_scope` the host by definition did not know, and the two-call Jev budget made a NEEDS_CONTEXT → inspector → reevaluate cycle feel unaffordable. In shadow runs the roles were never dispatched.

Changes:
1. `decision.budgets.max_semantic_calls_per_task_revision` 2 → **5**; evidence orders never consume it (CLS-11).
2. New `evidence_orders` section: positive triggers INS-1..7 / RES-1..5, host self-inspection cap, order defaults with scope tokens and a report write path, fixed output contracts, tool preflight (EVID-6, ORDER-7).
3. Skipping a triggered order now requires a recorded reason (EVID-7); `task_record.evidence_orders_evaluated` added.
4. `evidence_packet.external_contracts` and the `repo:`/`external:` unknowns convention added; schema enforces the prefix.
5. Config file renamed to version-agnostic `jev_task_routing.json` (version inside).
6. The Jev `needs_context` question is **unchanged**: triggers are host-side and pre-route, so classification calibration is unaffected.

## v2.5.0-draft — restructuring

v2.4.0을 기계 판독 설정 + 규칙 ID 문서로 분리. 선언만 되고 소비되지 않던 trusted flag 3개(`needs_documentation`, `require_independent_review`, `needs_post_deployment_verification`)와 `inherited_risk_floor`에 소비 규칙·슬롯 부여. Jev 14문항·임계값·역할 설정·스테이지는 v2.4.0과 동일.

Structural (no behavior change):
- One normative statement per rule, keyed by ID; prose removed from the JSON. Word count 13,300 → ~4,300 (JSON, mostly the verbatim Jev rubric) + this document.
- `migration` replaced by `provenance` (source SHA-256 recorded) and this appendix; the vestigial `restored_configurable_roles` key is gone.
- New `templates.request` defines the host → router request shape that v2.4.0 referenced but never specified.
- `enums` consolidated; `stages` and `modifiers` carry owner/activation fields instead of paragraphs.

Semantic (small, additive — review before adoption):
1. `needs_documentation` now activates a `docs` modifier (MOD-1).
2. `require_independent_review` now inserts `independent_review_and_ci` into the minor workflow and makes task-verifier a candidate (WF-3).
3. `needs_post_deployment_verification` now adds the tester post-deployment item under VER-8 conditions.
4. `inherited_risk_floor` has a slot in `templates.request` and `templates.task_record` (CLS-2).
5. The three flags above and the field above were declared in v2.4.0 but consumed nowhere.

Unchanged: all 14 Jev questions and their criteria (byte-identical), all seven thresholds, the seven role settings, workflow stage lists, budgets, testing modes.

## v2.4.0 → 규칙 ID 대응표

| v2.4.0 section | Now |
|---|---|
| host_orchestration | AUTH-1, AUTH-2, MODEL-4, CLS-11 |
| model_routing, prompt_contract, roles.*.{harness,model,effort}, jev connection | MODEL-1..6, `model_routing`, `models.json` |
| roles.* prose | ROLE-1..8, `roles` |
| delegation_policy | AUTH-3, AUTH-5, AUTH-6, AUTH-7, ORDER-8, `delegation`, `precedence` |
| work_order_contract | ORDER-1..7, `work_order`, `templates.work_order` |
| question_protocol | Q-1, Q-2, `templates.worker_question` |
| advisor_policy | ROLE-7, ROLE-8, ROLE-9, ORDER-10, `consultation_orders` |
| evidence_preparation | EVID-1..7, `templates.evidence_packet`, `evidence_orders`, `enums` |
| roles.inspector / roles.researcher activation | ROLE-4, ROLE-5, EVID-6, EVID-7, ORDER-7 |
| jev.* | CLS-1, CLS-12, CLS-13, `jev` |
| decision_policy | CLS-2..11, `decision` |
| workflow_catalog, stage_contract | WF-1..5, `workflows`, `stages` |
| modifiers, activation_rules | MOD-1..2, `modifiers`; role activation → ROLE-1..8 |
| verification_policy.* | VER-1..11, `verification` |
| execution_safety | SAFE-1..7 |
| enforcement_requirements, migration.required_executor_changes | ENF-1..11 |
| validation_policy | VAL-1..3, `validation` |
| sources, reviews | 이 파일 |
| — (new in 2.5.6) | QUAL-1..11, `code_quality`, `playbooks`, `templates.worker_report`, `templates.review_report` |
| — (2.5.7) | `playbooks/<id>.md` (playbook text), `playbooks.render`, `task_record.playbook_sha256` |
| — (2.5.9) | ORDER-11, ORDER-12, `delegation.work_location`, `delegation.herdr_layout`, `work_order.workspace` (object), `work_order.herdr_tab_id`, `task_record.group_id`, `task_record.herdr_tab_id` |
| — (2.5.8) | MODEL-6, `models.json#/fallback`, `model_routing.fallback`, `task_record.quota_exhaustions`, `task_record.model_fallbacks` |
| — (2.5.10) | ORDER-13, `decision.evaluation`, `delegation.route_confirmation`, `task_record.route_confirmation`, `confirm_status.py` |

## 출처

- 원본: `jev_task_routing_v2.4.0.json` (저장소에 없음), sha256 `568166e24b04023924df1cc82d74d741f9acfe80552103b45f7e2b953ec75a87`, 2026-11-03에 재구성.
- TypeSafe 공식 문서 (2026-10-02 확인): https://docs.typesafe.ai/introduction · https://docs.typesafe.ai/introduction/coding-agents · https://docs.typesafe.ai/cookbooks · https://docs.typesafe.ai/api · https://docs.typesafe.ai/concepts/how-to-build-with-system-one · https://docs.typesafe.ai/confidence · https://docs.typesafe.ai/concepts/state · https://docs.typesafe.ai/patterns/intent-routing · https://docs.typesafe.ai/cookbooks/function_calling · https://docs.typesafe.ai/cookbooks/skill_suggestion · https://docs.typesafe.ai/models · https://docs.typesafe.ai/model-jaggedness/jev-1.13
- pstack에서 가져온 부분의 고지는 [`playbooks/NOTICE.md`](playbooks/NOTICE.md).
