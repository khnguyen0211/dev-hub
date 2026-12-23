// Status bar under IDE pages: project, newest revision, newest build, run count, server address.
import type { ProjectSummary } from "../../api/types";
import { useMeta } from "../../api/use-session";

export function StatusBar({ project }: { project?: ProjectSummary }) {
  const meta = useMeta().data;
  return (
    <footer className="sbar" aria-label="Status">
      <span className="live-tag">live</span>
      {project && (
        <>
          <span className="cut" title={project.name}>project <b>{project.name}</b></span>
          <span>rev <b>r{project.revision}</b></span>
          <span className="cut" title={project.newest_build ?? undefined}>build <b>{project.newest_build ?? "–"}</b></span>
          <span><b>{project.run_count}</b> {project.run_count === 1 ? "run" : "runs"}</span>
        </>
      )}
      <span className="grow" />
      <span>{window.location.host}</span>
      <span>MCP {meta?.mcp_path ?? "/mcp"}</span>
    </footer>
  );
}
