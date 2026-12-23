// Projects (mockup plan 003 members.html): my projects with "new project" | the selected project's users, pending
// invitations, structure and deletion, as far as my permissions go.
import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { useCreateProject, useProject, useProjects } from "../../api/use-projects";
import { TopBar } from "../../components/layout/TopBar";
import { Button } from "../../components/ui/Button";
import { Dialog } from "../../components/ui/Dialog";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { Input } from "../../components/ui/Input";
import { Note } from "../../components/ui/Note";
import { Skeleton } from "../../components/ui/Skeleton";
import { countOf, initials } from "../../lib/format";
import { useT } from "../../lib/i18n";
import { DeleteProjectPanel } from "./delete-project-panel";
import { PendingInvitations } from "./pending-invitations";
import { ProjectUsersPanel } from "./project-users-panel";
import { StructurePanel } from "./structure-panel";
import { ErrorText } from "../../components/ui/ErrorText";

export function ProjectsPage() {
  const t = useT();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const projects = useProjects();
  const selected = params.get("project") ?? projects.data?.[0]?.name;
  const detail = useProject(selected ?? "");
  const create = useCreateProject();
  const [open, setOpen] = useState(params.get("new") === "1"); // the Invitations page links here
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [createsFolders, setCreatesFolders] = useState(true);
  const permissions = detail.data?.permissions ?? [];

  return (
    <>
      <TopBar crumbs={[t("Projects", "Dự án")]} />
      <div className="pl">
        <section aria-label={t("Projects", "Dự án")}>
          <div className="pane-h"><span className="lbl">{t("Projects", "Dự án")}</span></div>
          <div className="scroll">
            {projects.isPending ? <Skeleton lines={4} /> : projects.isError ? <ErrorState error={projects.error} /> : (
              <>
                {projects.data.map((p) => (
                  <a key={p.name} href={`?project=${p.name}`} className={p.name === selected ? "prow on" : "prow"}
                    onClick={(e) => { e.preventDefault(); setParams({ project: p.name }); }}>
                    <span className="mark">{initials(p.name)}</span>
                    <span style={{ minWidth: 0 }}><b className="ellip" style={{ display: "block" }} title={p.name}>{p.name}</b>
                      <span className="xs muted">{p.role} · r{p.revision} · {countOf(p.file_count, t("file", "tệp"), t("files", "tệp"))} · {countOf(p.build_count, "build", "builds")}</span></span>
                    <span className="mono xs muted">{p.run_count}</span>
                  </a>
                ))}
                <a href="#new" className="prow new" onClick={(e) => { e.preventDefault(); setOpen(true); }}>
                  <span className="mark">+</span><span>{t("New project", "Dự án mới")}</span><span />
                </a>
                <p className="xs muted" style={{ padding: "12px 14px" }}>{t("Create a project and you are its owner. You see only projects in which you hold a role.",
                  "Bạn tạo project thì bạn là owner. Bạn chỉ thấy project mình có vai trò.")}</p>
              </>
            )}
          </div>
        </section>
        <section className="detail scroll" aria-label={t("Project", "Dự án")}>
          <div className="page col" style={{ gap: 16, maxWidth: 1100 }}>
            {!selected ? <EmptyState icon="layers" title={t("No project yet", "Chưa có dự án")}>
              {t("Create one, or run", "Tạo mới, hoặc chạy")} <code>devhub init &lt;name&gt; --from .</code></EmptyState>
              : detail.isError ? <ErrorState error={detail.error} />
              : (
                <>
                  <div className="page-head">
                    <div className="grow">
                      <h1 className="mono">{selected}</h1>
                      <p className="sub">{detail.data?.description || t("No description.", "Chưa có mô tả.")}</p>
                    </div>
                    <Button onClick={() => navigate(`/p/${selected}/overview`)}>{t("Open", "Mở")}</Button>
                  </div>
                  <ProjectUsersPanel project={selected} canManage={permissions.includes("manage_users")} onLeft={() => setParams({})} />
                  <PendingInvitations project={selected} canManage={permissions.includes("manage_users")} />
                  <StructurePanel project={selected} canManage={permissions.includes("manage_structure")} />
                  {permissions.includes("delete_project") && <DeleteProjectPanel project={selected} onDeleted={() => setParams({})} />}
                </>
              )}
          </div>
        </section>
      </div>
      <Dialog open={open} onOpenChange={setOpen} title={t("New project", "Dự án mới")}
        footer={<><Button onClick={() => setOpen(false)}>{t("Cancel", "Huỷ")}</Button>
          <Button variant="ink" disabled={!name || create.isPending} onClick={() => create.mutate({ name, description, push_creates_folders: createsFolders }, {
            onSuccess: (p) => { setOpen(false); setName(""); setDescription(""); setCreatesFolders(true); setParams({ project: p.name }); } })}>{t("Create", "Tạo")}</Button></>}>
        {create.error && <Note tone="fail"><ErrorText error={create.error} /></Note>}
        <Input label={t("Name", "Tên")} placeholder="sample-project" value={name} onChange={(e) => setName(e.target.value)} autoFocus
          hint={t("2–63 lowercase letters, digits and dashes", "2–63 ký tự: chữ thường, số và dấu gạch")} />
        <Input label={t("Description", "Mô tả")} value={description} onChange={(e) => setDescription(e.target.value)} />
        <label className="opt small">
          <input type="checkbox" checked={createsFolders} onChange={(e) => setCreatesFolders(e.target.checked)} />
          <span><b>{t("Pushes create folders", "Push được tạo folder")}</b><br />
            <span className="xs muted">{t("Agents and users (owners, members) create folders at any level when they push. Can be changed later in Structure.",
              "Agent và người dùng (owner, member) tạo folder ở mọi cấp khi push. Đổi được sau trong Structure.")}</span></span>
        </label>
        <p className="xs muted">{t("A new project is an empty root folder.", "Project mới là folder gốc rỗng.")}</p>
      </Dialog>
    </>
  );
}
