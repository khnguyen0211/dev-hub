// A failed query: the server's cause, its fix and code (ADR 0014), and a retry.
import { useT } from "../../lib/i18n";
import { Button } from "./Button";
import { ErrorText } from "./ErrorText";
import { Note } from "./Note";

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const t = useT();
  return (
    <div style={{ padding: 14 }}>
      <Note tone="fail">
        <div className="row wrap">
          <div className="grow"><ErrorText error={error} code /></div>
          {onRetry && <Button size="sm" onClick={onRetry}>{t("Retry", "Thử lại")}</Button>}
        </div>
      </Note>
    </div>
  );
}
