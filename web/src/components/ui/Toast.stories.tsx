import type { Meta, StoryObj } from "@storybook/react-vite";
import { Button } from "./Button";
import { ToastProvider, useToast } from "./Toast";

function Demo() {
  const toast = useToast();
  return (
    <div className="row" style={{ gap: 8 }}>
      <Button onClick={() => toast("ok", "Invitation e-mailed to chi@example.com.")}>Success</Button>
      <Button onClick={() => toast("fail", "Could not send the e-mail. Send the link yourself.")}>Failure</Button>
    </div>
  );
}

const meta = {
  title: "UI/Toast",
  component: Demo,
  decorators: [(Story) => <ToastProvider><Story /></ToastProvider>],
} satisfies Meta<typeof Demo>;
export default meta;
export const Default: StoryObj<typeof meta> = {};
