// Project structure: folders with description, allowed types and the open flag. Only the owner shapes it
// (ADR 0005); the server refuses otherwise and the panel shows the server's message.
import { useState } from "react";
import type { Folder } from "../../api/types";
import { useCreateFolder, useDeleteFolder, useFolders, useUpdateFolder } from "../../api/use-projects";
import { Button } from "../../components/ui/Button";
import { Dialog } from "../../components/ui/Dialog";
import { ErrorState } from "../../components/ui/ErrorState";
import { Icon } from "../../components/ui/Icon";
import { Input } from "../../components/ui/Input";
import { Note } from "../../components/ui/Note";
import { Panel } from "../../components/ui/Panel";
import { Skeleton } from "../../components/ui/Skeleton";
import { useT } from "../../lib/i18n";
import { EmptyRow } from "../../components/ui/DataTable";

type Draft = { id?: string; path: string; description: string; types: string; open: boolean };
const empty: Draft = { path: "", description: "", types: "", open: false };

export function StructurePanel({ project, canManage }: { project: string; canManage: boolean }) {
  const t = useT();
  const folders = useFolders(project);
  const create = useCreateFolder(project);
  const update = useUpdateFolder(project);
  const remove = useDeleteFolder(project);
  const [draft, setDraft] = useState<Draft | null>(null);
  const error = create.error ?? update.error ?? remove.error;
  const save = () => {
    if (!draft) return;
    const extensions = draft.types.split(/[\s,]+/).filter(Boolean);
    const done = { onSuccess: () => setDraft(null) };
    if (draft.id) update.mutate({ id: draft.id, description: draft.description, allowed_extensions: extensions, is_open: draft.open }, done);
    else create.mutate({ path: draft.path, description: draft.description, allowed_extensions: extensions, is_open: draft.open }, done);
  };
  const edit = (f: Folder) => setDraft({ id: f.id, path: f.path, description: f.description, types: f.allowed_extensions.join(" "), open: f.is_open });
  return (
    <Panel flush title={t("Structure (folders)", "Cấu trúc (thư mục)")}
      actions={canManage && <Button size="sm" icon="plus" onClick={() => setDraft(empty)}>{t("Folder", "Thư mục")}</Button>}>
      {error && !draft && <div style={{ padding: 10 }}><Note tone="fail">{error.message}</Note></div>}
      {folders.isPending ? <Skeleton lines={4} /> : folders.isError ? <ErrorState error={folders.error} /> : (
        <table className="tbl" aria-label={t("Folders", "Thư mục")}>
          <thead><tr><th>{t("Folder", "Thư mục")}</th><th>{t("Description", "Mô tả")}</th><th>{t("Types", "Loại tệp")}</th><th /></tr></thead>
          <tbody>
            {!folders.data.some((f) => f.path) && <EmptyRow cols={4}>{t("No folder yet. Add one with + Folder, or run devhub init <name> --from . on an owner machine.", "Chưa có thư mục. Bấm + Thư mục, hoặc chạy devhub init <name> --from . trên máy owner.")}</EmptyRow>}
            {folders.data.filter((f) => f.path).map((f) => (
              <tr key={f.id}>
                <td className="mono">
                  <span className="row" style={{ gap: 6 }}>{f.path}/<span className={f.is_open ? "lk open" : "lk"}
                    title={f.is_open ? t("open: members may add sub-folders", "mở: member được thêm thư mục con") : t("owner only", "chỉ owner")}>
                    <Icon name={f.is_open ? "plus" : "lock"} small /></span></span>
                </td>
                <td className="small ellip" style={{ maxWidth: 360 }} title={f.description}>{f.description || <span className="faint">–</span>}</td>
                <td className="mono xs">{f.allowed_extensions.join(" ") || t("any", "mọi loại")}</td>
                <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                  {canManage && <>
                    <Button size="sm" variant="ghost" onClick={() => edit(f)}>{t("Edit", "Sửa")}</Button>
                    <Button size="sm" variant="ghost" className="danger" onClick={() => remove.mutate(f.id)}>{t("Delete", "Xoá")}</Button>
                  </>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <Dialog open={draft !== null} onOpenChange={(open) => !open && setDraft(null)}
        title={draft?.id ? t("Edit folder", "Sửa thư mục") : t("New folder", "Thư mục mới")}
        footer={<><Button onClick={() => setDraft(null)}>{t("Cancel", "Huỷ")}</Button>
          <Button variant="ink" onClick={save} disabled={create.isPending || update.isPending}>{t("Save", "Lưu")}</Button></>}>
        {draft && <>
          {error && <Note tone="fail">{error.message}</Note>}
          <Input label={t("Path", "Đường dẫn")} value={draft.path} disabled={Boolean(draft.id)} placeholder="bench-notes"
            onChange={(e) => setDraft({ ...draft, path: e.target.value })} />
          <div className="field">
            <label htmlFor="folder-desc">{t("Description (agents read it to choose where a file goes)", "Mô tả (agent đọc để chọn nơi đặt tệp)")}</label>
            <textarea id="folder-desc" className="input" rows={3} value={draft.description}
              onChange={(e) => setDraft({ ...draft, description: e.target.value })} />
          </div>
          <Input label={t("Allowed types (empty = any)", "Loại tệp cho phép (trống = mọi loại)")} placeholder=".md .txt" value={draft.types}
            onChange={(e) => setDraft({ ...draft, types: e.target.value })} />
          <label className="row small"><input type="checkbox" checked={draft.open} onChange={(e) => setDraft({ ...draft, open: e.target.checked })} />
            {t("Open: members may create sub-folders inside", "Mở: member được tạo thư mục con bên trong")}</label>
        </>}
      </Dialog>
    </Panel>
  );
}
