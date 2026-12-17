// A failed query: the server's message (it says what to do) and a retry.
import { ApiError } from "../../lib/api";
import { useT } from "../../lib/i18n";
import { Button } from "./Button";
import { Note } from "./Note";

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const t = useT();
  const message = error instanceof Error ? error.message : t("Something went wrong.", "Đã có lỗi.");
  const code = error instanceof ApiError ? error.code : undefined;
  return (
    <div style={{ padding: 14 }}>
      <Note tone="fail">
        <div className="row wrap">
          <span className="grow">{message}{code && <span className="faint mono"> · {code}</span>}</span>
          {onRetry && <Button size="sm" onClick={onRetry}>{t("Retry", "Thử lại")}</Button>}
        </div>
      </Note>
    </div>
  );
}
