# Herdr 운용 규칙 (하네스 운영 문서)

이 문서는 **어떻게** 워커를 띄우고, 기다리고, 거두는지만 다룹니다. 무엇을 누구에게 언제 시키고 어떻게 검증·수락하는지는 `.routing/ROUTING_POLICY.md`가 정하며, 이 문서가 그것과 어긋나면 정책이 우선합니다(AUTH-7). 아래에서 규칙 ID는 그 정책을 가리킵니다.

## 1. 시작 전 점검
- 현재 Herdr 서버·세션에서 사용 가능한 워커, pane, 작업 디렉토리를 확인한다.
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
git worktree add -b jev/T-123-webhook-retry "$ROOT/$REPO/jev/T-123-webhook-retry" origin/main   # 작성자
git worktree add --detach "$ROOT/$REPO/O-7" <reviewed_sha>                                       # 검토·특수 검사
```

## 1-2. Herdr tab 배치 (ORDER-12)
- workspace는 저장소 하나에 하나. 호스트는 자기 tab에만 있고, 워커 pane을 호스트 tab에 열지 않는다.
- **그룹 하나 = tab 하나.** 기본 그룹은 과제(`group_id = task_id`)다. 사용자가 여러 과제를 "같은 그룹"으로 묶으라고 할 때만 `group_id`를 공유한다.
- 그룹의 첫 지시서는 tab을 만들고 그 루트 pane에서 워커를 띄운다. 이후 지시서는 그 tab 안의 pane을 나눈다. 다른 tab이나 workspace에 열지 않는다.

```bash
herdr tab create --workspace <ws> --cwd <작업 위치> --label "T-123 웹훅 재시도" --no-focus   # .result.root_pane.pane_id
herdr pane split <같은 tab의 pane> --direction right --cwd <작업 위치> --no-focus            # .result.pane.pane_id
```

- `herdr worktree create`는 쓰지 않는다. worktree를 별도 workspace로 열어 그룹이 흩어진다.
- tab이 붐비면 결과를 회수한 pane을 닫는다. 같은 그룹에 두 번째 tab을 만들지 않는다. 자기 산출물 검토에 pane을 재사용하지 않는다(ROLE-7).
- 지시서에 `herdr_tab_id`(발행 시)와 `pane_id`(띄운 직후)를, task_record에 `group_id`·`herdr_tab_id`를 적는다.

## 2. 워커 재사용과 분할
- 새 작업에는 기존 pane을 재사용해도 된다. 단, **자기 산출물을 검토하는 데는 절대 재사용하지 않는다**(ROLE-7).
- 구현 작업은 독립적으로 움직일 수 있는 조각일 때만 나눈다. 하나의 implementer로 끝낼 수 있으면 하나만 쓴다. 이 "최소화"는 구현 워커에만 해당하며, 워크플로가 요구하는 검토자·테스터 수는 줄이지 않는다(WF-2, WF-3).
- 작업 위치와 브랜치는 §1-1을 따른다. 쓰는 워커는 하나여도 자기 worktree를 받는다(ORDER-11, SAFE-4).

## 3. 지시 전달
- 워커를 시작하는 메시지는 `order_id`와 `role_id`로 시작한다. 워커 하네스도 CLAUDE.md/AGENTS.md를 스스로 읽으므로, 이 두 값이 있어야 호스트용 지시 블록을 건너뛴다(ENF-7).
- pane에 보내는 것은 작업 지시서 하나다: `templates.work_order`의 필수 필드(목표, 수용 기준, 입력 참조와 버전, 읽기/쓰기 범위, 허용 행동, 제약과 재량, 중단 조건, 산출물, 보고 경로)와 관련 verification_plan 항목, 공유 제약만 보낸다(ORDER-2). 정책 전문·이 문서·호스트 프롬프트는 보내지 않는다(ENF-7).
- 조사 역할(inspector/researcher)은 `evidence_orders.order_defaults`를 쓴다: 대상 저장소는 읽기 전용, 쓰기는 `.routing/evidence/<order_id>.json` 하나(ORDER-7).
- 자문(advisor)은 `consultation_orders.order_defaults`를 쓴다: `decision_question` 하나와 발동한 트리거 ID(ADV-n), 검토 중인 선택지, 근거 참조를 적고, 쓰기는 보고서 경로 하나뿐이다(ORDER-10). 계획 작성자와 다른 세션에서 띄우고, 가능하면 다른 모델을 쓴다(ROLE-8).
- 구현 지시서에는 `playbook_ref`에 해당하는 `.routing/playbooks/<id>.md`의 `## Steps`와 보고서에 담을 증거 목록(`report_evidence`), 그리고 `design_note`를 함께 넣는다(QUAL-1, QUAL-2). 단계는 그대로 붙여 넣되 `## Notes`와 정책 전문은 보내지 않는다.
- 워커에게 "다른 pane에 전달해 달라"고 시키지 않는다. 모든 전달은 호스트가 한다(AUTH-2).

