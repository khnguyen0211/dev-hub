"""The invitation e-mail (plan 008, tech design D5.5): a pure builder of a provider-neutral MailMessage.

One fixed template, English then Vietnamese, HTML and plain text. Only the project name, the inviter's display name, the
role, the link and the expiry are inserted; names are cleaned (no control characters, cut) and escaped in the HTML, and
the inviter writes no text. The layout is the approved mockup (`mockups/008-invitation-email/round-2/`): inline styles,
no image, no external font, no tracking. No I/O here: the caller passes every value in.
"""

import html
import unicodedata
from datetime import UTC, datetime

from app.shared.ports import MailMessage

PROJECT_MAX = 60
NAME_MAX = 80
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
# What a role may do, in each language (docs/glossary.md).
ABILITY = {
    "member": ("read, pull and add files, builds and runs", "đọc, kéo về và thêm tệp, build, run"),
    "owner": (
        "manage the project: read, pull and add files, builds and runs, change its structure and invite users",
        "quản lý project: đọc, kéo về, thêm tệp, build, run, đổi cấu trúc và mời người dùng",
    ),
}


def clean(value: str, limit: int) -> str:
    """No control character or line break, one space between words, cut to `limit` characters with an ellipsis."""
    text = "".join(" " if unicodedata.category(ch).startswith(("C", "Z")) else ch for ch in value)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _dates(expires_at: datetime) -> tuple[str, str]:
    day = expires_at.astimezone(UTC)
    return f"{MONTHS[day.month - 1]} {day.day}, {day.year}", f"{day.day:02d}/{day.month:02d}/{day.year}"


def build_invitation_mail(
    *,
    to: str,
    inviter_name: str,
    inviter_email: str,
    project: str,
    role: str,
    link: str,
    expires_at: datetime,
) -> MailMessage:
    who, name = clean(inviter_name, NAME_MAX), clean(project, PROJECT_MAX)
    can_en, can_vi = ABILITY.get(role, ABILITY["member"])
    date_en, date_vi = _dates(expires_at)
    subject = f"{who} invited you to {name} on dev-hub · {who} mời bạn vào {name}"
    return MailMessage(
        to=to,
        subject=subject,
        text=_text(to, who, name, role, link, can_en, can_vi, date_en, date_vi),
        html=_html(to, who, name, role, link, can_en, can_vi, date_en, date_vi),
        reply_to=inviter_email,
    )


def _text(
    to: str, who: str, name: str, role: str, link: str, can_en: str, can_vi: str, date_en: str, date_vi: str
) -> str:
    return f"""{who} invited you to {name} on dev-hub.

You can join as a {role}: {can_en}.
Claude Code on your computers will work on this project with the user you create.

Open this link to join:
{link}

  Project  {name}
  Role     {role}
  For      {to}
  Expires  {date_en} (7 days)

The link works once and only for {to}.
If you did not expect this, ignore this e-mail: nothing happens until you create a user.

----------------------------------------------------------------

{who} mời bạn vào {name} trên dev-hub.

Bạn tham gia với vai trò {role}: {can_vi}.
Claude Code trên máy của bạn sẽ làm việc với project này bằng user bạn tạo.

Mở link này để tham gia:
{link}

Link dùng được một lần và chỉ cho {to}, hết hạn ngày {date_vi}.
Nếu bạn không mong đợi e-mail này, hãy bỏ qua: sẽ không có gì xảy ra cho đến khi bạn tạo user.

--
Sent by dev-hub for {who}. Replies go to the person who invited you.
"""


MONO = "Consolas,'Courier New',monospace"
RULE = "1px solid #DAD6CB"
DARK = (
    "@media (prefers-color-scheme: dark){.bg{background:#0E0F11!important}"
    ".card{background:#1A1B1F!important;border-color:#2E3035!important}.ink{color:#ECEAE3!important}"
    ".muted{color:#8F8C84!important}.btn{background:#ECEAE3!important;color:#16171A!important}"
    ".acc{color:#45C7C3!important}.rule{border-color:#2E3035!important}}"
)
MARK = (
    '<table role="presentation" cellpadding="0" cellspacing="0" style="margin:0 0 20px"><tr>'
    '<td width="6" height="11" bgcolor="#0A7C83" style="font-size:0;line-height:0">&nbsp;</td><td width="2"></td>'
    '<td width="5" height="18" bgcolor="#16171A" style="font-size:0;line-height:0">&nbsp;</td><td width="2"></td>'
    '<td width="6" height="11" bgcolor="#C24A17" style="font-size:0;line-height:0">&nbsp;</td>'
    f'<td class="ink" style="padding-left:8px;font:bold 15px {MONO}">dev-hub</td></tr></table>'
)


