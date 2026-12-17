// File tree built from flat paths: folders (with lock or open marker) and files with size; keyboard reachable.
// Mockup `.tree`. Folders come from the project structure, so empty folders show too.
import { useMemo, useState, type ReactNode } from "react";
import { Icon } from "./Icon";

export type TreeFile = { path: string; size?: ReactNode; badge?: ReactNode };
export type TreeFolder = { path: string; open?: boolean; title?: string };
type Node = { name: string; path: string; folder: boolean; children: Node[]; file?: TreeFile; meta?: TreeFolder };

export function buildTree(folders: TreeFolder[], files: TreeFile[]): Node {
  const root: Node = { name: "", path: "", folder: true, children: [] };
  const index = new Map<string, Node>([["", root]]);
  const ensure = (path: string): Node => {
    const found = index.get(path);
    if (found) return found;
    const cut = path.lastIndexOf("/");
    const parent = ensure(cut < 0 ? "" : path.slice(0, cut));
    const node: Node = { name: path.slice(cut + 1), path, folder: true, children: [] };
    parent.children.push(node);
    index.set(path, node);
    return node;
  };
  for (const folder of folders) if (folder.path) ensure(folder.path).meta = folder;
  for (const file of files) {
    const cut = file.path.lastIndexOf("/");
    ensure(cut < 0 ? "" : file.path.slice(0, cut)).children.push(
      { name: file.path.slice(cut + 1), path: file.path, folder: false, children: [], file });
  }
  const sort = (node: Node) => {
    node.children.sort((a, b) => (a.folder === b.folder ? a.name.localeCompare(b.name) : a.folder ? -1 : 1));
    node.children.forEach(sort);
  };
  sort(root);
  return root;
}

export function Tree({ folders, files, selected, onSelect, filter = "", label }: {
  folders: TreeFolder[]; files: TreeFile[]; selected?: string; onSelect: (path: string) => void; filter?: string; label: string;
}) {
  const root = useMemo(() => buildTree(folders, files), [folders, files]);
  const [closed, setClosed] = useState<Set<string>>(new Set());
  const needle = filter.trim().toLowerCase();
  const visible = (node: Node): boolean =>
    !needle || node.path.toLowerCase().includes(needle) || node.children.some(visible);
  const toggle = (path: string) =>
    setClosed((prev) => {
      const next = new Set(prev);
      if (next.has(path)) next.delete(path); else next.add(path);
      return next;
    });

  const render = (node: Node, depth: number): ReactNode =>
    node.children.filter(visible).map((child) => (
      <li key={child.path} role="treeitem" aria-expanded={child.folder ? !closed.has(child.path) : undefined}
        aria-selected={!child.folder ? child.path === selected : undefined}>
        <div
          className={["f", "click", child.path === selected && "on"].filter(Boolean).join(" ")}
          style={{ ["--d" as string]: depth }}
          tabIndex={0}
          onClick={() => (child.folder ? toggle(child.path) : onSelect(child.path))}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              if (child.folder) toggle(child.path); else onSelect(child.path);
            }
          }}
          title={child.meta?.title}
        >
          <Icon name={child.folder ? "folder" : "file"} small />
          <span className="ellip">{child.name}{child.folder ? "/" : ""}</span>
          {child.folder && child.meta && (
            <span className={child.meta.open ? "lk open" : "lk"} aria-label={child.meta.open ? "open" : "owner only"}>
              <Icon name={child.meta.open ? "plus" : "lock"} small />
            </span>
          )}
          {child.file?.badge}
          <span className="sz">{child.folder ? countFiles(child) : child.file?.size}</span>
        </div>
        {child.folder && !closed.has(child.path) && child.children.length > 0 && (
          <ul className="tree" role="group">{render(child, depth + 1)}</ul>
        )}
      </li>
    ));

  return <ul className="tree" role="tree" aria-label={label}>{render(root, 0)}</ul>;
}

function countFiles(node: Node): number {
  return node.children.reduce((sum, c) => sum + (c.folder ? countFiles(c) : 1), 0);
}
