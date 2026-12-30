# Herdr 운용 규칙 (하네스 운영 문서)

이 문서는 **어떻게** 워커를 띄우고, 기다리고, 거두는지만 다룹니다. 무엇을 누구에게 언제 시키고 어떻게 검증·수락하는지는 `.routing/ROUTING_POLICY.md`가 정하며, 이 문서가 그것과 어긋나면 정책이 우선합니다(AUTH-7). 아래에서 규칙 ID는 그 정책을 가리킵니다.

## 1. 시작 전 점검
- `test "${HERDR_ENV:-}" = 1`로 Herdr 안에서 돌고 있는지 확인한다. 아니면 멈추고 사용자에게 알린다. 이어서 사용 가능한 워커, pane, 작업 디렉토리를 확인한다.
- 역할별 harness/model/effort는 `python3 .routing/resolve_models.py --role <id>`로 해석해 pane을 띄울 때 명시한다(MODEL-1). 해석 결과가 비어 있는 필드는 인자를 생략하고 하네스 기본값을 쓴다. `opencode` 하네스는 반드시 TUI 환경에서 시작한다.
- **모든 위임 역할은 Herdr pane으로 띄운다.** 호스트와 같은 하네스(claude)에 설정된 역할도 예외가 아니다. 호스트 하네스의 Agent/서브에이전트/백그라운드 실행 도구는 역할 실행 채널이 아니며(ORDER-9), 호스트 자신의 읽기 전용 조사(8파일 상한)에만 쓴다. 지시서에 `launch_channel=herdr_pane`을 적고 띄운 직후 `pane_id`를 채운다.
- 해당 역할에 필요한 도구(파일 읽기·검색, researcher는 웹 접근)가 pane에 있는지 먼저 확인한다(`evidence_orders.tool_preflight`). 없으면 그 역할은 BLOCKED이고, 호스트가 대신 기억으로 답하지 않는다(EVID-7).

## 1-1. 작업 위치와 브랜치 (ORDER-11)
지시서마다 어디서 일하는지 `workspace`에 적는다(`location`, `worktree_path`, `branch`, `base_ref`, `commit`). 기준은 지시서 목적이다.

| 지시서 | 위치 | 브랜치 |
|---|---|---|
| inspector · researcher · planner · advisor · 배포 후 tester | 호스트 체크아웃(읽기 전용) | 없음 |
| implementer — 쓰는 워커가 하나여도 | 새 worktree | `jev/<task_id>-<slug>` (최신 기본 브랜치에서) |
| implementer — 병렬 스트림 | 스트림마다 새 worktree | `jev/<task_id>--<stream>` |
| 수리 · 사용량 소진 재실행 | 기존 worktree 그대로 (이전 pane이 멈춘 뒤) | 같은 브랜치 |
| prototype | 새 worktree | `proto/<task_id>-<slug>` — 머지 금지, 결정 뒤 삭제 |
| emergency | 새 worktree (실제 배포된 리비전에서) | `hotfix/<task_id>-<slug>` |
| task-verifier · 특수 검사 tester | 대상 커밋으로 고정한 detached worktree | 없음 |
| 통합(스트림이 둘 이상일 때만) | 통합 worktree | `jev/<task_id>` |

- 호스트 체크아웃에서는 아무도 제품 파일을 고치지 않는다(AUTH-1). 동시에 진행 중인 두 작성자는 worktree를 공유하지 않는다(SAFE-4).
- 검토자는 구현자 worktree를 읽지 않는다. 움직이지 않는 커밋을 따로 체크아웃해 본다.
- 보고서 경로(`.routing/evidence/<order_id>.json`)는 호스트 체크아웃에 있다. 지시서에 절대 경로로 적어 준다.

