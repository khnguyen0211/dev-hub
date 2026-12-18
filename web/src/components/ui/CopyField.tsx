// A value to copy: a command or a link, with its button. Mockup `.copy`.
import { useState } from "react";
import { useT } from "../../lib/i18n";
import { Button } from "./Button";

export function CopyField({ value, label }: { value: string; label: string }) {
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
  return (
    <div className="copy">
      <code title={value} aria-label={label}>{value}</code>
      <Button size="sm" icon={state === "copied" ? "check" : "copy"} onClick={copy} aria-live="polite">
        {state === "copied" ? t("Copied", "Đã copy") : state === "failed" ? t("Select it", "Hãy bôi chọn") : t("Copy", "Copy")}
      </Button>
    </div>
  );
}
