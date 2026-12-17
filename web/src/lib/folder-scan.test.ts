import { describe, expect, it } from "vitest";
import { summarize, type Entry } from "./folder-scan";

const file = (path: string): Entry => ({ path, kind: "file" });
const dir = (path: string): Entry => ({ path, kind: "directory" });

describe("summarize a picked folder", () => {
  it("gives the root's own file types and each sub-folder with the types of the files directly inside it", () => {
    const scan = summarize("knowledge", [file("README.md"), file("notes.TXT"), dir("specs"), file("specs/flow.md"),
      file("specs/diagram.png"), file("specs/deep/a.yaml")]);
    expect(scan).toEqual({
      name: "knowledge",
      extensions: [".md", ".txt"],
      subfolders: [{ path: "specs", extensions: [".md", ".png"] }, { path: "specs/deep", extensions: [".yaml"] }],
      truncated: false,
    });
  });

  it("skips hidden folders, dependencies and build output", () => {
    const scan = summarize("app", [dir(".git"), file(".git/config"), file("node_modules/x/index.js"), file("bin/app.exe"),
      file("src/main.ts"), file(".env")]);
    expect(scan.subfolders).toEqual([{ path: "src", extensions: [".ts"] }]);
    expect(scan.extensions).toEqual([]);
  });

  it("keeps an empty sub-folder (any type) and ignores files without an extension", () => {
    const scan = summarize("logs", [dir("empty"), file("Makefile")]);
    expect(scan.subfolders).toEqual([{ path: "empty", extensions: [] }]);
    expect(scan.extensions).toEqual([]);
  });

  it("stops at four levels of sub-folders", () => {
    const scan = summarize("r", [file("a/b/c/d/e/deep.md")]);
    expect(scan.subfolders.map((s) => s.path)).toEqual(["a", "a/b", "a/b/c", "a/b/c/d"]);
  });
});
