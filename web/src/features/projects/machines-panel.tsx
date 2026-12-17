// Machines and tokens (owner only): create a machine (its token is shown once with the setup steps), rotate a
// token, revoke a machine. The token is never stored by the web app.
import { useState } from "react";
import type { MachineWithToken } from "../../api/types";
import { useCreateMachine, useMachines, useRevokeMachine, useRotateToken } from "../../api/use-projects";
import { Button } from "../../components/ui/Button";
import { Dialog } from "../../components/ui/Dialog";
import { ErrorState } from "../../components/ui/ErrorState";
import { Input } from "../../components/ui/Input";
import { MachineTag } from "../../components/ui/MachineTag";
import { Note } from "../../components/ui/Note";
import { Panel } from "../../components/ui/Panel";
import { Skeleton } from "../../components/ui/Skeleton";
import { shortTime } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { EmptyRow } from "../../components/ui/DataTable";

export function MachinesPanel() {
  const { t, lang } = useI18n();
  const machines = useMachines();
  const create = useCreateMachine();
  const rotate = useRotateToken();
  const revoke = useRevokeMachine();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [role, setRole] = useState<"owner" | "member">("member");
  const [shown, setShown] = useState<MachineWithToken | null>(null);
  const [revoking, setRevoking] = useState<{ id: string; name: string } | null>(null);
  // The token lives only in this dialog: drop it from the mutation cache as soon as the dialog closes.
  const closeToken = () => { setShown(null); create.reset(); rotate.reset(); };
  const error = create.error ?? rotate.error ?? revoke.error;
  return (
    <Panel flush title={t("Machines and tokens", "Máy và token")}
      actions={<Button size="sm" icon="plus" onClick={() => { setName(""); setOpen(true); }}>{t("Machine", "Máy")}</Button>}>
      {error && !open && <div style={{ padding: 10 }}><Note tone="fail">{error.message}</Note></div>}
      {machines.isPending ? <Skeleton lines={3} /> : machines.isError ? <ErrorState error={machines.error} /> : (
        <table className="tbl" aria-label={t("Machines", "Máy")}>
          <thead><tr><th>{t("Machine", "Máy")}</th><th>{t("Workspace role", "Vai trò")}</th><th>Token</th><th>{t("Last seen", "Lần cuối")}</th><th /></tr></thead>
          <tbody>
            {machines.data.length === 0 && <EmptyRow cols={5}>{t("No machine yet. Add one with + Machine: its token lets an agent (MCP) or the devhub CLI connect.", "Chưa có máy. Bấm + Máy để tạo: token của máy cho agent (MCP) hoặc CLI devhub kết nối.")}</EmptyRow>}
            {machines.data.map((m) => (
              <tr key={m.id}>
                <td><MachineTag name={m.name} role={m.workspace_role} off={m.revoked} /></td>
                <td><span className="chip plain">{m.workspace_role}</span></td>
                <td className="mono xs">{m.revoked ? t("revoked", "đã thu hồi") : `${m.token_prefix ?? "–"}…`}</td>
                <td className="mono small muted">{m.last_seen_at ? shortTime(m.last_seen_at, lang) : t("never", "chưa")}</td>
                <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                  {!m.revoked && <>
                    <Button size="sm" variant="ghost" onClick={() => rotate.mutate(m.id, { onSuccess: setShown })}>{t("New token", "Token mới")}</Button>
                    <Button size="sm" variant="ghost" className="danger" onClick={() => setRevoking({ id: m.id, name: m.name })}>{t("Revoke", "Thu hồi")}</Button>
                  </>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <Dialog open={open} onOpenChange={setOpen} title={t("New machine", "Máy mới")}
        footer={<><Button onClick={() => setOpen(false)}>{t("Cancel", "Huỷ")}</Button>
          <Button variant="ink" disabled={!name || create.isPending}
            onClick={() => create.mutate({ name, workspace_role: role }, { onSuccess: (made) => { setOpen(false); setShown(made); } })}>
            {t("Create", "Tạo")}</Button></>}>
        {create.error && <Note tone="fail">{create.error.message}</Note>}
        <Input label={t("Name", "Tên")} placeholder="test-pc" value={name} onChange={(e) => setName(e.target.value)} autoFocus />
        <div className="field">
          <label htmlFor="machine-role">{t("Workspace role", "Vai trò trong workspace")}</label>
          <select id="machine-role" className="input" value={role} onChange={(e) => setRole(e.target.value as "owner" | "member")}>
            <option value="member">{t("member (test machines)", "member (máy test)")}</option>
            <option value="owner">{t("owner (your dev machines; may create projects)", "owner (máy dev của bạn; được tạo dự án)")}</option>
          </select>
        </div>
      </Dialog>
      <Dialog open={revoking !== null} onOpenChange={(o) => !o && setRevoking(null)} title={t("Revoke", "Thu hồi") + ` ${revoking?.name ?? ""}?`}
        footer={<><Button onClick={() => setRevoking(null)}>{t("Cancel", "Huỷ")}</Button>
          <Button variant="ink" className="danger" disabled={revoke.isPending}
            onClick={() => revoking && revoke.mutate(revoking.id, { onSettled: () => setRevoking(null) })}>{t("Revoke", "Thu hồi")}</Button></>}>
        <p className="small">{t("Its token stops working at once; its history stays.", "Token của máy ngừng hoạt động ngay; lịch sử vẫn giữ.")}</p>
      </Dialog>
      <Dialog open={shown !== null} onOpenChange={(o) => !o && closeToken()} title={t("Token for", "Token cho") + ` ${shown?.machine.name ?? ""}`}
        footer={<Button variant="ink" onClick={closeToken}>{t("I saved it", "Tôi đã lưu")}</Button>}>
        <Note tone="wait">{t("Shown once. Set it on that machine; dev-hub keeps only a hash.", "Chỉ hiện một lần. Đặt nó trên máy đó; dev-hub chỉ giữ bản băm.")}</Note>
        <div className="token-box" aria-label="Token">{shown?.token}</div>
        <div className="steps">
          <span><b>1</b>{t("Install the plugin:", "Cài plugin:")} <code>/plugin install dev-hub@dev-hub</code></span>
          <span><b>2</b>{t("Set", "Đặt")} <code>DEVHUB_URL={window.location.origin}</code></span>
          <span><b>3</b>{t("Set", "Đặt")} <code>DEVHUB_TOKEN=&lt;token&gt;</code> {t("and restart Claude Code", "rồi mở lại Claude Code")}</span>
        </div>
      </Dialog>
    </Panel>
  );
}
