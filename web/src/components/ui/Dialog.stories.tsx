import type { Meta, StoryObj } from "@storybook/react-vite";
import { useState } from "react";
import { Button } from "./Button";
import { Dialog } from "./Dialog";
import { Input } from "./Input";

function Demo() {
  const [open, setOpen] = useState(true);
  return (
    <>
      <Button onClick={() => setOpen(true)}>Open dialog</Button>
      <Dialog open={open} onOpenChange={setOpen} title="New machine" description="Its token is shown once."
        footer={<><Button onClick={() => setOpen(false)}>Cancel</Button><Button variant="ink">Create</Button></>}>
        <Input label="Name" placeholder="test-pc" />
      </Dialog>
    </>
  );
}

const meta = { title: "UI/Dialog", component: Demo } satisfies Meta<typeof Demo>;
export default meta;
export const Default: StoryObj<typeof meta> = {};
