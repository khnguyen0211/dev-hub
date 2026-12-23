// The one tree of the app (plan 005 D10.9, check R10): renders `TreeNode`s from `lib/tree-model.ts` (Files,
// Builds, Runs) with the mockup's `.tree` look; keyboard reachable. It knows nothing about paths, builds or runs.
import { useMemo, useRef, useState, type ReactNode } from "react";
import type { TreeNode } from "../../lib/tree-model";
import { ContextMenu, useContextMenu, type MenuEntry } from "./ContextMenu";
import { Icon } from "./Icon";

const contains = (node: TreeNode, id: string | undefined): boolean =>
  id !== undefined && (node.id === id || node.children.some((c) => contains(c, id)));

/** The folder a dragged file lives in: its id up to the last "/" (Files ids are paths). */
const parentOf = (id: string) => id.slice(0, Math.max(0, id.lastIndexOf("/")));

export function Tree({ nodes, selected, onSelect, selectFolders = false, startClosed = false, filter = "", label, menu, onMove }: {
  nodes: TreeNode[];
  selected?: string;
  onSelect: (id: string, node: TreeNode) => void;
  selectFolders?: boolean; // a click on a folder selects it too (a build, a run), not only opens it
  startClosed?: boolean; // folders start closed, except the one that holds the selection
  filter?: string;
  label: string;
  menu?: (node: TreeNode) => MenuEntry[]; // right click (or Shift+F10) on a row; no entries: the browser's own menu
  onMove?: (fileId: string, folderId: string) => void; // set: file rows can be dragged onto folder rows
}) {
  const context = useContextMenu<TreeNode>();
  const [dragging, setDragging] = useState<string | null>(null);
  const [over, setOver] = useState<string | null>(null);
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

  const canDropFrom = (source: string, folder: TreeNode) => parentOf(source) !== folder.id;
  const canDrop = (folder: TreeNode) => dragging !== null && canDropFrom(dragging, folder);
  const hover = useRef<number | undefined>(undefined);
  const stopHover = () => window.clearTimeout(hover.current);
  const openFolderSoon = (node: TreeNode) => {
    // A closed folder opens when a drag rests on it, so a file can be dropped deeper.
    stopHover();
    hover.current = window.setTimeout(() => flip(node.id), 700);
  };

  const render = (list: TreeNode[], depth: number): ReactNode =>
    list.filter((n) => visible.has(n.id)).map((node) => {
      if (node.kind === "group") {
        return (
          <li key={node.id} role="none">
            <div className="grp b">{node.icon && <Icon name={node.icon} small />}<span className="ellip" title={node.label}>{node.label}</span></div>
            <ul className="tree" role="group" aria-label={node.label}>{render(node.children, depth)}</ul>
          </li>
        );
      }
      const folder = node.kind === "folder";
      const open = folder && isOpen(node);
      const whole = node.title ? `${node.label}\n${node.title}` : node.label; // on hover: a long name is cut in the row
      return (
        <li key={node.id} role="treeitem" aria-expanded={folder ? open : undefined}
          aria-selected={node.id === selected}>
          <div
            className={["f", "click", node.id === selected && "on", context.open?.target.id === node.id && "ctx",
              dragging === node.id && "dragging", folder && over === node.id && "drop"].filter(Boolean).join(" ")}
            style={{ ["--d" as string]: depth }}
            tabIndex={0}
            title={node.title}
            onClick={() => activate(node)}
            onContextMenu={(e) => { if (menu?.(node).length) context.show(e, node); }}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") { e.preventDefault(); activate(node); }
              if ((e.key === "ContextMenu" || (e.shiftKey && e.key === "F10")) && menu?.(node).length) {
                e.preventDefault();
                context.showAt(e.currentTarget, node);
              }
            }}
            draggable={Boolean(onMove) && node.kind === "file"}
            onDragStart={(e) => { e.dataTransfer.setData("text/plain", node.id); e.dataTransfer.effectAllowed = "move"; setDragging(node.id); }}
            onDragEnd={() => { stopHover(); setDragging(null); setOver(null); }}
            onDragOver={(e) => { if (folder && canDrop(node)) { e.preventDefault(); e.dataTransfer.dropEffect = "move"; } }}
            onDragEnter={() => { if (folder && canDrop(node)) { setOver(node.id); if (!open) openFolderSoon(node); } }}
            onDragLeave={(e) => { if (folder && !e.currentTarget.contains(e.relatedTarget as Node)) { stopHover(); setOver((cur) => (cur === node.id ? null : cur)); } }}
            onDrop={(e) => {
              e.preventDefault();
              stopHover();
              const source = dragging;
              setDragging(null); setOver(null);
              if (folder && source && canDropFrom(source, node)) onMove?.(source, node.id);
            }}
          >
            {node.dot && <span className="nw" />}
            {(folder || node.icon) && <Icon name={folder ? "folder" : node.icon ?? "file"} small />}
            {node.strong ? <b className="ellip" title={whole}>{node.label}</b> : <span className="ellip" title={whole}>{node.label}</span>}
            {node.pinned && <span className="pin" aria-label="pinned">●</span>}
            {node.badge && <span className="tag">{node.badge}</span>}
            {node.who && <span className="m test" style={{ fontSize: 11 }}><span className="ellip" title={node.who}>{node.who}</span></span>}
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

  return (
    <>
      <ul className="tree" role="tree" aria-label={label}>{render(nodes, 0)}</ul>
      {menu && <ContextMenu menu={context} entries={menu} />}
    </>
  );
}
