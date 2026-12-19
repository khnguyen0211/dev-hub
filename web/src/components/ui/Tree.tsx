// The one tree of the app (plan 005 D10.9, check R10): renders `TreeNode`s from `lib/tree-model.ts` (Files,
// Builds, Runs) with the mockup's `.tree` look; keyboard reachable. It knows nothing about paths, builds or runs.
import { useMemo, useState, type ReactNode } from "react";
import type { TreeNode } from "../../lib/tree-model";
import { Icon } from "./Icon";

const contains = (node: TreeNode, id: string | undefined): boolean =>
  id !== undefined && (node.id === id || node.children.some((c) => contains(c, id)));

export function Tree({ nodes, selected, onSelect, selectFolders = false, startClosed = false, filter = "", label }: {
  nodes: TreeNode[];
  selected?: string;
  onSelect: (id: string, node: TreeNode) => void;
  selectFolders?: boolean; // a click on a folder selects it too (a build, a run), not only opens it
  startClosed?: boolean; // folders start closed, except the one that holds the selection
  filter?: string;
  label: string;
}) {
  const [toggled, setToggled] = useState<Set<string>>(new Set());
  const needle = filter.trim().toLowerCase();
  const visible = useMemo(() => {
    const keep = new Set<string>();
    const walk = (node: TreeNode): boolean => {
      const own = !needle || node.label.toLowerCase().includes(needle);
      const kids = node.children.map(walk).some(Boolean);
      if (own || kids) keep.add(node.id);
      return own || kids;
    };
    nodes.forEach(walk);
    return keep;
  }, [nodes, needle]);
  const flip = (id: string) =>
    setToggled((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  const isOpen = (node: TreeNode) =>
    Boolean(needle) || ((!startClosed || contains(node, selected)) !== toggled.has(node.id));
  const activate = (node: TreeNode) => {
    if (node.kind === "file") return onSelect(node.id, node);
    if (selectFolders && node.id !== selected) {
      // A selected folder is open by default (startClosed opens the one holding the selection): forget a toggle.
      setToggled((prev) => { const next = new Set(prev); next.delete(node.id); return next; });
      return onSelect(node.id, node);
    }
    flip(node.id);
  };

  const render = (list: TreeNode[], depth: number): ReactNode =>
    list.filter((n) => visible.has(n.id)).map((node) => {
      if (node.kind === "group") {
        return (
          <li key={node.id} role="none">
            <div className="grp b">{node.icon && <Icon name={node.icon} small />}{node.label}</div>
            <ul className="tree" role="group" aria-label={node.label}>{render(node.children, depth)}</ul>
          </li>
        );
      }
      const folder = node.kind === "folder";
      const open = folder && isOpen(node);
      return (
        <li key={node.id} role="treeitem" aria-expanded={folder ? open : undefined}
          aria-selected={node.id === selected}>
          <div
            className={["f", "click", node.id === selected && "on"].filter(Boolean).join(" ")}
            style={{ ["--d" as string]: depth }}
            tabIndex={0}
            title={node.title}
            onClick={() => activate(node)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") { e.preventDefault(); activate(node); }
            }}
          >
            {node.dot && <span className="nw" />}
            {(folder || node.icon) && <Icon name={folder ? "folder" : node.icon ?? "file"} small />}
            {node.strong ? <b className="ellip">{node.label}</b> : <span className="ellip">{node.label}</span>}
            {node.pinned && <span className="pin" aria-label="pinned">●</span>}
            {node.badge && <span className="tag">{node.badge}</span>}
            {node.who && <span className="m test" style={{ fontSize: 11 }}>{node.who}</span>}
            {node.marker === "lock" && <span className="lk"><Icon name="lock" small /></span>}
            {node.marker === "new" && <span className="vb">{node.markerText}</span>}
            <span className="sz" style={node.tone ? { color: `var(--${node.tone})` } : undefined}>{node.size}</span>
          </div>
          {open && node.children.length > 0 && (
            <ul className="tree" role="group">{render(node.children, depth + 1)}</ul>
          )}
        </li>
      );
    });

  return <ul className="tree" role="tree" aria-label={label}>{render(nodes, 0)}</ul>;
}
