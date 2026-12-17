import type { Meta, StoryObj } from "@storybook/react-vite";
import { LineageChip } from "./LineageChip";

const meta = {
  title: "UI/LineageChip", component: LineageChip,
  args: { links: [{ kind: "files", value: "r12", onClick: () => {} }, { kind: "build", value: "1.4.2", onClick: () => {} }, { kind: "run", value: "#14" }] },
} satisfies Meta<typeof LineageChip>;
export default meta;
export const Default: StoryObj<typeof meta> = {};