## 4. 대기와 생존 확인 (ORDER-8)
- 위임한 뒤에는 pane의 신호를 기다린다. 신호는 `RESULT_SUBMITTED`, `NEEDS_DECISION`, `BLOCKED`, 또는 heartbeat 타임아웃 네 가지다.
- 신호 없이 600,000 ms가 지나면 pane 상태(실행 중인지, 종료됐는지)를 확인한다. 두 번 연속 무응답이면 그 지시서를 BLOCKED로 기록하고 재발행하거나 사용자에게 올린다.
- pane에 사용량·쿼터 한도 메시지(usage limit, quota exceeded, 429 등)가 보이면 heartbeat를 기다리지 않는다. 메시지를 pane에서 직접 확인해 `task_record.quota_exhaustions`에 적고, `python3 .routing/resolve_models.py --role <id> --exhausted <harness>`가 고른 대체 모델로 **새 pane**을 띄워 revision을 올려 재발행한다. 구현자는 마지막 커밋 단위부터 이어 가고, 멈춘 pane의 커밋 안 된 변경은 수락하지 않는다. 대체 후보가 없거나 모드가 `ask`이면 사용자에게 올린다(MODEL-6).
- 보고 없이 종료된 워커는 **결과를 제출한 것이 아니다.** 남은 산출물을 수락하지 않고, 진단 목적으로만 들여다본 뒤 새 revision으로 재발행한다(AUTH-5).
- 기다리는 동안 호스트가 할 수 있는 일: 워커의 `NEEDS_DECISION`에 답하기(Q-2), 읽기 전용 조사·자문 지시서 발행, 이미 돌아온 보고서·아티팩트 검사, 상태 기록. 할 수 없는 일: 제품 코드 수정, 같은 자원에 두 번째 작성자 투입, 작업 수락.

## 5. 보고서 처리
- 워커의 보고서는 짧아야 하고 `templates.worker_report` 형식을 따른다: 목표 재진술, 변경, 단위별 검사와 결과 참조, 검증한 표면, 자체 점검, 미해결 결정. 주장마다 증거 참조나 measured/inferred/guess 라벨이 붙는다(QUAL-10). 전체 로그는 메인 대화에 넣지 않는다.
- 검토 보고서는 `templates.review_report` 형식이다. 차단(blocking) 지적은 실행 결과·실패한 검사·`file:line` 중 하나의 증명이 있어야 하고, 증명 없는 지적으로는 수리 지시서를 내지 않는다(QUAL-9).
- 보고서를 받은 직후, 그리고 수리 지시서를 내기 전에 advisor 트리거(ADV-1, ADV-2)를 평가해 `consultations_evaluated`에 적는다(ROLE-9).
- 보고서를 읽은 뒤 반드시 실제 diff·스크린샷·아티팩트를 직접 검사한다. 완료 메시지나 검토자 PASS는 수락의 입력이지 수락이 아니다(AUTH-5, VER-7).
- standard·high·emergency 과제와 `require_independent_review`가 true인 과제는 독립 검토가 필수다(ROLE-3). 그 변경을 작성·옹호하지 않은 **다른 세션**의 워커에게 특정 커밋/아티팩트 버전을 고정해 검사시킨다. 다른 모델이면 더 좋지만 그것만으로 독립성이 되지는 않는다(ROLE-7). 고친 뒤의 재검토는 같은 지시서의 다음 `order_revision`으로 발행한다(ROLE-3).
- 사실 불일치는 테스트나 검증 가능한 증거로 푼다. 판단은 호스트가 내린다(Q-2).

## 6. 통합
- 수락된 변경은 한 체크아웃으로 모아 통합한다. 통합은 새로운 대상이므로 정책의 재검증 규칙(VER-10 `target_or_contract_change`)에 따라 필수 현재-헤드 검사를 다시 실행한다. 유효성이 입증된 증거는 VER-9에 따라 재사용할 수 있고, 라벨은 `reused`/`revalidated_from_prior_revision`으로 남긴다.
- 사용자가 명시적으로 승인하지 않는 한 push, PR 생성, 머지, 배포, 게시, 프로덕션 접근, 민감 정보 외부 전송을 하지 않는다(AUTH-4). 승인이 없으면 "머지 준비됨"으로 보고하고 멈춘다.

## 7. 정리와 마무리
- 이 작업을 위해 만든 pane·worktree·임시 자원은 더 이상 필요 없을 때 해제한다. 기존 작업과 아직 전달되지 않은 아티팩트는 보존한다.
- worktree는 수락 후 머지되거나 폐기된 뒤 `git worktree remove`로 지운다. 커밋 안 된 변경이 있으면 지우지 않고 보고한다. 브랜치는 머지될 때까지 두고, `proto/` 브랜치는 결정 뒤 지운다. push·PR·머지·원격 브랜치 삭제는 승인이 있어야 한다(AUTH-4).
- 그룹이 수락·정리되면 그 tab을 닫는다.
- 마무리 보고는 다음 네 항목으로 쓴다: 완료된 것 / 검증 증거(명령·대상 리비전·결과 참조) / 미해결·미검증 항목 / 아직 유지 중인 pane과 worktree.
