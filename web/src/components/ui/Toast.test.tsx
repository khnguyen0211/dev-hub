// Toast: text only, success closes by itself, failure stays and can be closed, three at most.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { I18nProvider } from "../../lib/i18n";
import { ToastProvider, useToast } from "./Toast";

function Buttons() {
  const toast = useToast();
  return (
    <>
      <button onClick={() => toast("ok", "Sent <b>now</b>")}>ok</button>
      <button onClick={() => toast("fail", "Not sent")}>fail</button>
    </>
  );
}
const open = () => render(<I18nProvider lang="en"><ToastProvider><Buttons /></ToastProvider></I18nProvider>);

beforeEach(() => vi.useFakeTimers());
afterEach(() => { cleanup(); vi.useRealTimers(); });

describe("Toast", () => {
  it("shows a success as a status, as text only, and closes it after 6 seconds", () => {
    open();
    fireEvent.click(screen.getByText("ok"));
    const toast = screen.getByRole("status");
    expect(toast.textContent).toBe("Sent <b>now</b>");
    expect(toast.querySelector("b")).toBeNull();
    act(() => { vi.advanceTimersByTime(5900); });
    expect(screen.queryByRole("status")).not.toBeNull();
    act(() => { vi.advanceTimersByTime(200); });
    expect(screen.queryByRole("status")).toBeNull();
  });

  it("shows a failure as an alert with a close button, kept for 10 seconds", () => {
    open();
    fireEvent.click(screen.getByText("fail"));
    expect(screen.getByRole("alert").textContent).toContain("Not sent");
    act(() => { vi.advanceTimersByTime(9900); });
    expect(screen.queryByRole("alert")).not.toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("keeps three at most, the oldest goes first", () => {
    open();
    for (const label of ["fail", "ok", "fail", "ok"]) fireEvent.click(screen.getByText(label));
    const shown = [...document.querySelectorAll(".toast")].map((el) => el.className);
    expect(shown).toEqual(["toast", "toast fail", "toast"]);
  });

  it("does nothing outside a provider", () => {
    render(<I18nProvider lang="en"><Buttons /></I18nProvider>);
    fireEvent.click(screen.getByText("ok"));
    expect(screen.queryByRole("status")).toBeNull();
  });
});