```bash
ROOT=~/.herdr/worktrees; REPO=$(basename "$(git rev-parse --show-toplevel)")
git fetch origin
git worktree add --no-track -b jev/T-123-webhook-retry "$ROOT/$REPO/jev/T-123-webhook-retry" origin/main   # 작성자 (기본 브랜치가 main일 때)
git worktree add --detach "$ROOT/$REPO/O-7" <reviewed_sha>       # 검토·특수 검사
git -C "$ROOT/$REPO/O-7" checkout --detach <new_reviewed_sha>    # 재검토: 있던 worktree를 새 커밋으로 옮긴다
```

## 1-2. Herdr tab 배치 (ORDER-12)
- workspace는 저장소 하나에 하나. 호스트는 자기 tab에만 있고, 워커 pane을 호스트 tab에 열지 않는다.
- **그룹 하나 = tab 하나.** 기본 그룹은 과제(`group_id = task_id`)다. 사용자가 여러 과제를 "같은 그룹"으로 묶으라고 할 때만 `group_id`를 공유한다.
- 그룹의 첫 지시서는 tab을 만들고 그 루트 pane에서 워커를 띄운다. 이후 지시서는 그 tab 안의 pane을 나눈다. 다른 tab이나 workspace에 열지 않는다.

```bash
herdr tab create --workspace "$HERDR_WORKSPACE_ID" --cwd <작업 위치> --label "T-123 웹훅 재시도" --no-focus   # .result.tab.tab_id, .result.root_pane.pane_id
herdr pane split <같은 tab의 pane_id> --direction right --cwd <작업 위치> --no-focus                         # .result.pane.pane_id
```

- `herdr worktree create`는 쓰지 않는다. worktree를 별도 workspace로 열어 그룹이 흩어진다.
- tab이 붐비면 결과를 회수한 pane을 `herdr pane close <pane_id>`로 닫는다. 같은 그룹에 두 번째 tab을 만들지 않는다.
- 지시서에 `herdr_tab_id`(발행 시)와 `pane_id`(띄운 직후)를, task_record에 `group_id`·`herdr_tab_id`를 적는다.

## 1-3. 워커 명령
자리(§1-2)를 만든 다음 그 pane에서 띄운다. Herdr 0.9.5 기준이며, `herdr --version`이 다르면 `herdr agent`로 문법을 먼저 확인한다.

```bash
herdr agent start o-7-r1 --kind <harness> --pane <pane_id> -- <모델·effort 인자>    # claude: --model <model> --effort <effort>
herdr agent prompt o-7-r1 "$(cat <지시서 파일>)" --wait --timeout 590000           # 보내고 기다린다
herdr agent wait o-7-r1 --timeout 590000                                          # 아직 일하는 중일 때만. 멈춘 워커에게는 바로 돌아온다
herdr agent read o-7-r1 --source recent-unwrapped --lines 120                     # idle·done일 때. 그 밖에는 --source visible
```

- 이름은 `<order_id>-r<order_revision>`을 소문자로 쓴다. 영문자로 시작하고 영문 소문자·숫자·`-`·`_`로 32자까지이며, 살아 있는 워커끼리 겹치면 거절된다.
- 590,000 ms는 heartbeat(600,000 ms) 안에 응답을 받기 위한 값이다. Claude Code 호스트는 Bash 도구의 `timeout`도 600000으로 준다. 기본값은 2분이라 먼저 끊긴다.
- `agent prompt`가 `timeout`이나 `agent_prompt_stalled`로 끝나도 지시는 갔을 수 있다. `agent read`로 먼저 보고, 같은 지시서를 바로 다시 보내지 않는다.
- `agent start`가 `agent_not_ready`로 끝나면 시작 화면에 승인 창이 떠 있을 수 있다. 화면을 읽고 §4의 `blocked`처럼 다룬다.

