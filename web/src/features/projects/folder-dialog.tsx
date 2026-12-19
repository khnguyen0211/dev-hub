// New or edited project folder. "Browse…" picks a folder on this computer and fills its name, file types and
// sub-folders (lib/folder-scan.ts); only names are read, files are pushed later with the CLI or an agent.
import { useState } from "react";
import { Button } from "../../components/ui/Button";
import { Dialog } from "../../components/ui/Dialog";
import { Input } from "../../components/ui/Input";
import { Note } from "../../components/ui/Note";
import { pickFolder, type ScannedFolder } from "../../lib/folder-scan";
import { countOf } from "../../lib/format";
import { useT } from "../../lib/i18n";
import { ErrorText } from "../../components/ui/ErrorText";

export type FolderDraft = {
  id?: string; path: string; description: string; types: string; open: boolean;
  subfolders: ScannedFolder[]; withSubfolders: boolean; truncated: boolean;
};
export const emptyDraft: FolderDraft = { path: "", description: "", types: "", open: false, subfolders: [], withSubfolders: true, truncated: false };

export function FolderDialog({ draft, setDraft, onSave, busy, error }: {
  draft: FolderDraft | null; setDraft: (d: FolderDraft | null) => void; onSave: () => void; busy: boolean; error: Error | null;
}) {
  const t = useT();
  const [scanning, setScanning] = useState(false);
  const browse = async () => {
    if (!draft) return;
    setScanning(true);
    try {
      const scan = await pickFolder();
      if (scan) setDraft({ ...draft, path: scan.name, types: scan.extensions.join(" "), subfolders: scan.subfolders, truncated: scan.truncated, withSubfolders: true });
    } finally { setScanning(false); }
  };
  const subs = draft?.subfolders ?? [];
  return (
    <Dialog open={draft !== null} onOpenChange={(open) => !open && setDraft(null)}
      title={draft?.id ? t("Edit folder", "Sửa thư mục") : t("New folder", "Thư mục mới")}
      footer={<><Button onClick={() => setDraft(null)}>{t("Cancel", "Huỷ")}</Button>
        <Button variant="ink" onClick={onSave} disabled={busy || !draft?.path.trim()}>{t("Save", "Lưu")}</Button></>}>
      {draft && <>
        {error && <Note tone="fail"><ErrorText error={error} /></Note>}
        <div className="row" style={{ gap: 8, alignItems: "flex-end" }}>
          <div className="grow">
            <Input label={t("Path", "Đường dẫn")} value={draft.path} disabled={Boolean(draft.id)} placeholder="bench-notes"
              onChange={(e) => setDraft({ ...draft, path: e.target.value })} />
          </div>
          {!draft.id && <Button icon="folder" onClick={browse} disabled={scanning} style={{ height: 34 }}
            title={t("Pick a folder on this computer: its name, file types and sub-folders fill the form", "Chọn một thư mục trên máy: tên, loại tệp và thư mục con được điền sẵn")}>
            {scanning ? t("Reading…", "Đang đọc…") : t("Browse…", "Chọn…")}</Button>}
        </div>
        <div className="field">
          <label htmlFor="folder-desc">{t("Description (agents read it to choose where a file goes)", "Mô tả (agent đọc để chọn nơi đặt tệp)")}</label>
          <textarea id="folder-desc" className="input" rows={3} value={draft.description}
            onChange={(e) => setDraft({ ...draft, description: e.target.value })} />
        </div>
        <Input label={t("Allowed types (empty = any)", "Loại tệp cho phép (trống = mọi loại)")} placeholder=".md .txt" value={draft.types}
          onChange={(e) => setDraft({ ...draft, types: e.target.value })} />
        <label className="row small"><input type="checkbox" checked={draft.open} onChange={(e) => setDraft({ ...draft, open: e.target.checked })} />
          {t("Open: members may create sub-folders inside", "Mở: member được tạo thư mục con bên trong")}</label>
        {subs.length > 0 && <div className="col" style={{ gap: 6 }}>
          <label className="row small"><input type="checkbox" checked={draft.withSubfolders}
            onChange={(e) => setDraft({ ...draft, withSubfolders: e.target.checked })} />
            {t(`Also create its ${countOf(subs.length, "sub-folder", "sub-folders")}`, `Tạo luôn ${subs.length} thư mục con`)}</label>
          {draft.withSubfolders && <ul className="mono xs muted folder-preview">
            {subs.map((s) => <li key={s.path}>{draft.path.trim() || "…"}/{s.path}/ <span className="faint">{s.extensions.join(" ") || t("any type", "mọi loại")}</span></li>)}
          </ul>}
        </div>}
        {draft.truncated && <Note tone="wait">{t("The folder is large: only its first 5,000 entries were read.", "Thư mục lớn: chỉ đọc 5.000 mục đầu tiên.")}</Note>}
        {!draft.id && <p className="xs muted">{t("Only names are read; no file is uploaded. Push files later with devhub push or your agent.",
          "Chỉ đọc tên; không tệp nào được tải lên. Đẩy tệp sau bằng devhub push hoặc agent.")}</p>}
      </>}
    </Dialog>
  );
}
