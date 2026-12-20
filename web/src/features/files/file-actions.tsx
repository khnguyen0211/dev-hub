// What a right click, a drag and the details command do to a file in the Files tree: View details, Move to…,
// Delete (owner), and dropping a file on a folder. The server decides what is allowed (ADR 0020); a refusal shows with
// its fix in the dialog. One hook gives the tree its `menu` and `onMove`, and the dialogs to render.
import { useState, type ReactNode } from "react";
import { useDeleteFiles, useMoveFiles } from "../../api/use-files";
import type { Folder } from "../../api/types";
import { Button } from "../../components/ui/Button";
import { ConfirmDialog } from "../../components/ui/ConfirmDialog";
import type { MenuEntry } from "../../components/ui/ContextMenu";
import { Dialog } from "../../components/ui/Dialog";
import { ErrorText } from "../../components/ui/ErrorText";
import { useT } from "../../lib/i18n";
import type { TreeNode } from "../../lib/tree-model";

const base = (path: string) => path.slice(path.lastIndexOf("/") + 1);
const folderOf = (path: string) => path.slice(0, Math.max(path.lastIndexOf("/"), 0));
const join = (folder: string, name: string) => (folder ? `${folder}/${name}` : name);

export function useFileActions({ project, folders, permissions, selected, onSelect, onDetails }: {
  project: string; folders: Folder[]; permissions: string[]; selected?: string;
  onSelect: (path: string | undefined) => void; onDetails: (path: string) => void;
}): { menu: (node: TreeNode) => MenuEntry[]; onMove?: (fileId: string, folderId: string) => void; dialogs: ReactNode } {
  const t = useT();
  const mayMove = permissions.includes("delete_files") && permissions.includes("write_files"); // a move removes a path
  const mayDelete = permissions.includes("delete_files");
  const move = useMoveFiles(project);
  const remove = useDeleteFiles(project);
  const [moving, setMoving] = useState<string | null>(null);
  const [target, setTarget] = useState("");
  const [deleting, setDeleting] = useState<string | null>(null);
  const [dropError, setDropError] = useState<Error | null>(null);

  const doMove = (from: string, folder: string, done?: () => void) =>
    move.mutate([{ from_path: from, to_path: join(folder, base(from)) }], {
      onSuccess: () => { if (selected === from) onSelect(join(folder, base(from))); done?.(); },
      onError: (e) => { if (!done) setDropError(e); },
    });

  const menu = (node: TreeNode): MenuEntry[] => node.kind !== "file" ? [] : [
    { key: "details", label: t("View details", "Xem chi tiết"), icon: "info", onSelect: () => onDetails(node.id) },
    ...(mayMove ? [{ key: "move", label: t("Move to…", "Di chuyển đến…"), icon: "swap" as const,
      onSelect: () => { move.reset(); setTarget(folderOf(node.id)); setMoving(node.id); } }] : []),
    ...(mayDelete ? [
      { key: "sep", separator: true as const },
      { key: "delete", label: t("Delete…", "Xoá…"), icon: "x" as const, danger: true, onSelect: () => { remove.reset(); setDeleting(node.id); } },
    ] : []),
  ];

  const dialogs = (
    <>
      <Dialog open={moving !== null} onOpenChange={(open) => { if (!open && !move.isPending) setMoving(null); }}
        title={t("Move file", "Di chuyển tệp")} description={moving ?? undefined}
        footer={<>
          <Button variant="ghost" disabled={move.isPending} onClick={() => setMoving(null)}>{t("Cancel", "Huỷ")}</Button>
          <Button variant="ink" icon="swap" disabled={move.isPending || moving === null || target === folderOf(moving)}
            onClick={() => moving && doMove(moving, target, () => setMoving(null))}>
            {move.isPending ? t("Moving…", "Đang chuyển…") : t("Move", "Di chuyển")}
          </Button>
        </>}>
        <div className="field">
          <label htmlFor="move-target">{t("To folder", "Đến thư mục")}</label>
          <select id="move-target" className="input" value={target} onChange={(e) => setTarget(e.target.value)}>
            {folders.map((f) => <option key={f.path} value={f.path}>{f.path ? `${f.path}/` : t("(root)", "(gốc)")}</option>)}
          </select>
          <span className="xs muted">{t("The file keeps its content and its history; its folder's rules apply.", "Tệp giữ nguyên nội dung và lịch sử; áp dụng luật của thư mục đích.")}</span>
        </div>
        {move.error && <span className="err" role="alert"><ErrorText error={move.error} /></span>}
      </Dialog>
      <ConfirmDialog open={deleting !== null} onOpenChange={(open) => { if (!open) setDeleting(null); }} danger icon="x"
        title={t("Delete this file?", "Xoá tệp này?")} description={deleting ?? ""} pending={remove.isPending} error={remove.error}
        confirmLabel={t("Delete", "Xoá")} pendingLabel={t("Deleting…", "Đang xoá…")}
        onConfirm={() => deleting && remove.mutate([deleting], { onSuccess: () => {
          if (selected === deleting) onSelect(undefined);
          setDeleting(null);
        } })} />
      <Dialog open={dropError !== null} onOpenChange={(open) => { if (!open) setDropError(null); }} title={t("The file was not moved", "Tệp chưa được chuyển")}
        footer={<Button variant="ink" onClick={() => setDropError(null)}>{t("OK", "Đã hiểu")}</Button>}>
        {dropError && <span className="err" role="alert"><ErrorText error={dropError} /></span>}
      </Dialog>
    </>
  );
  return { menu, dialogs, onMove: mayMove ? (from, folder) => doMove(from, folder) : undefined };
}
