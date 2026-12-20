import type { Meta, StoryObj } from "@storybook/react-vite";
import { InspectorPane } from "./InspectorPane";
import { KeyValue } from "./KeyValue";

function Demo() {
  return (
    <div className="ide" style={{ height: 320, gridTemplateColumns: "1fr 300px" }}>
      <section className="viewer"><p className="small muted" style={{ padding: 14 }}>Viewer: the details pane closes with its X.</p></section>
      <InspectorPane open onClose={() => {}}>
        <div className="isec"><KeyValue tight items={[["Pushed by", "An"], ["At", "Dec 19 17:56"]]} /></div>
      </InspectorPane>
    </div>
  );
}

const meta = { title: "UI/InspectorPane", component: Demo } satisfies Meta<typeof Demo>;
export default meta;
export const Default: StoryObj<typeof meta> = {};
