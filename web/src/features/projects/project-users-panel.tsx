// The users of a project (mockup members.html): who holds which role, from which devices; an owner changes roles,
// removes users and invites. What may be done comes from the API's `permissions` and `is_you`, refusals from its
// message.
import { useState } from "react";
import { useLeaveProject, useProjectUsers, useRemoveUser, useSetUserRole } from "../../api/use-project-users";
import type { ProjectUser, Role } from "../../api/types";
import { Button } from "../../components/ui/Button";
import { Chip } from "../../components/ui/Chip";
import { Dialog } from "../../components/ui/Dialog";
import { ErrorState } from "../../components/ui/ErrorState";
import { Note } from "../../components/ui/Note";
import { Panel } from "../../components/ui/Panel";
import { Skeleton } from "../../components/ui/Skeleton";
import { DeviceTag, WhoTag } from "../../components/ui/WhoTag";
import { absoluteTime, relativeTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { InviteForm } from "./invite-form";
import { RolesHelp } from "./roles-help";
import { ErrorText } from "../../components/ui/ErrorText";

type Pending = { kind: "leave" | "remove"; user: ProjectUser };

export function ProjectUsersPanel({ project, canManage, onLeft }: { project: string; canManage: boolean; onLeft: () => void }) {
  const { t, lang } = useI18n();
  const users = useProjectUsers(project);
  const setRole = useSetUserRole(project);
  const remove = useRemoveUser(project);
  const leave = useLeaveProject(project);
  const [asking, setAsking] = useState<Pending | null>(null);
  const error = setRole.error ?? remove.error ?? leave.error;
  const reset = () => { setRole.reset(); remove.reset(); leave.reset(); };
  const confirm = () => {
    const close = { onSettled: () => setAsking(null) };
    if (asking?.kind === "leave") leave.mutate(undefined, { ...close, onSuccess: onLeft });
    else if (asking) remove.mutate(asking.user.user_id, close);
  };
  return (
    <Panel flush title={t("Users", "Người dùng")} help={<RolesHelp />}
      actions={!canManage && <span className="xs muted">{t("Only owners invite or change roles.", "Chỉ owner mời hoặc đổi vai trò.")}</span>}>
      {error && <div style={{ padding: "12px 14px 0" }}><Note tone="fail"><ErrorText error={error} /></Note></div>}
      {users.isPending ? <Skeleton lines={3} /> : users.isError ? <ErrorState error={users.error} onRetry={() => users.refetch()} /> : (
        <div className="panel-flush"><table className="tbl" aria-label={t("Users", "Người dùng")}>
          <thead><tr><th>{t("User", "Người dùng")}</th><th>{t("Role here", "Vai trò ở đây")}</th><th>{t("Devices used here", "Thiết bị dùng ở đây")}</th>
            <th>{t("Last active", "Hoạt động gần nhất")}</th><th aria-label={t("Actions", "Thao tác")} /></tr></thead>
          <tbody>
            {users.data.map((u) => (
              <tr key={u.user_id}>
                <td><span className="row" style={{ gap: 8 }}><WhoTag who={u.name} />{u.is_you && <Chip>{t("you", "bạn")}</Chip>}</span><span className="mail">{u.email}</span></td>
                <td>{canManage ? (
                  <select className="input" style={{ width: 104, height: 28 }} value={u.role} aria-label={`${t("Role of", "Vai trò của")} ${u.name}`}
                    disabled={setRole.isPending} onChange={(e) => { reset(); setRole.mutate({ userId: u.user_id, role: e.target.value as Role }); }}>
                    <option value="owner">owner</option><option value="member">member</option></select>
                ) : <Chip>{u.role}</Chip>}</td>
                <td>{u.devices.length ? <span className="row wrap" style={{ gap: 12 }}>{u.devices.map((d) => <DeviceTag key={d} name={d} tone={u.role === "owner" ? "dev" : "test"} />)}</span>
                  : <span className="xs muted">{t("no device yet", "chưa có thiết bị nào")}</span>}</td>
                <td>{u.last_active_at ? <time className="mono xs muted" title={absoluteTime(u.last_active_at, lang)}>{relativeTime(u.last_active_at, new Date(), lang)}</time>
                  : <span className="xs muted">{t("never", "chưa")}</span>}</td>
                <td style={{ textAlign: "right" }}>
                  {u.is_you ? <Button size="sm" variant="ghost" onClick={() => { reset(); setAsking({ kind: "leave", user: u }); }}>{t("Leave", "Rời project")}</Button>
                    : canManage && <Button size="sm" variant="ghost" aria-label={`${t("Remove", "Gỡ")} ${u.name}`} onClick={() => { reset(); setAsking({ kind: "remove", user: u }); }}>{t("Remove", "Gỡ")}</Button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table></div>
      )}
      {canManage && <InviteForm key={project} project={project} />}
      <Dialog open={asking !== null} onOpenChange={(o) => !o && setAsking(null)}
        title={asking?.kind === "leave" ? `${t("Leave", "Rời")} ${project}?` : `${t("Remove", "Gỡ")} ${asking?.user.name ?? ""}?`}
        footer={<><Button onClick={() => setAsking(null)}>{t("Cancel", "Huỷ")}</Button>
          <Button variant="ink" className="danger-fill" disabled={leave.isPending || remove.isPending} onClick={confirm}>
            {asking?.kind === "leave" ? t("Leave", "Rời project") : t("Remove", "Gỡ")}</Button></>}>
        <p className="small">{asking?.kind === "leave"
          ? t("You lose access, and so do your devices. What you pushed stays.", "Bạn mất quyền xem project, thiết bị của bạn cũng vậy. Những gì bạn đã đẩy vẫn còn.")
          : t("The user and their devices lose access at once. What they pushed stays.", "Người này và thiết bị của họ mất quyền ngay. Những gì họ đã đẩy vẫn còn.")}</p>
      </Dialog>
    </Panel>
  );
}