## 2. 워커 재사용과 분할
- 새 작업에는 기존 pane을 재사용해도 된다. 단, **자기 산출물을 검토하는 데는 절대 재사용하지 않는다**(ROLE-7).
- 구현 작업은 독립적으로 움직일 수 있는 조각일 때만 나눈다. 하나의 implementer로 끝낼 수 있으면 하나만 쓴다. 이 "최소화"는 구현 워커에만 해당하며, 워크플로가 요구하는 검토자·테스터 수는 줄이지 않는다(WF-2, WF-3).

## 3. 지시 전달
- 워커를 시작하는 메시지는 `order_id`와 `role_id`로 시작한다. 워커 하네스도 CLAUDE.md/AGENTS.md를 스스로 읽으므로, 이 두 값이 있어야 호스트용 지시 블록을 건너뛴다(ENF-7).
- pane에 보내는 것은 작업 지시서 하나다: `templates.work_order`의 필수 필드(목표, 수용 기준, 입력 참조와 버전, 읽기/쓰기 범위, 허용 행동, 제약과 재량, 중단 조건, 산출물, 보고 경로)와 관련 verification_plan 항목, 공유 제약만 보낸다(ORDER-2). 정책 전문·이 문서·호스트 프롬프트는 보내지 않는다(ENF-7).
- 조사 역할(inspector/researcher)은 `evidence_orders.order_defaults`를 쓴다: 대상 저장소는 읽기 전용, 쓰기는 `.routing/evidence/<order_id>.json` 하나(ORDER-7).
- 자문(advisor)은 `consultation_orders.order_defaults`를 쓴다: `decision_question` 하나와 발동한 트리거 ID(ADV-n), 검토 중인 선택지, 근거 참조를 적고, 쓰기는 보고서 경로 하나뿐이다(ORDER-10). 계획 작성자와 다른 세션에서 띄우고, 가능하면 다른 모델을 쓴다(ROLE-8).
- 구현 지시서에는 그 리스크에 걸리는 QUAL 규칙(`code_quality.applies`)을 넣는다. `playbooks.select`가 playbook을 고르면 `.routing/playbooks/<id>.md`의 `## Steps`와 증거 목록(`report_evidence`)을, `code_quality.design_note.required_when`에 해당하면 `design_note`를 더한다(QUAL-1, QUAL-2). minor에는 둘 다 넣지 않는다(QUAL-11). 단계는 그대로 붙여 넣되 `## Notes`와 정책 전문은 보내지 않는다.
- 워커에게 "다른 pane에 전달해 달라"고 시키지 않는다. 모든 전달은 호스트가 한다(AUTH-2).

## 4. 대기와 생존 확인 (ORDER-8)
- 기다리는 신호는 `RESULT_SUBMITTED`, `NEEDS_DECISION`, `BLOCKED`, heartbeat 타임아웃 네 가지다. 앞의 셋은 워커가 보고서나 답에 적는 값이고, Herdr가 알려 주는 것은 아래 상태와 오류다. 상태만 보고 결과로 치지 않는다.

| Herdr | 뜻 | 할 일 |
|---|---|---|
| `idle` · `done` | 입력을 받을 수 있다. 완료의 증거는 아니다(agy는 뒤에서 작업이 돌아도 `idle`일 수 있다) | 지금 지시서의 보고서(§5)가 있으면 결과가 제출된 것이고, `status` 칸이 있으면 그 값을 따른다. 없으면 화면에서 질문이나 BLOCKED를 찾는다. 그것도 없고 도는 작업도 없으면 보고서를 한 번 요청하고, 그래도 없으면 BLOCKED로 기록한다 |
| `blocked` · `agent_blocked` | 화면에 승인·질문 창이 떠 있다. 지시서의 BLOCKED(진행 불가)가 아니다 | **항상 사용자에게 묻는다.** 창의 내용을 보여 주고, 받은 답만 `herdr agent send-keys`로 누른다 |
| `unknown` | Herdr가 상태를 판단하지 못했다 | 완료로 보지 않는다. `agent read`와 `herdr agent explain`으로 확인한다 |
| `timeout` | 신호 없이 시간이 지났다 | `herdr agent get`으로 실행 중인지, 종료됐는지 확인하고 지난 확인 뒤의 진척을 본다(아래). 있으면 `agent wait`로 계속 기다린다. 두 번 연속 없으면 BLOCKED로 기록하고 재발행하거나 사용자에게 올린다 |
| `agent_not_running` · `agent_not_found` | 워커가 종료됐다 | 보고서가 없으면 **결과를 제출한 것이 아니다.** 남은 산출물은 진단 목적으로만 보고 새 revision으로 재발행한다(AUTH-5) |

