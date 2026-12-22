// The web marks the lines the server counts: both read the server's list of examples (plan 009 D5.5, ADR 0027).
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { isErrorLine } from "./error-line";

const examples = JSON.parse(readFileSync("../server/tests/fixtures/error_lines.json", "utf8")) as { error: string[]; not_error: string[] };

describe("isErrorLine", () => {
  it.each(examples.error)("marks %j", (line) => expect(isErrorLine(line)).toBe(true));
  it.each(examples.not_error)("does not mark %j", (line) => expect(isErrorLine(line)).toBe(false));

  it.each([["one word", "error".repeat(400_000)], ["zeros", " 0".repeat(1_000_000)], ["spaces", "error" + " ".repeat(2_000_000)]])(
    "judges a line of two megabytes at once: %s", (_, line) => {
      const started = performance.now();
      isErrorLine(line);
      expect(performance.now() - started).toBeLessThan(1000);
    });
});
