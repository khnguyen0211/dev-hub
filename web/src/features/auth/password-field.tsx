// Password input of the sign-in form: show/hide toggle and a Caps Lock hint (mockup round 5). Paste and password
// managers stay allowed (accessible authentication).
import { forwardRef, useId, useState, type KeyboardEvent } from "react";
import { Icon } from "../../components/ui/Icon";
import { useI18n } from "../../lib/i18n";

type Props = { value: string; onChange: (value: string) => void; invalid?: boolean };

export const PasswordField = forwardRef<HTMLInputElement, Props>(function PasswordField({ value, onChange, invalid }, ref) {
  const { t } = useI18n();
  const id = useId();
  const [shown, setShown] = useState(false);
  const [caps, setCaps] = useState(false);
  const watchCaps = (event: KeyboardEvent<HTMLInputElement>) => setCaps(event.getModifierState("CapsLock"));
  return (
    <div className={invalid ? "field bad" : "field"}>
      <label htmlFor={id}>{t("Password", "Mật khẩu")}</label>
      <div className="login-pw with-icon">
        <Icon name="key" small />
        <input ref={ref} id={id} className="input" type={shown ? "text" : "password"} autoComplete="current-password" required
          value={value} onChange={(e) => onChange(e.target.value)} onKeyDown={watchCaps} onKeyUp={watchCaps}
          onBlur={() => setCaps(false)} aria-invalid={invalid || undefined} aria-describedby={caps ? `${id}-caps` : undefined} />
        <button type="button" className="reveal" aria-pressed={shown} onClick={() => setShown(!shown)}
          aria-label={t("Show the typed text", "Hiện chữ đã gõ")}>
          <Icon name="eye" small />
        </button>
      </div>
      {caps && (
        <span id={`${id}-caps`} className="hint warn" role="status">
          <Icon name="alert" small />{t("Caps Lock is on", "Caps Lock đang bật")}
        </span>
      )}
    </div>
  );
});
