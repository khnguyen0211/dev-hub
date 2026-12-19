// Delete a project (its owners, on the web; owner decision 2026-12-17): the name must be typed again, here and on
// the server. Files, builds, runs and the project's activity go; nothing can be restored but from a backup.
import { useState } from "react";
import { useDeleteProject } from "../../api/use-projects";
import { Button } from "../../components/ui/Button";
import { Dialog } from "../../components/ui/Dialog";
import { Input } from "../../components/ui/Input";
import { Note } from "../../components/ui/Note";
import { Panel } from "../../components/ui/Panel";
import { useT } from "../../lib/i18n";
import { ErrorText } from "../../components/ui/ErrorText";

export function DeleteProjectPanel({ project, onDeleted }: { project: string; onDeleted: () => void }) {
  const t = useT();
  const remove = useDeleteProject();
  const [open, setOpen] = useState(false);
  const [typed, setTyped] = useState("");
  const close = (next: boolean) => { setOpen(next); if (!next) { setTyped(""); remove.reset(); } };
  const matches = typed === project;
  return (
    <Panel title={t("Delete project", "Xoá dự án")}>
      <div className="row" style={{ gap: 16, alignItems: "center" }}>
        <p className="small muted grow" style={{ margin: 0 }}>
          {t("Deletes the project with its folders, files, builds, runs and activity. This cannot be undone.",
            "Xoá dự án cùng thư mục, tệp, build, run và hoạt động của nó. Không thể hoàn tác.")}</p>
        <Button className="danger" onClick={() => close(true)}>{t("Delete project…", "Xoá dự án…")}</Button>
      </div>
      <Dialog open={open} onOpenChange={close} title={t("Delete project", "Xoá dự án")}
        footer={<><Button onClick={() => close(false)}>{t("Cancel", "Huỷ")}</Button>
          <Button variant="ink" className="danger-fill" disabled={!matches || remove.isPending}
            onClick={() => remove.mutate({ project, confirm: typed }, { onSuccess: () => { close(false); onDeleted(); } })}>
            {t("Delete forever", "Xoá vĩnh viễn")}</Button></>}>
        {remove.error && <Note tone="fail"><ErrorText error={remove.error} /></Note>}
        <Note tone="wait">{t(`${project} and everything in it will be deleted: folders, every file version, builds, runs and their logs. Devices keep their own copies.`,
          `${project} và mọi thứ bên trong sẽ bị xoá: thư mục, mọi phiên bản tệp, build, run và log. Các thiết bị vẫn giữ bản sao riêng của chúng.`)}</Note>
        <Input label={t(`Type ${project} to confirm`, `Gõ ${project} để xác nhận`)} value={typed} autoFocus
          placeholder={project} autoComplete="off" spellCheck={false} onChange={(e) => setTyped(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && matches) remove.mutate({ project, confirm: typed }, { onSuccess: () => { close(false); onDeleted(); } }); }} />
      </Dialog>
    </Panel>
  );
}
