import type { Meta, StoryObj } from "@storybook/react-vite";
import { DeviceTag, WhoTag } from "./WhoTag";

const meta = { title: "UI/WhoTag", component: WhoTag, args: { who: "An Tran @ dev-pc" } } satisfies Meta<typeof WhoTag>;
export default meta;
type Story = StoryObj<typeof meta>;

export const OnADevice: Story = {};
export const OnTheWeb: Story = { args: { who: "An Tran" } };
export const Toned: Story = { args: { who: "Binh Le @ test-rig-1", tone: "test" } };
export const DeviceOnly: Story = { render: () => <DeviceTag name="dev-pc" tone="dev" /> };
