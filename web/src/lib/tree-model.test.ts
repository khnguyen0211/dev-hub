// The tree adapters of plan 005 D5.7: grouping, ordering, markers and the "not counted" errors.
import { describe, expect, it } from "vitest";
import { deviceOf, treeFromBuilds, treeFromPaths, treeFromRuns, type RunLike, type TreeNode } from "./tree-model";

const labels = (nodes: TreeNode[]) => nodes.map((n) => n.label);
const size = (n: number) => `${n} B`;
const newText = (r: number) => `new · r${r}`;

describe("treeFromPaths", () => {
  const folders = [{ path: "Logs", description: "per ticket" }, { path: "Logs/DEMO-142", created_revision: 14 },
    { path: "empty" }, { path: "" }];
  const files = [{ path: "readme.md", size: "1 KB" }, { path: "Logs/DEMO-142/b.md", size: "2 KB" },
    { path: "Logs/DEMO-142/a.zip", size: "3 KB", kind: "archive" }, { path: "src/x/y.cs", size: "4 KB" }];

  it("nests files under folders, folders first, keeps empty folders and counts files", () => {
    const tree = treeFromPaths(folders, files, { locked: false, newestRevision: 14, newText });
    expect(labels(tree)).toEqual(["empty/", "Logs/", "src/", "readme.md"]);
    const logs = tree[1]!;
    expect([logs.size, logs.title, logs.children[0]!.size]).toEqual(["2", "per ticket", "2"]);
    expect(labels(logs.children[0]!.children)).toEqual(["a.zip", "b.md"]);
    expect(logs.children[0]!.children[0]!.icon).toBe("box");
    expect(tree[2]!.children[0]!.id).toBe("src/x");
  });

  it("marks folders made by the newest revision, or locks every folder when the setting is off", () => {
    const on = treeFromPaths(folders, files, { locked: false, newestRevision: 14, newText });
    expect(on[1]!.marker).toBeUndefined();
    expect([on[1]!.children[0]!.marker, on[1]!.children[0]!.markerText]).toEqual(["new", "new · r14"]);
    expect(treeFromPaths(folders, files, { locked: false, newestRevision: 15, newText })[1]!.children[0]!.marker).toBeUndefined();
    const off = treeFromPaths(folders, files, { locked: true, newestRevision: 14, newText });
    expect([off[0]!.marker, off[1]!.marker, off[1]!.children[0]!.marker]).toEqual(["lock", "lock", "lock"]);
  });
});

describe("treeFromBuilds", () => {
  it("makes one folder per build with its files, revision, pin and error lines", () => {
    const tree = treeFromBuilds([
      { version: "1.4.2-rc4", revision: 9, pinned: false, error_count: 2,
        files: [{ name: "Setup.exe", size: 10, kind: "binary" }, { name: "s.zip", size: 5, kind: "archive" }] },
      { version: "1.4.1", revision: null, pinned: true, error_count: 0, files: [] },
    ], size);
    expect(tree.map((n) => [n.id, n.label, n.badge, n.size, n.tone, n.pinned])).toEqual([
      ["b:1.4.2-rc4", "1.4.2-rc4/", "r9", "2 err", "fail", undefined],
      ["b:1.4.1", "1.4.1/", undefined, "0 err", undefined, true],
    ]);
    expect(tree[0]!.children.map((n) => [n.id, n.icon, n.size])).toEqual([
      ["b:1.4.2-rc4/Setup.exe", "file", "10 B"], ["b:1.4.2-rc4/s.zip", "box", "5 B"]]);
  });
});

describe("treeFromRuns", () => {
  const run = (number: number, build: string | null, more: Partial<RunLike> = {}): RunLike => ({
    number, name: `run-${number}`, build, error_count: 0, errors_counted: true, pushed_by: "Binh Le @ test-pc",
    pulled_by: [], created_at: "2026-12-16T00:00:00Z", files: [{ name: "a.log", size: 1, kind: "text" }], ...more });

  it("groups by build in the builds' order, then no build; runs newest first", () => {
    const tree = treeFromRuns([run(1, null), run(2, "1.0"), run(5, "2.0"), run(3, "2.0"), run(4, "old")],
      ["2.0", "1.0"], size, "no build");
    expect(labels(tree)).toEqual(["build 2.0", "build 1.0", "build old", "no build"]);
    expect(labels(tree[0]!.children)).toEqual(["#5 run-5", "#3 run-3"]);
    expect([tree[0]!.icon, tree[3]!.icon, tree[0]!.kind]).toEqual(["box", undefined, "group"]);
  });

  it("puts builds that are not loaded after the others, by their newest run and not by the letters of the version", () => {
    const tree = treeFromRuns([run(9, "3.0.0"), run(8, "1.0.29"), run(7, "1.0.10"), run(6, "1.0.2"), run(5, null)], ["3.0.0"], size, "no build");
    expect(labels(tree)).toEqual(["build 3.0.0", "build 1.0.29", "build 1.0.10", "build 1.0.2", "no build"]);
  });

  it("shows – when no file was counted, error lines otherwise, the device and not-pulled files", () => {
    const tree = treeFromRuns([
      run(13, null, { error_count: 3 }),
      run(12, null, { errors_counted: false, pulled_by: ["An @ dev-pc"], files: [{ name: "abcd.zip", size: 9, kind: "archive" }] }),
    ], [], size, "no build");
    const [a, b] = tree[0]!.children;
    expect([a!.size, a!.tone, a!.who, a!.children[0]!.dot]).toEqual(["3 err", "fail", "test-pc", true]);
    expect([b!.size, b!.tone, b!.children[0]!.dot, b!.children[0]!.icon, b!.id]).toEqual(["–", undefined, false, "box", "r:12"]);
  });

  it("reads the device from a who label", () => {
    expect([deviceOf("An Tran @ dev-pc"), deviceOf("An Tran")]).toEqual(["dev-pc", "An Tran"]);
  });
});
