// Display helpers and the safe Markdown renderer (stored text never becomes HTML).
import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { absoluteTime, countOf, formatSize, initials, relativeTime, shortCommit } from "./format";
import { headings, Markdown } from "./markdown";

afterEach(cleanup);

describe("format", () => {
  it("formats sizes in human units", () => {
    expect(formatSize(0)).toBe("0 B");
    expect(formatSize(1536)).toBe("1.5 KB");
    expect(formatSize(5 * 1024 ** 3)).toBe("5 GB");
    expect(formatSize(-1)).toBe("–");
  });
  it("gives relative and absolute times, and passes bad input through", () => {
    const now = new Date("2026-12-17T10:00:00Z");
    expect(relativeTime("2026-12-17T09:58:00Z", now)).toBe("2 minutes ago");
    expect(absoluteTime("not a date")).toBe("not a date");
  });
  it("counts with the right English plural", () => {
    expect(countOf(1, "file", "files")).toBe("1 file");
    expect(countOf(0, "file", "files")).toBe("0 files");
    expect(countOf(3, "tệp", "tệp")).toBe("3 tệp");
  });
  it("shortens a git commit to 7 digits and keeps a short one whole", () => {
    expect(shortCommit("32189b6d64846bdcb373dbe67090903a8afb8a1f")).toBe("32189b6");
    expect(shortCommit("9f2c1ab")).toBe("9f2c1ab");
    expect(shortCommit("abcd")).toBe("abcd");
  });
  it("makes initials from names", () => {
    expect(initials("sample-project")).toBe("SP");
    expect(initials("dev")).toBe("DE");
  });
});

describe("Markdown", () => {
  it("renders headings, lists and code, and never raw HTML or live links", () => {
    const source = "# Title\n\n- one\n- two\n\n```\n<script>x</script>\n```\n\n<b>bold?</b> [link](javascript:alert(1))";
    const { container } = render(<Markdown source={source} />);
    expect(container.querySelector("h1")!.textContent).toBe("Title");
    expect(container.querySelectorAll("li")).toHaveLength(2);
    expect(container.querySelector("script")).toBeNull();
    expect(container.querySelector("b")).toBeNull();
    expect(container.querySelector("a")).toBeNull();
    expect(container.textContent).toContain("<script>x</script>");
  });
  it("lists headings for the outline with stable ids", () => {
    expect(headings("# A b\ntext\n## C\n```\n# not a heading\n```")).toEqual([
      { level: 1, text: "A b", id: "h-a-b" }, { level: 2, text: "C", id: "h-c" }]);
  });
});
