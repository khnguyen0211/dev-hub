// My devices (mockup devices.html): where an agent or the CLI works as me, and how to cut one off.
import { useState } from "react";
import { useMyDevices, useRevokeDevice } from "../../api/use-devices";
import { useMe } from "../../api/use-session";
import type { Device } from "../../api/types";
import { TopBar } from "../../components/layout/TopBar";
import { Button } from "../../components/ui/Button";
import { Chip } from "../../components/ui/Chip";
import { CopyField } from "../../components/ui/CopyField";
import { DataTable } from "../../components/ui/DataTable";
import { Dialog } from "../../components/ui/Dialog";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { Note } from "../../components/ui/Note";
import { Panel } from "../../components/ui/Panel";
import { Skeleton } from "../../components/ui/Skeleton";
import { DeviceTag } from "../../components/ui/WhoTag";
import { absoluteTime, isDue, relativeTime, shortDate } from "../../lib/format";
import { useI18n } from "../../lib/i18n";
import { PRODUCT_NAME } from "../../lib/product-name";
import { ErrorText } from "../../components/ui/ErrorText";

const SOON_MS = 7 * 86_400_000;

function ConnectSteps() {
  const { t } = useI18n();
  const origin = window.location.origin;
  return (
    <div className="steps">
      <span><b>1</b><span className="grow">{t("In a terminal, once per computer:", "Trong terminal, một lần cho mỗi máy:")}
        <CopyField label={t("Command", "Lệnh")} value={`claude mcp add --transport http --scope user dev-hub ${origin}/mcp`} /></span></span>
      <span><b>2</b><span>{t("In Claude Code run", "Trong Claude Code chạy")} <code>/mcp</code>, {t("pick dev-hub, Authenticate: the browser opens the connect page.", "chọn dev-hub, Authenticate: trình duyệt mở trang kết nối.")}</span></span>
      <span><b>3</b><span className="grow">{t("For builds, logs and large files, sign the plugin's CLI in as well:", "Để đẩy build, log và tệp lớn, đăng nhập cả CLI của plugin:")}
        <CopyField label={t("CLI command", "Lệnh CLI")} value={`devhub login ${origin}`} /></span></span>
    </div>
  );
}

