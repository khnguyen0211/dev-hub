// Join from an invitation link (mockup join.html): one form creates the account and accepts; an e-mail with an
// account signs in instead; a link that opens nothing, or that is for another user, says so.
import { useState, type FormEvent, type ReactNode } from "react";
import { useNavigate, useParams } from "react-router";
import { useDeclineByLink, useJoin, useJoinPreview } from "../../api/use-invitations";
import { useLogout, useMe } from "../../api/use-session";
import type { JoinPreview } from "../../api/types";
import { Button } from "../../components/ui/Button";
import { Chip } from "../../components/ui/Chip";
import { ErrorState } from "../../components/ui/ErrorState";
import { Icon } from "../../components/ui/Icon";
import { Input } from "../../components/ui/Input";
import { KeyValue } from "../../components/ui/KeyValue";
import { Note } from "../../components/ui/Note";
import { Skeleton } from "../../components/ui/Skeleton";
import { WhoTag } from "../../components/ui/WhoTag";
import { relativeTime, shortDate } from "../../lib/format";
import { useI18n, useT } from "../../lib/i18n";
import { PasswordField } from "../auth/password-field";
import { SignInCard, SignInFrame } from "../auth/sign-in-frame";
import { ErrorText } from "../../components/ui/ErrorText";

function InvitationStage({ invitation }: { invitation: JoinPreview }) {
  const { t, lang } = useI18n();
  const open = invitation.state === "open";
  const role = invitation.role === "owner"
    ? t("You join as an owner: you also set the structure and invite others.", "Bạn sẽ là owner: bạn còn đặt cấu trúc và mời người khác.")
    : t("You join as a member: read, pull and add files, builds and runs.", "Bạn sẽ là member: đọc, kéo về và thêm tệp, build, run.");
  return (
    <div className="login-stage-body">
      <div className="col" style={{ gap: 14 }}>
        <span className="lbl">{t("Invitation", "Lời mời")}</span>
        <h2 className="login-claim">{invitation.invited_by} {t("invites you to", "mời bạn vào")} <span className="k dev">{invitation.project}</span>.</h2>
        <p className="login-sub">{role} {t("Claude Code on your devices works on this project with the account you create here.",
          "Claude Code trên thiết bị của bạn làm việc với project này bằng chính tài khoản bạn tạo ở đây.")}</p>
      </div>
      <section className="panel" aria-label={t("Details", "Chi tiết")}>
        <div className="panel-h"><span className="lbl">{t("Details", "Chi tiết")}</span><span className="grow" />
          {!open && <Chip tone="wait" square>{invitation.state === "expired" ? t("expired", "hết hạn") : t("closed", "đã đóng")}</Chip>}</div>
        <div style={{ padding: "12px 14px" }}>
          <KeyValue tight items={[
            [t("Project", "Project"), <span className="mono">{invitation.project}</span>],
            [t("Invited by", "Mời bởi"), <WhoTag who={invitation.invited_by} />],
            [t("For e-mail", "Cho email"), <span className="mono">{invitation.email}</span>],
            [t("Role", "Vai trò"), <Chip>{invitation.role}</Chip>],
            [t("Expires", "Hết hạn"), <span className="mono">{shortDate(invitation.expires_at, lang)}
              {open && <span className="muted"> · {relativeTime(invitation.expires_at, new Date(), lang)}</span>}</span>],
          ]} />
        </div>
      </section>
    </div>
  );
}

function CreateAccount({ token, invitation, onDeclined }: { token: string; invitation: JoinPreview; onDeclined: () => void }) {
  const t = useT();
  const navigate = useNavigate();
  const join = useJoin(token);
  const decline = useDeclineByLink(token);
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const busy = join.isPending || decline.isPending;
  const error = join.error ?? decline.error;
  const submit = (event: FormEvent) => {
    event.preventDefault();
    join.mutate({ display_name: name, password }, { onSuccess: () => navigate(`/p/${invitation.project}/overview`, { replace: true }) });
  };
  return (
    <SignInCard icon="users" label={t("Create your account", "Tạo tài khoản")} title={`${t("Join", "Tham gia")} ${invitation.project}`}
      lead={t("One step: create the account and accept the invitation.", "Một bước: tạo tài khoản và chấp nhận lời mời.")}
      foot={<><Icon name="bot" small /><span>{t("Then connect Claude Code with this account from My devices.", "Sau đó, kết nối Claude Code bằng tài khoản này từ trang Thiết bị của tôi.")}</span></>}>
      <form className="col" style={{ gap: 16 }} onSubmit={submit}>
        {error && <Note tone="fail"><ErrorText error={error} /></Note>}
        <Input label="E-mail" icon="lock" value={invitation.email} readOnly autoComplete="username"
          hint={t("Fixed by the invitation.", "Cố định theo lời mời.")} />
        <Input label={t("Display name", "Tên hiển thị")} value={name} maxLength={80} required autoFocus autoComplete="name"
          onChange={(e) => setName(e.target.value)} />
        <PasswordField value={password} onChange={setPassword} isNew />
        <Button type="submit" variant="ink" className="go" disabled={busy}>
          <span>{t("Create account and join", "Tạo tài khoản và tham gia")}</span><Icon name="right" small /></Button>
        <Button disabled={busy} onClick={() => decline.mutate(undefined, { onSuccess: onDeclined })} style={{ justifyContent: "center" }}>
          {t("Decline the invitation", "Từ chối lời mời")}</Button>
      </form>
    </SignInCard>
  );
}

