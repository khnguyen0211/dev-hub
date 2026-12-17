// Behaviour of the shared components: tree building and selection, segmented choice, text-only log view.
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { CodeView } from "./CodeView";
import { Seg } from "./Seg";
import { buildTree, Tree } from "./Tree";

afterEach(cleanup);

describe("buildTree", () => {
  it("nests files under their folders, folders first, and keeps empty structure folders", () => {
    const root = buildTree([{ path: "docs" }, { path: "empty", open: true }], [
      { path: "readme.md" }, { path: "docs/b.md" }, { path: "docs/a.md" }, { path: "src/x/y.cs" }]);
    expect(root.children.map((c) => c.name)).toEqual(["docs", "empty", "src", "readme.md"]);
    expect(root.children[0]!.children.map((c) => c.name)).toEqual(["a.md", "b.md"]);
    expect(root.children[2]!.children[0]!.path).toBe("src/x");
  });
});

describe("Tree", () => {
  const files = [{ path: "docs/a.md" }, { path: "logs/run.log" }];
  it("selects a file by click and by keyboard", () => {
    const onSelect = vi.fn();
    render(<Tree label="Files" folders={[]} files={files} onSelect={onSelect} />);
    fireEvent.click(screen.getByText("a.md"));
    fireEvent.keyDown(screen.getByText("run.log").parentElement!, { key: "Enter" });
    expect(onSelect.mock.calls).toEqual([["docs/a.md"], ["logs/run.log"]]);
  });
  it("filters by name and collapses a folder", () => {
    const { rerender } = render(<Tree label="Files" folders={[]} files={files} onSelect={() => {}} filter="run" />);
    expect(screen.queryByText("a.md")).toBeNull();
    rerender(<Tree label="Files" folders={[]} files={files} onSelect={() => {}} />);
    fireEvent.click(screen.getByText("docs/"));
    expect(screen.queryByText("a.md")).toBeNull();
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
