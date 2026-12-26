# jev_task_routing

멀티 에이전트 코딩 파이프라인용 **작업 라우팅·거버넌스 정책**입니다. 호스트 세션(코디네이터)이 Jev(TypeSafe 의미 분류기)로 작업을 분류하고, 리스크에 맞는 최소 워크플로를 고른 뒤, 범위가 제한된 작업 지시서로만 워커를 움직이게 합니다. v2.5.6부터는 지시서 안에서 코드를 어떻게 쓰고 검토할지(작업 유형별 playbook, 보고서 계약)와 advisor 자문을 언제 붙일지도 정합니다. v2.5.7-draft부터 playbook 본문은 [`playbooks/<id>.md`](playbooks/)에만 있으며, 설치 시 `.routing/playbooks/`로 복사됩니다. v2.5.8-draft부터 워커의 모델 사용량이 다 되면 `models.json`에 미리 적어 둔 대체 모델로만 넘어갑니다(MODEL-6). v2.5.9-draft부터 지시서마다 작업 위치(호스트 체크아웃 / 전용 worktree·브랜치 / 고정 커밋)가 정해지고, 같은 그룹의 pane은 Herdr의 한 tab에 모입니다(ORDER-11, ORDER-12). v2.5.10-draft부터 섀도 모드 대신 **확인 모드**를 씁니다 — 호스트가 워커를 띄우기 전에 분류 결과를 보여 주고 승인을 받습니다(ORDER-13).

> 이 저장소는 **정책**입니다. 그 자체로는 아무것도 실행하거나 강제하지 않습니다. 실제 강제는 호스트 실행기가 구현해야 하며(ROUTING_POLICY.md §11 ENF), 그 전까지는 사람이 옆에서 경로를 확인하며 씁니다(ORDER-13).

## 구성

| 파일 | 내용 |
|---|---|
| `jev_task_routing.json` | 기계 판독용 정책(버전은 파일 안 `version`) — 임계값, 7개 역할의 권한·발동 조건, 워크플로·스테이지, Jev 14문항 루브릭, inspector/researcher 트리거, advisor 트리거(`consultation_orders`), 코드 품질 기준(`code_quality`)과 playbook 선택 규칙(`playbooks`: id → 경로만. 본문은 `playbooks/<id>.md`, 설치 시 `.routing/playbooks/`), 템플릿. **모델 설정은 없음** |
| `models.json` | **모델 설정의 유일한 위치** — 역할별 harness/model/effort, 기본값, 프로필(`standard`, `high_assurance`), 라우터(Jev) 연결 정보, 어댑터별 허용 effort, **사용량 소진 시 역할별 대체 모델 체인(`fallback`)** |
| `models.schema.json` | `models.json`의 JSON Schema |
| `resolve_models.py` | 역할별 최종 harness/model/effort와 그 출처(오버라이드/프로필/역할/기본값)를 출력하고 어댑터 preflight 수행. `--exhausted`로 사용량이 소진된 하네스를 주면 대신 쓸 대체 모델을 골라 줌 |
| `confirm_status.py` | 이 경로를 사용자에게 확인받아야 하는지(CONFIRM/AUTO)와 확인·수정 횟수를 출력 (ORDER-13) |
| `jev_task_routing.schema.json` | 설정 파일과 런타임 객체(request, evidence_packet, work_order, worker_question, task_record, worker_report, review_report, consultation record)의 JSON Schema |
| `ROUTING_POLICY.md` | 규칙 ID(AUTH·MODEL·ROLE·ORDER·Q·EVID·CLS·WF·MOD·VER·SAFE·ENF·VAL·QUAL) 단일 출처 문서. JSON의 `rule_refs`가 여기를 가리킴 |
| `AGENTS_ROUTING.md` | 프로젝트의 CLAUDE.md / AGENTS.md에 삽입되는 호스트 지시 블록 |
| `repo_checks.example.json` / `repo_checks.schema.json` | 저장소 필수 CI·명령을 적는 템플릿과 그 스키마 — 하네스가 채울 수 있도록 README에 프롬프트 제공 |
| `verify_routing.py` | 설치 검증 스크립트 |
| `init_routing.sh` | 설치 스크립트 (아래) |
| `playbooks/` | **playbook의 유일한 출처** — 작업 유형별 단계·보고 증거·호스트 노트(Markdown + frontmatter). JSON에는 선택 규칙과 id → 경로만 있음. 형식은 `playbooks/README.md`, 저작권 고지는 `playbooks/NOTICE.md` |
| `tests/` | 회귀 테스트. 저장소 루트에서 `python3 -m unittest discover -s tests` (`pip install jsonschema` 필요). 프로젝트에는 설치되지 않음 |
| `build_config.py` | `jev_task_routing.json` 생성기. v2.4.0 원본 JSON을 입력으로 받으며 그 원본은 저장소에 없음. 프로젝트에는 설치되지 않음 |

## 설치

프로젝트 루트에서 한 줄로 실행합니다. 프로젝트는 **git 저장소**여야 하고, GitHub에 **인증**되어 있어야 합니다(비공개 저장소인 경우).

```bash
curl -fsSL https://raw.githubusercontent.com/DomineYH/jev_task_routing/main/init_routing.sh | bash
```

또는 저장소를 받아서 실행:

```bash
git clone https://github.com/DomineYH/jev_task_routing.git /tmp/jtr
cd /path/to/your-project
bash /tmp/jtr/init_routing.sh
```

### 스크립트가 하는 일

