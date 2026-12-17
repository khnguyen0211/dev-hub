import type { Meta, StoryObj } from "@storybook/react-vite";
import { HelpPopover } from "./HelpPopover";

const meta = {
  title: "UI/HelpPopover", component: HelpPopover,
  args: { title: "Revisions", children: "Every accepted push makes one revision. Pick an older one to see the files as they were then." },
} satisfies Meta<typeof HelpPopover>;
export default meta;
export const Default: StoryObj<typeof meta> = {};
