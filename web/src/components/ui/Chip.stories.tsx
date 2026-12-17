import type { Meta, StoryObj } from "@storybook/react-vite";
import { Chip, StatusChip } from "./Chip";

const meta = { title: "UI/Chip", component: Chip, args: { children: "r12" } } satisfies Meta<typeof Chip>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Tones: Story = {
  render: () => (
    <div className="row wrap">
      {(["plain", "pass", "fail", "wait", "dev", "test", "ink"] as const).map((tone) => <Chip key={tone} tone={tone}>{tone}</Chip>)}
    </div>
  ),
};
export const Square: Story = { args: { square: true, tone: "fail", children: "refused" } };
export const Status: Story = {
  render: () => <div className="row"><StatusChip status="pass" label="pass" /><StatusChip status="fail" label="fail" /><StatusChip status="unknown" label="unknown" /></div>,
};
