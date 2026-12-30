# jev_task_routing

멀티 에이전트 코딩 파이프라인용 **작업 라우팅·거버넌스 정책**입니다. 호스트 세션(코디네이터)이 Jev(TypeSafe 의미 분류기)로 작업을 분류하고, 리스크에 맞는 최소 워크플로를 고른 뒤, 범위가 제한된 작업 지시서로만 워커를 움직이게 합니다. 워커를 띄우기 전에 분류 결과를 보여 주고 승인을 받습니다(ORDER-13).

규칙은 [`ROUTING_POLICY.md`](ROUTING_POLICY.md), 값은 [`jev_task_routing.json`](jev_task_routing.json), 모델 설정은 [`models.json`](models.json)에만 있습니다. 이 문서는 설치와 사용법을 다룹니다. 바뀐 내용은 [`CHANGELOG.md`](CHANGELOG.md)에 있습니다.

> 이 저장소는 **정책**입니다. 그 자체로는 아무것도 실행하거나 강제하지 않습니다. 실제 강제는 호스트 실행기가 구현해야 하며(ROUTING_POLICY.md §11 ENF), 그 전까지는 사람이 옆에서 경로를 확인하며 씁니다(ORDER-13).

## 구성

| 파일 | 내용 |
|---|---|
| `jev_task_routing.json` | 기계 판독용 정책(버전은 파일 안 `version`) — 임계값, 7개 역할의 권한·발동 조건, 워크플로·스테이지, Jev 14문항 루브릭, inspector/researcher 트리거, advisor 트리거(`consultation_orders`), 워커 대기·시간 상한(`delegation.liveness`), 코드 품질 기준(`code_quality`)과 playbook 선택 규칙(`playbooks`: id → 경로만. 본문은 `playbooks/<id>.md`, 설치 시 `.routing/playbooks/`), 템플릿. **모델 설정은 없음** |
| `models.json` | **모델 설정의 유일한 위치** — 역할별 harness/model/effort, 기본값, 프로필(`standard`, `high_assurance`), 라우터(Jev) 연결 정보, 어댑터별 허용 effort, **사용량 소진 시 역할별 대체 모델 체인(`fallback`)** |
| `models.schema.json` | `models.json`의 JSON Schema |
| `resolve_models.py` | 역할별 최종 harness/model/effort와 그 출처(오버라이드/프로필/역할/기본값)를 출력하고 어댑터 preflight 수행. `--exhausted`로 사용량이 소진된 하네스를 주면 대신 쓸 대체 모델을 골라 줌 |
| `migrate_models.py` | 업데이트 때 기존 `models.json`에 새 스키마가 요구하는 항목만 더함. 역할·프로필 설정은 바꾸지 않음 |
| `confirm_status.py` | 이 경로를 사용자에게 확인받아야 하는지(CONFIRM/AUTO)와 확인·수정 횟수를 출력 (ORDER-13) |
| `jev_task_routing.schema.json` | 설정 파일과 런타임 객체(request, evidence_packet, work_order, worker_question, task_record, worker_report, review_report, consultation record)의 JSON Schema |
| `ROUTING_POLICY.md` | 규칙 ID(AUTH·MODEL·ROLE·ORDER·Q·EVID·CLS·WF·MOD·VER·SAFE·ENF·VAL·QUAL) 단일 출처 문서. JSON의 `rule_refs`가 여기를 가리킴 |
| `AGENTS_ROUTING.md` | 프로젝트의 CLAUDE.md / AGENTS.md에 삽입되는 호스트 지시 블록 |
| `repo_checks.example.json` / `repo_checks.schema.json` | 저장소 필수 CI·명령을 적는 템플릿과 그 스키마 — 하네스가 채울 수 있도록 README에 프롬프트 제공 |
| `verify_routing.py` | 설치 검증 스크립트 |
| `init_routing.sh` | 설치 스크립트 (아래) |
| `playbooks/` | **playbook의 유일한 출처** — 작업 유형별 단계·보고 증거·호스트 노트(Markdown + frontmatter). JSON에는 선택 규칙과 id → 경로만 있음. 형식은 `playbooks/README.md`, 저작권 고지는 `playbooks/NOTICE.md` |
| `hooks/` | Claude Code용 ORDER-9 가드 훅과 설정 예시 ([설명](#claude-code-훅-order-9-가드)) |
| `examples/herdr/` | Herdr 운용 문서 `herdr_orchestrator.md`(설치 시 `.routing/`으로 복사)와 프로젝트 `AGENTS.md` 예시 |
| `AGENTS.md` | 이 저장소를 고칠 때 보는 안내. 프로젝트에는 설치되지 않음 |
| `tests/` | 회귀 테스트. 저장소 루트에서 `python3 -m unittest discover -s tests` (`pip install jsonschema` 필요). 프로젝트에는 설치되지 않음 |
| `CHANGELOG.md` | 버전별 변경 이력과 업데이트 안내, v2.4.0 대응표. 프로젝트에는 설치되지 않음 |

## 설치

프로젝트 루트에서 한 줄로 실행합니다. 프로젝트는 **git 저장소**여야 합니다. 이 저장소는 공개라 GitHub 로그인이 필요 없고, 비공개 포크에서 설치할 때만 인증이 필요합니다.

```bash
curl -fsSL https://raw.githubusercontent.com/DomineYH/jev_task_routing/main/init_routing.sh | bash
```

옵션은 `bash -s --` 뒤에 붙입니다(예: `… | bash -s -- --harness both`). 또는 저장소를 받아서 실행:

```bash
git clone https://github.com/DomineYH/jev_task_routing.git /tmp/jtr
cd /path/to/your-project
bash /tmp/jtr/init_routing.sh
```

### 스크립트가 하는 일

1. **의존성 확인** — `git`, `python3 ≥ 3.8`
2. **git 저장소·인증 확인** — 현재 폴더가 git 저장소가 아니면 `git init` 안내 후 종료(exit 2). 원격에 접근할 수 없으면 `gh auth login` / `gh auth setup-git` 또는 credential helper·SSH 설정을 안내 후 종료(exit 3)
3. **다운로드** — 저장소를 임시 폴더에 얕게 복제
4. **설치** — `.routing/` 아래에 정책·스키마·`models.json`(**없을 때만** 생성, 있으면 유지하고 `models.example.json`만 갱신) + `playbooks/`(파일별 sha256을 `INSTALLED.json`에 기록) + `verify_routing.py`·`resolve_models.py`·`confirm_status.py`·`migrate_models.py` + `herdr_orchestrator.md`(Herdr 운용 문서, 원본은 `examples/herdr/`) + `repo_checks.json`(없을 때만 예시로 생성) + `tasks/`·`evidence/` 생성, `.gitignore`에 `.routing/tasks/*.json`·`.routing/evidence/*.json` 추가, 구버전 `jev_task_routing_v*.json`은 `.bak`으로 이름 변경, `INSTALLED.json`에 버전·원본 커밋 기록. 기존 파일과 내용이 다르면 `.bak`으로 백업 후 교체
5. **에이전트 지시 블록 삽입** — 하네스를 감지해 `CLAUDE.md`(Claude Code) 또는 `AGENTS.md`(codex·agy·opencode 등)에 `AGENTS_ROUTING.md` 내용을 추가. 파일이 없으면 생성, 있으면 끝에 추가. 마커(`<!-- jev-routing:start/end -->`) 사이만 관리하므로 **재실행해도 중복되지 않고 갱신**됩니다. Claude Code면 ORDER-9 가드 훅도 등록합니다
6. **검증** — `jsonschema`가 없으면 설치를 시도한 뒤 `verify_routing.py` 실행(아래 참조)

하네스 감지 규칙: `CLAUDECODE` 환경변수·`CLAUDE.md`·`.claude/`가 있으면 Claude Code → `CLAUDE.md`. `AGENTS.md`·`.codex/`·`opencode.json` 등이 있으면 → `AGENTS.md`. 둘 다 없고 터미널이면 물어보고, 비대화형이면 `AGENTS.md`.

### 옵션

```
--harness claude|agents|both   하네스 자동 감지 대신 지정
--ping                         설치 후 Jev 엔드포인트 스모크 테스트 (TYPESAFE_API_KEY 필요)
--source <url|path>            다른 원격/로컬 경로에서 설치 (오프라인·포크·테스트용)
--ref <branch|tag>             특정 브랜치/태그 설치
--no-auth-check                인증 사전 확인 생략
--hooks user|project|local|none  Claude Code 가드 훅을 등록할 곳 (기본 user)
--uninstall-hooks              가드 훅을 모든 곳에서 제거
```

종료 코드: `0` 정상 · `1` 검증 실패 · `2` git 저장소 아님 · `3` 인증 실패 · `4` 다운로드 실패 · `5` 의존성 없음

## 업데이트

새 버전은 저절로 들어오지 않습니다. 라우팅을 쓰는 **프로젝트마다** 설치 스크립트를 다시 실행합니다.

**1. 지금 버전 확인** — 프로젝트 루트에서 실행합니다.

```bash
python3 -c 'import json; d = json.load(open(".routing/INSTALLED.json")); print(d["policy_version"], d["source_revision"], "hooks=" + d["hook_scope"])'
git ls-remote https://github.com/DomineYH/jev_task_routing.git main   # 이 커밋의 앞자리가 위의 source_revision과 같으면 최신
grep -ls "jev-routing:start" CLAUDE.md AGENTS.md                      # 지시 블록이 들어 있는 파일
```

**2. 준비** — 돌고 있는 워커의 결과를 먼저 회수합니다. `.routing/`과 지시 파일을 커밋해 두면 바뀐 점을 `git diff`로 보고 되돌릴 수 있습니다. [`CHANGELOG.md`](CHANGELOG.md)에서 지금 버전보다 새 항목의 "업데이트" 문단을 읽습니다.

**3. 실행** — 처음 설치할 때 쓴 `--harness`와 `--hooks`를 **그대로** 붙입니다.

```bash
curl -fsSL https://raw.githubusercontent.com/DomineYH/jev_task_routing/main/init_routing.sh | bash -s -- --harness both --hooks project
```

- `--harness`를 빼면 `CLAUDE.md`가 있는 프로젝트에서는 `CLAUDE.md`만 바뀌고 `AGENTS.md`에는 옛 블록이 남습니다. 1번에서 두 파일이 모두 나왔으면 `both`를 붙입니다.
- `--hooks`를 빼면 Claude Code 프로젝트의 훅은 `user`로 옮겨 갑니다. 1번에 나온 `hooks=` 값을 그대로 씁니다.

**4. 바뀌는 것과 남는 것**

| 파일 | 업데이트하면 |
|---|---|
| 정책 문서, `jev_task_routing.json`, 스키마, 스크립트, `playbooks/`, `herdr_orchestrator.md` | 새 파일로 바뀜. 내용이 달랐으면 바로 앞 파일이 `.bak`으로 남음 |
| `CLAUDE.md`, `AGENTS.md` | 마커 사이의 지시 블록만 바뀜 |
| `models.json` | 역할·기본값·프로필·라우터 설정은 그대로. 새 스키마가 요구하는 항목만 더하고, 그 전 사본을 `models.json.pre-migrate.bak`에 남김 |
| `repo_checks.json`, `hooks.json`, `tasks/`, `evidence/` | 그대로 |

- **직접 고친 값:** `jev_task_routing.json`에서 바꾼 값(예: `delegation.liveness`)은 저장소 값으로 돌아갑니다. `diff .routing/jev_task_routing.json.bak .routing/jev_task_routing.json`으로 보고 다시 적습니다. 계속 쓸 값이면 이 저장소나 포크에서 바꾸고 `--source`로 설치합니다.
- **새 기본 모델:** 저절로 적용되지 않습니다. `diff .routing/models.json .routing/models.example.json`으로 비교해 원하는 것만 옮깁니다.

**5. 마무리**

```bash
python3 .routing/verify_routing.py --quiet            # [FAIL]이 없어야 함
python3 .routing/confirm_status.py --risk standard    # classifier가 전과 같으면 확인 횟수가 이어짐
```

- `.bak` 파일은 `.gitignore`에 없습니다. 확인이 끝나면 지운 뒤 커밋합니다.
- 열려 있던 호스트 세션은 옛 지시 블록을 읽은 상태이므로 새로 시작합니다.
- 작성자 worktree는 원격 기본 브랜치에서 시작합니다(ORDER-11). 업데이트 커밋을 기본 브랜치에 올려야 새 worktree에도 들어갑니다.

**되돌리기와 버전 고정** — 커밋하기 전이면 `git restore .routing CLAUDE.md`처럼 되돌립니다(`user` 훅은 그대로). 다른 브랜치는 `--ref <branch>`로, 특정 커밋은 그 커밋을 받아 둔 폴더에서 설치합니다.

```bash
git -C /tmp/jtr fetch origin && git -C /tmp/jtr checkout <commit>
bash /tmp/jtr/init_routing.sh --source /tmp/jtr
```

**라우팅 규칙 자체를 고칠 때** — 무엇을 어느 파일에서 고치는지, 버전과 테스트는 어떻게 하는지는 [`AGENTS.md`](AGENTS.md)에 있습니다. 이 저장소에 반영한 다음 프로젝트마다 위 순서로 업데이트합니다.

## 검증

설치 스크립트가 마지막에 자동으로 돌리며, 언제든 다시 실행할 수 있습니다.

```bash
python3 .routing/verify_routing.py            # 전체 검사
python3 .routing/verify_routing.py --quiet    # 경고·실패만
python3 .routing/verify_routing.py --ping     # + Jev 엔드포인트 스모크 테스트
```

검사 항목:

| 단계 | 내용 | 실패 시 |
|---|---|---|
| files | 정책 파일·`herdr_orchestrator.md`·스크립트·`tasks/`·`evidence/` 존재, `repo_checks.json` 존재 | FAIL / WARN |
| schema | 정책이 JSON Schema를 통과 | FAIL |
| models | `models.json`이 스키마 통과, 정책의 모든 역할이 harness/model/effort를 해석할 수 있음, `active_profile` 존재, 어댑터 허용 effort 위반 없음, 대체 모델 후보가 preflight를 통과하고 소진된 하네스를 벗어날 수 있음 (MODEL-1/3/5/6) | FAIL/WARN |
| repo_checks | `repo_checks.json`이 `repo_checks.schema.json`을 통과, `required_ci`마다 `commands` 존재, 미편집·unknowns 경고 | FAIL/WARN |
| cross references | 워크플로→스테이지·역할 참조, Jev 14문항, JSON이 참조한 규칙 ID가 정책 문서에 정의됨, trusted flag마다 소비 규칙 존재, inspector/researcher·advisor 트리거 비어 있지 않음, playbook 선택 대상과 QUAL 규칙 참조 유효, playbook 파일 형식(frontmatter·id·단계 수와 길이·규칙 ID), Jev 예산 | FAIL |
| agent instructions | CLAUDE.md 또는 AGENTS.md에 라우팅 블록 존재 | FAIL |
| ORDER-9 guard hook | Claude Code 프로젝트면 user/project/local 중 한 곳에 훅 등록 여부, `hooks.json` mode 유효성 | WARN/FAIL |
| task records | 기록된 과제마다 발동한 inspector/researcher 트리거(EVID-7)와 advisor 트리거(ROLE-9)에 지시서 또는 skip 기록이 있는지. `.routing/evidence/`의 검토 보고서에 증명 없는 차단 지적이 있는지(QUAL-9). advisor 사용 현황 한 줄 요약. 실행 채널(ORDER-9), 작업 위치와 Herdr tab(ORDER-11, ORDER-12), 선언되지 않은 대체 모델 전환(MODEL-6). v2.5.10 이후 기록은 확인 없이 발행된 지시서, 호스트가 확인 없이 보낸 minor, 확인값과 다른 기록(ORDER-13)도 검사하고 확인·수정 횟수를 출력. v2.5.11 이후 기록은 병합 준비 이상인데 독립 검토가 없거나, 지금 검토 지시서 가운데 revision·커밋에 맞는 PASS 보고서가 없는 것이 있는 standard·high·emergency 과제(ROLE-3, ROLE-7)도 검사 | FAIL/WARN |
| install record | INSTALLED.json 버전 = 설정 버전 | WARN |
| environment | `TYPESAFE_API_KEY` 설정 여부 | WARN |
| ping (옵션) | 엔드포인트 도달·인증 확인, `response.model`이 고정 버전과 같은지 | FAIL/WARN |

`--ping`은 도달성·인증 스모크 테스트입니다. 요청 본문 형식은 TypeSafe 현재 API 문서로 확인해야 하며, 2xx가 아니더라도 401/403이 아니면 "도달 가능, 페이로드 형식 조정 필요"로 보고합니다.

## Claude Code 훅 (ORDER-9 가드)

Claude Code를 호스트로 쓸 때, 위임 역할을 Herdr pane 대신 Claude Code의 Agent/Task 서브에이전트로 돌리는 것을 **도구 호출 단계에서 차단**하는 PreToolUse 훅입니다. 정책 문서와 검증기는 "기록된 것"만 잡지만, 이 훅은 호출 자체를 막습니다.

설치 스크립트가 하네스를 Claude Code로 감지하면 자동으로 등록합니다. 스코프는 `--hooks`로 선택하고 **기본값은 `user`** 입니다.

| 스코프 | 설정 파일 | 스크립트 위치 | 적용 범위 |
|---|---|---|---|
| `user` (기본) | `~/.claude/settings.json` | `~/.claude/hooks/jev_order9_guard.py` | 이 컴퓨터의 모든 프로젝트. 단, `.routing/`이 없는 프로젝트에서는 아무 일도 하지 않음 |
| `project` | `.claude/settings.json` (커밋됨) | `.routing/hooks/jev_order9_guard.py` | 이 저장소를 쓰는 모든 사람 |
| `local` | `.claude/settings.local.json` (커밋 안 됨) | `.routing/hooks/jev_order9_guard.py` | 이 저장소, 나만 |
| `none` | — | — | 등록하지 않음 |

```bash
bash init_routing.sh                   # Claude Code 감지 시 user 스코프에 등록
bash init_routing.sh --hooks project   # 팀 공유
bash init_routing.sh --hooks local
bash init_routing.sh --hooks none
bash init_routing.sh --uninstall-hooks # 세 스코프에서 모두 제거
```

한 스코프에 등록하면 다른 스코프의 기존 등록은 제거해 중복 실행을 막습니다. 기존 `settings.json`의 다른 훅은 건드리지 않고 `hooks.PreToolUse` 배열에 항목 하나만 병합합니다. Claude Code 안에서 `/hooks`로 등록 상태를 볼 수 있습니다.

**판정 규칙** (`.routing/hooks.json`으로 조정):

| Agent/Task 호출 내용 | 판정 |
|---|---|
| `subagent_type`이 역할 ID, 또는 프롬프트에 "You are the implementer"류 역할 지정 | **deny** |
| 프롬프트에 작업 지시서 필드(`order_id`, `write_scope`, `acceptance_criteria` …) | **deny** |
| 구현·수정·테스트 실행·커밋·배포 등 쓰기/실행 의도("수정해줘" 같은 한국어 포함) | **deny** (AUTH-1) |
| 편집 도구가 없는 타입(`Explore`, `Plan`)이 위 동사를 언급만 함(예: "수정하는 함수가 어디인지 알려줘") | 쓰기 의도로 보지 않음. "고쳐줘"처럼 직접 시키는 문장만 deny |
| "수정하지 마", "do not modify" 같은 금지 문장 | 쓰기 의도로 보지 않음 |
| `allow_subagent_types`(기본 `["Explore"]`)에 있고 위 신호 없음 | allow (조용히) |
| 목록에 없는 타입(`Plan` 포함)이거나 `subagent_type`을 생략함(범용 에이전트)이고 위 신호 없음 | `unlisted_subagent_type`에 따라 **ask**(기본) / deny / allow |
| Agent/Task 이외 도구, 또는 `.routing/`이 없는 디렉터리 | 관여하지 않음 |

`mode`를 `ask`로 두면 모든 deny가 사용자 확인으로 바뀌고, `log`로 두면 차단 없이 `.routing/hook_log.jsonl`에만 기록합니다(오탐 확인용으로 유용). 모든 판정은 로그에 남습니다.

한계: 호스트가 역할 이름도 지시서 필드도 쓰기 동사도 없이 서브에이전트에 작업을 넘기면 통과합니다. 그런 경우는 `ask`로 사용자에게 올라오므로, 로그에서 `ask`가 반복되는 패턴을 보고 `allow_subagent_types`를 조정하세요.

## 설치 후 해야 할 것

1. **`.routing/repo_checks.json` 채우기** — 저장소의 필수 CI 잡 이름과 실제 명령을 CI와 똑같이 적습니다. 호스트가 verification_plan의 `required_by: repository` 항목을 여기서 채웁니다(VER-5). 브랜치 보호에 리뷰가 필수면 `require_review: true`로 두고, 그러면 minor 워크플로에도 독립 검토가 붙습니다(WF-3). 형식은 `.routing/repo_checks.schema.json`에 정의되어 있고 검증기가 검사합니다.

   직접 쓰지 않고 **하네스에게 채우게** 할 수 있습니다. 설치한 프로젝트 루트에서 호스트 세션(Claude Code, Codex, agy, opencode 등 — 모두 같은 프롬프트)을 열고 아래를 그대로 붙여 넣으세요. 이 작업은 라우팅 대상 "과제"가 아니라 설치 후 설정이므로 Jev 호출이나 워커 없이 호스트가 직접 수행해도 됩니다(제품 코드는 건드리지 않음).

   <details open>
   <summary><b>프롬프트 (English — 모든 하네스 공통)</b></summary>

   ```text
   Fill in .routing/repo_checks.json for this repository. This is post-install setup, not a routed task: do it yourself, read-only except for that one file. Do not call Jev, do not launch workers, do not touch product code.

   1. Read .routing/repo_checks.schema.json (the required shape) and .routing/repo_checks.example.json.
   2. Inspect, in this order and only what exists: CI workflow files (.github/workflows/*.yml, .gitlab-ci.yml, .circleci/, Jenkinsfile, azure-pipelines.yml), package manifests and task runners (package.json scripts, pyproject.toml / tox.ini / noxfile.py, Makefile, justfile, Cargo.toml, go.mod, build.gradle, pom.xml), lint/format/typecheck configs, test configs (jest/vitest/pytest/playwright/cypress), and any CONTRIBUTING or README section on running checks.
   3. If the gh CLI is available and authenticated, run: gh api repos/{owner}/{repo}/branches/{default_branch}/protection — use it to fill branch_protection.require_review and required_status_checks, and record the command in branch_protection.source. If it fails or gh is absent, set require_review to null and source to "not checked".
   4. Write .routing/repo_checks.json with:
      - required_ci: the check names a PR must pass (job names from CI, or the script names if there is no CI);
      - commands: for every required_ci entry, the exact command CI runs (copy it verbatim from the workflow or script; null if it only runs in CI with no local equivalent). Never invent a command that does not exist in the repository;
      - branch_protection as above;
      - e2e.command (null if none) and e2e.critical_flows: up to 8 named user journeys you can identify from routes, pages or existing E2E specs — leave empty if unsure;
      - sources: every file you read; generated_by: your harness and model; generated_on: today's date;
      - unknowns: anything you could not determine. Do not guess to make unknowns empty.
   5. Run: python3 .routing/verify_routing.py --quiet — it validates the file against the schema. Fix any [FAIL] about repo_checks.json and run it again.
   6. Reply with: the final required_ci list and commands, the branch_protection result and how you got it, and the unknowns list for me to resolve. Do not commit.
   ```
   </details>

   <details>
   <summary>같은 프롬프트 (한국어)</summary>

   ```text
   이 저장소의 .routing/repo_checks.json을 채워 줘. 설치 후 설정이므로 라우팅 과제가 아니다: Jev 호출·워커 실행 없이 네가 직접 하고, 그 파일 하나 외에는 읽기 전용으로, 제품 코드는 건드리지 마.

   1. .routing/repo_checks.schema.json(필수 형식)과 .routing/repo_checks.example.json을 읽어.
   2. 다음을 이 순서로, 존재하는 것만 조사해: CI 워크플로(.github/workflows/*.yml, .gitlab-ci.yml, .circleci/, Jenkinsfile, azure-pipelines.yml), 패키지 매니페스트·태스크 러너(package.json scripts, pyproject.toml/tox.ini/noxfile.py, Makefile, justfile, Cargo.toml, go.mod, build.gradle, pom.xml), 린트·포맷·타입체크 설정, 테스트 설정(jest/vitest/pytest/playwright/cypress), CONTRIBUTING·README의 검사 실행 안내.
   3. gh CLI가 있고 로그인돼 있으면 gh api repos/{owner}/{repo}/branches/{default_branch}/protection 를 실행해 branch_protection.require_review와 required_status_checks를 채우고, 실행한 명령을 branch_protection.source에 적어. 실패하거나 gh가 없으면 require_review는 null, source는 "not checked".
   4. .routing/repo_checks.json에 다음을 써:
      - required_ci: PR이 통과해야 하는 체크 이름(CI 잡 이름, CI가 없으면 스크립트 이름);
      - commands: required_ci 항목마다 CI가 실제로 실행하는 명령을 그대로 복사(CI에서만 돌고 로컬 대응이 없으면 null). 저장소에 없는 명령을 만들어 내지 마;
      - branch_protection: 위 결과;
      - e2e.command(없으면 null)과 e2e.critical_flows: 라우트·페이지·기존 E2E 스펙에서 식별한 핵심 사용자 흐름 최대 8개, 확신 없으면 비워 둬;
      - sources: 읽은 파일 전부; generated_by: 네 하네스와 모델; generated_on: 오늘 날짜;
      - unknowns: 알 수 없었던 것. unknowns를 비우기 위해 추측하지 마.
   5. python3 .routing/verify_routing.py --quiet 를 실행해 스키마 검증을 통과시켜. repo_checks.json 관련 [FAIL]이 있으면 고치고 다시 실행.
   6. 최종 required_ci와 commands, branch_protection 결과와 확인 방법, 내가 해결할 unknowns 목록을 답해. 커밋은 하지 마.
   ```
   </details>

   하네스별 실행 방법:

   | 하네스 | 방법 |
   |---|---|
   | Claude Code | 프로젝트 루트에서 `claude` 실행 후 프롬프트 붙여 넣기. ORDER-9 훅은 Agent 호출만 보므로 이 작업에는 관여하지 않음 |
   | Codex CLI | `codex` 대화형 세션에 붙여 넣기, 또는 `codex "<프롬프트>"` 로 한 번에 실행 |
   | agy / opencode / Herdr pane | 호스트 pane의 입력에 그대로 붙여 넣기 |

   결과를 눈으로 한 번 확인하세요 — 특히 `commands`가 CI와 글자 단위로 같은지, `unknowns`에 남은 항목이 무엇인지. 검증기는 `generated_by`·`sources`가 비어 있으면 "미편집"으로 경고하고, `required_ci`에 있는데 `commands`에 없는 항목은 FAIL로 잡습니다.

   <details>
   <summary>선택: models.json 어댑터 점검 프롬프트</summary>

   ```text
   Review .routing/models.json against the harnesses actually installed on this machine. Read-only except for that file; no workers, no Jev.
   For each harness in adapters (codex, agy, opencode, claude): check whether the CLI exists on PATH and which effort/reasoning strings it accepts (consult its --help or config docs if available). Correct adapters.<harness>.efforts to the accepted values, keep launch_channels as ["herdr_pane"], and note in adapters.<harness>.notes how you verified. Do not change roles, default, profiles or router. Then run python3 .routing/resolve_models.py and python3 .routing/verify_routing.py --quiet, and report any role whose effort is now BLOCKED so I can choose a valid value.
   ```
   </details>
2. **역할 모델 조정** — `.routing/models.json`을 편집합니다. 정책 파일에는 모델 설정이 없습니다(MODEL-5). 지금 값은 파일을 직접 보거나 아래 명령으로 확인하세요.

   ```bash
   python3 .routing/resolve_models.py                        # 역할별 harness/model/effort와 출처
   python3 .routing/resolve_models.py --role task-verifier --profile high_assurance
   python3 .routing/resolve_models.py --overrides request.json
   ```

   - 우선순위(MODEL-1): 요청의 `prompt_overrides` → `profiles[active_profile]` → `roles` → `default` → 런타임 기본값. 각 필드(harness/model/effort)는 독립적으로 해석됩니다.
   - `adapters.<harness>.efforts`에 없는 effort는 preflight에서 BLOCKED 됩니다(MODEL-3). 모델은 별칭(`opus`)이 아니라 전체 ID로 적습니다. 실제 설치된 어댑터가 받는 문자열에 맞게 `adapters`를 먼저 손보세요.
   - 보안·데이터 변경이 잦은 저장소는 `active_profile: "high_assurance"`를 권합니다. task-verifier가 더 강한 모델로 바뀝니다.
   - advisor는 planner·호스트와 다른 계열 모델로 두세요. 같은 모델의 자문은 두 번째 의견이 되지 못해서(ROLE-8) 검증기가 경고합니다.

   **사용량 소진 시 대체 모델(MODEL-6).** 워커의 하네스나 모델이 사용량 한도에 걸리면 호스트는 `fallback.roles.<역할>`에 적힌 후보로만 넘어갑니다. 목록에 없는 모델을 즉석에서 고르는 것은 금지입니다(MODEL-3). 감지·건너뛰기·재실행 규칙은 `ROUTING_POLICY.md`의 MODEL-6에 있고, 직접 고를 값은 다음과 같습니다.

   | `models.json` 값 | 뜻 |
   |---|---|
   | `fallback.mode` | `auto`: 바로 대체 후 보고 · `ask`: 먼저 물음 · `off`: BLOCKED. 프롬프트로 모델을 지정한 역할은 항상 먼저 물음 |
   | `fallback.wait_if_reset_within_minutes` | 리셋이 이 시간 안이면 바꾸지 않고 기다렸다가 같은 모델로 한 번 재시도 |
   | `fallback.max_switches_per_order` | 지시서 하나에서 바꿀 수 있는 횟수 |
   | `fallback.roles.<역할>` | 위에서부터 시도할 후보. effort는 후보마다 따로 적음 |
   | `adapters.<harness>.quota_scope` | `harness`: 한 모델이 막히면 그 하네스 전체를 소진으로 봄 · `model`: 그 모델만 |

   - Claude Code 호스트와 `claude` 워커는 같은 계정 사용량을 나눠 씁니다. `claude` 후보로 대체가 길어지면 호스트까지 멈출 수 있습니다.
   - 기본 모델과 후보가 모두 한 하네스인 역할은 그 하네스가 소진되면 쓸 후보가 없어 BLOCKED가 됩니다. 검증기가 그런 역할을 경고로 알려 주며, 다른 하네스 후보를 넣으면 풀립니다.

   ```bash
   python3 .routing/resolve_models.py --fallbacks                                   # 역할별 대체 체인과 각 후보의 preflight 결과
   python3 .routing/resolve_models.py --role inspector --exhausted agy              # agy가 소진됐을 때 inspector가 쓸 모델
   python3 .routing/resolve_models.py --role task-verifier --exhausted agy \
       --author claude:claude-opus-5-6                                              # 검토할 변경을 쓴 모델은 건너뜀(ROLE-7)
   ```
3. **API 키** — `models.json#/router/api_key_env`에 적힌 변수(기본 `TYPESAFE_API_KEY`)를 `export` (셸 프로필이나 시크릿 매니저에; `.env`를 커밋하지 마세요). 그 뒤 `--ping`으로 확인.
4. **커밋** — `git add .routing CLAUDE.md|AGENTS.md .gitignore && git commit`

## 사용 흐름 (호스트 세션 기준)

작업마다 호스트는 다음 순서를 밟습니다. 자세한 규칙은 `ROUTING_POLICY.md`, 예시는 아래.

1. **증거 패킷** — 관련 파일·호출자·가까운 테스트만 읽고(최대 8개 파일) `templates.evidence_packet`을 채움 (EVID-1..5). `unknowns`는 `repo:` / `external:` 접두어로 적음
2. **trusted_flags** — 호스트가 직접 확인한 것만 true/false, 모르면 `null` (EVID-5)
3. **조사 지시서** — `evidence_orders.inspector_triggers`(INS-1..7)·`researcher_triggers`(RES-1..5)를 패킷에 대조. 하나라도 참이면 **Jev 호출 전에** inspector/researcher 지시서를 발행하고 결과를 패킷에 병합. 발행하지 않으면 `skip_reason`을 반드시 기록 — 조용히 건너뛰면 검증에서 FAIL (EVID-6, EVID-7). 조사 지시서는 Jev 예산을 쓰지 않음
4. **Jev 호출** — 14문항 한 번에 (CLS-1). 과제 리비전당 최대 5회(초기 1회 + 증거가 바뀐 뒤 재평가 4회)
5. **결정 규칙 적용** — `decision.rules`를 `decision.evaluation`이 정한 순서와 우선순위로; 결과는 READY_FOR_PREFLIGHT / NEEDS_CONTEXT / NEEDS_DECOMPOSITION / NOT_APPLICABLE / BLOCKED. NEEDS_CONTEXT가 저장소 사실을 요구하면 INS-6, 외부 사실이면 RES-5가 다시 발동
6. **playbook과 design_note** — `playbooks.select`에서 작업 유형에 맞는 playbook을 고르고 `.routing/playbooks/<id>.md`를 읽어 해시를 기록하고(QUAL-1), standard/high 딜리버리면 로직보다 먼저 데이터 형태·상태 소유자·경계를 `design_note`에 적음. 모듈 경계를 넘으면 후보 형태를 둘 이상 비교(QUAL-2)
7. **verification_plan** — 체크 패밀리 단위로 task_record에 기록 (VER-5)
8. **advisor 트리거 평가** — `consultation_orders.advisor_triggers`(ADV-1..5)를 계획 직후·검토 판정 직후·수리 지시서 발행 전·워커의 `NEEDS_DECISION`을 받았을 때 대조. 참이면 `decision_question`을 적은 자문 지시서를 발행하거나 skip 사유를 기록(ROLE-9). 값싼 검사로 가를 수 있으면 실행해서 가르는 쪽이 우선
9. **작업 지시서 발행** — 역할별, 스키마 검증 통과한 것만 (ORDER-1). 구현 지시서에는 해당할 때 playbook 단계와 `design_note`가 들어감. `workspace`에 작업 위치·브랜치(ORDER-11), `herdr_tab_id`에 그룹 tab(ORDER-12)을 적음. **첫 planner/implementer 지시서 전에** `confirm_status.py`를 돌려 CONFIRM이면 경로를 보여 주고 승인을 기다림(ORDER-13)
10. **워커 실행과 대기** — Herdr pane에 워커를 띄우고 신호를 기다림. 10분마다 진척을 보고, 오래 걸리면 계속할지 사용자에게 물음(ORDER-8, [워커 대기와 시간 상한](#워커-대기와-시간-상한-order-8))
11. **보고서 검사** — 구현자는 `templates.worker_report`, 검토자는 `templates.review_report`로 보고. 증거 없는 주장과 증명 없는 차단 지적은 받아들이지 않음(QUAL-9, QUAL-10)
12. **completion_gate** — 증거 대조 후 호스트만 수락 (AUTH-5). 병합하거나 병합 준비를 보고하기 전에 `rollout_status`를 `ready_to_merge`로 적고 `verify_routing.py --quiet`를 돌려, 독립 검토가 빠진 과제를 걸러 냄(ROLE-3)

task_record는 `.routing/tasks/<task_id>.json`에 저장합니다(`templates.task_record`).

### 예시: "비밀번호 8자 규칙인데 7자도 통과함"

- 패킷: `change_kind=change_behavior`, `spec_status=precise_enough`("abc1234는 거부, abcd1234는 허용"), `test_seam.status=ready`
- 호스트가 `validators/password.js`를 읽고 `security_sensitive: true` attest
- CLS-2 즉시 발동 → **risk=high**. Jev `testing_mode=test_first` → VER-3 가드 통과
- 워크플로 `high`: planner(짧은 계획 + `design_note`) → implementer(red→fix→green) → task-verifier(독립 검토) → `security` modifier로 부정 케이스·회귀 테스트 필수
- Jev `task_type=bug_fix` → `playbook_id=bug_fix`: 7자 비밀번호가 통과하는 것을 먼저 재현 → 원인 좁히기 → 근본 원인에서 최소 수정 → 같은 재현이 이제 실패하는지 확인. 보고서에 실패→통과 출력을 그대로 첨부
- 비가역 결정이 없으므로 ADV-4는 발동하지 않음. 수리 후에도 같은 검사가 다시 실패하면 그때 ADV-1이 발동

### 예시: "결제 웹훅 재시도 로직 수정" (researcher 발동)

- 패킷: `change_kind=change_behavior`, `targets=[server/webhooks/stripe.js]`, 저장소에 Stripe 재시도 정책을 설명하는 로컬 소스가 없음 → `external_contracts.status=unverified`, `unknowns=["external: Stripe webhook retry schedule and idempotency key semantics"]`
- RES-1·RES-2 발동 → Jev 호출 전에 researcher 지시서(`read_scope=["network:web"]`, `write_scope=[".routing/evidence/RM-051-res-1.json"]`, `evidence_gap="RES-1: Stripe webhook retry schedule"`) 발행
- researcher가 `{fact, source_url, retrieved_on, confidence, limitations}` 형식으로 반환 → 호스트가 패킷에 병합 → 그 다음 Jev 호출
- 호스트가 "내가 안다"며 건너뛰려면 `skip_reason=gap_already_closed_by_host_read`와 근거 `source_refs`를 적어야 하고, 기억에서 답하는 것은 허용되지 않음

### 예시: "README 오타 수정"

- `change_kind=nonbehavioral`, 호스트가 diff 확인 후 `minor_scope_verified: true`
- 리스크 4종 ≤ 0.1, `minor_eligible ≥ 0.95` → **minor**, implementer 하나, `checks_only`
- `task_type=docs`는 playbook이 없고(`playbook_id=null`), minor라 QUAL-3·7·8만 적용 — `design_note`도 advisor 평가 부담도 없음

### 예시: "주문 조회에 캐시 추가" (advisor 발동)

- Jev `task_type=feature`, 리스크 standard → `playbook_id=feature`, 호스트가 `brief_plan`에서 `design_note` 작성
- 캐시를 주문 모듈 안에 둘지, 공용 캐시 계층을 새로 만들지 — 모듈 경계를 넘는 후보가 둘이고 가를 증거가 없음 → **ADV-3 발동**
- 값싼 검사로 가를 수 있으면 그쪽이 우선: 예를 들어 호출자 수를 세어 한쪽이 명백해지면 `skip_reason=settled_by_discriminating_check`와 결과 참조를 기록
- 가를 수 없으면 자문 지시서 발행: `decision_question="주문 조회 캐시를 모듈 내부에 둘 것인가, 공용 계층으로 뺄 것인가"`, `write_scope=[".routing/evidence/RM-072-adv-1.json"]`
- advisor가 권고·가정·위험·"권고가 틀렸음을 보일 가장 작은 검사"를 돌려줌 → 호스트가 결정을 `coordinator_decisions`에 기록한 뒤 지시서를 개정. 조언을 implementer에게 그대로 전달하지 않음(ORDER-10)

### 예시: 검토 중 사용량 소진 (대체 모델 발동)

- task-verifier pane에 "quota exceeded, resets in 3h" 메시지 → 호스트가 pane에서 직접 확인하고 `quota_exhaustions`에 `{harness, scope, signal, observed_at, reset_at}` 기록. 리셋이 15분 안이 아니므로 기다리지 않음
- `resolve_models.py --role task-verifier --exhausted <harness> --author <구현한 harness>:<구현한 model>` → 변경을 쓴 모델과 같은 후보는 건너뛰고(ROLE-7) 다음 후보를 출력
- 모드가 `auto`라 그룹 tab에 새 pane을 띄워 같은 커밋의 detached worktree에서 revision 2로 처음부터 검토
- 같은 하네스를 쓰는 다른 역할도 소진 기록이 남아 있는 동안은 각자의 대체 모델로 해석되고, 리셋되면 원래 모델로 돌아감

## 코드 품질과 playbook (QUAL)

정책 13절(QUAL-1..11)은 지시서 **안에서** 코드를 어떻게 쓰고 검토하는지를 정합니다. 스테이지·역할·Jev 문항은 늘지 않고, 구현 지시서의 내용과 보고서 형식, 검토 기준만 바뀝니다. [pstack](https://github.com/cursor/plugins/tree/main/pstack)(MIT)의 playbook과 원칙 스킬을 하네스 중립으로 옮긴 것이라 워커에 스킬을 설치할 필요가 없습니다 — 호스트가 단계를 지시서에 넣어 보냅니다.

playbook 본문은 [`playbooks/<id>.md`](playbooks/)에만 있습니다. 유형별 선택 조건, 파일 형식, 고치는 방법은 [`playbooks/README.md`](playbooks/README.md)를 보세요.

**Jev와의 연결은 한 방향입니다.** Jev의 `task_type`·`work_mode`가 playbook을 고르고, 결정 규칙이 낸 리스크가 적용할 QUAL 규칙 범위를 정합니다. playbook은 분류·리스크·`testing_mode`를 바꾸지 못하며, 테스트 순서가 충돌하면 `testing_mode`를 따릅니다(QUAL-1). 그래서 Jev가 작업 유형을 잘못 분류하면 playbook도 잘못 붙습니다 — 경로를 확인할 때 작업 유형도 함께 보세요.

보고서 형식은 `templates.worker_report`(implementer, QUAL-10), `templates.review_report`(task-verifier, QUAL-9), consultation record(advisor, ROLE-8)입니다. 검토·자문 보고서는 `.routing/evidence/<order_id>.json`에 씁니다(ORDER-10). minor에는 QUAL-3·7·8만 적용되어 가볍게 유지됩니다(QUAL-11).

pstack에서 일부러 가져오지 않은 것: 후보 병렬 실행(`arena`)과 워커 내부 서브에이전트 분기(WF-2·AUTH-3·ORDER-9와 충돌), "사람에게 묻지 말고 진행" 자율성(AUTH-4와 충돌). 워커 pane에서 `/poteto-mode`를 그대로 돌리면 워커가 서브에이전트를 띄우므로 이 정책과 맞지 않습니다.

## 작업 위치와 Herdr tab (ORDER-11, ORDER-12)

쓰는 워커는 하나여도 자기 worktree와 브랜치에서 일하고, 검토자는 고정 커밋을 따로 체크아웃해 보며, 읽기 전용 역할은 호스트 체크아웃에서 일합니다. 저장소 하나가 Herdr workspace 하나, 과제 하나가 tab 하나입니다. 여러 과제를 한 tab에 묶고 싶으면 호스트에게 "같은 그룹"이라고 말하세요.

지시서별 위치·브랜치 표와 `git worktree`·`herdr` 명령은 [`examples/herdr/herdr_orchestrator.md`](examples/herdr/herdr_orchestrator.md) §1-1~§1-3에 있습니다.

## 워커 대기와 시간 상한 (ORDER-8)

호스트는 결과나 질문이 올 때까지 10분마다 워커를 확인합니다. 지난 확인 뒤로 새 출력, 파일 변경, 커밋이 있으면 계속 기다리고, 두 번 연속 없으면 BLOCKED로 적습니다. 스피너나 경과 시간만 바뀐 화면은 진척이 아닙니다.

사용자에게 묻는 경우는 두 가지입니다.

- **한 시간이 지났을 때:** 진척이 있어도 계속할지 묻습니다. 묻는 동안 워커는 계속 일하고 답이 없어도 멈추지 않으므로, 헛도는 것 같으면 멈추라고 답하세요.
- **승인·질문 창이 떴을 때:** 호스트가 대신 누르지 않고 항상 묻습니다.

값은 `jev_task_routing.json`의 `delegation.liveness`에 있습니다. 설치한 프로젝트에서 고친 값은 업데이트 때 저장소 값으로 돌아갑니다([업데이트](#업데이트)).

| 값 | 뜻 |
|---|---|
| `heartbeat_interval_ms` | 확인 간격. Herdr 문서의 대기 명령이 이 간격에 맞춰져 있어 그대로 두는 편이 좋음 |
| `silent_checks_before_blocked` | 진척 없는 확인이 몇 번 이어지면 BLOCKED로 볼지. 출력 없이 20분 넘게 도는 테스트나 빌드가 있으면 늘림(최대 10) |
| `checks_before_asking_user` | 신호 없는 확인이 몇 번 쌓이면 계속할지 물을지 |

Herdr에서 워커를 띄우고, 보내고, 기다리고, 읽는 명령과 상태별로 할 일은 [`herdr_orchestrator.md`](examples/herdr/herdr_orchestrator.md) §1-3과 §4에 있습니다.

## 확인 모드 (ORDER-13)

임계값은 아직 실측으로 맞춘 값이 아닙니다. 그래서 워커를 띄우기 전에 사용자가 분류를 확인합니다. 설치 직후부터 실제 과제에 씁니다.

```
T-123 · bug_fix · standard · implementer+task-verifier · test_first · 결제 재시도, 위험 점수 모두 0.1 이하
```

호스트가 위 한 줄을 보여 주면 승인하거나 고칩니다("high로", "test_with_change로"). 답이 없으면 진행하지 않습니다.

- **언제**: 라우팅이 끝난 뒤 첫 planner/implementer 지시서 전(delivery·emergency). Jev 호출 전의 inspector/researcher 조사와 advisor 자문은 읽기 전용이라 확인 없이 돕니다 — 그래서 Jev가 빈틈을 채운 자료로 분류합니다.
- **자동 전환**: 수정 없이 승인한 경로가 20건 이어지면(`delegation.route_confirmation.auto_after_clean`) standard와 high는 묻지 않고 진행하고 다음 보고에 경로를 적습니다. **minor는 항상 확인**합니다 — 독립 검토가 빠지는 유일한 delivery 경로라서 횟수에도 넣지 않습니다.
- **다시 확인으로**: 한 번이라도 고치면(진행된 뒤에 알게 된 것 포함) 횟수가 0이 됩니다. Jev 모델·문항·임계값·결정 규칙이 바뀌어도 새로 셉니다.
- **그대로인 것**: push·PR·머지·배포는 이 확인과 별개로 항상 승인이 필요합니다(AUTH-4).

```bash
python3 .routing/confirm_status.py --risk standard
# CONFIRM  (7 of 20 confirmed routes in a row without a correction)
# classifier: 3f0c1a9be2d4
# routes: 8 confirmed by the user, 1 corrected, 0 automatic; clean in a row 7/20
```

**교정** — `task_record.route_confirmation`의 `proposed`(제안)와 `final`(확정)이 그대로 채점 자료입니다. 이 순서로 봅니다(`validation.priority_metrics`):

- high를 놓친 건, minor로 잘못 허용된 건 → 0이어야 함
- NEEDS_CONTEXT / BLOCKED 비율, 2회차 재호출 비율 → 높으면 `risk_clear_max`(0.1) 상향 검토
- 한국어 요청의 정규화 손실(부정문·식별자)
- `task_type` 오분류 → playbook이 그대로 따라감
- advisor 트리거를 호스트가 평가해 기록하는지 — `verify_routing.py`가 사용 현황을 출력함

임계값·문항·Jev 모델을 바꿀 때는 쌓인 기록으로 먼저 다시 채점합니다. 임계값은 저장된 `jev_answers`로, 문항이나 모델은 저장된 증거로 Jev를 다시 불러 비교하고, 워커는 띄우지 않습니다. 개발 세트로 튜닝하고 별도 holdout으로 보고합니다(VAL-1, VAL-3).

### 사람 없이 돌리기 전 체크리스트 (ENF)

확인 모드는 사람이 옆에 있을 때를 전제로 합니다. 무인으로 돌리거나 다른 사람에게 배포하려면 최소 다음이 코드로 있어야 합니다:

- [ ] 작업 지시서가 스키마 검증을 통과해야만 워커 실행 (ORDER-1)
- [ ] 워커 실행 명령이 호스트 세션에서만 나감 — 워커 세션에는 spawn 권한 없음 (ENF-2)
- [ ] task-verifier·advisor·inspector는 대상 저장소 read-only로 실행하고, 쓰기는 지시서에 적힌 보고서 경로 하나만 허용 (ENF-4, ORDER-10)
- [ ] 워커에게는 지시서+관련 plan 항목만 전달, 호스트 프롬프트 전체·키 전달 금지 (ENF-7)
- [ ] 예산 카운터(Jev 5회, 자동 수리 2회)가 task_record에서 실제로 증가·차단 (CLS-11, VER-11)

하나라도 없으면 해당 역할만 BLOCKED로 두고 나머지만 켭니다(ENF-5).

## 예시: Herdr 프로젝트 문서

`examples/herdr/`에 이 정책과 함께 쓰는 프로젝트 문서의 정리본이 있습니다.

- `AGENTS.md` — 프로젝트 고유 규칙을 적을 자리 + 라우팅 블록
- `herdr_orchestrator.md` — Herdr 운용 메커니즘만(점검, 작업 위치와 tab, 워커 명령, 재사용·분할, 지시 전달, 대기, 보고서 처리, 통합, 정리). **설치 시 `.routing/herdr_orchestrator.md`로 복사**되고 지시 블록이 그 경로를 가리킴

설치본은 정책 파일처럼 업데이트 때 교체됩니다(바뀌었으면 `.bak` 백업). 프로젝트만의 Herdr 규칙은 이 파일이 아니라 CLAUDE.md/AGENTS.md의 마커 바깥에 적으세요. 프로젝트 루트에 이미 `herdr_orchestrator.md`가 있으면 건드리지 않고 경고만 합니다 — 두 벌이면 호스트가 다른 판을 읽을 수 있으니 고유 내용만 옮기고 루트 사본은 지우는 편이 좋습니다.

문서 간 우선순위(AUTH-7): 사용자 승인·저장소 보호 → 현재 작업 지시서 → 정책 → 하네스 운용 문서 → AGENTS.md의 나머지 산문.

## 문제 해결

| 증상 | 조치 |
|---|---|
| `This directory is not a git repository` | `git init` 후 재실행 |
| `Cannot reach ... with the current git credentials` | `gh auth login && gh auth setup-git`, 또는 SSH URL로 `--source git@github.com:DomineYH/jev_task_routing.git` |
| `[WARN] 'jsonschema' not installed` | `pip install jsonschema` 후 `python3 .routing/verify_routing.py` |
| `[FAIL] routing block ... not found` | `bash init_routing.sh --harness claude` 또는 `--harness agents`로 재삽입 |
| `[FAIL] ... triggers fired but no evidence order issued and no skip record` | 호스트가 inspector/researcher를 조용히 건너뜀. 해당 task_record의 `evidence_orders_evaluated`에 `issued` 또는 `skipped`를 채우고, AGENTS/CLAUDE.md 블록이 최신인지 확인 |
| `[FAIL] ... advisor triggers ... fired but no consultation order issued and no skip record` | 호스트가 발동한 advisor 트리거를 조용히 건너뜀(ROLE-9). 해당 task_record의 `consultations_evaluated`에 `issued` 또는 `skipped`(허용된 `skip_reason` 포함)를 채움 |
| `[FAIL] evidence/...: review report violates its contract` | 검토 보고서에 증명 없는 차단 지적이 있거나, FAIL인데 차단 지적이 없음(QUAL-9). 검토자에게 증명을 붙이게 하거나 해당 지적을 비차단으로 내림 |
| advisor가 전혀 호출되지 않음 | `python3 .routing/verify_routing.py`의 task records 단계가 advisor 사용 현황을 출력함. `consultations_evaluated`가 있는 기록이 0건이면 호스트가 트리거를 평가하지 않는 것 — AGENTS/CLAUDE.md 블록이 v2.5.6 이상인지 확인. 평가는 하는데 발동이 0건이면 `design_note.candidates`와 `repair_cycles`가 실제로 기록되는지 확인 |
| advisor와 planner가 같은 모델이라는 경고 | 같은 모델의 자문은 두 번째 의견이 아님(ROLE-8). `models.json`에서 advisor를 planner·호스트와 다른 계열 모델로 지정 |
| inspector/researcher가 전혀 호출되지 않음 | task_record의 `evidence_orders_evaluated.inspector_triggers`가 비어 있는지 확인. 비어 있으면 호스트가 트리거를 평가하지 않은 것 — `unknowns`에 `repo:`/`external:` 접두어를 쓰는지, `external_contracts.status`를 채우는지 확인 |
| `--ping`에서 401/403 | `models.json#/router/api_key_env`에 적힌 환경변수 확인 |
| `[FAIL] models.json violates models.schema.json ... 'launch_channels' is a required property` | 구버전 `models.json`. `init_routing.sh`를 다시 실행하면 자동 마이그레이션되며, 수동으로는 `python3 .routing/migrate_models.py .routing/models.json .routing/models.example.json` |
| `[FAIL] ... effort 'x' not allowed by adapters` | `models.json`의 역할 effort를 어댑터 허용값으로 바꾸거나, 어댑터가 실제로 받는 값이면 `adapters.<harness>.efforts`에 추가 |
| 워커가 Herdr pane 대신 백그라운드 서브에이전트로 실행됨 | 정책 위반(ORDER-9). task_record의 `role_work_items.*.launch_channel`을 확인 — `herdr_pane`이 아니면 검증 FAIL. AGENTS/CLAUDE.md 블록이 v2.5.5 이상인지 확인 |
| 모델을 바꿨는데 적용이 안 됨 | `python3 .routing/resolve_models.py --role <id>`로 출처 확인. 요청의 `prompt_overrides`가 `models.json`보다 우선함(MODEL-1). 이미 해석된 과제는 다음 요청부터 반영 |
| `--ping`에서 4xx(401/403 제외) | 엔드포인트는 도달 가능. 요청 형식을 TypeSafe API 문서와 대조 |
| `[WARN] models.json has no fallback block` | 구버전 `models.json`. `init_routing.sh`를 다시 실행하거나 `migrate_models.py`로 `fallback`을 추가(`ask` 모드) |
| `[WARN] fallback.roles.<id>: every candidate is on '<harness>'` | 대체 후보가 모두 원래와 같은 하네스라 하네스 단위 한도에선 쓸 후보가 없음. 다른 하네스 후보를 넣거나, 실제로 모델 단위 한도면 `adapters.<harness>.quota_scope`를 `model`로 |
| `[FAIL] ... model_fallbacks[...] switched ... to undeclared` | 호스트가 `fallback.roles`에 없는 모델로 스스로 바꿈(MODEL-3, MODEL-6). 후보를 `models.json`에 추가하거나, 사용자가 고른 것이면 `decided_by: "user"`로 기록 |
| 사용량 소진인데 대체가 안 일어남 | `resolve_models.py --role <id> --exhausted <harness>`로 후보 상태 확인. `mode`가 `ask`/`off`인지, 그 역할에 프롬프트 오버라이드가 있는지(항상 ask), `max_switches_per_order`를 넘었는지 확인 |
| `[FAIL] ... writes product files but has no own worktree and branch` | 쓰기 지시서는 작성자가 하나여도 전용 worktree·브랜치가 필요(ORDER-11). `workspace`에 `location: worktree`, `worktree_path`, `branch`를 채움 |
| `[FAIL] ... must run in a detached worktree at a fixed commit` / `reviews/tests inside a writer's worktree` | 검토·특수 검사는 고정 커밋의 detached worktree에서(`git worktree add --detach <path> <sha>`) |
| `[FAIL] ... opened in several Herdr tabs` | 같은 과제·그룹의 pane이 여러 tab에 열림(ORDER-12). 그룹 tab 안에서 `herdr pane split`으로 열고, `herdr worktree create`는 쓰지 않음 |
| `[FAIL] missing: .routing/herdr_orchestrator.md` | Herdr 운용 문서가 자동 설치되기 전 버전으로 설치함. `init_routing.sh`를 다시 실행 |
| `[FAIL] ... issued without a route_confirmation record` | 호스트가 경로 확인을 건너뜀(ORDER-13). 확인받은 값을 `route_confirmation`에 적고, 지시 블록이 v2.5.10 이상인지 확인 |
| `[FAIL] ... no task-verifier order with purpose independent_review was issued` | 독립 검토 없이 병합 단계로 넘어간 과제(ROLE-3). 변경을 쓰지 않은 pane에서 검토 지시서를 발행하고, 결과를 반영한 뒤 병합 |
| `[FAIL] ... every review needs its own session` | 검토 지시서 가운데 `pane_id`가 비었거나, 변경을 쓴 pane과 같은 것이 있음(ROLE-7). 새 pane에서 같은 지시서의 다음 revision으로 다시 검토하거나, 기록이 빠졌으면 실제 `pane_id`를 채움 |
| `[FAIL] ... write order(s) ... have no pane_id` | 변경을 쓴 pane을 몰라 검토가 다른 세션인지 확인할 수 없음. 실제 `pane_id`를 채움. 띄우기 전에 취소한 지시서면 `role_work_items`에서 지우고 `coordinator_decisions`에 적음(ORDER-6) |
| `[WARN] ... no review report ... matches the order_revision and workspace.commit` | 검토 보고서가 없거나, 이전 revision·다른 커밋의 보고서임. 지금 지시서대로 검토를 마치고 `order_revision`과 `reviewed_revision`(= 지시서의 `workspace.commit`, 7자 이상의 커밋 ID)을 맞춤 |
| `[WARN] ... review order(s) ended {... 'FAIL'}` | PASS가 아닌 검토가 남아 있음. 고친 뒤의 재검토는 새 지시서가 아니라 같은 지시서의 다음 `order_revision`으로 발행(ORDER-6). 기록만으로는 서로 다른 지시서의 앞뒤를 알 수 없음 |
| `[FAIL] ... select no workflow` | `mode`·`risk`·`workflow_id`가 비어 있어 독립 검토가 필요한지 알 수 없음. 확정된 경로를 기록에 채움 |
| 20건을 채웠는데 계속 CONFIRM | `confirm_status.py`로 횟수 확인. 수정이 있었거나, Jev 모델·문항·임계값이 바뀌어 `classifier`가 달라졌거나, minor 과제임(항상 확인) |
| 업데이트했는데 `CLAUDE.md`나 `AGENTS.md`의 블록이 옛 버전 | 자동 감지가 한 파일만 고름. `--harness both`로 다시 실행 |
| 업데이트 뒤 직접 고친 값이 사라짐 | `jev_task_routing.json`은 업데이트 때 바뀜. `.bak`과 비교해 다시 적음([업데이트](#업데이트) 4번) |
| 업데이트 뒤 훅이 `user`로 옮겨 감 | `--hooks` 없이 실행함. 처음 쓴 값(`project`, `local`, `none`)을 붙여 다시 실행 |
| 일하는 중인 워커가 BLOCKED로 기록됨 | 지시 블록이 v2.5.12 이상인지 확인. 출력 없는 긴 명령을 기다리는 중이었으면 `silent_checks_before_blocked`를 늘림(ORDER-8) |
| 잘못된 하네스에 블록이 들어감 | 해당 파일에서 마커 블록을 지우고 `--harness`로 재실행 |
