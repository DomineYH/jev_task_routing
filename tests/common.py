"""Shared helpers. Everything runs in a temporary directory with its own HOME."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class TempProject(unittest.TestCase):
    """An empty git project plus a plain copy of this repository to install from."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.source, self.project, self.home = base / "source", base / "project", base / "home"
        shutil.copytree(ROOT, self.source, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        self.home.mkdir()
        self.project.mkdir()
        self.env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_PROJECT_DIR")}
        self.env["HOME"] = str(self.home)
        subprocess.run(["git", "init", "-q", "."], cwd=self.project, check=True)

    def write(self, rel, text):
        path = self.project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def install(self, *args):
        r = subprocess.run(["bash", str(self.source / "init_routing.sh"), "--source", str(self.source), "--no-auth-check", *args],
                           cwd=self.project, env=self.env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout + r.stderr

    def run_py(self, script, *args):
        r = subprocess.run([sys.executable, f".routing/{script}", *args], cwd=self.project, env=self.env, capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr
