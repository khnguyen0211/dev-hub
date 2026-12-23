// Left pane of Runs (mockup 005 round 2 runs.html): the project's runs as a tree rooted at the project, grouped by
// the build they tested (builds newest first, then "no build"); each run a folder `#N name` with its device, its
// error lines ("–" when no file was text) and its files, a marker on files no other device has pulled yet.
import { useMemo, type ComponentProps } from "react";
import type { Build, Run } from "../../api/types";
import type { MenuEntry } from "../../components/ui/ContextMenu";
import { LoadMore } from "../../components/ui/LoadMore";
import { ProjectTreeHeader } from "../../components/ui/ProjectTreeHeader";
import { Seg } from "../../components/ui/Seg";
import { Tree } from "../../components/ui/Tree";
import { formatSize } from "../../lib/format";
import { useT } from "../../lib/i18n";
import { treeFromRuns } from "../../lib/tree-model";

export type Show = "all" | "errors" | "not_pulled";

export function RunsExplorer({ project, runs, more, placeholder, builds, show, onShow, selected, onSelect, menu }: {
  project: string; runs: Run[]; more: Omit<ComponentProps<typeof LoadMore>, "label">; placeholder?: React.ReactNode; builds: Build[]; show: Show; onShow: (s: Show) => void;
  selected?: string; onSelect: (run: number, file?: string) => void;
  menu?: (run: number, file: string | undefined) => MenuEntry[];
}) {
  const t = useT();
  const noBuild = t("no build", "không build");
  const nodes = useMemo(() => treeFromRuns(runs, builds.map((b) => b.version), formatSize, noBuild), [runs, builds, noBuild]);
  const select = (id: string) => {
    const [number = "", ...rest] = id.slice(2).split("/");
    onSelect(Number(number), rest.length ? rest.join("/") : undefined);
  };
  const nodeMenu = (node: { id: string; kind: string }) => {
    if (node.kind === "group" || !menu) return [];
    const [number = "", ...rest] = node.id.slice(2).split("/");
    return menu(Number(number), rest.length ? rest.join("/") : undefined);
  };
  return (
    <>
      <div className="flt" style={{ flexDirection: "column" }}>
        <Seg mini label={t("Show", "Hiển thị")} value={show} onChange={onShow} options={[
          { value: "all", label: t("All", "Tất cả") }, { value: "errors", label: t("With errors", "Có lỗi") },
          { value: "not_pulled", label: t("Not pulled", "Chưa kéo") }]} />
      </div>
      <div className="scroll">
        <div className="shelf">
          <ProjectTreeHeader project={project} side="test" what={`${t("Runs", "Run")} · ${runs.length}${more.hasMore ? "+" : ""}`} />
          {placeholder ?? <Tree label={t("Runs", "Run")} nodes={nodes} selected={selected} onSelect={select} menu={nodeMenu} selectFolders startClosed />}
        </div>
        <LoadMore {...more} label={t("Load older runs", "Tải run cũ hơn")} />
      </div>
    </>
  );
}