- **진척**은 지난 확인(처음이면 띄운 때) 뒤에 생긴 새 출력, 파일 변경, 커밋이다. 아래 결과를 지난번 것과 비교한다. 새 메시지·도구 호출·명령 출력은 진척이고, 스피너·경과 시간·토큰 수만 바뀐 화면은 아니다. 커밋도 파일 변경도 없는 읽기 전용 역할은 화면만 본다.

```bash
herdr agent read o-7-r1 --source visible
git -C <worktree> log --oneline -1    # 작성자만: 커밋
git --no-optional-locks -C <worktree> status --short; git --no-optional-locks -C <worktree> diff --stat HEAD    # 작성자만: 파일 변경
```

- **시간 상한:** 신호 없이 확인이 `delegation.liveness.checks_before_asking_user`번 쌓이면 진척이 있어도 계속할지 사용자에게 묻는다. 어느 지시서인지, 얼마나 돌았는지, 최근에 무엇이 나아갔는지 보여 준다. BLOCKED로 적지 않고, 묻는 동안에도 워커를 멈추지 않고 확인을 이어 간다. 답이 없는 것은 멈추라는 뜻이 아니다. 계속하라고 하면 횟수를 다시 센다.
- pane에 사용량·쿼터 한도 메시지(usage limit, quota exceeded, 429 등)가 보이면 heartbeat를 기다리지 않고 MODEL-6을 따른다.
  1. pane에서 직접 확인해 `task_record.quota_exhaustions`에 적는다. 15분 안에 풀린다고 나오면 기다렸다가 같은 설정으로 한 번 다시 띄운다.
  2. 아니면 아래 명령이 고른 대체 모델로 **새 pane**에 다음 revision을 띄우고 `task_record.model_fallbacks`에 적는다. 모드가 `ask`이거나 사용자가 프롬프트로 모델을 지정한 역할이면 먼저 묻는다. 구현자는 마지막 커밋 단위부터 이어 가고, 멈춘 pane의 커밋 안 된 변경은 수락하지 않는다.
  3. 남은 후보가 없거나 이 지시서에서 이미 두 번 바꿨으면 BLOCKED로 기록하고 사용자에게 올린다.

```bash
# --exhausted는 기록된 소진마다 하나씩. task-verifier·advisor는 --author <대상을 쓴 harness>:<model>을 더한다
python3 .routing/resolve_models.py --role <id> --exhausted <harness>[:<model>]
```

- 기다리는 동안 호스트가 할 수 있는 일: 워커의 `NEEDS_DECISION`에 답하기(Q-2), 읽기 전용 조사·자문 지시서 발행, 이미 돌아온 보고서·아티팩트 검사, 상태 기록. 할 수 없는 일: 제품 코드 수정, 같은 자원에 두 번째 작성자 투입, 작업 수락.

