// Sign in (owner). Same look as the app: the brand, one panel, the server's error message on failure.
import { useState, type FormEvent } from "react";
import { useLocation, useNavigate } from "react-router";
import { useLogin } from "../../api/use-session";
import { Button } from "../../components/ui/Button";
import { Input } from "../../components/ui/Input";
import { Note } from "../../components/ui/Note";
import { Seg } from "../../components/ui/Seg";
import { useI18n, type Lang } from "../../lib/i18n";

export function LoginPage() {
  const { t, lang, setLang } = useI18n();
  const login = useLogin();
  const navigate = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from ?? "/";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const submit = (event: FormEvent) => {
    event.preventDefault();
    login.mutate({ email, password }, { onSuccess: () => navigate(from, { replace: true }) });
  };
  return (
    <div className="login dotgrid">
      <form className="panel login-card" onSubmit={submit} aria-label={t("Sign in", "Đăng nhập")}>
        <div className="panel-h">
          <svg width="18" height="18" viewBox="0 0 16 16" aria-hidden="true">
            <rect x="1" y="3" width="4" height="10" fill="var(--dev)" /><rect x="6" y="1" width="4" height="14" fill="var(--ink)" />
            <rect x="11" y="5" width="4" height="8" fill="var(--test)" />
          </svg>
          <b className="mono">dev-hub</b>
          <div className="grow" />
          <Seg<Lang> mini label={t("Language", "Ngôn ngữ")} value={lang} onChange={setLang}
            options={[{ value: "en", label: "EN" }, { value: "vi", label: "VI" }]} />
        </div>
        <div className="panel-b col" style={{ gap: 14 }}>
          <div>
            <h1>{t("Sign in", "Đăng nhập")}</h1>
            <p className="muted small" style={{ marginTop: 4 }}>
              {t("Project files, builds and runs shared by your machines.", "Tệp dự án, build và run chia sẻ giữa các máy.")}
            </p>
          </div>
          {login.error && <Note tone="fail">{login.error.message}</Note>}
          <Input label={t("Email", "Email")} type="email" autoComplete="username" required value={email}
            onChange={(e) => setEmail(e.target.value)} autoFocus />
          <Input label={t("Password", "Mật khẩu")} type="password" autoComplete="current-password" required
            value={password} onChange={(e) => setPassword(e.target.value)} />
          <Button type="submit" variant="ink" disabled={login.isPending}>
            {login.isPending ? t("Signing in…", "Đang đăng nhập…") : t("Sign in", "Đăng nhập")}
          </Button>
        </div>
      </form>
    </div>
  );
}
