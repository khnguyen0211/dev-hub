import type { Meta, StoryObj } from "@storybook/react-vite";
import { Button } from "./Button";
import { Tooltip } from "./Tooltip";

const meta = { title: "UI/Tooltip", component: Tooltip, args: { content: "Dec 17 2026, 09:10:22", children: <Button>Hover me</Button> } } satisfies Meta<typeof Tooltip>;
export default meta;
export const Default: StoryObj<typeof meta> = {};
