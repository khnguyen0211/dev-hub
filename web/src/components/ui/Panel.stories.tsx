import type { Meta, StoryObj } from "@storybook/react-vite";
import { Button } from "./Button";
import { HelpPopover } from "./HelpPopover";
import { Panel } from "./Panel";

const meta = { title: "UI/Panel", component: Panel, args: { title: "Readiness", children: "Panel body" } } satisfies Meta<typeof Panel>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};
export const WithHelpAndActions: Story = {
  args: { help: <HelpPopover title="Readiness">What the project still needs.</HelpPopover>, actions: <Button size="sm">All runs</Button> },
};
