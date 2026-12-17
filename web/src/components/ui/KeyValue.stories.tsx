import type { Meta, StoryObj } from "@storybook/react-vite";
import { KeyValue } from "./KeyValue";

const meta = {
  title: "UI/KeyValue", component: KeyValue,
  args: { items: [["Version", <span className="mono">3 · r12</span>], ["Pushed by", "dev-pc"], ["Size", "14 KB"]] },
} satisfies Meta<typeof KeyValue>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
export const Tight: Story = { args: { tight: true } };
