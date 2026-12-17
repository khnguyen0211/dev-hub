import type { Meta, StoryObj } from "@storybook/react-vite";
import { ApiError } from "../../lib/api";
import { ErrorState } from "./ErrorState";

const meta = { title: "UI/ErrorState", component: ErrorState } satisfies Meta<typeof ErrorState>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Network: Story = { args: { error: new TypeError("Failed to fetch"), onRetry: () => {} } };
export const FromServer: Story = { args: { error: new ApiError(403, "forbidden", "This machine is not a member of the project.") } };
