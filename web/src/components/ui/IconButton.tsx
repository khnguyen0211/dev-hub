// Square icon-only button; the label is required (accessible name and tooltip text).
import type { ButtonHTMLAttributes } from "react";
import { Icon, type IconName } from "./Icon";

type Props = Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children"> & {
  icon: IconName;
  label: string;
  variant?: "default" | "ghost" | "ink";
  pressed?: boolean;
};

export function IconButton({ icon, label, variant = "default", pressed, className, type = "button", ...rest }: Props) {
  const classes = ["btn", "icon-only", variant !== "default" && variant, className].filter(Boolean).join(" ");
  return (
    <button type={type} className={classes} aria-label={label} title={label} aria-pressed={pressed} {...rest}>
      <Icon name={icon} />
    </button>
  );
}
