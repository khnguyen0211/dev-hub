"""The invitation e-mail: both languages, the link where a reader needs it, escaping, cleaning and cutting."""

from datetime import UTC, datetime

from app.modules.invitations.mail_content import build_invitation_mail, clean
from app.shared.ports import MailMessage

LINK = "https://hub.example.com/join/dhi_exampleexampleexampleexample"
EXPIRES = datetime(2026, 12, 27, 23, 30, tzinfo=UTC)


def build(**values: str) -> MailMessage:
    args = {
        "to": "chi@example.com",
        "inviter_name": "An Tran",
        "inviter_email": "an@example.com",
        "project": "sample-project",
        "role": "member",
        "link": LINK,
    }
    return build_invitation_mail(**{**args, **values}, expires_at=EXPIRES)  # type: ignore[arg-type]


def test_both_languages_and_both_parts_are_there() -> None:
    mail = build()
    assert mail.to == "chi@example.com" and mail.reply_to == "an@example.com"
    assert mail.subject == "An Tran invited you to sample-project on dev-hub · An Tran mời bạn vào sample-project"
    assert "invited you to sample-project" in mail.text and "mời bạn vào sample-project" in mail.text
    assert mail.html is not None
    assert "Join sample-project" in mail.html and "Tham gia sample-project" in mail.html


def test_the_link_stands_alone_in_the_text_and_is_a_button_and_visible_text_in_the_html() -> None:
    mail = build()
    assert mail.text.count(LINK) == 2 and f"\n{LINK}\n" in mail.text  # once per language, alone on its line
    assert mail.html is not None
    assert mail.html.count(f'href="{LINK}"') == 4  # button and visible link, in each language


def test_the_expiry_is_the_utc_date_in_each_language() -> None:
    mail = build()
    assert "Dec 27, 2026 (7 days)" in mail.text and "hết hạn ngày 27/12/2026" in mail.text


def test_values_are_escaped_in_the_html_and_cleaned_everywhere() -> None:
    mail = build(inviter_name="<script>alert(1)</script>\r\nBcc: x@y.zz", project="a&b <i>x</i>")
    assert mail.html is not None
    assert "<script>" not in mail.html and "<i>x</i>" not in mail.html
    assert "&lt;script&gt;" in mail.html and "a&amp;b" in mail.html
    assert "\n" not in mail.subject and "\r" not in mail.subject


def test_a_long_project_name_is_cut_to_60_characters() -> None:
    mail = build(project="p" * 200)
    assert "p" * 59 + "…" in mail.subject
    assert "p" * 61 not in mail.subject


def test_clean_removes_controls_and_collapses_spaces() -> None:
    assert clean("  a\tb\u200bc \x00 d ", 80) == "a b c d"
    assert clean("abcdef", 4) == "abc…"


def test_an_owner_is_told_what_an_owner_may_do() -> None:
    assert "invite users" in build(role="owner").text
