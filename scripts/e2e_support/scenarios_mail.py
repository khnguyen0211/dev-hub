"""Plan 008 scenario S19: the invitation e-mail, through the Resend stand-in inside the server container.

An owner invites; the mail reaches the provider with the link of the answer; the invitee joins with the link taken from
that mail. A refusing provider never fails the invitation: it answers `mail_status: failed` with the link, and a new
link sends the mail again once the provider works.
"""

from __future__ import annotations

import re
import uuid

from e2e_support.clients import WebSession, expect
from e2e_support.mail_stub import FROM, KEY, MailStub
from e2e_support.scenarios import AN, DEV, World, join_token

LAB = "/api/v1/projects/mail-lab"


def s19_invitation_mail(w: World, stub: MailStub) -> None:
    w.an.ok("POST", "/api/v1/projects", {"name": "mail-lab", "description": "Invitation e-mail"})
    stub.answer(200)
    before = len(stub.sent())

    # 1. a mail goes with the link of the answer
    made = w.an.ok("POST", f"{LAB}/invitations", {"email": "mia@example.com", "role": "member"})
    expect(made["mail_status"] == "sent", f"mail_status {made['mail_status']}")
    sent = stub.sent()[before:]
    expect(len(sent) == 1, f"one mail reached the provider, got {len(sent)}")
    call = sent[0]
    body = call["body"]
    expect(body["to"] == ["mia@example.com"] and body["from"] == FROM and body["reply_to"] == [w.admin_email], f"{body}")
    subject = body["subject"]
    expect(AN in subject and "mail-lab" in subject and "on DevHub" in subject, f"subject {subject}")
    expect(call["headers"]["authorization"] == f"Bearer {KEY}", "the key goes in the Authorization header")
    expect(call["headers"]["user-agent"].startswith("devhub-server/"), f"user agent {call['headers']['user-agent']}")
    expect(made["link"] in body["text"] and made["link"] in body["html"], "the link of the answer is in both parts")

    # 2. the invitee joins with the link taken from the mail itself
    token = join_token(re.search(r"https?://\S+/join/dhi_[A-Za-z0-9_-]+", body["text"]).group(0), w.base)  # type: ignore[union-attr]
    mia = WebSession(w.base)
    me = mia.ok("POST", f"/api/v1/join/{token}", {"display_name": "Mia Ho", "password": "e2e-" + uuid.uuid4().hex})
    expect(me["email"] == "mia@example.com", f"joined {me}")

    # 3. a provider that fails never fails the invitation
    links: dict[str, str] = {}
    for status in (500, 401):
        stub.answer(status)
        email = f"noa{status}@example.com"
        failed = w.an.ok("POST", f"{LAB}/invitations", {"email": email, "role": "member"})
        expect(failed["mail_status"] == "failed", f"status {status}: {failed['mail_status']}")
        expect(failed["link"].startswith(w.base + "/join/dhi_"), "the link is there anyway")
        links[email] = failed["link"]
        listed = [i["email"] for i in w.an.ok("GET", f"{LAB}/invitations")]
        expect(email in listed, f"the invitation of {email} exists: {listed}")

    # 4. the provider works again: New link sends the mail with the new link
    stub.answer(200)
    pending = next(i for i in w.an.ok("GET", f"{LAB}/invitations") if i["email"] == "noa500@example.com")
    renewed = w.an.ok("POST", f"{LAB}/invitations/{pending['id']}/link")
    expect(renewed["mail_status"] == "sent", f"new link: {renewed['mail_status']}")
    last = stub.sent()[-1]["body"]
    expect(last["to"] == ["noa500@example.com"] and renewed["link"] in last["text"], "the new link was mailed")
    expect(links["noa500@example.com"] not in last["text"], "the dead link was not")

    # 5. a device token cannot invite, so it cannot send mail either (plan 003 FR-10)
    count = len(stub.sent())
    w.an.refused("POST", f"{LAB}/invitations", {"email": "x@example.com", "role": "member"}, status=403,
                 token=w.mcp_tokens[DEV])
    expect(len(stub.sent()) == count, "a refused invitation sends nothing")