1. **의존성 확인** — `git`, `python3 ≥ 3.8`
2. **git 저장소·인증 확인** — 현재 폴더가 git 저장소가 아니면 `git init` 안내 후 종료(exit 2). 원격에 접근할 수 없으면 `gh auth login` / `gh auth setup-git` 또는 credential helper·SSH 설정을 안내 후 종료(exit 3)
3. **다운로드** — 저장소를 임시 폴더에 얕게 복제
4. **설치** — `.routing/` 아래에 정책·스키마·`models.json`(**없을 때만** 생성, 있으면 유지하고 `models.example.json`만 갱신) + `playbooks/`(파일별 sha256을 `INSTALLED.json`에 기록) + `verify_routing.py`·`resolve_models.py`·`confirm_status.py` + `herdr_orchestrator.md`(Herdr 운용 문서, 원본은 `examples/herdr/`) + `repo_checks.json`(없을 때만 예시로 생성) + `tasks/`·`evidence/` 생성, `.gitignore`에 `.routing/tasks/*.json`·`.routing/evidence/*.json` 추가, 구버전 `jev_task_routing_v*.json`은 `.bak`으로 이름 변경, `INSTALLED.json`에 버전·원본 커밋 기록. 기존 파일과 내용이 다르면 `.bak`으로 백업 후 교체
5. **에이전트 지시 블록 삽입** — 하네스를 감지해 `CLAUDE.md`(Claude Code) 또는 `AGENTS.md`(codex·agy·opencode 등)에 `AGENTS_ROUTING.md` 내용을 추가. 파일이 없으면 생성, 있으면 끝에 추가. 마커(`<!-- jev-routing:start/end -->`) 사이만 관리하므로 **재실행해도 중복되지 않고 갱신**됩니다
6. **검증** — `verify_routing.py` 실행(아래 참조)

하네스 감지 규칙: `CLAUDECODE` 환경변수·`CLAUDE.md`·`.claude/`가 있으면 Claude Code → `CLAUDE.md`. `AGENTS.md`·`.codex/`·`opencode.json` 등이 있으면 → `AGENTS.md`. 둘 다 없고 터미널이면 물어보고, 비대화형이면 `AGENTS.md`.

### 옵션

```
--harness claude|agents|both   하네스 자동 감지 대신 지정
--ping                         설치 후 Jev 엔드포인트 스모크 테스트 (TYPESAFE_API_KEY 필요)
--source <url|path>            다른 원격/로컬 경로에서 설치 (오프라인·포크·테스트용)
--ref <branch|tag>             특정 브랜치/태그 설치
--no-auth-check                인증 사전 확인 생략
```

