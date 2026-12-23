"""The pre-push hook refuses a push from an agent session and lets the owner's push through (docs/workflow.md section 6).

Pushes only into a bare repository created in a temporary folder; nothing leaves this machine.
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HOOKS = ROOT / ".githooks"
AGENT_VARS = ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")


def _git(cwd: Path, env: dict[str, str], *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-c", f"core.hooksPath={HOOKS.as_posix()}", *args], cwd=cwd, env=env,
                          capture_output=True, text=True, check=False)


class PrePushHookTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.bare, self.work = base / "origin.git", base / "work"
        self.owner_env = {k: v for k, v in os.environ.items() if k not in AGENT_VARS}
        subprocess.run(["git", "init", "--bare", "-q", str(self.bare)], check=True)
        subprocess.run(["git", "init", "-q", str(self.work)], check=True)
        (self.work / "a.txt").write_text("a\n")
        for cmd in (["add", "a.txt"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"],
                    ["remote", "add", "origin", str(self.bare)]):
            self.assertEqual(_git(self.work, self.owner_env, *cmd).returncode, 0)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _push(self, env: dict[str, str], *extra: str) -> subprocess.CompletedProcess[str]:
        return _git(self.work, env, *extra, "push", "origin", "HEAD:refs/heads/t")

    def test_an_agent_session_cannot_push(self) -> None:
        for var in AGENT_VARS:
            result = self._push({**self.owner_env, var: "1"})
            self.assertNotEqual(result.returncode, 0, var)
            self.assertIn("push refused", result.stderr)

    def test_the_spelling_of_the_command_does_not_matter(self) -> None:
        result = self._push({**self.owner_env, "CLAUDECODE": "1"}, "-C", str(self.work))
        self.assertNotEqual(result.returncode, 0)

    def test_the_hook_is_executable_in_git(self) -> None:
        """Linux git silently skips a hook without the execute bit, so every agent push would pass (CI found it, 2026-12-21).
        Windows ignores the bit, so read the mode git stores: 100755."""
        listed = subprocess.run(["git", "ls-files", "-s", ".githooks/pre-push"], cwd=ROOT, capture_output=True,
                                text=True, check=True).stdout
        self.assertTrue(listed.startswith("100755"), f"mode of .githooks/pre-push is not 100755: {listed.strip()}")

    def test_the_owner_can_push(self) -> None:
        result = self._push(self.owner_env)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
