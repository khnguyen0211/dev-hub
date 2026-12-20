"""The Resend adapter against an in-process stand-in: the request it makes and every way an answer can go wrong."""

import pytest

from app.infra.mail_resend import ResendSender
from app.shared.ports import MailMessage, MailSendError
from tests.integration.mail_support import KEY, ResendStub

MESSAGE = MailMessage(
    to="chi@example.com", subject="Hello", text="plain", html="<p>html</p>", reply_to="an@example.com"
)


def sender(stub: ResendStub, **values: str) -> ResendSender:
    args = {
        "api_key": KEY,
        "api_url": stub.url,
        "from_address": "dev-hub <invite@example.com>",
        "user_agent": "devhub-server/0.3.0",
    }
    return ResendSender(**{**args, **values})


def test_a_mail_is_one_post_with_the_headers_and_body_resend_needs(resend_stub: ResendStub) -> None:
    assert sender(resend_stub).send_message(MESSAGE, 5.0) == "stub-1"
    call = resend_stub.calls[0]
    assert call.path == "/emails"
    assert call.headers["authorization"] == f"Bearer {KEY}"
    assert call.headers["user-agent"] == "devhub-server/0.3.0"
    assert call.headers["content-type"] == "application/json"
    assert call.body == {
        "from": "dev-hub <invite@example.com>",
        "to": ["chi@example.com"],
        "subject": "Hello",
        "text": "plain",
        "html": "<p>html</p>",
        "reply_to": ["an@example.com"],
    }


def test_html_and_reply_to_are_left_out_when_absent(resend_stub: ResendStub) -> None:
    sender(resend_stub).send_message(MailMessage(to="chi@example.com", subject="s", text="t"), 5.0)
    assert set(resend_stub.calls[0].body) == {"from", "to", "subject", "text"}


@pytest.mark.parametrize(
    ("status", "name"),
    [
        (401, "missing_api_key"),
        (403, "validation_error"),
        (422, "invalid_parameter"),
        (429, "rate_limit_exceeded"),
        (500, "application_error"),
    ],
)
def test_an_error_answer_becomes_status_and_name_only(resend_stub: ResendStub, status: int, name: str) -> None:
    resend_stub.status, resend_stub.name = status, name
    with pytest.raises(MailSendError) as caught:
        sender(resend_stub).send_message(MESSAGE, 5.0)
    assert (caught.value.status, caught.value.name) == (status, name)
    assert "text we never show" not in str(caught.value)


def test_an_error_page_without_json_is_a_plain_http_error(resend_stub: ResendStub) -> None:
    resend_stub.status, resend_stub.raw = 502, b"<html>Bad gateway</html>"
    with pytest.raises(MailSendError) as caught:
        sender(resend_stub).send_message(MESSAGE, 5.0)
    assert (caught.value.status, caught.value.name) == (502, "http_error")


def test_an_odd_error_name_is_not_kept(resend_stub: ResendStub) -> None:
    resend_stub.status, resend_stub.name = 400, "Contains An@Address.com and spaces"
    with pytest.raises(MailSendError) as caught:
        sender(resend_stub).send_message(MESSAGE, 5.0)
    assert caught.value.name == "http_error"


def test_a_success_with_an_unreadable_body_still_counts_as_sent(resend_stub: ResendStub) -> None:
    resend_stub.raw = b"not json"
    assert sender(resend_stub).send_message(MESSAGE, 5.0) == ""


def test_a_redirect_is_a_failure_not_a_silent_get(resend_stub: ResendStub) -> None:
    resend_stub.location = resend_stub.url + "/elsewhere"
    with pytest.raises(MailSendError) as caught:
        sender(resend_stub).send_message(MESSAGE, 5.0)
    assert caught.value.status == 302
    assert len(resend_stub.calls) == 1


def test_a_slow_answer_times_out(resend_stub: ResendStub) -> None:
    resend_stub.delay = 1.5
    with pytest.raises(MailSendError) as caught:
        sender(resend_stub).send_message(MESSAGE, 0.3)
    assert (caught.value.status, caught.value.name) == (None, "timeout")


def test_a_closed_port_is_a_network_failure(resend_stub: ResendStub) -> None:
    target = sender(resend_stub)
    resend_stub.stop()
    with pytest.raises(MailSendError) as caught:
        target.send_message(MESSAGE, 6.0)  # Windows reports a refused connection after about 2 s
    assert (caught.value.status, caught.value.name) == (None, "network")


@pytest.mark.parametrize(
    ("values", "setting"),
    [
        ({"api_key": "nope"}, "resend_api_key"),
        ({"api_key": "re_short"}, "resend_api_key"),
        ({"api_url": "http://api.resend.com"}, "resend_api_url"),
        ({"from_address": ""}, "mail_from"),
        ({"from_address": "dev-hub <not-an-address>"}, "mail_from"),
        ({"from_address": "a@example.com\nBcc: x@y.zz"}, "mail_from"),
    ],
)
def test_a_wrong_setting_names_itself(resend_stub: ResendStub, values: dict[str, str], setting: str) -> None:
    with pytest.raises(ValueError, match=setting):
        sender(resend_stub, **values)