export function JoinPage() {
  const t = useT();
  const navigate = useNavigate();
  const { token = "" } = useParams();
  const preview = useJoinPreview(token);
  const me = useMe();
  const logout = useLogout();
  const [declined, setDeclined] = useState(false);
  const invitation = preview.data;
  const toSignIn = <Button className="go" onClick={() => navigate("/login")}><span>{t("Go to sign-in", "Tới trang đăng nhập")}</span><Icon name="right" small /></Button>;

  let card: ReactNode;
  if (preview.isPending || me.isPending) card = <Skeleton lines={5} />;
  else if (preview.isError) card = <ErrorState error={preview.error} onRetry={() => preview.refetch()} />;
  else if (declined) card = (
    <SignInCard icon="x" label={t("Declined", "Đã từ chối")} title={t("Invitation declined", "Đã từ chối lời mời")}
      lead={t("Nothing was created. The owner can invite you again.", "Không có gì được tạo. Owner có thể mời lại bạn.")} />);
  else if (!invitation || invitation.state !== "open") card = (
    <SignInCard icon="history" label={t("Invitation no longer valid", "Lời mời không còn hiệu lực")}
      title={t("This link is no longer valid", "Link này không còn hiệu lực")}
      lead={invitation
        ? t(`The invitation expired, was withdrawn or was already answered. Ask ${invitation.invited_by} to invite you again.`,
          `Lời mời đã hết hạn, bị rút lại hoặc đã được trả lời. Nhờ ${invitation.invited_by} mời lại.`)
        : t("Ask the project owner for a new link.", "Nhờ owner của project gửi link mới.")}>{toSignIn}</SignInCard>);
  else if (me.data && me.data.email !== invitation.email) card = (
    <SignInCard icon="alert" label={t("Another account", "Sai tài khoản")} title={t("This invitation is for someone else", "Lời mời này cho người khác")}
      lead={<>{t("You are signed in as", "Bạn đang đăng nhập là")} <b>{me.data.email}</b>; {t("the invitation is for", "lời mời dành cho")} <b>{invitation.email}</b>.{" "}
        {t("Sign out, then go on here.", "Đăng xuất rồi tiếp tục ở đây.")}</>}>
      <Button variant="ink" className="go" disabled={logout.isPending} onClick={() => logout.mutate()}>
        <span>{t("Sign out", "Đăng xuất")}</span><Icon name="right" small /></Button>
    </SignInCard>);
  else if (me.data || invitation.has_user) card = (
    <SignInCard icon="lock" label={t("You have an account", "Đã có tài khoản")}
      title={me.data ? t("Your invitation is waiting", "Lời mời đang chờ bạn") : t("Sign in to answer", "Đăng nhập để trả lời")}
      lead={me.data ? t("Accept or decline it under Invitations.", "Chấp nhận hoặc từ chối ở mục Lời mời.")
        : t(`${invitation.email} already has an account. Sign in and the invitation opens.`, `${invitation.email} đã có tài khoản. Đăng nhập, lời mời sẽ mở ngay.`)}>
      <Button variant="ink" className="go" onClick={() => navigate(me.data ? "/invitations" : "/login", { state: { from: "/invitations" } })}>
        <span>{me.data ? t("Open the invitation", "Mở lời mời") : t("Sign in", "Đăng nhập")}</span><Icon name="right" small /></Button>
    </SignInCard>);
  else card = <CreateAccount token={token} invitation={invitation} onDeclined={() => setDeclined(true)} />;

  return (
    <SignInFrame label={t("The invitation", "Lời mời")} stageFoot={["self-hosted", window.location.host]}
      stage={invitation ? <InvitationStage invitation={invitation} /> : <div className="login-stage-body" />}
      note={t("Sign-up by invitation only", "Đăng ký chỉ qua lời mời")}>{card}</SignInFrame>
  );
}