export function DevicesPage() {
  const { t, lang } = useI18n();
  const me = useMe().data;
  const devices = useMyDevices();
  const revoke = useRevokeDevice();
  const [connecting, setConnecting] = useState(false);
  const [revoking, setRevoking] = useState<Device | null>(null);
  const when = (iso: string | null | undefined) => iso
    ? <time className="mono xs" title={absoluteTime(iso, lang)}>{relativeTime(iso, new Date(), lang)}</time> : <span className="faint">–</span>;
  return (
    <>
      <TopBar crumbs={[t("My devices", "Thiết bị của tôi")]}>
        <Button size="sm" variant="ink" icon="plus" onClick={() => setConnecting(true)}>{t("Connect a device", "Kết nối thiết bị")}</Button>
      </TopBar>
      <div className="page"><div className="page-in">
        <div className="page-head"><div className="grow">
          <h1>{t("My devices", "Thiết bị của tôi")}</h1>
          <p className="sub">{t("Each computer where Claude Code or the CLI works as you. A device has no rights of its own: it works with your role in each project. Only you see this list.",
            "Mỗi máy tính nơi Claude Code hoặc CLI làm việc với tài khoản của bạn. Thiết bị không có quyền riêng: nó làm việc với vai trò của bạn trong từng project. Chỉ bạn thấy danh sách này.")}</p></div></div>
        {revoke.error && <Note tone="fail"><ErrorText error={revoke.error} /></Note>}
        {devices.isPending ? <Skeleton lines={4} /> : devices.isError ? <ErrorState error={devices.error} onRetry={() => devices.refetch()} />
          : devices.data.length === 0 ? (
            <Panel>
              <EmptyState icon="laptop" title={t("No device yet", "Chưa có thiết bị nào")}>
                {t(`Connect Claude Code on your computer. The browser opens a ${PRODUCT_NAME} page; you name the device and allow it.`, `Kết nối Claude Code trên máy của bạn. Trình duyệt mở trang ${PRODUCT_NAME}, bạn đặt tên thiết bị và cho phép.`)}</EmptyState>
              <ConnectSteps />
            </Panel>
          ) : (
            <Panel flush title={`${t("Connected", "Đang kết nối")} · ${devices.data.length}`}>
              <DataTable<Device> label={t("My devices", "Thiết bị của tôi")} rows={devices.data} rowKey={(d) => d.id} columns={[
                { key: "name", header: t("Device", "Thiết bị"), cell: (d) => <DeviceTag name={d.name} /> },
                { key: "clients", header: t("Client", "Ứng dụng"), className: "wrap", cell: (d) => <span className="small">{d.clients.join(", ") || "–"}</span> },
                { key: "created", header: t("Connected", "Kết nối"), cell: (d) => <time className="mono xs" title={absoluteTime(d.created_at, lang)}>{shortDate(d.created_at, lang)}</time> },
                { key: "used", header: t("Last used", "Dùng gần nhất"), cell: (d) => when(d.last_used_at) },
                { key: "project", header: t("Last project", "Project gần nhất"), cell: (d) => <span className="mono small">{d.last_project ?? "–"}</span> },
                { key: "expires", header: t("Expires if unused", "Hết hạn nếu không dùng"), cell: (d) => !d.expires_at ? <Chip tone="wait" square>{t("must connect again", "cần kết nối lại")}</Chip>
                  : isDue(d.expires_at, SOON_MS) ? <Chip tone="wait" square>{relativeTime(d.expires_at, new Date(), lang)}</Chip> : when(d.expires_at) },
                { key: "act", header: "", cell: (d) => <div style={{ textAlign: "right" }}><Button size="sm" variant="ghost" className="danger"
                  aria-label={`${t("Revoke", "Thu hồi")} ${d.name}`} onClick={() => setRevoking(d)}>{t("Revoke", "Thu hồi")}</Button></div> },
              ]} />
              <p className="xs muted" style={{ padding: "8px 12px", borderTop: "1px solid var(--line)" }}>{t("A device renews itself while it is used. Lost one? Revoke it: it is cut off at its next call.",
                "Thiết bị được gia hạn tự động khi còn dùng. Mất máy? Thu hồi ngay: thiết bị bị ngắt ở lần gọi tiếp theo.")}</p>
            </Panel>
          )}
      </div></div>
      <Dialog open={connecting} onOpenChange={setConnecting} title={t("Connect a device", "Kết nối một thiết bị")}><ConnectSteps /></Dialog>
      <Dialog open={revoking !== null} onOpenChange={(o) => !o && setRevoking(null)} title={`${t("Revoke", "Thu hồi")} ${revoking?.name ?? ""}?`}
        footer={<><Button onClick={() => setRevoking(null)}>{t("Cancel", "Huỷ")}</Button>
          <Button variant="ink" className="danger-fill" disabled={revoke.isPending}
            onClick={() => revoking && revoke.mutate(revoking.id, { onSettled: () => setRevoking(null) })}>{t("Revoke", "Thu hồi")}</Button></>}>
        <p className="small">{t("Every client on this device loses access at its next call. Files, builds and runs it pushed stay, credited to", "Mọi ứng dụng trên thiết bị này mất quyền ở lần gọi tiếp theo. Tệp, build và run nó đã đẩy vẫn còn, ghi là")} <b>{me?.name} @ {revoking?.name}</b>.</p>
        <p className="xs muted">{t("To use it again, sign in from that device again.", "Muốn dùng lại: đăng nhập lại từ thiết bị đó.")}</p>
      </Dialog>
    </>
  );
}