종료 코드: `0` 정상 · `1` 검증 실패 · `2` git 저장소 아님 · `3` 인증 실패 · `4` 다운로드 실패 · `5` 의존성 없음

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
| files | 정책 파일·`herdr_orchestrator.md`·verify·tasks/ 존재, repo_checks.json 존재 | FAIL / WARN |
| schema | 정책이 JSON Schema를 통과 | FAIL |
| models | `models.json`이 스키마 통과, 정책의 모든 역할이 harness/model/effort를 해석할 수 있음, `active_profile` 존재, 어댑터 허용 effort 위반 없음 (MODEL-1/3/5) | FAIL |
| repo_checks | `repo_checks.json`이 `repo_checks.schema.json`을 통과, `required_ci`마다 `commands` 존재, 미편집·unknowns 경고 | FAIL/WARN |
| cross references | 워크플로→스테이지·역할 참조, Jev 14문항, JSON이 참조한 규칙 ID가 정책 문서에 정의됨, trusted flag마다 소비 규칙 존재, inspector/researcher·advisor 트리거 비어 있지 않음, playbook 선택 대상과 QUAL 규칙 참조 유효, playbook 파일 형식(frontmatter·id·단계 수와 길이·규칙 ID), Jev 예산 | FAIL |
| agent instructions | CLAUDE.md 또는 AGENTS.md에 라우팅 블록 존재 | FAIL |
| ORDER-9 guard hook | Claude Code 프로젝트면 user/project/local 중 한 곳에 훅 등록 여부, `hooks.json` mode 유효성 | WARN/FAIL |
| task records | 기록된 과제마다 발동한 inspector/researcher 트리거(EVID-7)와 advisor 트리거(ROLE-9)에 지시서 또는 skip 기록이 있는지. `.routing/evidence/`의 검토 보고서에 증명 없는 차단 지적이 있는지(QUAL-9). advisor 사용 현황 한 줄 요약. v2.5.10 이후 기록은 확인 없이 발행된 지시서, 호스트가 확인 없이 보낸 minor, 확인값과 다른 기록(ORDER-13)도 검사하고 확인·수정 횟수를 출력 | FAIL/WARN |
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
| 편집 도구가 없는 타입(`Explore`, `Plan`)이 위 동사를 언급만 함(예: "merge 함수 위치 찾기") | allow. "고쳐줘"처럼 직접 시키는 문장만 deny |
| "수정하지 마", "do not modify" 같은 금지 문장 | 쓰기 의도로 보지 않음 |
| `allow_subagent_types`(기본 `["Explore"]`)에 있고 위 신호 없음 | allow (조용히) |
| 목록에 없는 타입이거나 `subagent_type`을 생략함(범용 에이전트)이고 위 신호 없음 | `unlisted_subagent_type`에 따라 **ask**(기본) / deny / allow |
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
2. **역할 모델 조정** — `.routing/models.json`을 편집합니다. 정책 파일에는 모델 설정이 없습니다(MODEL-5).

   ```jsonc
   {
     "default":  { "harness": null, "model": null, "effort": null },
     "roles": {
       "planner":       { "harness": "claude", "model": "claude-opus-5-6",   "effort": "xhigh" },
       "implementer":   { "harness": "claude", "model": "claude-opus-5-6",   "effort": "high" },
       "task-verifier": { "harness": "agy",    "model": "gemini-4-neon",     "effort": "high" },
       "inspector":     { "harness": "agy",    "model": "gemini-4-helium", "effort": "high" },
       "researcher":    { "harness": "agy",    "model": "gemini-4-neon",     "effort": "medium" },
       "tester":        { "harness": "agy",    "model": "gemini-4-helium", "effort": "high" },
       "advisor":       { "harness": "codex",  "model": "gpt-6.3-astra",     "effort": "high" }
     },
     "active_profile": "standard",          // "high_assurance"로 바꾸면 task-verifier가 codex/gpt-6.3-astra(medium)로 바뀜
     "profiles": { "standard": {...}, "high_assurance": {...} },
     "router":   { "provider": "typesafe", "model": "jev-1.13.0", "api_key_env": "TYPESAFE_API_KEY", ... },
     "adapters": { "codex": { "efforts": ["low","medium","high"] }, ... }
   }
   ```

   **advisor는 planner·호스트와 다른 계열 모델로 지정하세요.** 기본값은 advisor와 planner가 같은 모델이라, planner 계획에 대한 자문이 두 번째 의견이 되지 못합니다(ROLE-8). 같으면 검증기가 경고합니다.

   우선순위(MODEL-1): 요청의 `prompt_overrides` → `profiles[active_profile]` → `roles` → `default` → 런타임 기본값. 각 필드(harness/model/effort)는 독립적으로 해석됩니다. 결과 확인:

   ```bash
   python3 .routing/resolve_models.py                        # 전체 역할
   python3 .routing/resolve_models.py --role task-verifier --profile high_assurance
   python3 .routing/resolve_models.py --overrides request.json
   ```

   `adapters.<harness>.efforts`에 없는 effort(예: codex에 `max`)는 preflight에서 BLOCKED 됩니다(MODEL-3). 실제 설치된 어댑터가 받는 문자열에 맞게 `adapters`를 먼저 손보세요. 보안·데이터 변경이 잦은 저장소는 `active_profile: "high_assurance"`를 권합니다.

   **사용량 소진 시 대체 모델(MODEL-6).** 워커의 하네스나 모델이 사용량·쿼터 한도에 걸리면, 호스트는 `models.json`의 `fallback.roles.<역할>`에 적힌 후보로만 넘어갑니다. 목록에 없는 모델을 호스트가 즉석에서 고르는 것은 여전히 금지입니다(MODEL-3).

   ```jsonc
   "fallback": {
     "mode": "auto",                     // auto: 바로 대체 후 사용자에게 보고 · ask: 사용자에게 물음 · off: BLOCKED
     "wait_if_reset_within_minutes": 15, // 리셋이 이 시간 안이면 바꾸지 않고 기다렸다가 같은 모델로 1회 재시도
     "max_switches_per_order": 2,
     "roles": {
       "planner":       [ {"harness": "claude", "model": "claude-opus-5-6",   "effort": "high"} ],
       "implementer":   [ {"harness": "claude", "model": "claude-sonnet-5-6", "effort": "high"} ],
       "task-verifier": [ {"harness": "claude", "model": "claude-opus-5-6",   "effort": "high"},
                          {"harness": "claude", "model": "claude-sonnet-5-6", "effort": "high"} ],
       "inspector":     [ {"harness": "claude", "model": "claude-haiku-5-5",  "effort": "high"} ],
       "researcher":    [ {"harness": "claude", "model": "claude-sonnet-5-6", "effort": "medium"} ],
       "tester":        [ {"harness": "claude", "model": "claude-sonnet-5-6", "effort": "medium"} ],
       "advisor":       [ {"harness": "claude", "model": "claude-opus-5-6",   "effort": "xhigh"},
                          {"harness": "claude", "model": "claude-sonnet-5-6", "effort": "high"} ]
     }
   },
   "adapters": { "claude": { "efforts": ["low","medium","high","xhigh","max"], "quota_scope": "harness", ... } }
   // quota_scope harness: 한 모델이 막히면 그 하네스 전체를 소진으로 봄 · model: 그 모델만
   ```

   | 역할 | 대체 모델 · effort | 이유 |
   |---|---|---|
   | planner | Opus 5.6 · high | 기본값(Opus 5.6 · xhigh)과 같은 모델에 effort만 낮춤 — 같은 claude 하네스라 사용량 소진 때는 함께 건너뛰어짐(검증 경고) |
   | implementer | Sonnet 5.6 · high | 토큰을 가장 많이 쓰는 역할. 코딩 성능이 좋으면서 호스트와 같은 계정 한도를 덜 소모 |
   | task-verifier | Opus 5.6 · high → Sonnet 5.6 · high | 미묘한 결함을 잡는 검토라 Opus. 기본 implementer가 Opus이므로 그 작업을 검토할 때는 Opus를 건너뛰고 Sonnet으로(ROLE-7) |
   | inspector | Haiku 5.5 · high | 범위가 정해진 저장소 사실 조회(코드·호출자·테스트 위치) — 작은 모델로 충분, effort로 꼼꼼함 보강 |
   | researcher | Sonnet 5.6 · medium | 공식 출처 판별과 요약 — 범용 모델이면 충분 |
   | tester | Sonnet 5.6 · medium | 정해진 검사 실행과 실제 결과 보고 — 판단보다 실행 위주 |
   | advisor | Opus 5.6 · xhigh → Sonnet 5.6 · high | 결정 하나에 대한 두 번째 의견, 호출 드묾. 기본 planner·implementer가 Opus 5.6이라 그 작업을 자문할 땐 Opus를 건너뛰고 Sonnet으로(ROLE-7) |

   - 기본 체인은 모든 역할을 **`claude` 하네스(Claude Code)** 로 보냅니다. 모델은 별칭(`opus`)이 아닌 전체 ID로 적어, 새 모델이 나와도 해석 결과가 조용히 바뀌지 않게 합니다(MODEL-3). 실행은 pane에서 `claude --model <id> --effort <level>`.
   - **주의**: Claude Code 호스트와 claude 워커는 같은 계정 사용량을 나눠 씁니다. 대체가 길어지면 호스트까지 멈출 수 있어 토큰을 많이 쓰는 역할은 Sonnet/Haiku로 두었습니다. 문서상 Opus 별도 한도가 명시돼 있지 않아 `quota_scope`는 `harness`입니다 — claude 하네스가 소진되면 모든 역할이 BLOCKED가 됩니다. Fable 5.2는 사용량 크레딧이 필요할 수 있어 기본 체인에 넣지 않았습니다.
   - **판단 기준**: pane 출력이나 하네스 종료 메시지에서 사용량 한도(usage limit, quota exceeded, 쿼터 사유의 429 등)를 호스트가 직접 확인했을 때만. 느림, 메시지 없는 heartbeat 타임아웃, preflight 실패, 도구 없음, 인증 오류, 테스트 실패는 해당하지 않습니다.
   - **후보 건너뛰기**: 이미 소진된 하네스/모델, 어댑터 preflight 실패, 방금 실패한 설정과 같은 것. task-verifier·advisor는 검토 대상을 만든 모델과 같은 후보를 다른 후보가 남아 있는 한 건너뜁니다(ROLE-7). effort는 후보마다 따로 적으며 변환하지 않습니다.
   - **재실행**: 새 Herdr pane, `order_revision + 1`, 목표·범위·testing_mode·playbook은 그대로. 구현자는 **마지막 커밋 단위부터** 이어 가고(QUAL-4), 멈춘 pane의 커밋 안 된 변경은 진단용으로만 기록하고 수락하지 않습니다. 검토·자문·조사·테스트는 처음부터 다시 합니다.
   - 사용자가 프롬프트로 모델을 지정한 역할은 `auto`여도 **항상 먼저 묻습니다**. 후보가 모두 소진되면 그 지시서는 `BLOCKED`(사유 `quota_exhausted`)이고, 호스트는 리셋 시각을 알리되 그 역할의 일을 직접 하거나 서브에이전트로 대신하지 않습니다.
   - 대체는 리스크·워크플로·검증 기준·권한을 바꾸지 않고, 수리 횟수나 Jev 예산도 쓰지 않습니다. 다음 새 지시서부터는 다시 원래 모델로 해석됩니다(아직 소진 기록이 있으면 대체 유지). 기록: `task_record.quota_exhaustions`, `task_record.model_fallbacks`.
   - 호스트(코디네이터) 세션 자신의 사용량은 범위 밖입니다(MODEL-4). 호스트가 멈추면 task_record에서 이어 갑니다.

   ```bash
   python3 .routing/resolve_models.py --fallbacks                                   # 역할별 대체 체인과 각 후보의 preflight 결과
   python3 .routing/resolve_models.py --role implementer --exhausted codex           # codex가 소진됐을 때 구현자가 쓸 모델
   python3 .routing/resolve_models.py --role advisor --exhausted codex \
       --author claude:claude-opus-5-6                                              # 자문 대상이 Opus 작성물이면 advisor는 Sonnet으로
   ```
