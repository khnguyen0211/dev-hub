// Password input of the sign-in and join forms: show/hide toggle and a Caps Lock hint (mockup round 5). Paste and password
// managers stay allowed (accessible authentication).
import { forwardRef, useId, useState, type KeyboardEvent } from "react";
import { Icon } from "../../components/ui/Icon";
import { useI18n } from "../../lib/i18n";

type Props = { value: string; onChange: (value: string) => void; invalid?: boolean; /** A password to choose, not one to remember. */ isNew?: boolean };

export const PasswordField = forwardRef<HTMLInputElement, Props>(function PasswordField({ value, onChange, invalid, isNew }, ref) {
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
        <input ref={ref} id={id} className="input" type={shown ? "text" : "password"} autoComplete={isNew ? "new-password" : "current-password"} required minLength={isNew ? 12 : undefined}
          value={value} onChange={(e) => onChange(e.target.value)} onKeyDown={watchCaps} onKeyUp={watchCaps}
          onBlur={() => setCaps(false)} aria-invalid={invalid || undefined} aria-describedby={caps ? `${id}-caps` : isNew ? `${id}-rule` : undefined} />
        <button type="button" className="reveal" aria-pressed={shown} onClick={() => setShown(!shown)}
          aria-label={t("Show the typed text", "Hiện chữ đã gõ")}>
          <Icon name="eye" small />
        </button>
      </div>
      {isNew && <span id={`${id}-rule`} className="xs muted">{t("At least 12 characters.", "Ít nhất 12 ký tự.")}</span>}
      {caps && (
        <span id={`${id}-caps`} className="hint warn" role="status">
          <Icon name="alert" small />{t("Caps Lock is on", "Caps Lock đang bật")}
        </span>
      )}
    </div>
  );
});
