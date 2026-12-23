"""Tests of the guard decisions (guard_rules.check). Run: python scripts/check.py"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guard_rules import check  # noqa: E402


def kind(tool: str, **tool_input) -> str | None:
    decision = check(tool, tool_input)
    return decision.kind if decision else None


class SecretFiles(unittest.TestCase):
    def test_env_files_are_denied_for_file_tools(self):
        for path in (".env", "server/.env", "C:\\repo\\.env.local", ".env.production", "secrets/db.txt",
                     "deploy/tls.key", "certs/site.pem", "~/.ssh/id_ed25519"):
            with self.subTest(path=path):
                self.assertEqual(kind("Read", file_path=path), "deny")
                self.assertEqual(kind("Write", file_path=path), "deny")

    def test_env_example_and_normal_files_are_allowed(self):
        for path in (".env.example", "server/.env.example", "docs/security.md", "server/app/keys.py",
                     "environment.md"):
            with self.subTest(path=path):
                self.assertIsNone(kind("Read", file_path=path))

    def test_grep_on_secret_path_is_denied(self):
        self.assertEqual(kind("Grep", pattern="PASSWORD", path=".env"), "deny")

    def test_shell_reading_a_secret_is_denied(self):
        for cmd in ("cat .env", "type server\\.env.local", "Get-Content .env", "cp .env /tmp/x",
                    "grep TOKEN secrets/prod.txt", 'cat ".env"', "openssl x509 -in site.pem"):
            with self.subTest(cmd=cmd):
                self.assertEqual(kind("Bash", command=cmd), "deny")

    def test_shell_mentioning_env_in_prose_is_allowed(self):
        for cmd in ('git commit -m "ignore .env files"', "cat .env.example", "ls docs/", "python -m venv .venv"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(kind("Bash", command=cmd))

    def test_heredoc_body_written_to_a_file_is_not_a_secret_access(self):
        # Code written through a heredoc mentions `e.key`, "secrets/" in prose and so on: that is content.
        cmd = "cat > page.tsx <<'EOF'\nonKeyDown={(e) => e.key === \"Enter\"}\nkeep secrets/ out\nEOF\necho ok"
        self.assertIsNone(kind("Bash", command=cmd))

    def test_heredoc_written_after_other_commands_is_content(self):
        cmd = "cd web && cat > src/a.tsx <<'EOF'\nconst k = e.key; // secrets/ stay out\nEOF\nnpx tsc"
        self.assertIsNone(kind("Bash", command=cmd))

    def test_heredoc_fed_to_a_shell_or_interpreter_is_still_checked(self):
        # Review finding: the body is commands here, not content.
        for cmd in ("bash <<EOF\ncat .env\nEOF", "python - <<EOF\nprint(open('.env').read())\nEOF",
                    "cat <<EOF | bash\ncat .env\nEOF", "sh <<'X'\ncat secrets/db.txt\nX"):
            with self.subTest(cmd=cmd):
                self.assertEqual(kind("Bash", command=cmd), "deny")
        self.assertEqual(kind("Bash", command="bash <<EOF\ngit push origin main\nEOF"), "deny")

    def test_double_angle_that_is_not_a_heredoc_strips_nothing(self):
        for cmd in ("cat <<< x\ncat .env", "echo $((1<<2))\ncat .env", 'echo "a<<b"\ncat secrets/db.txt',
                    "cat > f <<EOF\nno closing line\ncat .env"):
            with self.subTest(cmd=cmd):
                self.assertEqual(kind("Bash", command=cmd), "deny")
        self.assertEqual(kind("Bash", command="echo $((1<<2))\ngit push"), "deny")

    def test_heredoc_into_or_after_a_secret_is_still_denied(self):
        for cmd in ("cat > .env <<'EOF'\nA=1\nEOF", "cat <<EOF > x.txt\nhello\nEOF\ncat .env"):
            with self.subTest(cmd=cmd):
                self.assertEqual(kind("Bash", command=cmd), "deny")


class GitRules(unittest.TestCase):
    def test_every_form_of_push_is_denied(self):
        for cmd in ("git push", "git push origin main", "git -C . push", "git -c a.b=c push --force",
                    "cd x && git push", "/usr/bin/git push", "git.exe push", "FOO=1 git push"):
            with self.subTest(cmd=cmd):
                self.assertEqual(kind("Bash", command=cmd), "deny")
        self.assertEqual(kind("PowerShell", command="git push; echo done"), "deny")

    def test_push_in_a_commit_message_is_allowed(self):
        self.assertIsNone(kind("Bash", command='git commit -m "feat: push notifications"'))

    def test_history_rewrites_ask(self):
        for cmd in ("git reset --hard HEAD~1", "git rebase main", "git commit --amend", "git clean -fd"):
            with self.subTest(cmd=cmd):
                self.assertEqual(kind("Bash", command=cmd), "ask")

    def test_normal_git_is_allowed(self):
        for cmd in ("git status", "git add docs/STATE.md", "git commit -m x", "git log --oneline -5",
                    "git diff --staged", "git checkout -b plan/001-mvp", "git reset HEAD file"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(kind("Bash", command=cmd))


class ProductionAndData(unittest.TestCase):
    def test_remote_access_asks(self):
        for cmd in ("ssh deploy@203.0.113.5", "scp a.tar host:/tmp", "rsync -a dist/ host:/srv",
                    "docker -H ssh://host ps", "docker context use vps", "DOCKER_HOST=ssh://h docker ps",
                    "DOCKER_HOST=ssh://h docker compose -f compose.yaml -f deploy/compose.prod.yaml up -d",
                    "docker --context vps compose -f deploy/compose.prod.yaml up -d",
                    # the context or host may come from the environment or a prefix
                    "DOCKER_CONTEXT=vps docker compose -f compose.yaml -f deploy/compose.prod.yaml down -v",
                    "export DOCKER_CONTEXT=vps; docker compose down -v", "export DOCKER_HOST=ssh://h",
                    '$env:DOCKER_HOST = "ssh://h"', "sudo docker --context vps ps", "env docker -H ssh://h ps",
                    "sudo ssh root@203.0.113.5", "docker --config /tmp/remote ps", "docker context create vps",
                    "docker -c vps ps", "docker --context=vps ps"):
            with self.subTest(cmd=cmd):
                self.assertEqual(kind("Bash", command=cmd), "ask")

    def test_reading_docker_contexts_is_local(self):
        # Owner, 2026-12-18: everything local runs without a prompt; only writes to other systems ask.
        for cmd in ("docker context ls", "docker context ls --format '{{.Name}}'", "docker context show",
                    "docker context inspect default"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(kind("Bash", command=cmd))

    def test_local_data_commands_are_allowed_while_developing(self):
        # Owner, 2026-12-17: local dev and test data is disposable; asking for each command blocks the work.
        for cmd in ("docker compose down -v", "docker volume rm app_pg", "docker system prune -a",
                    "rm -rf data/", "Remove-Item -Recurse data", 'psql -c "DROP TABLE entries"',
                    "psql -c 'truncate artifacts'", 'docker exec db psql -c "DROP DATABASE app_e2e"'):
            with self.subTest(cmd=cmd):
                self.assertIsNone(kind("Bash", command=cmd))

    def test_production_compose_file_on_this_machine_is_allowed(self):
        # Owner, 2026-12-18: "đang develop ngay ở local mà cần gì? auto approve hết đi". The production compose
        # file run here is a local stack (prod-like test, CI replay); production is reached only through the
        # remote rules above (ssh, scp, rsync, -H, context, DOCKER_HOST).
        for cmd in ("docker compose -f compose.yaml -f deploy/compose.prod.yaml config -q",
                    "COMPOSE_PROJECT_NAME=app-smoke docker compose -f deploy/compose.prod.yaml up -d --build --wait",
                    "docker compose -f deploy/compose.prod.yaml down -v"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(kind("Bash", command=cmd))

    def test_local_docker_work_is_allowed(self):
        for cmd in ("docker compose up -d", "docker compose down", "docker compose logs server",
                    "docker ps", "rm -rf web/dist"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(kind("Bash", command=cmd))


class ProjectCommands(unittest.TestCase):
    def test_what_the_project_names_asks_and_a_deny_stays_a_deny(self):
        asks = (r"\bkubectl\s+delete\b", r"\bdrop\s+table\b")
        for cmd in ("kubectl delete pod x", 'psql -h db.prod -c "DROP TABLE a"'):
            self.assertIsNone(check("Bash", {"command": cmd}))
            self.assertEqual(check("Bash", {"command": cmd}, asks).kind, "ask", cmd)
        self.assertIsNone(check("Bash", {"command": "kubectl get pods"}, asks))
        self.assertEqual(check("Bash", {"command": "kubectl delete pod x && git push"}, asks).kind, "deny")


class OtherTools(unittest.TestCase):
    def test_unknown_tools_pass(self):
        self.assertIsNone(kind("WebSearch", query="x"))
        self.assertIsNone(kind("Edit", file_path="docs/STATE.md"))


class ExternalTools(unittest.TestCase):
    """Owner, 2026-12-18: "chỉ block và cần approve đối với các tác vụ GHI/SỬA/XÓA các external, ví dụ thông qua jira,
    gitlab và các MCP; còn local, approve tất"."""

    def test_mcp_writes_ask(self):
        for tool in ("mcp__atlassian__createJiraIssue", "mcp__atlassian__editJiraIssue",
                     "mcp__atlassian__transitionJiraIssue", "mcp__atlassian__addCommentToJiraIssue",
                     "mcp__gitlab__create_merge_request", "mcp__gitlab__delete_branch", "mcp__gitlab__push_files",
                     "mcp__gitlab__merge_merge_request", "mcp__files__push_file", "mcp__files__submit_run",
                     "mcp__claude-artifacts__publish_version", "mcp__claude-artifacts__delete_artifact",
                     "mcp__slack__send_message", "mcp__github__update_issue", "mcp__x__remove-label"):
            with self.subTest(tool=tool):
                self.assertEqual(kind(tool), "ask")

    def test_mcp_reads_pass(self):
        for tool in ("mcp__atlassian__getJiraIssue", "mcp__atlassian__searchJiraIssuesUsingJql",
                     "mcp__gitlab__get_merge_request", "mcp__gitlab__list_pipelines", "mcp__files__read_file",
                     "mcp__files__search", "mcp__claude-artifacts__read_artifact", "mcp__context7__query-docs",
                     "mcp__plugin_claude-platform_docs__get_doc"):
            with self.subTest(tool=tool):
                self.assertIsNone(kind(tool))


if __name__ == "__main__":
    unittest.main()
