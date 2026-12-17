// Sign in (owner), mockup round 5 `login.html`: the relay stage on the left, the form on the right. Errors are the
// server's own messages; a wrong password clears the field and puts the focus back on it.
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useLocation, useNavigate } from "react-router";
import { useLogin, useMeta, useReady } from "../../api/use-session";
import { BrandMark } from "../../components/layout/BrandMark";
import { PreferenceControls } from "../../components/layout/PreferenceControls";
import { Button } from "../../components/ui/Button";
import { Chip } from "../../components/ui/Chip";
import { Icon } from "../../components/ui/Icon";
import { Input } from "../../components/ui/Input";
import { Note } from "../../components/ui/Note";
import { ApiError } from "../../lib/api";
import { useI18n } from "../../lib/i18n";
import { loginErrorText } from "./login-error-text";
import { PasswordField } from "./password-field";
import { RelayIllustration } from "./relay-illustration";

function ReadyChip() {
  const { t } = useI18n();
  const ready = useReady();
  if (ready.isPending) return <Chip tone="wait" square>{t("checking server", "đang kiểm tra server")}</Chip>;
  if (ready.isError) return <Chip tone="fail" square title={ready.error.message}>{t("server not ready", "server chưa sẵn sàng")}</Chip>;
  return <Chip tone="pass" square>{t("server ready", "server sẵn sàng")}</Chip>;
}

export function LoginPage() {
  const { t, lang } = useI18n();
  const login = useLogin();
  const version = useMeta().data?.server_version;
  const navigate = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from ?? "/";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const passwordInput = useRef<HTMLInputElement>(null);
  const error = login.error;
  const limited = error instanceof ApiError && error.status === 429;
  const wrong = error instanceof ApiError && error.status === 401;
  useEffect(() => {
    if (wrong) passwordInput.current?.focus();
  }, [wrong, error]);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    login.mutate({ email, password }, {
      onSuccess: () => navigate(from, { replace: true }),
      onError: (failure) => { if (failure instanceof ApiError && failure.status === 401) setPassword(""); },
    });
  };

  return (
    <div className="login-page">
      <section className="login-stage dotgrid" aria-label={t("About dev-hub", "Về dev-hub")}>
        <div className="login-brand"><BrandMark size={22} /><b>dev-hub</b>{version && <span className="ver">{version}</span>}</div>
        <RelayIllustration />
        <div className="login-stage-foot"><span>self-hosted</span><span>·</span><span>REST /api/v1</span><span>·</span><span>MCP /mcp</span></div>
      </section>

      <main className="login-side">
        <div className="login-side-top"><PreferenceControls /></div>
        <div className="login-side-body">
          <form className="panel login-card" onSubmit={submit} aria-labelledby="login-title">
            <div className="panel-h">
              <Icon name="lock" small /><span className="lbl">{t("Owner sign-in", "Owner đăng nhập")}</span>
              <span className="grow" /><ReadyChip />
            </div>
            <div className="panel-b">
              <div>
                <h1 id="login-title">{t("Sign in", "Đăng nhập")}</h1>
                <p className="lead">{t("Review the files, builds and runs your machines shared.", "Xem tệp, build và run mà các máy của bạn đã chia sẻ.")}</p>
              </div>
              {error && <Note tone={limited ? "wait" : "fail"}>{loginErrorText(error, lang)}</Note>}
              <Input label={t("Email", "Email")} icon="users" type="email" autoComplete="username" required value={email}
                onChange={(e) => setEmail(e.target.value)} autoFocus />
              <PasswordField ref={passwordInput} value={password} onChange={setPassword} invalid={wrong} />
              <Button type="submit" variant="ink" className="go" disabled={login.isPending} aria-busy={login.isPending || undefined}>
                <span>{login.isPending ? t("Signing in…", "Đang đăng nhập…") : t("Sign in", "Đăng nhập")}</span>
                {login.isPending
                  ? <span className="spin" aria-hidden="true" />
                  : <span className="row" style={{ gap: 8 }}><span className="kb" aria-hidden="true">Enter</span><Icon name="right" small /></span>}
              </Button>
            </div>
            <div className="login-card-foot">
              <Icon name="bot" small />
              <span>{t("Agents and machines don't sign in here: they use a ", "Agent và máy không đăng nhập ở đây: chúng dùng ")}
                <code>DEVHUB_TOKEN</code>{t(" the owner creates in Projects.", " do owner tạo trong Projects.")}</span>
            </div>
          </form>
        </div>
        <div className="login-side-foot">
          <span>dev-hub {version ?? ""}</span><span>{t("Web sign-in is for the owner only", "Chỉ owner đăng nhập web")}</span>
        </div>
      </main>
    </div>
  );
}
