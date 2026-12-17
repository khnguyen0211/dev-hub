// Reads a folder the owner picks on this computer, to prefill a new project folder: its name, the file types
// in it and its sub-folders. Only names are read, never file contents; nothing is uploaded (files reach the hub
// through the devhub CLI or an agent, ADR 0006).

/** Folders never worth a project folder: tool output, dependencies, caches. Hidden folders (".git") too. */
const SKIPPED = new Set(["node_modules", "bin", "obj", "dist", "build", "out", "target", "__pycache__", "venv", "coverage"]);
const MAX_ENTRIES = 5000; // a huge tree (a whole drive) stops here; the result says it was cut
const MAX_DEPTH = 4;

export type ScannedFolder = { path: string; extensions: string[] };
export type FolderScan = { name: string; extensions: string[]; subfolders: ScannedFolder[]; truncated: boolean };
export type Entry = { path: string; kind: "file" | "directory" }; // relative to the picked folder, "/" separated

function extensionOf(name: string): string {
  const bare = name.replace(/^\.+/, "");
  const dot = bare.lastIndexOf(".");
  return dot > 0 ? "." + bare.slice(dot + 1).toLowerCase() : "";
}

function skipped(segment: string): boolean {
  return segment.startsWith(".") || SKIPPED.has(segment.toLowerCase());
}

/** Turns the entries of a picked folder into the root's file types and its sub-folders with theirs.
 *  Types are those of the files directly inside each folder (empty = any type, as the server reads it). */
export function summarize(name: string, entries: Entry[], truncated = false): FolderScan {
  const types = new Map<string, Set<string>>([["", new Set()]]);
  for (const entry of entries) {
    const segments = entry.path.split("/").filter(Boolean);
    if (segments.length === 0 || segments.some(skipped)) continue;
    const parent = segments.slice(0, -1).join("/");
    if (entry.kind === "directory") {
      if (segments.length <= MAX_DEPTH && !types.has(entry.path)) types.set(segments.join("/"), new Set());
      continue;
    }
    for (let i = 1; i < segments.length && i <= MAX_DEPTH; i++) {
      const folder = segments.slice(0, i).join("/");
      if (!types.has(folder)) types.set(folder, new Set());
    }
    const ext = extensionOf(segments.at(-1) ?? "");
    if (ext && types.has(parent)) types.get(parent)!.add(ext);
  }
  const sorted = (set: Set<string>) => [...set].sort();
  const subfolders = [...types.entries()].filter(([path]) => path !== "")
    .map(([path, set]) => ({ path, extensions: sorted(set) }))
    .sort((a, b) => a.path.localeCompare(b.path));
  return { name, extensions: sorted(types.get("")!), subfolders, truncated };
}

type DirHandle = { name: string; kind: "directory"; values(): AsyncIterable<{ name: string; kind: "file" | "directory" }> };
type PickerWindow = Window & { showDirectoryPicker?: (options?: { mode?: string }) => Promise<DirHandle> };

async function walk(dir: DirHandle, prefix: string, depth: number, out: Entry[]): Promise<boolean> {
  for await (const child of dir.values()) {
    if (out.length >= MAX_ENTRIES) return true;
    if (skipped(child.name)) continue;
    const path = prefix ? `${prefix}/${child.name}` : child.name;
    out.push({ path, kind: child.kind });
    if (child.kind === "directory" && depth < MAX_DEPTH && await walk(child as unknown as DirHandle, path, depth + 1, out)) return true;
  }
  return false;
}

/** Chromium: the File System Access picker (reads names lazily, no "upload" prompt). */
async function pickWithHandle(picker: NonNullable<PickerWindow["showDirectoryPicker"]>): Promise<FolderScan | null> {
  let root: DirHandle;
  try { root = await picker({ mode: "read" }); }
  catch { return null; } // the owner closed the picker
  const entries: Entry[] = [];
  const truncated = await walk(root, "", 1, entries);
  return summarize(root.name, entries, truncated);
}

/** Other browsers: a hidden folder input; it lists every file (names only are used). */
function pickWithInput(): Promise<FolderScan | null> {
  return new Promise((resolve) => {
    const input = document.createElement("input");
    input.type = "file";
    input.setAttribute("webkitdirectory", "");
    input.addEventListener("change", () => {
      const files = [...(input.files ?? [])];
      const first = files[0];
      if (!first) return resolve(null);
      const name = first.webkitRelativePath.split("/")[0] ?? "";
      const entries = files.slice(0, MAX_ENTRIES)
        .map((f) => ({ path: f.webkitRelativePath.split("/").slice(1).join("/"), kind: "file" as const }));
      resolve(summarize(name, entries, files.length > MAX_ENTRIES));
    });
    input.addEventListener("cancel", () => resolve(null));
    input.click();
  });
}

/** Opens the system folder picker; null when the owner cancels. */
export function pickFolder(): Promise<FolderScan | null> {
  const picker = (window as PickerWindow).showDirectoryPicker;
  return picker ? pickWithHandle(picker.bind(window)) : pickWithInput();
}
