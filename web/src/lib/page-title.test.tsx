// The tab reads "DevHub - <page>" in the viewer's language, with no project name; the wordmark is one word to a screen reader.
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { Wordmark } from "../components/layout/Wordmark";
import { I18nProvider } from "./i18n";
import { PageTitle, pageTitle } from "./page-title";
import { PRODUCT_NAME } from "./product-name";

afterEach(() => { cleanup(); document.title = ""; });

describe("PageTitle", () => {
  it("sets DevHub - <page> in English", () => {
    render(<I18nProvider lang="en"><PageTitle en="Overview" vi="Tổng quan" /></I18nProvider>);
    expect(document.title).toBe("DevHub - Overview");
  });

  it("sets it in Vietnamese when that is the language", () => {
    render(<I18nProvider lang="vi"><PageTitle en="Overview" vi="Tổng quan" /></I18nProvider>);
    expect(document.title).toBe("DevHub - Tổng quan");
  });

  it("builds the title from the name and the page only", () => {
    expect(pageTitle("Runs")).toBe(`${PRODUCT_NAME} - Runs`);
  });
});

describe("Wordmark", () => {
  it("reads as the one word DevHub, drawn as two words", () => {
    render(<Wordmark />);
    expect(screen.getByText("DevHub")).toBeTruthy();
    expect(document.querySelectorAll(".wordmark [aria-hidden='true']")).toHaveLength(2);
    expect(document.querySelector(".wm-dev")?.textContent).toBe("Dev");
    expect(document.querySelector(".wm-hub")?.textContent).toBe("Hub");
  });
});
