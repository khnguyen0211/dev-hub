import type { Meta, StoryObj } from "@storybook/react-vite";
import { IconButton } from "./IconButton";

const meta = { title: "UI/IconButton", component: IconButton, args: { icon: "download", label: "Download" } } satisfies Meta<typeof IconButton>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
export const Ghost: Story = { args: { variant: "ghost", icon: "x", label: "Close" } };
export const Pressed: Story = { args: { pressed: true, icon: "filter", label: "Filter" } };
