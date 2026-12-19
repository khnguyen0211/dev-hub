// Behaviour of the shared components: tree building and selection, segmented choice, text-only log view.
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { CodeView } from "./CodeView";
import { Seg } from "./Seg";
import { treeFromPaths } from "../../lib/tree-model";
import { Tree } from "./Tree";

afterEach(cleanup);

describe("Tree", () => {
  const nodes = treeFromPaths([], [{ path: "docs/a.md", size: "1 KB" }, { path: "logs/run.log", size: "2 KB" }],
    { locked: false, newText: (r) => `new · r${r}` });
  it("selects a file by click and by keyboard", () => {
    const onSelect = vi.fn();
    render(<Tree label="Files" nodes={nodes} onSelect={onSelect} />);
    fireEvent.click(screen.getByText("a.md"));
    fireEvent.keyDown(screen.getByText("run.log").parentElement!, { key: "Enter" });
    expect(onSelect.mock.calls.map((c) => c[0])).toEqual(["docs/a.md", "logs/run.log"]);
  });
  it("filters by name and collapses a folder", () => {
    const { rerender } = render(<Tree label="Files" nodes={nodes} onSelect={() => {}} filter="run" />);
    expect(screen.queryByText("a.md")).toBeNull();
    rerender(<Tree label="Files" nodes={nodes} onSelect={() => {}} />);
    fireEvent.click(screen.getByText("docs/"));
    expect(screen.queryByText("a.md")).toBeNull();
  });
  it("selects a folder when asked to, and opens only the folder that holds the selection", () => {
    const onSelect = vi.fn();
    const { rerender } = render(<Tree label="Builds" nodes={nodes} onSelect={onSelect} selectFolders startClosed />);
    expect(screen.queryByText("a.md")).toBeNull();
    fireEvent.click(screen.getByText("docs/"));
    expect(onSelect.mock.calls[0]![0]).toBe("docs");
    rerender(<Tree label="Builds" nodes={nodes} onSelect={onSelect} selectFolders startClosed selected="docs" />);
    expect(screen.getByText("a.md")).toBeTruthy();
    expect(screen.queryByText("run.log")).toBeNull();
  });
});

describe("Seg", () => {
  it("marks the current option and reports a new choice", () => {
    const onChange = vi.fn();
    render(<Seg label="Theme" value="light" onChange={onChange}
      options={[{ value: "light", label: "Light" }, { value: "dark", label: "Dark" }]} />);
    expect(screen.getByRole("radio", { name: "Light" }).getAttribute("aria-checked")).toBe("true");
    fireEvent.click(screen.getByRole("radio", { name: "Dark" }));
    expect(onChange).toHaveBeenCalledWith("dark");
  });
});

describe("CodeView", () => {
  it("renders stored HTML as text, marks error lines and gaps", () => {
    const { container } = render(<CodeView label="log" lines={[
      { n: 1, text: "<img src=x onerror=alert(1)>" }, { n: 5, text: "ERROR boom" }]} />);
    expect(container.querySelector("img")).toBeNull();
    expect(screen.getByText("<img src=x onerror=alert(1)>")).toBeTruthy();
    expect(container.querySelector('[data-line="5"]')!.className).toBe("err");
    expect(container.querySelector(".sep")).not.toBeNull();
  });
});
