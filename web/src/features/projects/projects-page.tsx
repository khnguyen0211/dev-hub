// Projects (mockup projects.html): project list with "new project" | the selected project's members and
// structure, and the workspace's machines and tokens (owner).
import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { useCreateProject, useProject, useProjects } from "../../api/use-projects";
import { useMe } from "../../api/use-session";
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
import { MachinesPanel } from "./machines-panel";
import { MembersPanel } from "./members-panel";
import { StructurePanel } from "./structure-panel";

export function ProjectsPage() {
  const t = useT();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const projects = useProjects();
  const me = useMe().data;
  const selected = params.get("project") ?? projects.data?.[0]?.name;
  const detail = useProject(selected ?? "");
  const create = useCreateProject();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const permissions = detail.data?.permissions ?? [];
  const isOwnerUser = me?.kind === "user";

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
                    <span style={{ minWidth: 0 }}><b className="ellip" style={{ display: "block" }}>{p.name}</b>
                      <span className="xs muted">{p.role} · r{p.revision} · {countOf(p.file_count, t("file", "tệp"), t("files", "tệp"))} · {countOf(p.build_count, "build", "builds")}</span></span>
                    <span className="mono xs muted">{p.run_count}</span>
                  </a>
                ))}
                {isOwnerUser && (
                  <a href="#new" className="prow new" onClick={(e) => { e.preventDefault(); setOpen(true); }}>
                    <span className="mark">+</span><span>{t("New project", "Dự án mới")}</span><span />
                  </a>
                )}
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
                  <MembersPanel project={selected} canManage={permissions.includes("manage_members")} isOwnerUser={isOwnerUser} />
                  <StructurePanel project={selected} canManage={permissions.includes("manage_structure")} />
                  {isOwnerUser && <DeleteProjectPanel project={selected} onDeleted={() => setParams({})} />}
                </>
              )}
            {isOwnerUser && <MachinesPanel />}
          </div>
        </section>
      </div>
      <Dialog open={open} onOpenChange={setOpen} title={t("New project", "Dự án mới")}
        footer={<><Button onClick={() => setOpen(false)}>{t("Cancel", "Huỷ")}</Button>
          <Button variant="ink" disabled={!name || create.isPending} onClick={() => create.mutate({ name, description }, {
            onSuccess: (p) => { setOpen(false); setName(""); setDescription(""); setParams({ project: p.name }); } })}>{t("Create", "Tạo")}</Button></>}>
        {create.error && <Note tone="fail">{create.error.message}</Note>}
        <Input label={t("Name", "Tên")} placeholder="sample-project" value={name} onChange={(e) => setName(e.target.value)} autoFocus
          hint={t("2–63 lowercase letters, digits and dashes", "2–63 ký tự: chữ thường, số và dấu gạch")} />
        <Input label={t("Description", "Mô tả")} value={description} onChange={(e) => setDescription(e.target.value)} />
      </Dialog>
    </>
  );
}
