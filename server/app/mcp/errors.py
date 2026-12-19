"""The text of an MCP tool error (ADR 0014, plan 005 D4.3): `code: cause`, then `Fix: fix`, then one line per problem.

Agents read this text to retry in one step, so it always carries the fix and at most 20 problem lines (then a
count), never a stack trace.
"""

from pydantic import ValidationError

from app.shared.errors import AppError, retry_fix
from app.shared.problems import Problem, validation_problems

MAX_PROBLEM_LINES = 20


def tool_error_text(code: str, cause: str, fix: str, problems: tuple[Problem, ...] | list[Problem] = ()) -> str:
    lines = [f"{code}: {cause}", f"Fix: {fix}"]
    lines += [p.line() for p in problems[:MAX_PROBLEM_LINES]]
    if len(problems) > MAX_PROBLEM_LINES:
        lines.append(f"… and {len(problems) - MAX_PROBLEM_LINES} more")
    return "\n".join(lines)


def format_tool_error(exc: Exception) -> str:
    """The text for any exception a tool lets out: an application error, invalid arguments, or a server fault."""
    if isinstance(exc, AppError):
        return tool_error_text(exc.code, exc.cause, exc.fix, exc.problems)
    if isinstance(exc, ValidationError):  # a model built inside a tool from its arguments (e.g. RunMeta)
        problems = validation_problems(list(exc.errors()))  # type: ignore[arg-type]
        return tool_error_text(
            "invalid_input",
            f"{len(problems)} argument(s) are not valid.",
            "Correct each argument as listed, following the tool's input schema, and call again.",
            problems,
        )
    return tool_error_text(
        "internal", "The server failed while handling this call; nothing is known to be changed.", retry_fix()
    )
