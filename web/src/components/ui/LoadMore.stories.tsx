import type { Meta, StoryObj } from "@storybook/react-vite";
import { ApiError } from "../../lib/api";
import { LoadMore } from "./LoadMore";

const meta = {
  title: "UI/LoadMore",
  component: LoadMore,
  args: { hasMore: true, pending: false, error: null, onLoad: () => {}, label: "Load older runs" },
} satisfies Meta<typeof LoadMore>;
export default meta;
type Story = StoryObj<typeof meta>;

export const More: Story = {};
export const Loading: Story = { args: { pending: true } };
export const Failed: Story = {
  args: { error: new ApiError(503, "unavailable", "m", {}, "The server cannot reach its database.", "Try again in a minute.") },
};
