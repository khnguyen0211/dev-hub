// The landing page keeps its promises: the brand is the app's, Contact leads nowhere outside, and nothing in the text goes stale with a release.
import { readdirSync, readFileSync } from "node:fs";
import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { BrandMark } from "../components/layout/BrandMark";
import { Wordmark } from "../components/layout/Wordmark";
import { digitsAt } from "./clock";
import { skyAt } from "./sky";

const html = readFileSync("landing.html", "utf8");
const page = new DOMParser().parseFromString(html, "text/html");

describe("landing.html", () => {
  it("draws the same mark and name as the app", () => {
    const shapes = (root: ParentNode) => [...root.querySelectorAll("rect, path")].map((el) => [...el.attributes].map((a) => `${a.name}=${a.value}`).sort());
    expect(shapes(page.querySelector("#baton")!)).toEqual(shapes(render(<BrandMark />).container));
    expect(page.querySelector(".lockup b")!.outerHTML).toBe(render(<Wordmark />).container.innerHTML);
  });

  it("opens the thank-you from every Contact, and links only to the page itself and the sign-in", () => {
    const contacts = [...page.querySelectorAll("button")].filter((b) => b.textContent === "Contact");
    expect(contacts.map((b) => b.getAttribute("popovertarget"))).toEqual(["thanks", "thanks", "thanks"]);
    expect(page.querySelector("#thanks")!.hasAttribute("popover")).toBe(true);
    expect([...page.querySelectorAll("a")].map((a) => a.getAttribute("href"))).toEqual(["#main", "#main", "/login"]);
    expect(html).not.toMatch(/mailto:|sign in/i);
  });

  it("offers a member whose session ended a Login, without spelling the address", () => {
    expect(page.querySelector("#thanks a[href='/login']")!.textContent).toBe("Login");
    expect(page.body.textContent).not.toMatch(/dev-hub\.cloud|\/login/);
  });

  it("says nothing that a release makes wrong", () => {
    expect(page.body.textContent).not.toMatch(/\b(\d+|two|three|five|ten|twelve)\s+(\w+\s+)?tools\b|\bversion \d/i);
  });

  it("runs under the CSP: no inline script, nothing from another host", () => {
    expect([...page.querySelectorAll("script")].every((s) => s.getAttribute("src")?.startsWith("/") && !s.textContent)).toBe(true);
    expect([...page.querySelectorAll("link[rel=icon], link[rel=stylesheet], img")].every((el) => (el.getAttribute("href") ?? el.getAttribute("src"))!.startsWith("/"))).toBe(true);
  });

  it("takes only styles from the app, never its scripts", () => {
    const outside = readdirSync("src/landing").filter((f) => /^(?!.*\.test\.).*\.ts$/.test(f))
      .flatMap((f) => [...readFileSync(`src/landing/${f}`, "utf8").matchAll(/^import (?:[^"\n]* from )?"([^"\n]+)"/gm)].map((m) => m[1]!))
      .filter((from) => !from.startsWith("./"));
    expect(outside.length).toBeGreaterThan(0);
    expect(outside.filter((from) => !/^(\.\.\/styles\/|@fontsource\/).*\.css$/.test(from))).toEqual([]);
  });
});

describe("the clock", () => {
  const shown = (minutes: number) => digitsAt(minutes).map((d) => d.value).join("");
  it("reads each hour of the story, also after midnight", () => {
    expect([550, 845, 1300, 1308, 1940].map(shown)).toEqual(["0910", "1405", "2140", "2148", "0820"]);
  });
  it("rolls every digit that a full hour changes, and none of the hours at 23:59", () => {
    expect(digitsAt(9 * 60 + 59.5).map((d) => d.part)).toEqual([0.5, 0.5, 0.5, 0.5]);
    expect(digitsAt(23 * 60 + 59.5).map((d) => d.part)).toEqual([0, 0, 0.5, 0.5]);
  });
});

it("the sky is the one of its hour, and between two hours in between", () => {
  expect(skyAt(550).power).toBeCloseTo(0.95);
  expect(skyAt(1300).tint).toEqual([1, 0.46, 0.2]);
  expect(skyAt(2060).sun).toEqual([0.5, 0.56]);
  expect(skyAt((1308 + 1620) / 2).sun[1]).toBeCloseTo(0.075);
});
