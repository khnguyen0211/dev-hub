import type { Meta, StoryObj } from "@storybook/react-vite";
import { useState } from "react";
import { Tree } from "./Tree";

function Demo({ filter }: { filter?: string }) {
  const [selected, setSelected] = useState("docs/install.md");
  return <Tree label="Project files" filter={filter} selected={selected} onSelect={setSelected}
    folders={[{ path: "docs", title: "How to install and test" }, { path: "bench-notes", open: true }]}
    files={[{ path: "README.md", size: "2 KB" }, { path: "docs/install.md", size: "4 KB" }, { path: "docs/api/errors.md", size: "1 KB" }]} />;
}

const meta = { title: "UI/Tree", component: Demo } satisfies Meta<typeof Demo>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
export const Filtered: Story = { args: { filter: "err" } };
