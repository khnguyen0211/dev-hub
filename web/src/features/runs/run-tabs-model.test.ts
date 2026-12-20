import { describe, expect, it } from "vitest";
import {
  afterClosing, closeAll, closeOthers, closeTab, closeToTheRight, emptyTabs, order, togglePin, withTab, type TabsState,
} from "./run-tabs-model";

const files = ["a.log", "b.log", "c.log", "d.log"];
const opened = (...names: string[]): TabsState => names.reduce(withTab, emptyTabs);

describe("run tabs model", () => {
  it("opens a file once and keeps the order it was opened in", () => {
    const s = opened("b.log", "a.log", "b.log");
    expect(order(s, files)).toEqual(["b.log", "a.log"]);
  });

  it("puts pinned tabs first and never closes them", () => {
    let s = opened("a.log", "b.log", "c.log");
    s = togglePin(s, "c.log");
    expect(order(s, files)).toEqual(["c.log", "a.log", "b.log"]);
    expect(order(closeTab(s, "c.log"), files)).toContain("c.log");
    expect(order(closeAll(s), files)).toEqual(["c.log"]);
    expect(order(closeOthers(s, "a.log"), files)).toEqual(["c.log", "a.log"]);
  });

  it("unpinning returns the tab to the open ones", () => {
    const s = togglePin(togglePin(opened("a.log", "b.log"), "a.log"), "a.log");
    expect(order(s, files)).toEqual(["b.log", "a.log"]);
  });

  it("closes to the right of a tab, keeping pinned ones", () => {
    let s = opened("a.log", "b.log", "c.log", "d.log");
    s = togglePin(s, "d.log");
    const bar = order(s, files); // d a b c
    expect(order(closeToTheRight(s, "a.log", bar), files)).toEqual(["d.log", "a.log"]);
  });

  it("drops names the run no longer has", () => {
    expect(order(opened("a.log", "gone.log"), files)).toEqual(["a.log"]);
  });

  it("moves to the right neighbour, else the left, else nothing", () => {
    expect(afterClosing(["a", "b", "c"], "b")).toBe("c");
    expect(afterClosing(["a", "b", "c"], "c")).toBe("b");
    expect(afterClosing(["a"], "a")).toBeUndefined();
  });
});
