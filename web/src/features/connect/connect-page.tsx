// A client (Claude Code, the devhub CLI) asks to work as the signed-in user (mockup connect.html, OAuth): sign in in
// place, name the device, allow or deny. The browser then returns to the client's own address on this computer.
import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { useConnectRequest, useDecideConnect } from "../../api/use-connect";
import { useMe } from "../../api/use-session";
import { Button } from "../../components/ui/Button";
import { ErrorState } from "../../components/ui/ErrorState";
import { Icon } from "../../components/ui/Icon";
import { Skeleton } from "../../components/ui/Skeleton";
import { useT } from "../../lib/i18n";
import { SignInForm } from "../auth/sign-in-form";
import { SignInCard, SignInFrame } from "../auth/sign-in-frame";
import { AllowForm } from "./allow-form";
import { ConnectStage } from "./connect-stage";

type Decision = { device: string | null; redirectTo: string };

/** `leave` hands the browser back to the client; tests replace it. */
export function ConnectPage({ leave = (url: string) => window.location.assign(url) }: { leave?: (url: string) => void }) {
  const t = useT();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const request = params.get("request") ?? "";
  const me = useMe();
  const asked = useConnectRequest(request, Boolean(me.data));
  const decide = useDecideConnect(request);
  const [device, setDevice] = useState<string | null>(null);
  const [done, setDone] = useState<Decision | null>(null);
  const view = asked.data;
  const client = view?.client_name ?? t("The client", "Ứng dụng");
  const name = device ?? view?.suggested_device ?? "";

  const answer = (chosen: string | null) => decide.mutate(chosen, {
    onSuccess: (redirectTo) => { setDone({ device: chosen, redirectTo }); leave(redirectTo); },
  });

  const card = () => {
    if (me.isPending || (me.data && request && asked.isPending)) return <Skeleton lines={5} />;
    if (done) {
      return done.device !== null ? (
        <SignInCard icon="check" label={t("Connected", "Đã kết nối")} title={t("You can close this tab", "Bạn có thể đóng tab này")}
          lead={<><b>{me.data?.name} @ {done.device}</b> {t("is connected.", "đã kết nối.")} {client} {t("is ready.", "đã sẵn sàng.")}</>}>
          <p className="small muted">{t("Nothing happened in the client?", "Ứng dụng chưa phản hồi?")} <a href={done.redirectTo}>{t("Hand over again", "Gửi lại")}</a></p>
          <Button className="go" onClick={() => navigate("/devices")}><span>{t("See my devices", "Xem thiết bị của tôi")}</span><Icon name="right" small /></Button>
        </SignInCard>
      ) : (
        <SignInCard icon="x" label={t("Denied", "Đã từ chối")} title={t("Not connected", "Không kết nối")}
          lead={<>{client} {t("got no access. Start the sign-in there again if you change your mind.", "không nhận được quyền nào. Đăng nhập lại từ đó nếu đổi ý.")}</>} />
      );
    }
    if (request && !me.data) {
      return (
        <SignInCard icon="lock" label={t("Sign in to continue", "Đăng nhập để tiếp tục")} title={t("Sign in", "Đăng nhập")}
          lead={t("A client on this computer is waiting. After signing in you name the device and allow it.", "Một ứng dụng trên máy này đang chờ. Sau khi đăng nhập bạn đặt tên thiết bị và cho phép.")}
          foot={<><Icon name="users" small /><span>{t("No account? Ask a project owner to invite your e-mail.", "Chưa có tài khoản? Nhờ owner của một project mời email của bạn.")}</span></>}>
          <SignInForm />
        </SignInCard>
      );
    }
    if (asked.isError) return <ErrorState error={asked.error} onRetry={() => asked.refetch()} />;
    if (!me.data || !view) {
      return (
        <SignInCard icon="alert" label={t("Invalid request", "Yêu cầu không hợp lệ")} title={t("This link cannot connect anything", "Không thể kết nối từ link này")}
          lead={<>{t("The request expired or was already used. Nothing was granted. Start the sign-in again: ", "Yêu cầu đã hết hạn hoặc đã dùng rồi. Không có gì được cấp. Đăng nhập lại: ")}
            <code>/mcp</code> {t("in Claude Code, or", "trong Claude Code, hoặc")} <code>devhub login</code>.</>} />
      );
    }
    return <AllowForm view={view} me={me.data} device={name} onDevice={setDevice} error={decide.error} busy={decide.isPending} onAnswer={answer} />;
  };

  return (
    <SignInFrame label={t("What is connecting", "Ứng dụng đang kết nối")} stageFoot={["OAuth 2.1", "MCP /mcp", window.location.host]}
      stage={<ConnectStage client={view?.client_name} host={view?.redirect_host} user={me.data?.name} device={name} />}
      note={t("Devices work with your rights", "Thiết bị làm việc bằng quyền của bạn")}>{card()}</SignInFrame>
  );
}
