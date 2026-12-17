// Members of a project: machines with their project role; the owner adds, changes and removes them.
import { useState } from "react";
import { useMachines, useMembers, useRemoveMember, useSetMember } from "../../api/use-projects";
import { Button } from "../../components/ui/Button";
import { ErrorState } from "../../components/ui/ErrorState";
import { MachineTag } from "../../components/ui/MachineTag";
import { Note } from "../../components/ui/Note";
import { Panel } from "../../components/ui/Panel";
import { Skeleton } from "../../components/ui/Skeleton";
import { shortTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { EmptyRow } from "../../components/ui/DataTable";

export function MembersPanel({ project, canManage, isOwnerUser }: { project: string; canManage: boolean; isOwnerUser: boolean }) {
  const { t, lang } = useI18n();
  const members = useMembers(project);
  const machines = useMachines(isOwnerUser && canManage);
  const setMember = useSetMember(project);
  const remove = useRemoveMember(project);
  const [adding, setAdding] = useState("");
  const [role, setRole] = useState<"owner" | "member">("member");
  const candidates = (machines.data ?? []).filter((m) => !m.revoked && !members.data?.some((x) => x.machine_id === m.id));
  const error = setMember.error ?? remove.error;
  return (
    <Panel flush title={t("Members (machines)", "Thành viên (máy)")}>
      {error && <div style={{ padding: 10 }}><Note tone="fail">{error.message}</Note></div>}
      {members.isPending ? <Skeleton lines={3} /> : members.isError ? <ErrorState error={members.error} /> : (
        <table className="tbl" aria-label={t("Members", "Thành viên")}>
          <thead><tr><th>{t("Machine", "Máy")}</th><th>{t("Role here", "Vai trò")}</th><th>{t("Last seen", "Lần cuối")}</th><th /></tr></thead>
          <tbody>
            {members.data.length === 0 && <EmptyRow cols={4}>{t("No machine in this project yet. Add one so it can read and push files here.", "Dự án chưa có máy nào. Thêm máy để nó đọc và đẩy tệp vào đây.")}</EmptyRow>}
            {members.data.map((m) => (
              <tr key={m.machine_id}>
                <td><MachineTag name={m.name} role={m.role} off={m.revoked} /></td>
                <td>
                  {canManage ? (
                    <select className="input" style={{ width: 120, height: 26 }} value={m.role} aria-label={t("Role", "Vai trò")}
                      onChange={(e) => setMember.mutate({ machineId: m.machine_id, role: e.target.value as "owner" | "member" })}>
                      <option value="owner">owner</option><option value="member">member</option>
                    </select>
                  ) : <span className="chip plain">{m.role}</span>}
                </td>
                <td className="mono small muted">{m.last_seen_at ? shortTime(m.last_seen_at, lang) : t("never", "chưa")}</td>
                <td style={{ textAlign: "right" }}>
                  {canManage && <Button size="sm" variant="ghost" onClick={() => remove.mutate(m.machine_id)}>{t("Remove", "Gỡ")}</Button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {canManage && isOwnerUser && (
        <form className="row" style={{ padding: 12, gap: 8, borderTop: "1px solid var(--line)" }}
          onSubmit={(e) => { e.preventDefault(); if (adding) setMember.mutate({ machineId: adding, role }, { onSuccess: () => setAdding("") }); }}>
          <select className="input" value={adding} onChange={(e) => setAdding(e.target.value)} aria-label={t("Machine to add", "Máy cần thêm")}>
            <option value="">{candidates.length ? t("Add a machine…", "Thêm máy…") : t("Every machine is a member", "Mọi máy đã là thành viên")}</option>
            {candidates.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
          <select className="input" style={{ width: 120 }} value={role} onChange={(e) => setRole(e.target.value as "owner" | "member")} aria-label={t("Role", "Vai trò")}>
            <option value="member">member</option><option value="owner">owner</option>
          </select>
          <Button type="submit" size="sm" variant="ink" disabled={!adding}>{t("Add", "Thêm")}</Button>
        </form>
      )}
    </Panel>
  );
}
