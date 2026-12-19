import type { Meta, StoryObj } from "@storybook/react-vite";
import { useState } from "react";
import { treeFromBuilds, treeFromPaths, treeFromRuns } from "../../lib/tree-model";
import { Tree } from "./Tree";

const size = (n: number) => `${Math.round(n / 1024)} KB`;
const paths = (locked: boolean) => treeFromPaths(
  [{ path: "docs", description: "How to install and test" }, { path: "Logs" }, { path: "Logs/DEMO-142", created_revision: 14 }],
  [{ path: "README.md", size: "2 KB" }, { path: "docs/install.md", size: "4 KB" }, { path: "Logs/DEMO-142/plan.md", size: "3 KB" },
    { path: "Logs/DEMO-142/captures.zip", size: "1 MB", kind: "archive" }],
  { locked, newestRevision: 14, newText: (r) => `new · r${r}` });
const builds = treeFromBuilds([
  { version: "1.4.2-rc4", revision: 9, pinned: false, error_count: 2,
    files: [{ name: "Setup.exe", size: 190_000_000, kind: "binary" }, { name: "symbols.zip", size: 42_000_000, kind: "archive" },
      { name: "release-notes.md", size: 3000, kind: "text" }] },
  { version: "1.4.1", revision: 1, pinned: true, error_count: 0, files: [{ name: "Setup.exe", size: 180_000_000, kind: "binary" }] },
], size);
const at = "2026-12-16T21:40:00Z";
const runs = treeFromRuns([
  { number: 13, name: "smoke-ffb-retry", build: "1.4.2-rc4", error_count: 3, errors_counted: true, pushed_by: "Binh @ test-pc",
    pulled_by: [], created_at: at, files: [{ name: "service.log", size: 6_100_000, kind: "text" }, { name: "env.json", size: 2000, kind: "text" }] },
  { number: 12, name: "smoke-ffb", build: "1.4.2-rc4", error_count: 0, errors_counted: false, pushed_by: "Binh @ test-pc",
    pulled_by: ["An @ dev-pc"], created_at: at, files: [{ name: "abcd.zip", size: 38_000_000, kind: "archive" }] },
  { number: 8, name: "device-check", build: null, error_count: 0, errors_counted: true, pushed_by: "Binh @ test-pc",
    pulled_by: [], created_at: at, files: [{ name: "check.log", size: 4000, kind: "text" }] },
], ["1.4.2-rc4"], size, "no build");

function Demo({ which, filter }: { which: "files" | "locked" | "builds" | "runs"; filter?: string }) {
  const [selected, setSelected] = useState<string>();
  const nodes = which === "builds" ? builds : which === "runs" ? runs : paths(which === "locked");
  return <Tree label="Demo" filter={filter} selected={selected} onSelect={setSelected}
    selectFolders={which === "builds" || which === "runs"} startClosed={which === "runs"} nodes={nodes} />;
}

const meta = { title: "UI/Tree", component: Demo, args: { which: "files" } } satisfies Meta<typeof Demo>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Files: Story = {};
export const FilesWithTheSettingOff: Story = { args: { which: "locked" } };
export const Filtered: Story = { args: { filter: "plan" } };
export const Builds: Story = { args: { which: "builds" } };
export const Runs: Story = { args: { which: "runs" } };
