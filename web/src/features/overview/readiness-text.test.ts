// Readiness text: English as the server sends it, Vietnamese composed from the key, state and overview data.
import { describe, expect, it } from "vitest";
import type { Overview, ReadinessCheck } from "../../api/types";
import { readinessText } from "./readiness-text";

const data = {
  revision: 4,
  newest_build: "1.4.2-rc4",
  lineage: { revisions: [], runs: [], builds: [{ version: "1.4.2-rc4", revision: 2, created_at: "2026-12-17T04:33:00Z" }] },
} as unknown as Overview;

const check = (key: string, state: string, label: string, detail: string): ReadinessCheck => ({ key, state, label, detail });

describe("readinessText", () => {
  it("keeps the server's English text", () => {
    const c = check("files", "ok", "Project has files", "r4");
    expect(readinessText(c, data, "en")).toEqual({ label: "Project has files", detail: "r4" });
  });

  it("translates every known check to Vietnamese", () => {
    expect(readinessText(check("files", "ok", "", "r4"), data, "vi")).toEqual({ label: "Dự án đã có tệp", detail: "r4" });
    expect(readinessText(check("member", "todo", "", ""), data, "vi").detail).toBe("Mời người sẽ test các build");
    expect(readinessText(check("build", "ok", "", "1.4.2-rc4 → r2"), data, "vi").detail).toBe("1.4.2-rc4 → r2");
    expect(readinessText(check("run", "ok", "", "3 run(s)"), data, "vi")).toEqual({ label: "Build mới nhất đã có run", detail: "3 run" });
    expect(readinessText(check("unbuilt", "info", "", ""), data, "vi")).toEqual({
      label: "r4 chưa nằm trong build nào",
      detail: "Các run của 1.4.2-rc4 vẫn đọc r2",
    });
  });

  it("falls back to English for a key it does not know", () => {
    const c = check("future", "info", "Something new", "detail");
    expect(readinessText(c, data, "vi")).toEqual({ label: "Something new", detail: "detail" });
  });
});