3. **API 키** — `models.json#/router/api_key_env`에 적힌 변수(기본 `TYPESAFE_API_KEY`)를 `export` (셸 프로필이나 시크릿 매니저에; `.env`를 커밋하지 마세요). 그 뒤 `--ping`으로 확인.
4. **커밋** — `git add .routing CLAUDE.md|AGENTS.md .gitignore && git commit`

## 사용 흐름 (호스트 세션 기준)

작업마다 호스트는 다음 순서를 밟습니다. 자세한 규칙은 `ROUTING_POLICY.md`, 예시는 아래.

1. **증거 패킷** — 관련 파일·호출자·가까운 테스트만 읽고(최대 8개 파일) `templates.evidence_packet`을 채움 (EVID-1..5). `unknowns`는 `repo:` / `external:` 접두어로 적음
2. **trusted_flags** — 호스트가 직접 확인한 것만 true/false, 모르면 `null` (EVID-5)
3. **조사 지시서** — `evidence_orders.inspector_triggers`(INS-1..7)·`researcher_triggers`(RES-1..5)를 패킷에 대조. 하나라도 참이면 **Jev 호출 전에** inspector/researcher 지시서를 발행하고 결과를 패킷에 병합. 발행하지 않으면 `skip_reason`을 반드시 기록 — 조용히 건너뛰면 검증에서 FAIL (EVID-6, EVID-7). 조사 지시서는 Jev 예산을 쓰지 않음
4. **Jev 호출** — 14문항 한 번에 (CLS-1). 과제 리비전당 최대 5회(초기 1회 + 증거가 바뀐 뒤 재평가 4회)
5. **결정 규칙 적용** — `decision.rules`를 순서대로; 결과는 READY_FOR_PREFLIGHT / NEEDS_CONTEXT / NEEDS_DECOMPOSITION / NOT_APPLICABLE / BLOCKED. NEEDS_CONTEXT가 저장소 사실을 요구하면 INS-6, 외부 사실이면 RES-5가 다시 발동
6. **playbook과 design_note** — `playbooks.select`에서 작업 유형에 맞는 playbook을 고르고 `.routing/playbooks/<id>.md`를 읽어 해시를 기록하고(QUAL-1), standard/high 딜리버리면 로직보다 먼저 데이터 형태·상태 소유자·경계를 `design_note`에 적음. 모듈 경계를 넘으면 후보 형태를 둘 이상 비교(QUAL-2)
7. **verification_plan** — 체크 패밀리 단위로 task_record에 기록 (VER-5)
8. **advisor 트리거 평가** — `consultation_orders.advisor_triggers`(ADV-1..5)를 계획 직후·검토 판정 직후·수리 지시서 발행 전에 대조. 참이면 `decision_question`을 적은 자문 지시서를 발행하거나 skip 사유를 기록(ROLE-9). 값싼 검사로 가를 수 있으면 실행해서 가르는 쪽이 우선
9. **작업 지시서 발행** — 역할별, 스키마 검증 통과한 것만 (ORDER-1). 구현 지시서에는 playbook 단계와 `design_note`가 들어감. `workspace`에 작업 위치·브랜치(ORDER-11), `herdr_tab_id`에 그룹 tab(ORDER-12)을 적음. **첫 planner/implementer 지시서 전에** `confirm_status.py`를 돌려 CONFIRM이면 경로를 보여 주고 승인을 기다림(ORDER-13)
10. **보고서 검사** — 구현자는 `templates.worker_report`, 검토자는 `templates.review_report`로 보고. 증거 없는 주장과 증명 없는 차단 지적은 받아들이지 않음(QUAL-9, QUAL-10)
11. **completion_gate** — 증거 대조 후 호스트만 수락 (AUTH-5)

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

