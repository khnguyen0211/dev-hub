import type { Meta, StoryObj } from "@storybook/react-vite";
import { useState } from "react";
import { Seg } from "./Seg";

const meta = { title: "UI/Seg", component: Seg } satisfies Meta<typeof Seg>;
export default meta;
type Story = StoryObj<typeof meta>;

function Demo({ mini }: { mini?: boolean }) {
  const [value, setValue] = useState<"all" | "errors" | "not_pulled">("all");
  return <Seg mini={mini} label="Show" value={value} onChange={setValue} options={[
    { value: "all", label: "All", count: 12 }, { value: "errors", label: "With errors", count: 3 }, { value: "not_pulled", label: "Not pulled" }]} />;
}

export const Default: Story = { args: { label: "", value: "", onChange: () => {}, options: [] }, render: () => <Demo /> };
export const Mini: Story = { args: { label: "", value: "", onChange: () => {}, options: [] }, render: () => <Demo mini /> };
