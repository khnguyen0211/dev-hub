// The question of the connect page: which device, what it may do, Allow or Deny.
import type { FormEvent } from "react";
import { useLogout } from "../../api/use-session";
import type { ConnectView, Me } from "../../api/types";
import { Button } from "../../components/ui/Button";
import { Icon } from "../../components/ui/Icon";
import { Input } from "../../components/ui/Input";
import { Note } from "../../components/ui/Note";
import { WhoTag } from "../../components/ui/WhoTag";
import { countOf } from "../../lib/format";
import { useT } from "../../lib/i18n";
import { SignInCard } from "../auth/sign-in-frame";
import { ErrorText } from "../../components/ui/ErrorText";

const SHOWN = 4;

export function AllowForm({ view, me, device, onDevice, error, busy, onAnswer }: {
  view: ConnectView; me: Me; device: string; onDevice: (name: string) => void; error: Error | null; busy: boolean;
  onAnswer: (device: string | null) => void;
}) {
  const t = useT();
  const logout = useLogout();
  const submit = (event: FormEvent) => { event.preventDefault(); onAnswer(device.trim()); };
  const known = view.devices.includes(device.trim());
  const listed = view.projects.slice(0, SHOWN).map((p) => `${p.name} · ${p.role}`).join(", ");
  const more = view.projects.length - SHOWN;
  return (
    <SignInCard icon="plug" label={t("Allow the connection", "Cho phép kết nối")} aside={<WhoTag who={me.name} />}
      title={`${t("Connect", "Kết nối")} ${view.client_name}`}
      lead={<>{t("Signed in as", "Đăng nhập là")} {me.email}.{" "}
        <button type="button" className="linklike" disabled={logout.isPending} onClick={() => logout.mutate()}>{t("Not you?", "Không phải bạn?")}</button></>}
      foot={<><Icon name="info" small /><span>{t("Revoke any time in My devices. Unused for 30 days, it expires by itself.", "Thu hồi bất cứ lúc nào trong Thiết bị của tôi. Không dùng 30 ngày thì tự hết hạn.")}</span></>}>
      <form className="col" style={{ gap: 16 }} onSubmit={submit}>
        {error && <Note tone="fail"><ErrorText error={error} /></Note>}
        <div>
          <Input label={t("Device name", "Tên thiết bị")} icon="laptop" className="mono" value={device} required maxLength={63} autoFocus
            list="my-devices" autoComplete="off" spellCheck={false} placeholder="dev-pc" onChange={(e) => onDevice(e.target.value)}
            hint={known
              ? t(`One of your devices. Shown in activity as ${me.name} @ ${device}.`, `Một thiết bị của bạn. Hiện trong hoạt động: ${me.name} @ ${device}.`)
              : t("Name this computer, for example dev-pc: lowercase letters, digits and dashes.", "Đặt tên máy này, ví dụ dev-pc: chữ thường, số và dấu gạch.")} />
          <datalist id="my-devices">{view.devices.map((d) => <option key={d} value={d} />)}</datalist>
        </div>
        <div className="field">
          <span className="field-label" id="grants">{t("On this device it will", "Trên thiết bị này, ứng dụng sẽ")}</span>
          <ul className="grant" aria-labelledby="grants">
            <li className="yes"><Icon name="check" small /><span>{view.projects.length === 0
              ? t("work with your role in each of your projects (none yet)", "làm việc với vai trò của bạn trong từng project (chưa có project nào)")
              : <>{t("work on your", "làm việc trên")} <b>{countOf(view.projects.length, "project", t("projects", "project"))}</b> ({listed}{more > 0 && `, +${more}`}), {t("with your role in each", "với đúng vai trò của bạn")}</>}</span></li>
            <li className="yes"><Icon name="check" small /><span>{t("reach new projects as you accept invitations", "dùng được project mới khi bạn chấp nhận lời mời")}</span></li>
            <li className="no"><Icon name="x" small /><span>{t("not invite users, change roles or delete projects (web only)", "không mời người, không đổi vai trò, không xoá project (chỉ làm trên web)")}</span></li>
          </ul>
        </div>
        <Button type="submit" variant="ink" className="go" disabled={busy || !device.trim()}><span>{t("Allow", "Cho phép")}</span>
          <span className="row" style={{ gap: 8 }}><span className="kb" aria-hidden="true">Enter</span><Icon name="right" small /></span></Button>
        <Button disabled={busy} onClick={() => onAnswer(null)} style={{ justifyContent: "center" }}>{t("Deny", "Từ chối")}</Button>
      </form>
    </SignInCard>
  );
}
