// Invitations not answered yet. An owner takes a new link (the old one stops: only a hash of it is kept) or withdraws.
import { useState } from "react";
import { useInvitations, useNewInvitationLink, useWithdrawInvitation } from "../../api/use-invitations";
import type { InvitationWithLink } from "../../api/types";
import { Button } from "../../components/ui/Button";
import { Chip } from "../../components/ui/Chip";
import { EmptyRow } from "../../components/ui/DataTable";
import { Dialog } from "../../components/ui/Dialog";
import { ErrorState } from "../../components/ui/ErrorState";
import { Note } from "../../components/ui/Note";
import { Panel } from "../../components/ui/Panel";
import { Skeleton } from "../../components/ui/Skeleton";
import { WhoTag } from "../../components/ui/WhoTag";
import { absoluteTime, isDue, relativeTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { useToast } from "../../components/ui/Toast";
import { mailToast } from "./mail-toast";
import { InvitationLink } from "./invite-form";
import { ErrorText } from "../../components/ui/ErrorText";

export function PendingInvitations({ project, canManage }: { project: string; canManage: boolean }) {
  const { t, lang } = useI18n();
  const invitations = useInvitations(project);
  const newLink = useNewInvitationLink(project);
  const withdraw = useWithdrawInvitation(project);
  const [shown, setShown] = useState<InvitationWithLink | null>(null);
  const toast = useToast();
  const close = () => { setShown(null); newLink.reset(); }; // the link lives only in this dialog
  const showNewLink = (made: InvitationWithLink) => {
    setShown(made);
    const news = mailToast(made.mail_status, made.invitation.email, t, "link");
    if (news) toast(news.kind, news.message);
  };
  const busy = newLink.isPending || withdraw.isPending;
  const error = newLink.error ?? withdraw.error;
  return (
    <Panel flush title={t("Pending invitations", "Lời mời đang chờ")}>
      {error && <div style={{ padding: "12px 14px 0" }}><Note tone="fail"><ErrorText error={error} /></Note></div>}
      {invitations.isPending ? <Skeleton lines={2} /> : invitations.isError ? <ErrorState error={invitations.error} onRetry={() => invitations.refetch()} /> : (
        <table className="tbl" aria-label={t("Pending invitations", "Lời mời đang chờ")}>
          <thead><tr><th>E-mail</th><th>{t("Role", "Vai trò")}</th><th>{t("Invited by", "Mời bởi")}</th><th>{t("Expires", "Hết hạn")}</th><th aria-label={t("Actions", "Thao tác")} /></tr></thead>
          <tbody>
            {invitations.data.length === 0 && <EmptyRow cols={5}>{t("No invitation is waiting for an answer.", "Không có lời mời nào đang chờ trả lời.")}</EmptyRow>}
            {invitations.data.map((i) => {
              const expired = isDue(i.expires_at);
              return (
                <tr key={i.id}>
                  <td className="mono small">{i.email}</td><td><Chip>{i.role}</Chip></td><td><WhoTag who={i.invited_by} /></td>
                  <td>{expired ? <Chip tone="wait" square>{t("expired", "hết hạn")}</Chip>
                    : <time className="mono xs muted" title={absoluteTime(i.expires_at, lang)}>{relativeTime(i.expires_at, new Date(), lang)}</time>}</td>
                  <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>{canManage && <>
                    <Button size="sm" variant="ghost" disabled={busy} aria-label={`${t("New link for", "Link mới cho")} ${i.email}`}
                      onClick={() => { newLink.mutateAsync(i.id).then(showNewLink, () => {}); }}>{t("New link", "Link mới")}</Button>
                    <Button size="sm" variant="ghost" className="danger" disabled={busy} aria-label={`${t("Withdraw the invitation of", "Rút lời mời của")} ${i.email}`}
                      onClick={() => withdraw.mutate(i.id)}>{t("Withdraw", "Rút lại")}</Button></>}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
      <Dialog open={shown !== null} onOpenChange={(o) => !o && close()} title={t("New invitation link", "Link mời mới")}
        footer={<Button variant="ink" onClick={close}>{t("Done", "Xong")}</Button>}>
        <p className="small">{t("The earlier link no longer works. Send this one to", "Link trước không còn dùng được. Gửi link này cho")} <b>{shown?.invitation.email}</b>.</p>
        {shown && <InvitationLink link={shown.link} email={shown.invitation.email} />}
      </Dialog>
    </Panel>
  );
}
