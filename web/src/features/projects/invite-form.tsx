// Invite by e-mail (owners): the answer carries the link once, to send to a user who has no account yet.
import { useState, type FormEvent } from "react";
import { useInvite } from "../../api/use-invitations";
import type { Role } from "../../api/types";
import { Button } from "../../components/ui/Button";
import { CopyField } from "../../components/ui/CopyField";
import { Icon } from "../../components/ui/Icon";
import { Input } from "../../components/ui/Input";
import { Note } from "../../components/ui/Note";
import { useT } from "../../lib/i18n";
import { useToast } from "../../components/ui/Toast";
import { mailToast } from "./mail-toast";
import { ErrorText } from "../../components/ui/ErrorText";

export function InvitationLink({ link, email }: { link: string; email: string }) {
  const t = useT();
  return (
    <>
      <CopyField label={t("Invitation link", "Link mời")} value={link} />
      <span className="xs muted">{t(`Shown once. It works once, only for ${email}, and expires in 7 days.`, `Chỉ hiện một lần. Link dùng được một lần, chỉ cho ${email}, hết hạn sau 7 ngày.`)}</span>
    </>
  );
}

export function InviteForm({ project }: { project: string }) {
  const t = useT();
  const invite = useInvite(project);
  const toast = useToast();
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<Role>("member");
  const made = invite.data;
  const submit = (event: FormEvent) => {
    event.preventDefault();
    // A promise, not mutate()'s callbacks: those do not run if the user leaves the page within the (up to 5 s) answer.
    invite.mutateAsync({ email, role }).then((made) => {
      setEmail("");
      const news = mailToast(made.mail_status, made.invitation.email, t);
      if (news) toast(news.kind, news.message);
    }, () => {}); // a refusal is shown by `invite.error`
  };
  return (
    <>
      <form className="invite-row" onSubmit={submit} aria-label={t("Invite a user", "Mời một người")}>
        <Input icon="users" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} aria-label={t("E-mail to invite", "Email người được mời")}
          placeholder={t("e-mail of the user to invite", "email người được mời")} autoComplete="off" disabled={invite.isPending} />
        <select className="input" value={role} onChange={(e) => setRole(e.target.value as Role)} aria-label={t("Role", "Vai trò")} disabled={invite.isPending}>
          <option value="member">member</option><option value="owner">owner</option></select>
        <Button type="submit" variant="ink" disabled={!email || invite.isPending}>{invite.isPending ? t("Inviting…", "Đang mời…") : t("Invite", "Mời")}</Button>
      </form>
      {invite.error && <div style={{ padding: "0 14px 12px", background: "var(--sunken)" }}><Note tone="fail"><ErrorText error={invite.error} /></Note></div>}
      {made && (
        <div className="panel-b col" style={{ gap: 8, borderTop: "1px solid var(--line)" }} role="status">
          <div className="row" style={{ gap: 8 }}><span style={{ color: "var(--pass)" }}><Icon name="check" small /></span>
            <span className="small">{t("Invitation created for", "Đã tạo lời mời cho")} <b>{made.invitation.email}</b> ({made.invitation.role}).{" "}
              {t("A user with an account sees it at sign-in. If there is none yet, send this link:", "Người đã có tài khoản sẽ thấy khi đăng nhập. Nếu chưa có, gửi link này:")}</span></div>
          <InvitationLink link={made.link} email={made.invitation.email} />
        </div>
      )}
    </>
  );
}
