import type { Meta, StoryObj } from "@storybook/react-vite";
import { Button } from "./Button";

const meta = { title: "UI/Button", component: Button, args: { children: "Publish build" } } satisfies Meta<typeof Button>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
export const Ink: Story = { args: { variant: "ink" } };
export const WithIcon: Story = { args: { icon: "download", children: "Download" } };
export const Small: Story = { args: { size: "sm" } };
export const Disabled: Story = { args: { disabled: true } };
