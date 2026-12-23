"""`devhub` command line: argument parsing and dispatch. Exit codes: 0 ok, 1 refused or failed, 2 usage."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from devhub_cli import __version__, auth
from devhub_cli import commands_builds_runs as br
from devhub_cli import commands_files as cf
from devhub_cli.build_exists import BuildExists
from devhub_cli.command_pull import cmd_pull
from devhub_cli.config import CliError
from devhub_cli.http import ApiError, Client
from devhub_cli.output import Out
from devhub_cli.record_files import RecordFilesRefused
from devhub_cli.tool_files import NotOneName


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="devhub", description="Move project files, builds and runs to dev-hub.")
    parser.add_argument("--version", action="version", version=f"devhub {__version__}")
    parser.add_argument("--json", action="store_true", help="print one JSON document on stdout")
    sub = parser.add_subparsers(dest="command", required=True, metavar="command")

    p = sub.add_parser("login", help="sign in through the browser and name this device")
    p.add_argument("url", help="the dev-hub address, e.g. https://hub.example.com")
    p.add_argument("--device", help="name suggested for this device (default: this computer's name)")
    p.add_argument("--no-browser", action="store_true", help="print the address to open instead of opening it")

    sub.add_parser("logout", help="sign this computer out and forget its sign-in")
    sub.add_parser("whoami", help="the signed-in user, the device and the server")

    p = sub.add_parser("bind", help="bind this folder to a project (writes .dev-hub.json)")
    p.add_argument("project")
    p.add_argument("--folder", default=".", help="folder to bind (default: current)")

    sub.add_parser("status", help="server, identity, bound project and local changes")

    p = sub.add_parser("init", help="create a project from a local folder: structure + first push (dry run first)")
    p.add_argument("project")
    p.add_argument("--from", dest="source", default=".", help="local folder (default: current)")
    p.add_argument("--description", default="")
    p.add_argument("--yes", action="store_true", help="apply; without it only the plan is shown")

    p = sub.add_parser("push", help="push changed files of the bound folder as one revision")
    p.add_argument("paths", nargs="*", help="folders or files to push (default: everything)")
    p.add_argument("-m", "--message", default="")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--restore", action="store_true", help="also send files that were deleted or moved on the server")

    p = sub.add_parser("pull", help="download project files (newest, or as of a revision or build)")
    p.add_argument("folder", nargs="?", help="only this folder")
    at = p.add_mutually_exclusive_group()
    at.add_argument("--revision", type=int)
    at.add_argument("--build", help="files as they were when this build was published")
    p.add_argument("--force", action="store_true", help="overwrite files changed locally")
    p.add_argument("--prune", action="store_true",
                   help="remove unchanged local files that were deleted or moved on the server")
    _allow_tool_file(p)

    p = sub.add_parser("mkdir", help="create a folder in the project structure")
    p.add_argument("path")
    p.add_argument("--description", default="")
    p.add_argument("--types", default="", help="allowed extensions, comma separated, e.g. .md,.txt")

    p = sub.add_parser("publish-build", help="upload a build (installer, binaries) linked to the newest revision")
    p.add_argument("version")
    p.add_argument("files", nargs="+", help="files of the build (zip a folder first)")
    p.add_argument("--commit", help="git commit the build was made from")
    p.add_argument("--notes", default="")
    p.add_argument("--revision", type=int, help="project revision (default: newest)")
    p.add_argument("--project", help="project (default: the bound one)")
    _allow_secret_name(p)

    p = sub.add_parser("pull-build", help="download a build (default: newest) and verify SHA-256")
    p.add_argument("version", nargs="?")
    p.add_argument("--dest", default="devhub-builds")
    p.add_argument("--project")
    _allow_tool_file(p)

    p = sub.add_parser("push-run", help="upload a test run's logs, linked to a build")
    p.add_argument("name")
    p.add_argument("files", nargs="+", help="log files (zip a folder first)")
    p.add_argument("--build")
    p.add_argument("--status", choices=["pass", "fail", "unknown"], default="unknown")
    p.add_argument("--summary", default="")
    p.add_argument("--env", action="append", default=[], metavar="KEY=VALUE")
    p.add_argument("--project")
    _allow_secret_name(p)

    p = sub.add_parser("pull-run", help="download a run's files (default: newest run)")
    p.add_argument("number", nargs="?", type=int)
    p.add_argument("--dest", default="devhub-runs")
    p.add_argument("--project")
    _allow_tool_file(p)
    return parser


def _allow_secret_name(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--allow-secret-name", action="append", default=[], metavar="NAME",
                        help="send this file although its name looks like a file with secrets (repeatable)")


def _allow_tool_file(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--allow-tool-file", action="append", default=[], metavar="NAME",
                        help="also write this file or folder although an agent, an editor or the shell obeys it by itself, "
                             "such as CLAUDE.md or .vscode (repeatable)")


def dispatch(args: argparse.Namespace, out: Out, cwd: Path) -> int:
    if args.command == "login":
        return auth.cmd_login(out, args.url, args.device, args.no_browser)
    if args.command == "logout":
        return auth.cmd_logout(out)
    client = Client(auth.open_session())
    match args.command:
        case "whoami":
            return auth.cmd_whoami(client, out)
        case "bind":
            return cf.cmd_bind(client, out, args.project, args.folder)
        case "status":
            return cf.cmd_status(client, out, cwd)
        case "init":
            return cf.cmd_init(client, out, args.project, args.source, args.description, args.yes)
        case "push":
            return cf.cmd_push(client, out, cwd, args.paths, args.message, args.dry_run, args.restore)
        case "pull":
            return cmd_pull(client, out, cwd, args.folder, args.revision, args.build, args.force, args.prune,
                            args.allow_tool_file)
        case "mkdir":
            return cf.cmd_mkdir(client, out, cwd, args.path, args.description, args.types)
        case "publish-build":
            return br.cmd_publish_build(client, out, cwd, args.project, args.version, args.files, args.commit,
                                        args.notes, args.revision, args.allow_secret_name)
        case "pull-build":
            return br.cmd_pull_build(client, out, cwd, args.project, args.version, args.dest, args.allow_tool_file)
        case "push-run":
            return br.cmd_push_run(client, out, cwd, args.project, args.name, args.build, args.status, args.summary,
                                   args.env, args.files, args.allow_secret_name)
        case "pull-run":
            return br.cmd_pull_run(client, out, cwd, args.project, args.number, args.dest, args.allow_tool_file)
    raise CliError(f"unknown command {args.command}", 2)


def _utf8_streams() -> None:
    """Print UTF-8 whatever the code page: on Windows a pipe (how an agent reads `--json`) defaults to the ANSI code
    page, which cannot hold `→` or most non-Latin text, and the print raised instead of showing the refusal.
    stderr never raises on a character it cannot write."""
    for stream, errors in ((sys.stdout, "strict"), (sys.stderr, "backslashreplace")):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors=errors)


def main(argv: list[str] | None = None) -> int:
    _utf8_streams()
    args = build_parser().parse_args(argv)
    out = Out(args.json)
    try:
        return dispatch(args, out, Path.cwd())
    except (ApiError, RecordFilesRefused, BuildExists, NotOneName) as exc:
        out.error("\n".join(exc.lines()), exc.data())
        return exc.code
    except CliError as exc:
        out.error(str(exc))
        return exc.code
    except OSError as exc:  # local disk: folder missing, no space, no permission
        out.error(f"Local file error: {exc}")
        return 1
    except KeyboardInterrupt:
        out.error("interrupted")
        return 130


if __name__ == "__main__":
    sys.exit(main())
