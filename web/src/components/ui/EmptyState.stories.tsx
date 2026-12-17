import type { Meta, StoryObj } from "@storybook/react-vite";
import { EmptyState } from "./EmptyState";

const meta = { title: "UI/EmptyState", component: EmptyState, args: { icon: "terminal", title: "No runs yet" } } satisfies Meta<typeof EmptyState>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
export const WithCommand: Story = { args: { children: <code>devhub push-run smoke --build 1.4.2 logs/</code> } };