## 5. 보고서 처리
- 보고서 경로는 지시서마다 하나라서 재발행한 뒤에도 앞선 보고서가 남아 있다. `order_revision`이, 검토 보고서는 `reviewed_revision`까지 지금 지시서와 같아야 새 결과다(ORDER-6). 이 칸이 없는 조사·자문 보고서는 이번에 띄운 뒤에 쓰인 파일인지 본다.
- 워커의 보고서는 짧아야 하고 `templates.worker_report` 형식을 따른다: 목표 재진술, 변경, 단위별 검사와 결과 참조, 검증한 표면, 자체 점검, 미해결 결정. 주장마다 증거 참조나 measured/inferred/guess 라벨이 붙는다(QUAL-10). 전체 로그는 메인 대화에 넣지 않는다.
- 검토 보고서는 `templates.review_report` 형식이다. 차단(blocking) 지적은 실행 결과·실패한 검사·`file:line` 중 하나의 증명이 있어야 하고, 증명 없는 지적으로는 수리 지시서를 내지 않는다(QUAL-9).
- 계획이 나온 뒤, 검토 판정을 받은 뒤, 수리 지시서를 내기 전, 워커가 `NEEDS_DECISION`을 냈을 때마다 advisor 트리거(ADV-1~5)를 모두 평가해 `consultations_evaluated`에 적는다(ROLE-9).
- 보고서를 읽은 뒤 반드시 실제 diff·스크린샷·아티팩트를 직접 검사한다. 완료 메시지나 검토자 PASS는 수락의 입력이지 수락이 아니다(AUTH-5, VER-7).
- standard·high·emergency 과제와 `require_independent_review`가 true인 과제는 독립 검토가 필수다(ROLE-3). 그 변경을 작성·옹호하지 않은 **다른 세션**의 워커에게 특정 커밋/아티팩트 버전을 고정해 검사시킨다. 다른 모델이면 더 좋지만 그것만으로 독립성이 되지는 않는다(ROLE-7). 고친 뒤의 재검토는 같은 지시서의 다음 `order_revision`으로 발행하고(ROLE-3), 앞선 검토가 멈춘 뒤 그 worktree를 새 커밋으로 옮긴다(§1-1). 커밋 안 된 변경이 남아 있으면 옮기지 않고 먼저 확인한다.
- 사실 불일치는 테스트나 검증 가능한 증거로 푼다. 판단은 호스트가 내린다(Q-2).

## 6. 통합
- 스트림이 하나면 그 브랜치가 통합 브랜치다. 둘 이상이면 수락된 변경을 통합 worktree에 모은다(ORDER-11). 통합은 새로운 대상이므로 정책의 재검증 규칙(VER-10 `target_or_contract_change`)에 따라 필수 현재-헤드 검사를 다시 실행한다. 유효성이 입증된 증거는 VER-9에 따라 재사용할 수 있고, 라벨은 `reused`/`revalidated_from_prior_revision`으로 남긴다.
- 사용자가 명시적으로 승인하지 않는 한 push, PR 생성, 머지, 원격 브랜치 삭제, 배포, 게시, 프로덕션 접근, 민감 정보 외부 전송을 하지 않는다(AUTH-4). 승인이 없으면 "머지 준비됨"으로 보고하고 멈춘다.
- 머지하거나 "머지 준비됨"으로 보고하기 전에 `task_record.rollout_status`를 `ready_to_merge`로 적고 `python3 .routing/verify_routing.py --quiet`를 돌린다. 그 과제에 `[FAIL]`이 있으면 머지하지 않는다(ROLE-3).

## 7. 정리와 마무리
- 이 작업을 위해 만든 pane·worktree·임시 자원은 더 이상 필요 없을 때 해제한다. 기존 작업과 아직 전달되지 않은 아티팩트는 보존한다.
- worktree는 수락 후 머지되거나 폐기된 뒤 `git worktree remove`로 지운다. 커밋 안 된 변경이 있으면 지우지 않고 보고한다. 브랜치는 머지될 때까지 두고, `proto/` 브랜치는 결정 뒤 지운다.
- 그룹이 수락·정리되면 그 tab을 `herdr tab close <tab_id>`로 닫는다.
- 마무리 보고는 다음 네 항목으로 쓴다: 완료된 것 / 검증 증거(명령·대상 리비전·결과 참조) / 미해결·미검증 항목 / 아직 유지 중인 pane과 worktree.
