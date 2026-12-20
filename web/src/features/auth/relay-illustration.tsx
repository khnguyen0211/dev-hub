// The sign-in stage (mockup round 5, login.html): what the hub carries, drawn as the relay dev → hub → test.
// An illustration with sample names, labelled as such: nothing from the server is shown before sign-in.
import { Chip } from "../../components/ui/Chip";
import { Icon, type IconName } from "../../components/ui/Icon";
import { LineageChip } from "../../components/ui/LineageChip";
import { WhoTag } from "../../components/ui/WhoTag";
import { useI18n } from "../../lib/i18n";
import { PRODUCT_NAME } from "../../lib/product-name";

function RelayDiagram({ label }: { label: string }) {
  return (
    <svg viewBox="0 0 720 196" role="img" aria-label={label}>
      <path className="login-wire dev" d="M180 98H290" />
      <path className="login-wire test" d="M430 98H540" />
      <g className="login-node">
        <rect className="box" x="20" y="62" width="160" height="72" /><rect x="20" y="62" width="4" height="72" fill="var(--dev)" />
        <text className="role" x="38" y="86">owner · dev</text><text x="38" y="112">dev-pc</text>
      </g>
      <g className="login-node hub">
        <rect className="box" x="290" y="62" width="140" height="72" />
        <text className="role" x="306" y="86">hub</text><text x="306" y="112">{PRODUCT_NAME}</text>
        <rect x="398" y="74" width="8" height="8" fill="var(--dev)" /><rect x="410" y="74" width="8" height="8" fill="var(--test)" />
      </g>
      <g className="login-node">
        <rect className="box" x="540" y="62" width="160" height="72" /><rect x="696" y="62" width="4" height="72" fill="var(--test)" />
        <text className="role" x="556" y="86">member · test</text><text x="556" y="112">test-rig-1</text>
      </g>
      <g className="login-pk dev a"><rect x="190" y="26" width="90" height="22" /><text x="200" y="41">files r14 →</text></g>
      <g className="login-pk dev b"><rect x="440" y="26" width="98" height="22" /><text x="450" y="41">build 0.4.2 →</text></g>
      <g className="login-pk pass c"><rect x="182" y="150" width="104" height="22" /><text x="192" y="165">← run #12 pass</text></g>
    </svg>
  );
}

const FACTS: { icon: IconName; title: [string, string]; text: [string, string] }[] = [
  { icon: "folder", title: ["Structure set by the owner", "Cấu trúc do owner đặt"],
    text: ["Users join by invitation, as owner or member.", "Người được mời theo email, vai trò owner hoặc member."] },
  { icon: "plug", title: ["Agents over MCP", "Agent qua MCP"],
    text: ["Each user connects their devices through the browser; each one revocable.", "Mỗi người kết nối thiết bị của mình qua trình duyệt; thu hồi được từng thiết bị."] },
  { icon: "server", title: ["On your server", "Trên server của bạn"],
    text: ["Postgres and blobs on your VPS; nothing leaves it.", "Postgres và blob trên VPS của bạn; không gửi đi đâu."] },
];

export function RelayIllustration() {
  const { t, lang } = useI18n();
  return (
    <div className="login-stage-body">
      <div className="col" style={{ gap: 14 }}>
        <span className="lbl">{t("Self-hosted context hub", "Hub ngữ cảnh tự host")}</span>
        {lang === "vi" ? (
          <h2 className="login-claim">Tệp, build và run, chuyển từ máy <span className="k dev">dev</span> sang máy <span className="k test">test</span>.</h2>
        ) : (
          <h2 className="login-claim">Files, builds and runs, relayed from <span className="k dev">dev</span> to <span className="k test">test</span>.</h2>
        )}
        <p className="login-sub">
          {t("The dev machine pushes project files and builds. The test machine pulls a build and pushes the run with its logs. The Claude Code agent on each machine reads the same source.",
            "Máy dev đẩy tệp dự án và build. Máy test kéo build về và đẩy run kèm log. Agent Claude Code ở mỗi máy đọc cùng một nguồn.")}
        </p>
      </div>

      <figure className="login-relay">
        <div className="login-relay-h">
          <span className="lbl">{t("Lineage: files revision → build → run", "Phả hệ: revision → build → run")}</span>
          <span className="grow" /><span className="live">{t("illustration", "minh họa")}</span>
        </div>
        <RelayDiagram label={t(`dev-pc pushes files revision 14 and build 0.4.2 through ${PRODUCT_NAME} to test-rig-1, which sends run 12 back`,
          `dev-pc đẩy revision 14 và build 0.4.2 qua ${PRODUCT_NAME} tới test-rig-1, máy này gửi lại run 12`)} />
        <figcaption className="login-relay-f">
          <LineageChip links={[{ kind: "rev", value: "r14" }, { kind: "build", value: "0.4.2" }, { kind: "run", value: "#12" }]} />
          <Chip tone="pass" square>pass</Chip><span className="grow" />
          <WhoTag who="An Tran @ dev-pc" tone="dev" /><WhoTag who="Binh Le @ test-rig-1" tone="test" />
        </figcaption>
      </figure>

      <div className="login-facts">
        {FACTS.map((fact) => (
          <div key={fact.icon}>
            <b><Icon name={fact.icon} small />{t(...fact.title)}</b>
            <span>{t(...fact.text)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