### 예시: 검토 중 agy 사용량 소진 (대체 모델 발동)

- task-verifier pane(agy/gemini-4-neon)에 "quota exceeded, resets in 3h" 메시지 → 호스트가 pane에서 직접 확인하고 `quota_exhaustions`에 `{harness: agy, scope: harness, reset_at: ...}` 기록. 리셋이 15분 안이 아니므로 기다리지 않음
- 검토 대상은 implementer(claude/claude-opus-5-6)가 만든 커밋 → `resolve_models.py --role task-verifier --exhausted agy --author claude:claude-opus-5-6` → 1순위 Opus 5.6는 작성자와 같아 건너뛰고(ROLE-7) `claude/claude-sonnet-5-6/high` → 모드 `auto`라 그룹 tab에 새 pane(`claude --model claude-sonnet-5-6 --effort high`)을 띄워 같은 커밋의 detached worktree에서 revision 2로 처음부터 검토
- 같은 과제에서 inspector·researcher·tester도 agy이므로 소진 기록이 남아 있는 동안은 각자의 대체 모델(Haiku 5.5, Sonnet 5.6)로 해석됨
- planner·implementer는 기본값과 대체 모델이 모두 claude라, claude 사용량이 다 되면 쓸 후보가 없어 `BLOCKED`(`quota_exhausted`)가 되고 호스트는 리셋 시각을 알림 — `verify_routing`이 이 상태를 경고함
- 다음 과제의 task-verifier는 agy 소진 기록이 끝난 뒤 다시 agy/gemini-4-neon으로 해석됨

## 코드 품질과 playbook (QUAL)

