// A value to copy: a command or a link, with its button (`iconOnly`: a small icon, the label in its name and tooltip).
// Mockup `.copy`.
import { useState } from "react";
import { useT } from "../../lib/i18n";
import { Button } from "./Button";
import { IconButton } from "./IconButton";

export function CopyField({ value, label, iconOnly }: { value: string; label: string; iconOnly?: boolean }) {
  const t = useT();
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setState("copied");
    } catch {
      setState("failed"); // no clipboard on plain http: the text stays selectable
    }
  };
  const status = state === "copied" ? t("Copied", "Đã copy") : state === "failed" ? t("Select it", "Hãy bôi chọn") : t("Copy", "Copy");
  const icon = state === "copied" ? "check" : "copy";
  return (
    <div className="copy">
      <code title={value} aria-label={label}>{value}</code>
      {iconOnly ? <IconButton icon={icon} label={status} variant="ghost" onClick={copy} aria-live="polite" />
        : <Button size="sm" icon={icon} onClick={copy} aria-live="polite">{status}</Button>}
    </div>
  );
}
