// The e-mail and password form, used by the sign-in page and, in place, by the connect page. Errors are the server's
// own messages; a wrong password clears the field and puts the focus back on it.
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useLogin } from "../../api/use-session";
import { Button } from "../../components/ui/Button";
import { Icon } from "../../components/ui/Icon";
import { Input } from "../../components/ui/Input";
import { Note } from "../../components/ui/Note";
import { ApiError } from "../../lib/api";
import { useI18n } from "../../lib/i18n";
import { loginErrorText } from "./login-error-text";
import { PasswordField } from "./password-field";

export function SignInForm({ onSignedIn }: { onSignedIn?: () => void }) {
  const { t, lang } = useI18n();
  const login = useLogin();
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
      onSuccess: () => onSignedIn?.(),
      onError: (failure) => { if (failure instanceof ApiError && failure.status === 401) setPassword(""); },
    });
  };
  return (
    <form className="col" style={{ gap: 16 }} onSubmit={submit} aria-label={t("Sign in", "Đăng nhập")}>
      {error && <Note tone={limited ? "wait" : "fail"}>{loginErrorText(error, lang)}</Note>}
      <Input label="Email" icon="users" type="email" autoComplete="username" required value={email}
        onChange={(e) => setEmail(e.target.value)} autoFocus />
      <PasswordField ref={passwordInput} value={password} onChange={setPassword} invalid={wrong} />
      <Button type="submit" variant="ink" className="go" disabled={login.isPending} aria-busy={login.isPending || undefined}>
        <span>{login.isPending ? t("Signing in…", "Đang đăng nhập…") : t("Sign in", "Đăng nhập")}</span>
        {login.isPending
          ? <span className="spin" aria-hidden="true" />
          : <span className="row" style={{ gap: 8 }}><span className="kb" aria-hidden="true">Enter</span><Icon name="right" small /></span>}
      </Button>
    </form>
  );
}
