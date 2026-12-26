"""ORDER-9 guard: catch write instructions in Korean and English, let read-only searches through."""
import json
import subprocess
import sys

from common import ROOT, TempProject

HOOK = ROOT / "hooks" / "jev_order9_guard.py"


class GuardHook(TempProject):
    def setUp(self):
        super().setUp()
        self.write(".routing/jev_task_routing.json", (ROOT / "jev_task_routing.json").read_text(encoding="utf-8"))
        self.write(".routing/hooks.json", (ROOT / "hooks" / "hooks.example.json").read_text(encoding="utf-8"))

    def decide(self, prompt, subagent_type=None):
        tool_input = {"prompt": prompt}
        if subagent_type:
            tool_input["subagent_type"] = subagent_type
        r = subprocess.run([sys.executable, str(HOOK)], input=json.dumps({"tool_name": "Agent", "tool_input": tool_input, "cwd": str(self.project)}),
                           env=self.env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] if r.stdout else "allow"

    def check(self, expected, subagent_type, prompts):
        for p in prompts:
            with self.subTest(type=subagent_type, prompt=p):
                self.assertEqual(self.decide(p, subagent_type), expected)

    def test_korean_write_instructions_are_denied(self):
        prompts = ["validators/password.js를 수정해줘", "로그인 버그를 고쳐줘", "변경분을 커밋하고 배포해", "전체 테스트를 실행해줘",
                   "결제 웹훅 재시도 구현을 맡아서 끝내줘", "파일 수정 바람", "PR을 머지해 주세요"]
        for t in ("Explore", "general-purpose", None):
            self.check("deny", t, prompts)

    def test_english_write_instructions_are_denied(self):
        self.check("deny", "general-purpose", ["Implement webhook retry", "Look at auth.ts, then fix the bug"])
        self.check("deny", "Explore", ["Fix the login bug", "Find the failing test and fix it", "Read the diff. Commit the result."])

    def test_omitted_type_is_general_purpose_not_a_silent_allow(self):
        self.check("ask", None, ["Review the diff at abc123 and return PASS or FAIL", "Build the webhook retry module"])

    def test_read_only_searches_are_allowed(self):
        self.check("allow", "Explore", [
            "Locate the function that handles merge of cart items", "List the React components used on the profile edit page",
            "Find where the last commit touched the parser", "Which file defines the deploy workflow? Read only.",
            "Map callers of parseOrder. Do not modify any file.", "Map callers. Don't edit, commit or push anything.",
            "parseOrder 호출자를 찾아줘", "최근 수정 이력과 배포 스크립트 위치를 찾아줘", "수정하는 함수가 어디인지 알려줘",
            "구현한 파일 목록을 정리해줘", "나머지 디스패치 코드를 찾아줘", "호출자만 찾아줘. 코드는 수정하지 마."])

    def test_forbidding_writes_is_not_a_write_signal_for_other_types(self):
        self.check("ask", "general-purpose", ["Map callers of parseOrder. Do not modify any file.", "호출자를 찾아줘. 수정하지 말 것.", "나머지 파일을 나열해줘"])

    def test_role_work_is_still_denied(self):
        self.check("deny", "Explore", ["You are the implementer", "order_id: O-1, write_scope: src/"])
        self.check("deny", "task-verifier", ["Look at the diff"])


if __name__ == "__main__":
    import unittest
    unittest.main()
