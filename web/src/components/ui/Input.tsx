// Text input with optional leading icon and label. Mockup classes `.input`, `.with-icon`, `.field`.
import { forwardRef, useId, type InputHTMLAttributes } from "react";
import { Icon, type IconName } from "./Icon";

type Props = InputHTMLAttributes<HTMLInputElement> & { icon?: IconName; label?: string; hint?: string };

export const Input = forwardRef<HTMLInputElement, Props>(function Input({ icon, label, hint, className, id, ...rest }, ref) {
  const autoId = useId();
  const inputId = id ?? autoId;
  const field = (
    <div className={icon ? "with-icon" : undefined}>
      {icon && <Icon name={icon} small />}
      <input ref={ref} id={inputId} className={["input", className].filter(Boolean).join(" ")} {...rest} />
    </div>
  );
  if (!label) return field;
  return (
    <div className="field">
      <label htmlFor={inputId}>{label}</label>
      {field}
      {hint && <span className="xs muted">{hint}</span>}
    </div>
  );
});
