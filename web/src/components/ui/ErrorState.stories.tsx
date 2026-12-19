import type { Meta, StoryObj } from "@storybook/react-vite";
import { ApiError } from "../../lib/api";
import { ErrorState } from "./ErrorState";

const meta = { title: "UI/ErrorState", component: ErrorState } satisfies Meta<typeof ErrorState>;
export default meta;
type Story = StoryObj<typeof meta>;

export const Network: Story = { args: { error: new TypeError("Failed to fetch"), onRetry: () => {} } };
export const FromServer: Story = {
  args: {
    error: new ApiError(403, "forbidden", "", {}, "Binh Le is member of sample-project, and manage_structure needs a project owner.",
      "Ask a project owner of sample-project to do it (web: Projects → Users lists them)."),
  },
};
export const WithProblems: Story = {
  args: {
    error: new ApiError(422, "push_refused", "", {
      problems: [
        { path: "tmp/x.md", code: "outside_structure", message: "Folder tmp/ does not exist and this project does not let a push create folders.", fix: "Put the file in an existing folder." },
        { path: "knowledge/r.log", code: "type_not_allowed", message: "Folder knowledge/ takes only .md; knowledge/r.log is .log.", fix: "Put the file in a folder that takes .log." },
      ],
    }, "The push was refused as a whole; nothing was taken: 2 problem(s).", "Fix each problem as its line says, then push all the files again."),
    onRetry: () => {},
  },
};
export const OlderServer: Story = { args: { error: new ApiError(403, "forbidden", "Only an owner of the project may do this.") } };
