import type { Meta, StoryObj } from "@storybook/react-vite";
import { Note } from "./Note";

const meta = { title: "UI/Note", component: Note, args: { children: "Shown once. Send it to the invited user." } } satisfies Meta<typeof Note>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Info: Story = {};
export const Wait: Story = { args: { tone: "wait" } };
export const Fail: Story = { args: { tone: "fail", children: "Folder 'logs' accepts .log and .txt only." } };
