import type { Meta, StoryObj } from "@storybook/react-vite";
import { FileKindPanel } from "./FileKindPanel";

const meta = {
  title: "UI/FileKindPanel",
  component: FileKindPanel,
  args: { name: "abcd.zip", kind: "archive", size: 38_000_000, sha256: "e2c7".padEnd(60, "0") + "51d0", href: "#", pullCommand: "devhub pull-run 12" },
} satisfies Meta<typeof FileKindPanel>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Archive: Story = {};
export const Binary: Story = { args: { name: "Setup.exe", kind: "binary", pullCommand: "devhub pull-build 1.4.3-rc1" } };
