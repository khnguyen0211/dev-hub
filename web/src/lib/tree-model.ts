// Tree models (plan 005 D5.7, D10.9): the three explorers (Files, Builds, Runs) turn their API answers into one
// `TreeNode` shape, and `components/ui/Tree.tsx` only renders nodes. A new tree is a new adapter here plus its test;
// the component never learns about paths, builds or runs.
import type { IconName } from "../components/ui/Icon";

export type TreeNode = {
  id: string; // unique in one tree; what `onSelect` receives
  label: string;
  kind: "folder" | "group" | "file";
  icon?: IconName;
  size?: string; // the right-hand slot: a size, a count or an error count
  tone?: "fail" | "wait";
  badge?: string; // a small tag after the label (revision, build tag)
  who?: string; // a device tag after the label (the device a run came from)
  marker?: "lock" | "new";
  markerText?: string;
  dot?: boolean; // a small "not pulled yet" square before the label
  pinned?: boolean; // a pinned build: never removed by retention
  title?: string;
  strong?: boolean; // label in bold (a build or a run folder)
  children: TreeNode[];
};

const byName = (a: TreeNode, b: TreeNode) =>
  a.kind === b.kind ? a.label.localeCompare(b.label) : a.kind === "folder" ? -1 : 1;

export type PathFolder = { path: string; description?: string; created_revision?: number | null };
export type PathFile = { path: string; size: string; kind?: string };
export type PathOptions = { locked: boolean; newestRevision?: number; newText: (revision: number) => string };

/** Files: folders from the project structure (empty ones too) and files at a revision, sorted folders first.
 * With "Pushes create folders" off every folder shows a lock; a folder made by the newest revision says so. */
export function treeFromPaths(folders: PathFolder[], files: PathFile[], options: PathOptions): TreeNode[] {
  const root: TreeNode = { id: "", label: "", kind: "folder", children: [] };
  const index = new Map<string, TreeNode>([["", root]]);
  const ensure = (path: string): TreeNode => {
    const found = index.get(path);
    if (found) return found;
    const cut = path.lastIndexOf("/");
    const node: TreeNode = { id: path, label: `${path.slice(cut + 1)}/`, kind: "folder", children: [] };
    ensure(cut < 0 ? "" : path.slice(0, cut)).children.push(node);
    index.set(path, node);
    return node;
  };
  for (const folder of folders) {
    if (!folder.path) continue;
    const node = ensure(folder.path);
    node.title = folder.description || undefined;
    if (options.locked) node.marker = "lock";
    else if (folder.created_revision != null && folder.created_revision === options.newestRevision) {
      node.marker = "new";
      node.markerText = options.newText(folder.created_revision);
    }
  }
  for (const file of files) {
    const cut = file.path.lastIndexOf("/");
    ensure(cut < 0 ? "" : file.path.slice(0, cut)).children.push({
      id: file.path, label: file.path.slice(cut + 1), kind: "file", size: file.size,
      icon: file.kind === "archive" ? "box" : "file", children: [],
    });
  }
  const finish = (node: TreeNode): number => {
    node.children.sort(byName);
    let count = 0;
    for (const child of node.children) count += child.kind === "folder" ? finish(child) : 1;
    if (node.kind === "folder" && node.id) node.size = String(count);
    return count;
  };
  finish(root);
  return root.children;
}

export type BuildLike = {
  version: string; revision: number | null; pinned: boolean; error_count: number;
  files: { name: string; size: number; kind: string }[];
};

/** Builds: one folder per build (newest first, as the API lists them) holding its files; the right-hand slot is
 * the error lines of the build's runs. Ids: `b:<version>` and `b:<version>/<name>`. */
export function treeFromBuilds(builds: BuildLike[], formatSize: (bytes: number) => string): TreeNode[] {
  return builds.map((build) => ({
    id: `b:${build.version}`, label: `${build.version}/`, kind: "folder", strong: true,
    badge: build.revision !== null ? `r${build.revision}` : undefined,
    pinned: build.pinned || undefined,
    size: `${build.error_count} err`, tone: build.error_count > 0 ? "fail" : undefined,
    children: build.files.map((file) => ({
      id: `b:${build.version}/${file.name}`, label: file.name, kind: "file",
      icon: file.kind === "archive" ? "box" : "file", size: formatSize(file.size), children: [],
    })),
  }));
}

export type RunLike = {
  number: number; name: string; build: string | null; error_count: number; errors_counted: boolean;
  pushed_by: string; pulled_by: string[]; created_at: string;
  files: { name: string; size: number; kind: string }[];
};

/** "An Tran @ test-pc" → "test-pc": the device a run came from. */
export const deviceOf = (who: string) => {
  const at = who.lastIndexOf(" @ ");
  return at < 0 ? who : who.slice(at + 3);
};

/** Runs: groups `build <version>` in the order of the builds (newest first), then builds that are not loaded (older ones) by
 * their newest run, then `no build`; inside a group the
 * runs newest first as folders `#N name` with their files. Errors show `–` when no file was text. */
export function treeFromRuns(runs: RunLike[], buildOrder: string[], formatSize: (bytes: number) => string,
  noBuild: string): TreeNode[] {
  const groups = new Map<string | null, RunLike[]>();
  for (const run of runs) groups.set(run.build, [...(groups.get(run.build) ?? []), run]);
  const rank = (b: string | null) => (b === null ? Infinity : buildOrder.indexOf(b) < 0 ? buildOrder.length : buildOrder.indexOf(b));
  const newest = (b: string | null) => Math.max(...(groups.get(b) ?? []).map((run) => run.number));
  const order = [...groups.keys()].sort((a, b) => (rank(a) === rank(b) ? newest(b) - newest(a) : rank(a) - rank(b)));
  return order.map((build) => ({
    id: `g:${build ?? ""}`, label: build === null ? noBuild : `build ${build}`, kind: "group",
    icon: build === null ? undefined : "box",
    children: (groups.get(build) ?? []).slice().sort((a, b) => b.number - a.number).map((run) => ({
      id: `r:${run.number}`, label: `#${run.number} ${run.name}`, kind: "folder", strong: true, who: deviceOf(run.pushed_by),
      size: run.errors_counted ? `${run.error_count} err` : "–",
      tone: run.errors_counted && run.error_count > 0 ? "fail" : undefined,
      title: run.errors_counted ? undefined : "not counted",
      children: run.files.map((file) => ({
        id: `r:${run.number}/${file.name}`, label: file.name, kind: "file", dot: run.pulled_by.length === 0,
        icon: file.kind === "archive" ? "box" : undefined, size: formatSize(file.size), children: [],
      })),
    })),
  }));
}
