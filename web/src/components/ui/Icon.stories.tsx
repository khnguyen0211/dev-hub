import type { Meta, StoryObj } from "@storybook/react-vite";
import { Icon, ICON_NAMES } from "./Icon";

const meta = { title: "UI/Icon", component: Icon, args: { name: "files" } } satisfies Meta<typeof Icon>;
export default meta;
type Story = StoryObj<typeof meta>;

export const One: Story = {};
export const All: Story = {
  render: () => (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 12 }}>
      {ICON_NAMES.map((name) => <span key={name} className="row small"><Icon name={name} />{name}</span>)}
    </div>
  ),
};
