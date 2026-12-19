import type { Meta, StoryObj } from "@storybook/react-vite";
import { ProjectTreeHeader } from "./ProjectTreeHeader";

const meta = {
  title: "UI/ProjectTreeHeader",
  component: ProjectTreeHeader,
  args: { project: "sample-project", side: "dev", what: "Builds · 4", meta: "612 MB" },
} satisfies Meta<typeof ProjectTreeHeader>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Builds: Story = {};
export const Runs: Story = { args: { side: "test", what: "Runs · 6", meta: undefined } };
