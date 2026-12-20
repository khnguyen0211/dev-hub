// The left side of the connect page: this device, the hub, and the user's badge on the wire (mockup connect.html).
import { WhoTag } from "../../components/ui/WhoTag";
import { initials } from "../../lib/format";
import { useT } from "../../lib/i18n";
import { PRODUCT_NAME } from "../../lib/product-name";

export function ConnectStage({ client, host, user, device }: { client?: string; host?: string; user?: string; device: string }) {
  const t = useT();
  const where = device || t("this device", "thiết bị này");
  const badge = `${user ?? t("you", "bạn")} @ ${where}`;
  return (
    <div className="login-stage-body">
      <div className="col" style={{ gap: 14 }}>
        <span className="lbl">{t("Agent sign-in", "Kết nối agent")}</span>
        <h2 className="login-claim">{client ?? t("A client", "Một ứng dụng")} {t("on", "trên")} <span className="k dev">{where}</span> {t("asks to work as you.", "muốn làm việc với tư cách của bạn.")}</h2>
        <p className="login-sub">{t("No token to copy, no environment variable. You sign in, name the device and allow it; the client gets your rights, and you can revoke it any time.",
          "Không token để copy, không biến môi trường. Bạn đăng nhập, đặt tên thiết bị và cho phép; ứng dụng nhận quyền của bạn, và bạn thu hồi được bất cứ lúc nào.")}</p>
      </div>
      <figure className="login-relay handshake">
        <div className="login-relay-h"><span className="lbl">{t("This device carries your badge", "Thiết bị này mang huy hiệu của bạn")}</span>
          <span className="grow" /><span className="live">{t("illustration", "minh họa")}</span></div>
        <svg viewBox="0 0 720 170" role="img" aria-label={t(`${where} connects to ${PRODUCT_NAME} as ${user ?? "you"}`, `${where} kết nối tới ${PRODUCT_NAME} với tư cách ${user ?? "bạn"}`)}>
          <path className="login-wire dev" d="M200 96H520" />
          <g className="login-node"><rect className="box" x="40" y="60" width="160" height="72" /><rect x="40" y="60" width="4" height="72" fill="var(--dev)" />
            <text className="role" x="58" y="84">{t("this device", "thiết bị này")}</text><text x="58" y="110">{device.slice(0, 17) || "…"}</text></g>
          <g className="login-node hub"><rect className="box" x="520" y="60" width="160" height="72" />
            <text className="role" x="536" y="84">hub</text><text x="536" y="110">{PRODUCT_NAME}</text></g>
          <g className="badge"><rect x="210" y="22" width="220" height="26" /><circle cx="226" cy="35" r="8" fill="var(--ink)" />
            <text className="ini" x="226" y="38" textAnchor="middle">{initials(user ?? "–")}</text><text x="240" y="40">{badge.length > 25 ? `${badge.slice(0, 24)}…` : badge}</text></g>
        </svg>
        <figcaption className="login-relay-f">
          {user && <WhoTag who={device ? `${user} @ ${device}` : user} tone="dev" />}<span className="grow" />
          {client && <span className="xs muted mono">{t("client", "ứng dụng")}: {client}{host && ` · ${host}`}</span>}
        </figcaption>
      </figure>
    </div>
  );
}
