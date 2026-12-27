"""init_routing.sh: fresh install, reinstall and upgrades."""
import unittest

from common import FIXTURES, ROOT, TempProject, read_json

OPS = ".routing/herdr_orchestrator.md"


class Install(TempProject):
    def test_fresh_install_and_reinstall(self):
        self.write("CLAUDE.md", "# mine\n")
        code, out = self.install()
        self.assertEqual(code, 0, out)
        first = (self.project / "CLAUDE.md").read_text(encoding="utf-8")
        code, out = self.install()
        self.assertEqual(code, 0, out)
        self.assertEqual((self.project / "CLAUDE.md").read_text(encoding="utf-8"), first)
        self.assertEqual(list((self.project / ".routing").rglob("*.bak")), [])

    def test_upgrade_from_2_5_5_models_json(self):
        for harness in ("agents", "claude"):
            with self.subTest(harness=harness):
                self.write(".routing/models.json", (FIXTURES / "models-1.1.0.json").read_text(encoding="utf-8"))
                code, out = self.install("--harness", harness)
                self.assertEqual(code, 0, out)
                claude = read_json(self.project / ".routing/models.json")["adapters"]["claude"]
                self.assertEqual(claude["efforts"], ["low", "medium", "high", "xhigh"])
                self.assertIn("verify against the installed adapter", claude["notes"])

    def test_rerun_repairs_an_upgrade_that_already_failed(self):
        models = read_json(ROOT / "models.json")
        models["adapters"]["claude"]["efforts"] = ["low", "medium", "high"]
        models["roles"]["planner"]["effort"] = "high"
        import json
        self.write(".routing/models.json", json.dumps(models))
        code, out = self.install("--harness", "agents")
        self.assertEqual(code, 0, out)

    def test_herdr_operations_doc_is_installed_and_named_in_the_block(self):
        self.assertEqual(self.install("--harness", "both")[0], 0)
        shipped = (ROOT / "examples/herdr/herdr_orchestrator.md").read_bytes()
        self.assertEqual((self.project / OPS).read_bytes(), shipped)
        for name in ("CLAUDE.md", "AGENTS.md"):
            self.assertIn(OPS, (self.project / name).read_text(encoding="utf-8"))

    def test_edited_operations_doc_is_backed_up(self):
        self.install("--harness", "agents")
        self.write(OPS, "my edit\n")
        self.assertEqual(self.install("--harness", "agents")[0], 0)
        self.assertEqual((self.project / (OPS + ".bak")).read_text(encoding="utf-8"), "my edit\n")

    def test_root_copy_of_operations_doc_is_never_touched(self):
        self.write("herdr_orchestrator.md", "내 규칙\n")
        code, out = self.install("--harness", "agents")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.project / "herdr_orchestrator.md").read_text(encoding="utf-8"), "내 규칙\n")
        self.assertIn("kept your herdr_orchestrator.md", out)

    def test_upgrade_announces_the_end_of_shadow_mode(self):
        self.write("AGENTS.md", "# mine\n\n<!-- jev-routing:start (managed) -->\n- **SHADOW MODE: ON.** Route and record only.\n<!-- jev-routing:end -->\n")
        code, out = self.install("--harness", "agents")
        self.assertEqual(code, 0, out)
        self.assertIn("shadow mode (route and record only) is replaced by route confirmation", out)
        self.assertNotIn("SHADOW MODE", (self.project / "AGENTS.md").read_text(encoding="utf-8"))


class HostBlock(unittest.TestCase):
    def test_block_sends_workers_past_it_first(self):
        lines = [x for x in (ROOT / "AGENTS_ROUTING.md").read_text(encoding="utf-8").splitlines() if x.startswith("- ")]
        self.assertIn("you are a worker, not the host", lines[0])
        self.assertIn("order_id", lines[0])
        self.assertIn("ignore the rest of this block", lines[0])

    def test_example_carries_the_shipped_block(self):
        self.assertIn((ROOT / "AGENTS_ROUTING.md").read_text(encoding="utf-8").strip(), (ROOT / "examples/herdr/AGENTS.md").read_text(encoding="utf-8"))

    def test_one_version_everywhere(self):
        cfg = read_json(ROOT / "jev_task_routing.json")
        self.assertEqual(cfg["templates"]["task_record"]["policy_version"], cfg["version"])
        for name in ("AGENTS_ROUTING.md", "ROUTING_POLICY.md"):
            head = "\n".join((ROOT / name).read_text(encoding="utf-8").splitlines()[:2])
            self.assertIn("v" + cfg["version"], head, name)
        self.assertIn(f"\n## v{cfg['version']} ", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
