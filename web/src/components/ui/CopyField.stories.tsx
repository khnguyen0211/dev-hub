import type { Meta, StoryObj } from "@storybook/react-vite";
import { CopyField } from "./CopyField";

const meta = {
  title: "UI/CopyField", component: CopyField,
  args: { value: "https://hub.example.com/join/dhi_sample", label: "Invitation link" },
} satisfies Meta<typeof CopyField>;
export default meta;
export const Link: StoryObj<typeof meta> = {};
export const CommandWithIcon: StoryObj<typeof meta> = { args: { value: "devhub pull-build 1.4.3-rc1", label: "Command", iconOnly: true } };