def _section(lang: str, title: str, intro: str, label: str, hint: str, href: str, fine: str, facts: str = "") -> str:
    """One language of the e-mail: heading, intro, button, the link as text, optional facts, the fine print."""
    return (
        f'<p class="muted" style="margin:0 0 8px;font:bold 11px {MONO};letter-spacing:.1em;color:#6A6862">{lang}</p>'
        f'<h1 class="ink" style="margin:0 8px 8px 0;font:bold 21px/1.25 Arial,Helvetica,sans-serif">{title}</h1>'
        f'<p style="margin:0 0 14px">{intro}</p>'
        '<table role="presentation" cellpadding="0" cellspacing="0" style="margin:20px 0 16px"><tr><td>'
        f'<a href="{href}" class="btn" style="display:inline-block;padding:11px 20px;background:#16171A;'
        f'color:#FBFAF6;text-decoration:none;font-weight:bold;font-size:15px;border-radius:2px">{label}</a>'
        "</td></tr></table>"
        f'<p class="muted" style="margin:0 0 14px;font-size:13px;color:#6A6862">{hint}</p>'
        f'<p style="margin:0 0 14px;font:13px {MONO};overflow-wrap:anywhere">'
        f'<a href="{href}" class="ink" style="color:#3B3C40">{href}</a></p>'
        f"{facts}"
        f'<p class="muted" style="margin:0 0 6px;font-size:13px;color:#6A6862">{fine}</p>'
    )


def _facts(rows: tuple[tuple[str, str], ...]) -> str:
    cell = f"padding:6px 0;border-top:{RULE}"
    body = "".join(
        f'<tr><td class="muted rule" style="{cell};width:96px;color:#6A6862">{html.escape(k)}</td>'
        f'<td class="rule" style="{cell};font-family:{MONO}">{html.escape(v)}</td></tr>'
        for k, v in rows
    )
    style = "border-collapse:collapse;width:100%;margin:4px 0 16px;font-size:14px"
    return f'<table role="presentation" style="{style}">{body}</table>'


def _html(
    to: str, who: str, name: str, role: str, link: str, can_en: str, can_vi: str, date_en: str, date_vi: str
) -> str:
    e = html.escape
    href = e(link, quote=True)
    accent = f'class="acc" style="font-family:{MONO};color:#0A7C83"'
    english = _section(
        "EN",
        f"{e(who)} invited you to <b {accent}>{e(name)}</b>",
        f"You can join as a <b>{e(role)}</b>: {e(can_en)}. "
        "Claude Code on your computers will work on this project with the user you create.",
        f"Join {e(name)}",
        "If the button does not work, open this link:",
        href,
        f"The link works once and only for {e(to)}. "
        "If you did not expect this, ignore this e-mail: nothing happens until you create a user.",
        _facts((("Project", name), ("Role", role), ("For", to), ("Expires", f"{date_en} (7 days)"))),
    )
    vietnamese = _section(
        "VI",
        f"{e(who)} mời bạn vào <b {accent}>{e(name)}</b>",
        f"Bạn tham gia với vai trò <b>{e(role)}</b>: {e(can_vi)}. "
        "Claude Code trên máy của bạn sẽ làm việc với project này bằng user bạn tạo.",
        f"Tham gia {e(name)}",
        "Nếu nút không mở được, dùng link này:",
        href,
        f"Link dùng được một lần và chỉ cho {e(to)}, hết hạn ngày {date_vi}. "
        "Nếu bạn không mong đợi e-mail này, hãy bỏ qua: sẽ không có gì xảy ra cho đến khi bạn tạo user.",
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark">'
        f"<style>{DARK}</style></head>"
        '<body class="bg" style="margin:0;padding:28px 12px;background:#F2F0EA;font-family:Arial,Helvetica,sans-serif;'
        'font-size:15px;line-height:1.5;color:#16171A">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center">'
        '<table role="presentation" width="560" cellpadding="0" cellspacing="0" class="card" '
        f'style="max-width:560px;width:100%;background:#FBFAF6;border:{RULE}"><tr>'
        '<td class="ink" style="padding:24px 28px">'
        f'{MARK}{english}<hr class="rule" style="border:0;border-top:{RULE};margin:22px 0">{vietnamese}'
        "</td></tr></table>"
        '<p class="muted" style="max-width:560px;margin:14px auto 0;font-size:12px;color:#6A6862;text-align:center">'
        f"Sent by dev-hub for {e(who)}. Replies go to the person who invited you.</p>"
        "</td></tr></table></body></html>"
    )
