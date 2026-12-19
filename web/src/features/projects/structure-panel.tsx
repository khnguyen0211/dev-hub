// Project structure: folders with description, allowed types and the open flag. Only the owner shapes it
// (ADR 0005); the server refuses otherwise and the panel shows the server's message.
import { useState } from "react";
import type { Folder } from "../../api/types";
import { useCreateFolder, useDeleteFolder, useFolders, useUpdateFolder } from "../../api/use-projects";
import { Button } from "../../components/ui/Button";
import { ErrorState } from "../../components/ui/ErrorState";
import { Icon } from "../../components/ui/Icon";
import { Note } from "../../components/ui/Note";
import { Panel } from "../../components/ui/Panel";
import { Skeleton } from "../../components/ui/Skeleton";
import { useT } from "../../lib/i18n";
import { EmptyRow } from "../../components/ui/DataTable";
import { emptyDraft as empty, FolderDialog, type FolderDraft } from "./folder-dialog";
import { ErrorText } from "../../components/ui/ErrorText";


export function StructurePanel({ project, canManage }: { project: string; canManage: boolean }) {
  const t = useT();
  const folders = useFolders(project);
  const create = useCreateFolder(project);
  const update = useUpdateFolder(project);
  const remove = useDeleteFolder(project);
  const [draft, setDraft] = useState<FolderDraft | null>(null);
  const [creating, setCreating] = useState(false);
  const error = create.error ?? update.error ?? remove.error;
  const save = async () => {
    if (!draft) return;
    const extensions = (types: string) => types.split(/[\s,]+/).filter(Boolean);
    if (draft.id) {
      update.mutate({ id: draft.id, description: draft.description, allowed_extensions: extensions(draft.types), is_open: draft.open }, { onSuccess: () => setDraft(null) });
      return;
    }
    const root = draft.path.trim().replace(/^\/+|\/+$/g, "");
    const subs = draft.withSubfolders ? draft.subfolders : [];
    setCreating(true);
    try { // one folder after another, parents first: the server refuses a folder whose parent is missing
      await create.mutateAsync({ path: root, description: draft.description, allowed_extensions: extensions(draft.types), is_open: draft.open });
      for (const sub of subs) await create.mutateAsync({ path: `${root}/${sub.path}`, description: "", allowed_extensions: sub.extensions, is_open: draft.open });
      setDraft(null);
    } catch { /* create.error shows the server's message in the dialog; folders made so far stay */ }
    finally { setCreating(false); }
  };
  const edit = (f: Folder) => setDraft({ ...empty, id: f.id, path: f.path, description: f.description, types: f.allowed_extensions.join(" "), open: f.is_open });
  return (
    <Panel flush title={t("Structure (folders)", "Cấu trúc (thư mục)")}
      actions={canManage && <Button size="sm" icon="plus" onClick={() => setDraft(empty)}>{t("Folder", "Thư mục")}</Button>}>
      {error && !draft && <div style={{ padding: 10 }}><Note tone="fail"><ErrorText error={error} /></Note></div>}
      {folders.isPending ? <Skeleton lines={4} /> : folders.isError ? <ErrorState error={folders.error} /> : (
        <table className="tbl" aria-label={t("Folders", "Thư mục")}>
          <thead><tr><th>{t("Folder", "Thư mục")}</th><th>{t("Description", "Mô tả")}</th><th>{t("Types", "Loại tệp")}</th><th /></tr></thead>
          <tbody>
            {!folders.data.some((f) => f.path) && <EmptyRow cols={4}>{t("No folder yet. Add one with + Folder, or run devhub init <name> --from . on your dev machine.", "Chưa có thư mục. Bấm + Thư mục, hoặc chạy devhub init <name> --from . trên máy dev.")}</EmptyRow>}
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
      <FolderDialog draft={draft} setDraft={setDraft} onSave={save} busy={creating || create.isPending || update.isPending}
        error={create.error ?? update.error} />
    </Panel>
  );
}
