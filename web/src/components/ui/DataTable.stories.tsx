import type { Meta, StoryObj } from "@storybook/react-vite";
import { useState } from "react";
import { StatusChip } from "./Chip";
import { DataTable } from "./DataTable";

type Row = { n: number; name: string; status: string; errors: number };
const rows: Row[] = [{ n: 14, name: "smoke", status: "fail", errors: 3 }, { n: 13, name: "install", status: "pass", errors: 0 }];

function Demo() {
  const [selected, setSelected] = useState("14");
  return <DataTable<Row> label="Runs" rows={rows} rowKey={(r) => String(r.n)} selected={selected} onSelect={(r) => setSelected(String(r.n))} columns={[
    { key: "run", header: "Run", cell: (r) => <span className="mono">#{r.n} {r.name}</span> },
    { key: "st", header: "Status", cell: (r) => <StatusChip status={r.status} label={r.status} /> },
    { key: "err", header: "Errors", cell: (r) => r.errors },
  ]} />;
}

const meta = { title: "UI/DataTable", component: Demo } satisfies Meta<typeof Demo>;
export default meta;
export const Selectable: StoryObj<typeof meta> = {};

/** No rows: the table says what is missing instead of showing headers alone. */
export const Empty: StoryObj<typeof meta> = { render: () => <DataTable<Row> label="Runs" rows={[]} rowKey={(r) => String(r.n)}
  empty="No run yet. Push one with devhub push-run." columns={[{ key: "run", header: "Run", cell: (r) => r.name }, { key: "st", header: "Status", cell: (r) => r.status }]} /> };
