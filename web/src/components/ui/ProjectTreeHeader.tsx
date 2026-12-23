// The root row of a project tree (mockup 005 round 2 `.shelf-h`): `project/`, what the tree holds and its count, and
// the page's own control (the Files revision picker, a help popover). Files and Builds are dev-side (blue), Runs test-side.
import type { ReactNode } from "react";
import { Icon } from "./Icon";

export function ProjectTreeHeader({ project, side, what, meta, children }: {
  project: string; side: "dev" | "test"; what?: ReactNode; meta?: ReactNode; children?: ReactNode;
}) {
  return (
    <div className={side === "test" ? "shelf-h test" : "shelf-h build"} style={{ cursor: "default", whiteSpace: "nowrap" }}>
      <Icon name="folder" small /><span className="lbl ellip" title={`${project}/`}>{project}/</span>
      {what !== undefined && <span className="sel">{what}</span>}
      {meta !== undefined && <span className="meta">{meta}</span>}
      {children}
    </div>
  );
}
