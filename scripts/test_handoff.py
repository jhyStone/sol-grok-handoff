#!/usr/bin/env python3

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("handoff.py")


class HandoffCliTests(unittest.TestCase):
    def run_cli(self, *args: str, expect: int = 0) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            text=True,
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(expect, result.returncode, result.stdout + result.stderr)
        return result

    def test_init_show_validate_and_transition(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            self.run_cli(
                "init",
                "--repo",
                str(repo),
                "--package",
                "P1-W1",
                "--openspec",
                "openspec/changes/example/tasks.md",
                "--objective",
                "Implement one bounded task",
            )
            state = json.loads(self.run_cli("show", "--repo", str(repo), "--actor", "GROK").stdout)
            self.assertEqual("GROK", state["actor"])
            self.assertEqual("P1-W1", state["package"])
            self.assertIn(".agent-handoffs/", (repo / ".gitignore").read_text(encoding="utf-8"))
            self.run_cli("validate", "--repo", str(repo))
            self.run_cli(
                "set-next",
                "--repo",
                str(repo),
                "--actor",
                "SOL",
                "--package",
                "P1-W1",
                "--action",
                "REVIEW_ATTEMPT_1",
                "--updated-by",
                "GROK",
            )
            state = json.loads(self.run_cli("show", "--repo", str(repo), "--actor", "SOL").stdout)
            self.assertEqual("SOL", state["actor"])
            self.assertEqual("REVIEW_ATTEMPT_1", state["action"])

    def test_actor_mismatch_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            self.run_cli(
                "init",
                "--repo",
                str(repo),
                "--package",
                "P2-W2",
                "--openspec",
                "openspec/changes/example/tasks.md",
                "--objective",
                "Implement another bounded task",
            )
            result = self.run_cli("show", "--repo", str(repo), "--actor", "SOL", expect=2)
            self.assertIn("ACTOR_MISMATCH", result.stderr)

    def test_repository_root_discovers_single_nested_project(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            project = repo / "subproject"
            self.run_cli(
                "init",
                "--repo",
                str(project),
                "--package",
                "P4-W4",
                "--openspec",
                "openspec/changes/example/tasks.md",
                "--objective",
                "Implement nested project work",
            )
            state = json.loads(self.run_cli("show", "--repo", str(repo), "--actor", "GROK").stdout)
            self.assertEqual("P4-W4", state["package"])
            self.assertIn("subproject", state["package_dir"])

    def test_validation_rejects_secret_like_handoff(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            self.run_cli(
                "init",
                "--repo",
                str(repo),
                "--package",
                "P3-W3",
                "--openspec",
                "openspec/changes/example/tasks.md",
                "--objective",
                "Implement a third bounded task",
            )
            handoff = repo / ".agent-handoffs/P3-W3/GROK-HANDOFF.md"
            handoff.write_text(handoff.read_text(encoding="utf-8") + "\nPassword=plain-secret\n", encoding="utf-8")
            result = self.run_cli("validate", "--repo", str(repo), expect=1)
            self.assertIn("secret-like content", result.stdout)


if __name__ == "__main__":
    unittest.main()
