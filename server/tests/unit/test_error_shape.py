"""The error model: AppError carries a cause, a fix and problems; REST dict and MCP text show all three (D2.2, D4)."""

import pytest
from pydantic import BaseModel, ValidationError

from app.mcp.errors import MAX_PROBLEM_LINES, format_tool_error, tool_error_text
from app.modules.files.problems import FILES
from app.shared.errors import Conflict, Forbidden, InvalidInput, PushRefused, retry_fix
from app.shared.problems import COMMON, Problem, validation_problems


def test_to_dict_has_cause_fix_and_legacy_message() -> None:
    error = Conflict("Folder Logs/ exists already.", fix="Use it as it is.", details={"reason": "x"})
    assert error.to_dict() == {
        "code": "conflict",
        "message": "Folder Logs/ exists already. Use it as it is.",
        "cause": "Folder Logs/ exists already.",
        "fix": "Use it as it is.",
        "details": {"reason": "x"},
    }
    assert error.status == 409 and str(error) == error.message


def test_of_takes_cause_and_fix_from_the_problem() -> None:
    problem = FILES.problem("sha_mismatch", "a/b.md", path="a/b.md")
    error = PushRefused.of(problem)
    assert (error.cause, error.fix) == (problem.cause, problem.fix)
    assert error.to_dict()["details"] == {"problems": [problem.to_dict()]}


def test_details_are_copied_not_shared() -> None:
    details = {"reason": "web_session_required"}
    error = Forbidden("c.", fix="f.", details=details)
    error.to_dict()["details"]["extra"] = 1
    assert error.details == {"reason": "web_session_required"} and details == {"reason": "web_session_required"}


def test_fix_is_required() -> None:
    with pytest.raises(TypeError):
        InvalidInput("cause only.")  # type: ignore[call-arg]


def test_tool_text_has_code_cause_fix_and_problem_lines() -> None:
    problems = [
        COMMON.problem("listed_twice", "a.md", name="a.md", call="push", item="path"),
        Problem("x_y", "", "Cause.", "Do it."),
    ]
    text = format_tool_error(PushRefused("Refused.", fix="Fix each.", problems=problems))
    assert text.splitlines() == [
        "push_refused: Refused.",
        "Fix: Fix each.",
        "- a.md [listed_twice]: a.md is listed twice in the same push. Fix: List each path once.",
        "- [x_y]: Cause. Fix: Do it.",
    ]


def test_tool_text_caps_problem_lines() -> None:
    problems = [Problem("c", f"p{i}", "Cause.", "Fix.") for i in range(MAX_PROBLEM_LINES + 5)]
    lines = tool_error_text("push_refused", "Refused.", "Fix.", problems).splitlines()
    assert len(lines) == 2 + MAX_PROBLEM_LINES + 1 and lines[-1] == "… and 5 more"


def test_tool_text_of_an_unexpected_error_has_no_internals() -> None:
    text = format_tool_error(RuntimeError("secret path /srv/x"))
    assert text.startswith("internal: The server failed") and "secret" not in text and "Fix: Retry once" in text


class _Meta(BaseModel):
    name: str
    count: int


def test_validation_errors_become_problems_with_where() -> None:
    with pytest.raises(ValidationError) as caught:
        _Meta.model_validate({"count": "many"})
    problems = validation_problems(list(caught.value.errors()))  # type: ignore[arg-type]
    assert [p.subject for p in problems] == ["name", "count"]
    item = problems[0].to_dict()
    assert item["where"] == item["path"] == "name" and item["code"] == "invalid_field" and item["fix"]
    text = format_tool_error(caught.value)
    assert text.startswith("invalid_input: 2 argument(s) are not valid.") and "- count [invalid_field]:" in text


def test_validation_problems_are_capped_at_twenty() -> None:
    errors = [{"loc": ("files", i, "path"), "msg": "bad"} for i in range(30)]
    problems = validation_problems(errors)  # type: ignore[arg-type]
    assert len(problems) == 20 and problems[3].subject == "files.3.path" and problems[3].cause == "bad."


def test_retry_fix_names_the_request_id_when_known() -> None:
    assert "request id abc" in retry_fix("abc") and "tell the admin" in retry_fix()
