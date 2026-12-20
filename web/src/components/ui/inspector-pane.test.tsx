// The details pane closes per selection: another item opens it again, and "View details" brings it back.
import { act, cleanup, fireEvent, render, renderHook, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { I18nProvider } from "../../lib/i18n";
import { InspectorPane, useInspector } from "./InspectorPane";

afterEach(cleanup);

describe("useInspector", () => {
  it("stays closed for the item it was closed on and opens for another", () => {
    const { result, rerender } = renderHook(({ sel }) => useInspector(sel), { initialProps: { sel: "a" as string | undefined } });
    expect(result.current.open).toBe(true);
    act(() => result.current.close());
    expect(result.current.open).toBe(false);
    rerender({ sel: "b" });
    expect(result.current.open).toBe(true);
    rerender({ sel: "a" });
    expect(result.current.open).toBe(true); // closing "a" was forgotten when "b" was chosen
    act(() => result.current.close());
    act(() => result.current.show());
    expect(result.current.open).toBe(true);
  });
});

describe("InspectorPane", () => {
  it("renders nothing when closed and closes with its X", () => {
    let closed = 0;
    const view = (open: boolean) => <I18nProvider lang="en"><InspectorPane open={open} onClose={() => { closed++; }}><p>body</p></InspectorPane></I18nProvider>;
    const { rerender } = render(view(true));
    fireEvent.click(screen.getByRole("button", { name: "Close details" }));
    expect(closed).toBe(1);
    rerender(view(false));
    expect(screen.queryByText("body")).toBeNull();
  });
});
