"""The brand of the invitation e-mail: the name DevHub and the Baton mark drawn without an image (ADR 0024)."""

from datetime import UTC, datetime

from app.modules.invitations.mail_brand import MARK_PIXELS, mail_lockup
from app.modules.invitations.mail_content import build_invitation_mail

MAIL = build_invitation_mail(
    to="chi@example.com",
    inviter_name="An Tran",
    inviter_email="an@example.com",
    project="sample-project",
    role="member",
    link="https://hub.example.com/join/dhi_exampleexampleexampleexample",
    expires_at=datetime(2026, 12, 27, tzinfo=UTC),
)


def test_the_mail_names_the_product_devhub_and_never_the_old_way() -> None:
    assert MAIL.html is not None
    for part in (MAIL.subject, MAIL.text, MAIL.html):
        assert "dev-hub" not in part
    assert "on DevHub." in MAIL.text and "trên DevHub." in MAIL.text and "Sent by DevHub for An Tran" in MAIL.text
    assert "Sent by DevHub for An Tran" in MAIL.html
    assert ">Dev</span>" in MAIL.html and ">Hub</span>" in MAIL.html


def test_the_mark_is_table_cells_and_no_image_is_loaded() -> None:
    assert MAIL.html is not None
    assert "<img" not in MAIL.html and "url(" not in MAIL.html
    for colour in ("#0A7C83", "#C24A17", "#16171A"):  # the dev leg, the test leg, the baton
        assert f'bgcolor="{colour}"' in MAIL.html


def test_the_mark_follows_a_dark_mail_client() -> None:
    assert MAIL.html is not None
    for rule in (".cdev{background:#45C7C3!important}", ".ctest{background:#FF8048!important}"):
        assert rule in MAIL.html
    assert ".cink{background:#ECEAE3!important}" in MAIL.html


def test_outlook_on_windows_gets_the_name_without_the_mark() -> None:
    lockup = mail_lockup()
    before, _, rest = lockup.partition("<!--[if !mso]><!-->")
    hidden, _, after = rest.partition("<!--<![endif]-->")
    assert "bgcolor" in hidden and "bgcolor" not in before + after
    assert ">Dev</span>" in after


def test_every_row_of_the_mark_has_the_same_width() -> None:
    assert {len(row) for row in MARK_PIXELS} == {24}
    assert set("".join(MARK_PIXELS)) == {".", "d", "t", "i"}
