// Project structure (mockup 005 round 2 projects.html): the setting "Pushes create folders" (a switch for owners,
// its state for members) and the folders with description, allowed types and who created each one. Only owners
// shape it; the server refuses otherwise and the panel shows the server's cause and fix.
import { useState } from "react";
import type { Folder } from "../../api/types";
import { useCreateFolder, useDeleteFolder, useFolders, useProject, useUpdateFolder, useUpdateProject } from "../../api/use-projects";
import { Button } from "../../components/ui/Button";
import { ErrorState } from "../../components/ui/ErrorState";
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
  const settings = useProject(project);
  const setting = useUpdateProject(project);
  const create = useCreateFolder(project);
  const update = useUpdateFolder(project);
  const remove = useDeleteFolder(project);
  const [draft, setDraft] = useState<FolderDraft | null>(null);
  const [creating, setCreating] = useState(false);
  const error = setting.error ?? create.error ?? update.error ?? remove.error;
  const on = settings.data?.push_creates_folders;
  const save = async () => {
    if (!draft) return;
    const extensions = (types: string) => types.split(/[\s,]+/).filter(Boolean);
    if (draft.id) {
      update.mutate({ id: draft.id, description: draft.description, allowed_extensions: extensions(draft.types) }, { onSuccess: () => setDraft(null) });
      return;
    }
    const root = draft.path.trim().replace(/^\/+|\/+$/g, "");
    const subs = draft.withSubfolders ? draft.subfolders : [];
    setCreating(true);
    try { // the named folder first (the server makes its missing parents), then the picked sub-folders
      await create.mutateAsync({ path: root, description: draft.description, allowed_extensions: extensions(draft.types), is_open: false });
      for (const sub of subs) await create.mutateAsync({ path: `${root}/${sub.path}`, description: "", allowed_extensions: sub.extensions, is_open: false });
      setDraft(null);
    } catch { /* create.error shows the server's cause and fix under the path; folders made so far stay */ }
    finally { setCreating(false); }
  };
  const edit = (f: Folder) => setDraft({ ...empty, id: f.id, path: f.path, description: f.description, types: f.allowed_extensions.join(" ") });
  const createdBy = (f: Folder) => f.created_revision !== null
    ? <>{f.created_by} <span className="faint mono">· {t("push", "push")} r{f.created_revision}</span></>
    : f.created_by;
  const explain = t(
    "A push (agent, CLI, web) by an owner or a member creates the missing folders at any level; a new folder takes the file types of its parent. Off: only an owner adds folders, here or with devhub mkdir.",
    "Một push (agent, CLI, web) của owner hoặc member tạo các folder còn thiếu ở mọi cấp; folder mới nhận loại file của folder cha. Tắt: chỉ owner thêm folder ở đây hoặc bằng devhub mkdir.");
  return (
    <Panel flush title={t("Structure (folders)", "Cấu trúc (thư mục)")}
      actions={canManage && <Button size="sm" icon="plus" onClick={() => setDraft(empty)}>{t("Folder", "Thư mục")}</Button>}>
      {error && !draft && <div style={{ padding: 10 }}><Note tone="fail"><ErrorText error={error} /></Note></div>}
      {settings.isError && <div style={{ padding: 10 }}><ErrorState error={settings.error} onRetry={() => settings.refetch()} /></div>}
      {on === undefined ? !settings.isError && <div style={{ margin: "10px 12px" }}><Skeleton lines={2} /></div> : (
      <div className="opt" style={{ margin: "10px 12px" }}>
        {canManage ? (
          <input id="push-creates-folders" type="checkbox" checked={on} disabled={setting.isPending}
            onChange={(e) => setting.mutate({ push_creates_folders: e.target.checked })} />
        ) : <span className={on ? "chip pass sq" : "chip sq"}>{on ? t("on", "bật") : t("off", "tắt")}</span>}
        <div>
          <label htmlFor={canManage ? "push-creates-folders" : undefined}><b className="small">{t("Pushes create folders", "Push được tạo folder")}</b></label>
          <div className="xs muted">{explain}</div>
        </div>
      </div>)}
      {folders.isPending ? <Skeleton lines={4} /> : folders.isError ? <ErrorState error={folders.error} /> : (
        <table className="tbl" aria-label={t("Folders", "Thư mục")}>
          <thead><tr><th>{t("Folder", "Thư mục")}</th><th>{t("Description (agents read it)", "Mô tả (agent đọc)")}</th>
            <th>{t("Types", "Loại tệp")}</th><th>{t("Created by", "Tạo bởi")}</th><th /></tr></thead>
          <tbody>
            {!folders.data.some((f) => f.path) && <EmptyRow cols={5}>{t("No folder yet. Add one with + Folder, push files into new folders, or run devhub init <name> --from . on your dev machine.", "Chưa có thư mục. Bấm + Thư mục, push file vào folder mới, hoặc chạy devhub init <name> --from . trên máy dev.")}</EmptyRow>}
            {folders.data.filter((f) => f.path).map((f) => (
              <tr key={f.id}>
                <td className="mono">{f.path}/</td>
                <td className="small ellip" style={{ maxWidth: 360 }} title={f.description}>{f.description || <span className="faint">–</span>}</td>
                <td className="mono xs">{f.allowed_extensions.join(" ") || t("any", "mọi loại")}</td>
                <td className="small">{createdBy(f)}</td>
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
