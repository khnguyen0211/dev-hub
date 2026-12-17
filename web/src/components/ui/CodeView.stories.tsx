import type { Meta, StoryObj } from "@storybook/react-vite";
import { CodeView } from "./CodeView";

const meta = {
  title: "UI/CodeView", component: CodeView,
  args: {
    label: "install.log",
    lines: [{ n: 1, text: "Starting install of Setup.msi" }, { n: 2, text: "WARN slow disk" },
      { n: 40, text: "ERROR 1603: fatal error during installation" }, { n: 41, text: "<script>stays text</script>" }],
  },
} satisfies Meta<typeof CodeView>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Log: Story = {};
export const Highlighted: Story = { args: { highlightText: "error" } };
export const PlainText: Story = { args: { markLevels: false } };
