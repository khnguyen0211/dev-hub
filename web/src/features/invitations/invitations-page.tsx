// Invitations waiting for me (mockup invitations.html): opens after sign-in when one waits. An answered one stays on
// the page as its result until the user leaves.
import { useState } from "react";
import { useNavigate } from "react-router";
import { useAnswerInvitation, useMyInvitations } from "../../api/use-invitations";
import { useMe } from "../../api/use-session";
import type { MyInvitation } from "../../api/types";
import { TopBar } from "../../components/layout/TopBar";
import { Button } from "../../components/ui/Button";
import { Chip } from "../../components/ui/Chip";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { Icon } from "../../components/ui/Icon";
import { Note } from "../../components/ui/Note";
import { Panel } from "../../components/ui/Panel";
import { Skeleton } from "../../components/ui/Skeleton";
import { WhoTag } from "../../components/ui/WhoTag";
import { absoluteTime, countOf, initials, relativeTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { ErrorText } from "../../components/ui/ErrorText";

type Answered = { invitation: MyInvitation; accepted: boolean };

function Waiting({ invitation, busy, onAnswer }: { invitation: MyInvitation; busy: boolean; onAnswer: (accept: boolean) => void }) {
  const { t, lang } = useI18n();
  return (
    <article className="inv" aria-label={invitation.project}>
      <span className="mark" aria-hidden="true">{initials(invitation.project)}</span>
      <div><h2>{invitation.project}</h2>
        <div className="meta">
          <span>{t("from", "mời bởi")}</span><WhoTag who={invitation.invited_by} /><span>·</span>
          <span>{t("role", "vai trò")}</span><Chip>{invitation.role}</Chip><span>·</span>
          <span>{countOf(invitation.project_users, t("user", "người"), t("users", "người"))}</span><span>·</span>
          <time className="mono" title={absoluteTime(invitation.expires_at, lang)}>{t("expires", "hết hạn")} {relativeTime(invitation.expires_at, new Date(), lang)}</time>
        </div></div>
      <div className="acts">
        <Button disabled={busy} onClick={() => onAnswer(false)}>{t("Decline", "Từ chối")}</Button>
        <Button variant="ink" disabled={busy} onClick={() => onAnswer(true)}>{t("Accept", "Chấp nhận")}</Button>
      </div>
    </article>
  );
}

function Result({ invitation, accepted }: Answered) {
  const { t } = useI18n();
  const navigate = useNavigate();
  return (
    <article className={accepted ? "inv done" : "inv gone"} aria-label={invitation.project}>
      <span className="mark" aria-hidden="true">{initials(invitation.project)}</span>
      <div><h2 className={accepted ? undefined : "muted"}>{invitation.project}</h2>
        <div className="meta" role="status">{accepted
          ? `${t("You joined as", "Bạn đã tham gia với vai trò")} ${invitation.role}. ${t("Your devices can use this project now.", "Thiết bị của bạn dùng được project này ngay.")}`
          : `${t("Declined.", "Đã từ chối.")} ${t(`${invitation.invited_by} can invite you again.`, `${invitation.invited_by} có thể mời lại bạn.`)}`}</div></div>
      {accepted ? <Button variant="ink" onClick={() => navigate(`/p/${invitation.project}/overview`)}>{t("Open project", "Mở project")}<Icon name="right" small /></Button> : <span />}
    </article>
  );
}

export function InvitationsPage() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const me = useMe().data;
  const waiting = useMyInvitations();
  const answer = useAnswerInvitation();
  const [answered, setAnswered] = useState<Answered[]>([]);
  const open = (waiting.data ?? []).filter((i) => !answered.some((a) => a.invitation.id === i.id));
  return (
    <>
      <TopBar crumbs={[t("Invitations", "Lời mời")]} />
      <div className="page"><div className="page-in">
        <div className="page-head"><div className="grow">
          <h1>{t("Invitations for you", "Lời mời cho bạn")}</h1>
          <p className="sub">{t(`Sent to ${me?.email}. Accept one to see the project and work on it from your devices.`, `Gửi tới ${me?.email}. Chấp nhận để thấy project và làm việc với nó từ các thiết bị của bạn.`)}</p></div>
          <Button onClick={() => navigate("/projects")}>{t("Go to your projects", "Tới project của bạn")}</Button></div>

        {answer.error && <Note tone="fail"><ErrorText error={answer.error} /></Note>}
        {waiting.isPending ? <Skeleton lines={3} /> : waiting.isError ? <ErrorState error={waiting.error} onRetry={() => waiting.refetch()} />
          : open.length + answered.length === 0 ? (
            <Panel><EmptyState icon="users" title={t("No invitations", "Không có lời mời nào")}>
              <p style={{ maxWidth: "52ch", margin: "0 auto 14px" }}>{t(`When an owner invites ${me?.email} to a project, it shows up here. You can also create a project of your own and invite others.`,
                `Khi owner của một project mời ${me?.email}, lời mời hiện ở đây. Bạn cũng có thể tạo project của riêng mình và mời người khác.`)}</p>
              <Button variant="ink" icon="plus" onClick={() => navigate("/projects?new=1")}>{t("New project", "Tạo project")}</Button>
            </EmptyState></Panel>
          ) : (
            <div className="inv-list">
              {answered.map((a) => <Result key={a.invitation.id} {...a} />)}
              {open.map((i) => <Waiting key={i.id} invitation={i} busy={answer.isPending}
                onAnswer={(accept) => answer.mutate({ id: i.id, accept }, { onSuccess: () => setAnswered((old) => [...old, { invitation: i, accepted: accept }]) })} />)}
            </div>
          )}

        <Panel title={t("Accepting means", "Chấp nhận nghĩa là")}>
          <ul className="grant">
            <li className="yes"><Icon name="check" small /><span>{t("You see the project on the web, with the role in the invitation.", "Bạn thấy project trên web, với vai trò trong lời mời.")}</span></li>
            <li className="yes"><Icon name="check" small /><span>{t("Claude Code on your connected devices can use it at once, no new sign-in.", "Claude Code trên các thiết bị đã kết nối dùng được project này ngay, không cần đăng nhập lại.")}</span></li>
            <li className="no"><Icon name="x" small /><span>{t("The inviter does not see your other projects.", "Người mời không thấy các project khác của bạn.")}</span></li>
          </ul>
        </Panel>
      </div></div>
    </>
  );
}
