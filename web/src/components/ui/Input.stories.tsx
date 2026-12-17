import type { Meta, StoryObj } from "@storybook/react-vite";
import { Input } from "./Input";

const meta = { title: "UI/Input", component: Input, args: { placeholder: "Filter by name" } } satisfies Meta<typeof Input>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Plain: Story = {};
export const WithIcon: Story = { args: { icon: "search", placeholder: "Search inside project files" } };
export const WithLabelAndHint: Story = { args: { label: "Name", hint: "2–63 lowercase letters, digits and dashes", placeholder: "sample-project" } };
