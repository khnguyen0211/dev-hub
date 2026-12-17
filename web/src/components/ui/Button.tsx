// Button: default (outlined), ink (primary), ghost and danger variants; sm size. Mockup class `.btn`.
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Icon, type IconName } from "./Icon";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "default" | "ink" | "ghost" | "danger";
  size?: "md" | "sm";
  icon?: IconName;
  children?: ReactNode;
};

export function Button({ variant = "default", size = "md", icon, className, children, type = "button", ...rest }: Props) {
  const classes = ["btn", variant !== "default" && variant, size === "sm" && "sm", className].filter(Boolean).join(" ");
  return (
    <button type={type} className={classes} {...rest}>
      {icon && <Icon name={icon} small={size === "sm"} />}
      {children}
    </button>
  );
}
