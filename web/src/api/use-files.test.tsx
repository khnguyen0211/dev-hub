// The whole tree and every revision are loaded, at one revision, and a list that reached its limit says so (plan 009 T31).
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { fakeApi } from "../test-support";
import { MAX_REVISION_PAGES, MAX_TREE_PAGES, useRevisions, useTree } from "./use-files";

const P = "/api/v1/projects/sample-project";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

const hook = <R,>(use: () => R) => {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return renderHook(use, { wrapper: ({ children }: { children: ReactNode }) => <QueryClientProvider client={client}>{children}</QueryClientProvider> });
};

/** `total` files in pages of 1000 at revision 12; `asked` keeps [cursor, revision] of each request. */
function treeServer(total: number) {
  const asked: [string | null, string | null][] = [];
  fakeApi({ [`GET ${P}/tree`]: (url: URL) => {
    const cursor = url.searchParams.get("cursor");
    asked.push([cursor, url.searchParams.get("revision")]);
    const from = Number(cursor ?? 0);
    const count = Math.min(1000, total - from);
    return { body: { revision: 12, files: Array.from({ length: count }, (_, i) => ({ path: `f-${from + i}` })),
      next_cursor: from + count < total ? String(from + count) : null } };
  } });
  return asked;
}

describe("useTree", () => {
  it("loads all pages at the revision of the first one", async () => {
    const asked = treeServer(2500);
    const { result } = hook(() => useTree("sample-project"));
    await waitFor(() => expect(result.current.data).toBeTruthy());
    expect(result.current.data).toMatchObject({ revision: 12, truncated: false });
    expect(new Set(result.current.data!.files.map((f) => f.path)).size).toBe(2500);
    expect(asked).toEqual([[null, null], ["1000", "12"], ["2000", "12"]]);
  });

  it("stops at its limit and says so; exactly the limit is not cut", async () => {
    treeServer(MAX_TREE_PAGES * 1000 + 1);
    const cut = hook(() => useTree("sample-project"));
    await waitFor(() => expect(cut.result.current.data).toBeTruthy());
    expect([cut.result.current.data!.files.length, cut.result.current.data!.truncated]).toEqual([20_000, true]);
    treeServer(MAX_TREE_PAGES * 1000);
    const whole = hook(() => useTree("sample-project"));
    await waitFor(() => expect(whole.result.current.data).toBeTruthy());
    expect([whole.result.current.data!.files.length, whole.result.current.data!.truncated]).toEqual([20_000, false]);
  });
});

describe("useRevisions", () => {
  const serve = (newest: number) => {
    let asked = 0;
    fakeApi({ [`GET ${P}/revisions`]: (url: URL) => {
      asked += 1;
      const before = Number(url.searchParams.get("before") ?? newest + 1);
      return { body: Array.from({ length: Math.min(200, before - 1) }, (_, i) => ({ number: before - 1 - i })) };
    } });
    return () => asked;
  };

  it.each([[0, 0, 1, false], [450, 450, 3, false], [400, 400, 2, false], [1000, 1000, 5, false], [1200, 1000, 5, true]])(
    "of %i revisions loads %i in %i requests (cut: %s)", async (newest, loaded, requests, truncated) => {
      const asked = serve(newest);
      const { result } = hook(() => useRevisions("sample-project"));
      await waitFor(() => expect(result.current.data).toBeTruthy());
      const numbers = result.current.data!.revisions.map((r) => r.number);
      expect([numbers.length, new Set(numbers).size, asked(), result.current.data!.truncated]).toEqual([loaded, loaded, requests, truncated]);
      expect(asked()).toBeLessThanOrEqual(MAX_REVISION_PAGES);
    });
});
