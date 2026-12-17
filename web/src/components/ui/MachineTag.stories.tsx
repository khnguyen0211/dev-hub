import type { Meta, StoryObj } from "@storybook/react-vite";
import { MachineTag } from "./MachineTag";

const meta = { title: "UI/MachineTag", component: MachineTag, args: { name: "dev-pc", role: "owner" } } satisfies Meta<typeof MachineTag>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Owner: Story = {};
export const Member: Story = { args: { name: "test-pc", role: "member" } };
export const Revoked: Story = { args: { name: "old-laptop", off: true } };
