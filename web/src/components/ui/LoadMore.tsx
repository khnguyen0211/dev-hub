// The button under a list that has more rows than are loaded (plan 009 D5.9): nothing when all are here, busy while a page
// is on its way, and the server's words above the button when it failed. The loaded rows stay; pressing again tries again.
import { Button } from "./Button";
import { ErrorText } from "./ErrorText";
import { Note } from "./Note";
import { useT } from "../../lib/i18n";

export function LoadMore({ hasMore, pending, error, onLoad, label }: {
  hasMore: boolean; pending: boolean; error: unknown; onLoad: () => void; label: string;
}) {
  const t = useT();
  if (!hasMore) return null;
  return (
    <div className="load-more">
      {error != null && !pending && <Note tone="fail"><ErrorText error={error} /></Note>}
      <Button size="sm" disabled={pending} onClick={onLoad}>{pending ? t("Loading…", "Đang tải…") : label}</Button>
    </div>
  );
}
