// A run file as numbered lines, 400 per page, with a case-insensitive filter (server-side grep). Text only.
import { useState } from "react";
import { useLogSlice } from "../../api/use-builds-runs";
import { Button } from "../../components/ui/Button";
import { CodeView } from "../../components/ui/CodeView";
import { ErrorState } from "../../components/ui/ErrorState";
import { Icon } from "../../components/ui/Icon";
import { Input } from "../../components/ui/Input";
import { Skeleton } from "../../components/ui/Skeleton";
import { downloadUrl } from "../../lib/api";
import { useT } from "../../lib/i18n";

export function LogViewer({ project, run, file, isText }: { project: string; run: number; file: string; isText: boolean }) {
  const t = useT();
  const [grep, setGrep] = useState("");
  const [applied, setApplied] = useState("");
  const [from, setFrom] = useState(1);
  const slice = useLogSlice(project, isText ? run : undefined, file, from, applied);
  const href = downloadUrl(`/api/v1/projects/${encodeURIComponent(project)}/runs/${run}/files/${encodeURIComponent(file)}`);
  return (
    <>
      <div className="vbar">
        <form className="row" style={{ gap: 6 }} onSubmit={(e) => { e.preventDefault(); setFrom(1); setApplied(grep.trim()); }}>
          <Input icon="filter" placeholder={t("Only lines containing… (e.g. ERROR)", "Chỉ dòng chứa… (vd ERROR)")} value={grep}
            onChange={(e) => setGrep(e.target.value)} style={{ width: 260, height: 26 }} aria-label={t("Filter lines", "Lọc dòng")} />
          <Button size="sm" type="submit">{t("Filter", "Lọc")}</Button>
          {applied && <Button size="sm" variant="ghost" onClick={() => { setGrep(""); setApplied(""); setFrom(1); }}>{t("Clear", "Bỏ lọc")}</Button>}
        </form>
        <span className="grow" />
        {slice.data && <span className="mono xs muted">{slice.data.lines.length} / {slice.data.total_lines} {t("lines", "dòng")}</span>}
        <a className="btn sm icon-only" href={href} download aria-label={t("Download", "Tải về")} title={t("Download", "Tải về")}>
          <Icon name="download" small />
        </a>
      </div>
      <div className="scroll">
        {!isText ? <p className="small muted" style={{ padding: 14 }}>{t("Binary file: download it.", "Tệp nhị phân: hãy tải về.")}</p>
          : slice.isPending ? <Skeleton lines={12} />
          : slice.isError ? <ErrorState error={slice.error} onRetry={() => slice.refetch()} />
          : (
            <>
              <CodeView label={file} lines={slice.data.lines} highlightText={applied || undefined} />
              <div className="row" style={{ padding: "8px 14px", gap: 8 }}>
                {from > 1 && <Button size="sm" onClick={() => setFrom(1)}>{t("First lines", "Về đầu")}</Button>}
                {slice.data.next_from_line && (
                  <Button size="sm" onClick={() => setFrom(slice.data.next_from_line ?? 1)}>{t("Next 400 lines", "400 dòng tiếp")}</Button>
                )}
                {slice.data.lines.length === 0 && <span className="small muted">{t("No line matches.", "Không có dòng nào khớp.")}</span>}
              </div>
            </>
          )}
      </div>
    </>
  );
}