정책 13절(QUAL-1..11)은 지시서 **안에서** 코드를 어떻게 쓰고 검토하는지를 정합니다. 스테이지·역할·Jev 문항은 늘지 않고, 구현 지시서의 내용과 보고서 형식, 검토 기준만 바뀝니다. [pstack](https://github.com/cursor/plugins/tree/main/pstack)(MIT)의 playbook과 원칙 스킬을 하네스 중립으로 옮긴 것이라 워커에 스킬을 설치할 필요가 없습니다 — 호스트가 단계를 지시서에 넣어 보냅니다.

playbook 본문은 [`playbooks/<id>.md`](playbooks/)에만 있습니다(v2.5.7부터). 호스트는 그 파일의 `## Steps`를 그대로, frontmatter의 `report_evidence`를 목록으로 지시서에 넣고, `## Notes`는 지시서를 쓸 때만 참고합니다. playbook을 고치려면 그 파일만 고치면 됩니다 — JSON과 `build_config.py`는 새 playbook을 추가할 때만 건드립니다.

| playbook | 선택 조건 | 핵심 순서 |
|---|---|---|
| `bug_fix` | task_type=bug_fix | 재현 → 소거법으로 원인 좁히기 → 근본 원인에서 최소 수정 → 같은 표면에서 원래 재현 통과 |
| `feature` | feature·ui_ux·api_integration·database·security | 서브시스템 추적 → design_note대로 구현 → 검사로 끝나는 작은 단위 → 실제 표면에서 검증 |
| `refactor` | task_type=refactor | 동작 고정(pin) → 목표 형태 → 먼저 빼기 → pin을 유지하는 작은 이동 → 동등성 증명 |
| `performance` | task_type=performance | 기준선 측정 → 측정된 원인 → 가장 싼 처방부터 → 같은 하네스로 재측정 |
| `investigation` / `prototype` | exploration | 읽기 전용 답변 / 버리는 코드로 결정만 산출 |

**Jev와의 연결은 한 방향입니다.** Jev의 `task_type`·`work_mode`가 playbook을 고르고, 결정 규칙이 낸 리스크가 적용할 QUAL 규칙 범위를 정합니다. playbook은 분류·리스크·`testing_mode`를 바꾸지 못하며, 테스트 순서가 충돌하면 `testing_mode`를 따릅니다(QUAL-1). 그래서 Jev가 작업 유형을 잘못 분류하면 playbook도 잘못 붙습니다 — 경로를 확인할 때 작업 유형도 함께 보세요.

| 보고서 | 작성자 | 핵심 요건 |
|---|---|---|
| `templates.worker_report` | implementer | 목표 재진술, 단위별 검사와 결과 참조, 검증한 표면, 자체 diff 점검. 주장마다 증거 참조 또는 measured/inferred/guess 라벨 (QUAL-10) |
| `templates.review_report` | task-verifier | 차단 지적은 실행 결과·실패한 검사·`file:line` 중 하나의 증명 필수. FAIL은 차단 지적이 하나 이상 있어야 함 (QUAL-9) |
| consultation record | advisor | 권고 또는 `insufficient_evidence`, 가정, 위험, 권고를 반증할 가장 작은 검사 (ROLE-8) |

검토·자문 보고서는 `.routing/evidence/<order_id>.json`에 쓰며, 이 경로가 해당 역할의 유일한 쓰기 범위입니다(ORDER-10).

리스크별 적용 범위는 `code_quality.applies`에 있습니다. minor는 QUAL-3(최소 diff)·QUAL-7(실제 산출물로 증명)·QUAL-8(diff 정리)만 적용되어 가볍게 유지됩니다.

pstack에서 일부러 가져오지 않은 것: 후보 병렬 실행(`arena`)과 워커 내부 서브에이전트 분기(WF-2·AUTH-3·ORDER-9와 충돌), "사람에게 묻지 말고 진행" 자율성(AUTH-4와 충돌). 워커 pane에서 `/poteto-mode`를 그대로 돌리면 워커가 서브에이전트를 띄우므로 이 정책과 맞지 않습니다.

## 작업 위치와 Herdr tab (ORDER-11, ORDER-12)

지시서마다 **어디서 일하는지**가 목적에 따라 정해집니다. 값은 `delegation.work_location`, 기록은 `work_order.workspace`(`location`, `worktree_path`, `branch`, `base_ref`, `commit`).

| 지시서 | 위치 | 브랜치 |
|---|---|---|
| inspector · researcher · planner · advisor · 배포 후 tester | 호스트 체크아웃(읽기 전용) | 없음 |
| implementer — 쓰는 워커가 하나여도 | 새 worktree | `jev/<task_id>-<slug>` (최신 기본 브랜치에서) |
| implementer — 병렬 스트림 | 스트림마다 새 worktree | `jev/<task_id>--<stream>` |
| 수리 · 사용량 소진 재실행 | 기존 worktree (이전 pane이 멈춘 뒤) | 같은 브랜치 |
| prototype | 새 worktree | `proto/<task_id>-<slug>` — 머지 금지, 결정 뒤 삭제 |
| emergency | 새 worktree (실제 배포된 리비전에서) | `hotfix/<task_id>-<slug>` |
| task-verifier · 특수 검사 tester | 대상 커밋으로 고정한 detached worktree | 없음 |
| 통합(스트림 둘 이상) | 통합 worktree | `jev/<task_id>` |

- worktree는 `git worktree add`로 `~/.herdr/worktrees/<repo>/<branch>`(detached는 `<repo>/<order_id>`)에 만듭니다. 호스트 체크아웃에서는 아무도 제품 파일을 고치지 않습니다.
- 검토자는 구현자 worktree가 아니라 고정 커밋을 따로 체크아웃해 봅니다 — 검토 중 대상이 바뀌지 않게.
- 수락 후 머지되거나 폐기되면 worktree를 지우고, 커밋 안 된 변경이 있으면 지우지 않고 보고합니다. 브랜치는 머지될 때까지 둡니다. push·PR·머지·원격 브랜치 삭제는 여전히 승인 필요(AUTH-4).

**Herdr 배치**: 저장소 하나 = workspace 하나, 호스트는 자기 tab, **그룹 하나 = tab 하나**. 기본 그룹은 과제(`group_id = task_id`)이고, 여러 과제를 한 tab에 묶고 싶으면 호스트에게 "같은 그룹"이라고 말하면 `group_id`를 공유합니다.

```bash
# 그룹 첫 지시서: tab 생성 (루트 pane이 워커)
herdr tab create --workspace <ws> --cwd <작업 위치> --label "T-123 웹훅 재시도" --no-focus
# 같은 그룹의 다음 지시서: 그 tab 안의 pane을 나눔
herdr pane split <같은 tab의 pane> --direction right --cwd <작업 위치> --no-focus
```

`herdr worktree create`는 쓰지 않습니다 — worktree를 별도 workspace로 열어 그룹이 흩어집니다. tab이 붐비면 결과를 회수한 pane을 닫고, 같은 그룹에 두 번째 tab을 만들지 않습니다. 세부 절차는 [`examples/herdr/herdr_orchestrator.md`](examples/herdr/herdr_orchestrator.md) §1-1, §1-2.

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

- `AGENTS.md` — 호스트 규칙(코드는 워커가 작성, 문서 우선순위, 워커 수 최소화는 구현 워커에만, 대기·생존 확인, 권한) + 라우팅 블록
- `herdr_orchestrator.md` (한국어) / `herdr_orchestrator_en.md` (English) — Herdr 운용 메커니즘만(점검, 재사용·분할, 지시 전달, 대기, 보고서 처리, 통합, 정리). 정책과 겹치던 문장은 규칙 ID 포인터로 대체. **한국어판은 설치 시 `.routing/herdr_orchestrator.md`로 복사**되고 지시 블록이 그 경로를 가리킴

설치본은 정책 파일처럼 업데이트 때 교체됩니다(바뀌었으면 `.bak` 백업). 프로젝트만의 Herdr 규칙은 이 파일이 아니라 CLAUDE.md/AGENTS.md의 마커 바깥에 적으세요. 프로젝트 루트에 이미 `herdr_orchestrator.md`가 있으면 건드리지 않고 경고만 합니다 — 두 벌이면 호스트가 다른 판을 읽을 수 있으니 고유 내용만 옮기고 루트 사본은 지우는 편이 좋습니다.

문서 간 우선순위(AUTH-7): 사용자 승인·저장소 보호 → 현재 작업 지시서 → 정책 → 하네스 운용 문서 → AGENTS.md의 나머지 산문.

## 업데이트

같은 명령을 다시 실행하면 됩니다. 변경된 파일은 `.bak`으로 백업되고, 지시 블록은 마커 사이만 교체되며, `repo_checks.json`과 `tasks/`는 건드리지 않습니다.

`models.json`은 사용자 편집 파일이라 **역할·기본값·프로필·라우터 설정을 그대로 두고**, 새 스키마가 요구하는 항목만 `migrate_models.py`가 추가합니다(예: `adapters.*.launch_channels`, 역할이 쓰는 하네스의 어댑터 항목). 마이그레이션 전 사본은 `models.json.pre-migrate.bak`에 남습니다. 수동 실행:

```bash
python3 .routing/migrate_models.py .routing/models.json .routing/models.example.json --dry-run
```

특정 브랜치나 태그로 고정해 설치하려면:

```bash
bash /tmp/jtr/init_routing.sh --ref v2.5.0
```

v2.5.9 → v2.5.10: `init_routing.sh`를 다시 실행하면 지시 블록의 `SHADOW MODE: ON`이 확인 모드로 바뀝니다 — **이때부터 호스트가 승인을 받은 뒤 워커를 실제로 띄웁니다.** `.routing/herdr_orchestrator.md`와 `confirm_status.py`가 새로 설치됩니다. `route_confirmation`은 선택 항목이고 검사는 v2.5.10 이후에 쓴 기록에만 적용됩니다.

v2.5.8 → v2.5.9: `init_routing.sh`를 다시 실행하면 지시 블록에 작업 위치·tab 규칙이 들어갑니다. `models.json`은 바뀌지 않습니다. 새 필드(`work_order.workspace` 객체, `herdr_tab_id`, `task_record.group_id`)는 선택 항목이고, 작업 위치·tab 검사는 v2.5.9 이후에 쓴 기록에만 적용됩니다.

v2.5.7 → v2.5.8: `init_routing.sh`를 다시 실행하면 기존 `models.json`에 `fallback` 블록이 **`mode: "ask"`로** 추가됩니다(체인이 기본 모델 문자열을 가리키므로 검토 전에는 자동 전환하지 않음). `fallback.roles`를 실제 요금제에 맞게 고친 뒤 `mode`를 `auto`로 바꾸세요. 새 task_record 필드(`quota_exhaustions`, `model_fallbacks`)는 선택 항목이라 기존 기록은 그대로 통과합니다.

v2.5.6 → v2.5.7: `init_routing.sh`를 다시 실행하면 `.routing/playbooks/`가 생기고 `INSTALLED.json`에 해시가 기록됩니다. `task_record.playbook_sha256`은 선택 항목이라 기존 기록은 그대로 통과합니다. 설치 명령과 `models.json` 형식은 바뀌지 않았습니다.

v2.5.5 → v2.5.6: 새 task_record 필드(`playbook_id`, `design_note`, `consultations_evaluated`)는 선택 항목이라 기존 기록은 그대로 검증을 통과합니다. 설치 명령과 `models.json` 형식은 바뀌지 않았습니다.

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
| 20건을 채웠는데 계속 CONFIRM | `confirm_status.py`로 횟수 확인. 수정이 있었거나, Jev 모델·문항·임계값이 바뀌어 `classifier`가 달라졌거나, minor 과제임(항상 확인) |
| 잘못된 하네스에 블록이 들어감 | 해당 파일에서 마커 블록을 지우고 `--harness`로 재실행 |

## 버전

- **2.5.10-draft** — ① 섀도 모드를 확인 모드로 교체(ORDER-13): 워커를 띄우기 전에 사용자가 경로를 확인하고, 수정 없이 20건 이어지면 standard·high는 자동, minor는 항상 확인. `confirm_status.py`, `task_record.route_confirmation`, `verify_routing` 검사. ② 결정 규칙 결합 방식 명시(`decision.evaluation`): CLS-3이 앞서 정한 high를 덮어쓰던 문제 수정. ③ 지시 블록이 워커 세션에게도 호스트라고 말하던 문제 수정(ENF-7). ④ 2.5.5~2.5.7에서 업그레이드하면 검증이 실패하던 마이그레이션 수정. ⑤ ORDER-9 훅: "수정해줘" 같은 한국어 지시와 `subagent_type` 생략을 놓치던 것, 읽기 전용 조사를 막던 것 수정. ⑥ `init_routing.sh`가 Herdr 운용 문서를 `.routing/herdr_orchestrator.md`로 설치하고 지시 블록이 그 경로를 가리킴. ⑦ `tests/` 회귀 테스트. 스테이지·역할·워크플로·임계값·모델 설정·Jev 문항은 변경 없음.
- **Opus·Sonnet 5.6 전환 (2026-12-22, 정책 2.5.9-draft 그대로)** — planner claude/claude-opus-5-6·xhigh, implementer claude/claude-opus-5-6·high, 대체 체인의 Opus·Sonnet을 5.6으로(Haiku는 5.5 유지), high_assurance의 task-verifier를 codex/gpt-6.3-astra·medium으로. 나머지 역할은 그대로.
- **기본 모델 변경 (2026-12-21, 정책 2.5.9-draft 그대로)** — planner claude/claude-fable-5-2·high, implementer claude/claude-opus-5-5·high, task-verifier agy/gemini-4-neon·high, inspector agy/gemini-4-helium·high, researcher agy/gemini-4-neon·medium, tester agy/gemini-4-helium·high, advisor codex/gpt-6.3-astra·high. advisor가 planner와 다른 모델이 되어 ROLE-8 경고 해소. planner·implementer는 대체 체인도 claude뿐이라 claude 소진 시 BLOCKED(검증 경고). 기존 설치의 `models.json` roles는 마이그레이션이 건드리지 않으므로 직접 바꿔야 함.
- **2.5.9-draft** — 작업 위치(ORDER-11): 읽기 전용 지시서는 호스트 체크아웃, 쓰는 워커는 하나여도 전용 worktree·브랜치(`jev/`, 스트림 `--<stream>`, `proto/`, `hotfix/`), 수리·사용량 소진 재실행은 같은 worktree, 검토·특수 검사는 고정 커밋의 detached worktree, 정리 규칙. Herdr 배치(ORDER-12): 저장소당 workspace 하나, 호스트 전용 tab, 그룹(기본 과제)당 tab 하나, `herdr worktree create` 미사용. `delegation.work_location`·`herdr_layout`, `work_order.workspace`(객체)·`herdr_tab_id`, `task_record.group_id`·`herdr_tab_id`, `verify_routing` 검사 추가. 스테이지·역할·워크플로·임계값·모델 설정·Jev 문항은 변경 없음.
- **2.5.8-draft** — 사용량 소진 시 대체 모델(MODEL-6): `models.json`에 역할별 `fallback` 체인과 `adapters.*.quota_scope`, 정책 JSON에 `model_routing.fallback`(판단 신호·건너뛰기 규칙·재실행 방식), `task_record.quota_exhaustions`·`model_fallbacks` 추가. 모드 auto/ask/off, 검토자 독립성 유지, 모든 후보 소진 시 BLOCKED. `resolve_models.py --exhausted/--author/--fallbacks`, `verify_routing`의 후보 preflight와 미선언 대체 검출, `migrate_models.py`의 `fallback` 추가(ask 모드). 스테이지·역할·워크플로·임계값·Jev 문항은 변경 없음.
- **2.5.7-draft** — playbook을 파일로 분리: `playbooks/<id>.md`(Markdown + frontmatter)가 단계·보고 증거·노트의 유일한 출처가 되고, `playbooks.catalog`는 id → 경로만 남김. 설치 시 `.routing/playbooks/`로 복사·해시 기록, `verify_routing`이 파일 형식과 규칙 ID를 검사, `task_record.playbook_sha256` 추가. 유형별 참고 문서 9개를 지우고 새 검사 항목 5개는 `modifiers`로 옮김. 단계 문장·선택 규칙·스테이지·역할·Jev 문항은 변경 없음.
- **2.5.6-draft** — ① advisor가 전혀 호출되지 않던 문제 수정: 긍정 발동 트리거(ADV-1..5), 평가 시점, 지시서 기본값·출력 계약, skip 기록 의무, `task_record.consultations_evaluated`, `needs_specialist`를 트리거로 승격(ROLE-8, ROLE-9, ORDER-10). ② 코드 품질 절 신설(QUAL-1..11): 작업 유형별 playbook, design_note, 최소 diff, 검증 가능한 단위, 근본 원인, 동작 기준 테스트, 실제 산출물 증명, diff 정리, 증명 있는 검토 지적, 보고서·PR 형식. `templates.worker_report`·`templates.review_report` 추가. 스테이지·역할·임계값·Jev 문항은 변경 없음.
- **2.5.5-draft (+hooks)** — Claude Code PreToolUse 훅 `hooks/jev_order9_guard.py` 추가: Agent/Task 서브에이전트로 위임 역할을 돌리는 호출을 차단. `init_routing.sh --hooks user|project|local|none`(기본 user), `--uninstall-hooks`.
- **2.5.5-draft** — 실행 채널 고정(ORDER-9): 모든 위임 역할은 하네스를 불문하고 Herdr pane으로 실행, 호스트의 Agent/서브에이전트 도구는 역할 실행 채널이 아님. `work_order`에 `launch_channel`·`pane_id`, `models.json` 어댑터에 `launch_channels`와 `claude` 항목 추가. 옵션 B(읽기 전용 역할의 제한 서브에이전트)는 전제 조건과 함께 비활성으로 문서화.
- **2.5.4-draft** — 분류→작업 매핑 감사 반영: ui_ux·database·security·api_integration modifier가 task_type으로도 활성화(MOD-1), analysis×delivery → NEEDS_CONTEXT(CLS-7b), `change_kind`에 `test_only` 추가(EVID-2a).
- **2.5.3-draft** — AGENTS.md·herdr_orchestrator.md와 대조해 상충 해소: 호스트는 제품 코드를 직접 쓰지 않음(AUTH-1), 문서 우선순위(AUTH-7), 검토 독립성은 '다른 세션 필수·다른 모델 권장'(ROLE-7), 워커 최소화는 구현 워커에만(WF-2), 대기·heartbeat·보고 없는 종료 처리(ORDER-8, `delegation.liveness`). `examples/herdr/` 추가.
- **2.5.2-draft** — 모델 설정을 `models.json`으로 분리(역할별 harness/model/effort, 기본값, 프로필, 라우터 연결, 어댑터 허용 effort). 정책 파일은 `settings: models.json#/roles/<id>`로 참조만 하며 스키마가 정책 안의 모델 설정을 거부. `resolve_models.py` 추가. 설치 시 `models.json`은 없을 때만 생성.
- **2.5.1-draft** — inspector/researcher가 전혀 호출되지 않던 문제 수정: 긍정 발동 트리거(INS-1..7, RES-1..5), 호스트 자가 조사 상한(8파일), skip 기록 의무, 조사 지시서 기본값·출력 계약·도구 preflight 추가. Jev 호출 예산 2→5회(조사 지시서는 예산 미소모). 설정 파일명을 `jev_task_routing.json`으로 변경. Jev 14문항·임계값은 그대로.
- **2.5.0-draft** — v2.4.0을 기계 판독 설정 + 규칙 ID 문서로 분리. 선언만 되고 소비되지 않던 trusted flag 3개(`needs_documentation`, `require_independent_review`, `needs_post_deployment_verification`)와 `inherited_risk_floor`에 소비 규칙·슬롯 부여. Jev 14문항·임계값·역할 설정·스테이지는 v2.4.0과 동일. 상세는 `ROUTING_POLICY.md` 부록 A.
