// Sign in (mockup plan 003 `login.html`): the relay stage on the left, the form on the right. Afterwards the
// invitations open when one waits, else the page asked for.
import { useLocation, useNavigate } from "react-router";
import { useLanding } from "../../api/use-invitations";
import { useReady } from "../../api/use-session";
import { Chip } from "../../components/ui/Chip";
import { Icon } from "../../components/ui/Icon";
import { useT } from "../../lib/i18n";
import { PRODUCT_NAME } from "../../lib/product-name";
import { RelayIllustration } from "./relay-illustration";
import { SignInForm } from "./sign-in-form";
import { SignInCard, SignInFrame } from "./sign-in-frame";

function ReadyChip() {
  const t = useT();
  const ready = useReady();
  if (ready.isPending) return <Chip tone="wait" square>{t("checking server", "đang kiểm tra server")}</Chip>;
  if (ready.isError) return <Chip tone="fail" square title={ready.error.message}>{t("server not ready", "server chưa sẵn sàng")}</Chip>;
  return <Chip tone="pass" square>{t("server ready", "server sẵn sàng")}</Chip>;
}

export function LoginPage() {
  const t = useT();
  const navigate = useNavigate();
  const landing = useLanding();
  const from = (useLocation().state as { from?: string } | null)?.from ?? "/";
  return (
    <SignInFrame label={t(`About ${PRODUCT_NAME}`, `Về ${PRODUCT_NAME}`)} stage={<RelayIllustration />}
      stageFoot={["self-hosted", "REST /api/v1", "MCP /mcp"]}
      note={t("No account? Ask a project owner to invite your e-mail.", "Chưa có tài khoản? Nhờ owner của một project mời email của bạn.")}>
      <SignInCard icon="lock" label={t("Sign in", "Đăng nhập")} aside={<ReadyChip />} title={t("Sign in", "Đăng nhập")}
        lead={t("Your projects, the invitations waiting for you and your connected devices.", "Xem project của bạn, lời mời đang chờ và các thiết bị đã kết nối.")}
        foot={<><Icon name="bot" small />
          <span>{t("Claude Code connects with this same account: ", "Claude Code kết nối bằng chính tài khoản này: ")}<code>claude mcp add</code>
            {t(" opens the browser, you sign in and press Allow.", " mở trình duyệt, bạn đăng nhập và bấm Cho phép.")}</span></>}>
        <SignInForm onSignedIn={() => { void landing(from).then((to) => navigate(to, { replace: true })); }} />
      </SignInCard>
    </SignInFrame>
  );
}
