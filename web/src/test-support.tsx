// Renders a screen with the app's providers and a fake API: only the network is replaced, so the hooks, the generated
// client and the error mapping run as they do in the browser. An unknown request answers 404 and is listed in `calls`.
// Import it before the screen under test: the API client keeps the `fetch` and `Request` it finds when it loads.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { vi } from "vitest";
import { ToastProvider } from "./components/ui/Toast";
import { I18nProvider } from "./lib/i18n";
import { ThemeProvider } from "./lib/theme";

export type Answer = { status?: number; body?: unknown };
export type Call = { request: string; body: unknown };

export const refusal = (status: number, code: string, message: string): Answer => ({ status, body: { error: { code, message, details: {} } } });

let respond: (request: Request) => Promise<Response> = async () => new Response(null, { status: 500 });
globalThis.fetch = (request) => respond(request as Request);
// Node's Request refuses the relative URLs a browser resolves against the page.
globalThis.Request = class extends Request {
  constructor(input: RequestInfo | URL, init?: RequestInit) {
    super(typeof input === "string" ? new URL(input, window.location.origin) : input, init);
  }
};

/** `answers` maps "METHOD /path" to an answer, or to a function of the asked URL for one that changes, has pages or comes later. */
export function fakeApi(answers: Record<string, Answer | ((url: URL) => Answer | Promise<Answer>)>): Call[] {
  const calls: Call[] = [];
  vi.stubGlobal("matchMedia", (query: string) => ({ matches: false, media: query, addEventListener: () => {}, removeEventListener: () => {} }));
  respond = async (request) => {
    const key = `${request.method} ${new URL(request.url).pathname}`;
    const text = await request.text();
    calls.push({ request: key, body: text ? JSON.parse(text) : undefined });
    const found = answers[key] ?? refusal(404, "not_found", `No answer for ${key}`);
    const { status = 200, body } = typeof found === "function" ? await found(new URL(request.url)) : found;
    return new Response(status === 204 ? null : JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
  };
  return calls;
}

export function renderAt(url: string, path: string, element: ReactElement) {
  const router = createMemoryRouter([{ path, element }, { path: "*", element: <p>other page</p> }], { initialEntries: [url] });
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}><ThemeProvider><I18nProvider lang="en"><ToastProvider><RouterProvider router={router} /></ToastProvider></I18nProvider></ThemeProvider></QueryClientProvider>,
  );
  return router;
}

export const me = { user_id: "u-an", name: "An Tran", email: "an@example.com", is_admin: false, device: null };
