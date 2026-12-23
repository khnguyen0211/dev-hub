// The long lists (plan 009 T30): pages follow each other without a row lost or doubled, a filter starts again, a deleted row
// goes, a later page that fails leaves the loaded rows, and Activity refreshes by itself only while one page is loaded.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { fakeApi, refusal, type Answer } from "../test-support";
import { useActivity, useBuilds, useDeleteRun, useRuns, type RunFilters } from "./use-builds-runs";

const P = "/api/v1/projects/sample-project";

afterEach(() => { cleanup(); vi.useRealTimers(); vi.unstubAllGlobals(); });

function wrapper({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
let client: QueryClient;
const hook = <R, A>(use: (args: A) => R, initialProps: A) => {
  client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: Infinity } } });
  return renderHook(use, { initialProps, wrapper });
};

/** 130 runs as the server pages them: newest first, `cursor` is the last number of the page before. */
function runsServer() {
  let numbers = Array.from({ length: 130 }, (_, i) => 130 - i);
  const asked: string[] = [];
  let broken = false;
  let held: Promise<void> | undefined;
  fakeApi({
    [`GET ${P}/runs`]: async (url: URL): Promise<Answer> => {
      asked.push(url.search);
      await held;
      const cursor = url.searchParams.get("cursor");
      if (cursor && broken) return refusal(503, "unavailable", "The database is away.");
      const matching = url.searchParams.get("has_errors") ? numbers.filter((n) => n % 2 === 0) : numbers;
      const rest = cursor ? matching.filter((n) => n < Number(cursor)) : matching;
      const page = rest.slice(0, 100);
      return { body: { runs: page.map((number) => ({ number })), next_cursor: rest.length > 100 ? String(page.at(-1)) : null } };
    },
    [`DELETE ${P}/runs/40`]: () => { numbers = numbers.filter((n) => n !== 40); return { body: {} }; },
  });
  const remove = (number: number) => { numbers = numbers.filter((n) => n !== number); };
  /** Answers wait until the returned function is called. */
  const hold = () => { let release = () => {}; held = new Promise((done) => { release = done; }); return () => { held = undefined; release(); }; };
  return { asked, remove, hold, fail: (on: boolean) => { broken = on; } };
}

describe("useRuns", () => {
  const use = (filters: RunFilters) => ({ runs: useRuns("sample-project", filters), remove: useDeleteRun("sample-project") });

  it("loads the older runs after the newer ones, none lost, none twice", async () => {
    runsServer();
    const { result } = hook(use, {});
    await waitFor(() => expect(result.current.runs.data).toHaveLength(100));
    expect(result.current.runs.more).toMatchObject({ hasMore: true, pending: false, error: null });
    act(() => result.current.runs.more.onLoad());
    await waitFor(() => expect(result.current.runs.data).toHaveLength(130));
    expect(result.current.runs.data!.map((r) => r.number)).toEqual(Array.from({ length: 130 }, (_, i) => 130 - i));
    expect(result.current.runs.more.hasMore).toBe(false);
  });

  it("starts again with another filter", async () => {
    const { asked } = runsServer();
    const { result, rerender } = hook(use, {} as RunFilters);
    await waitFor(() => expect(result.current.runs.data).toHaveLength(100));
    act(() => result.current.runs.more.onLoad());
    await waitFor(() => expect(result.current.runs.data).toHaveLength(130));
    rerender({ has_errors: true });
    expect(result.current.runs.more.pending).toBe(true); // the old rows are still there: no page of theirs now
    await waitFor(() => expect(result.current.runs.data).toHaveLength(65));
    expect(asked.at(-1)).toBe("?has_errors=true&limit=100");
    expect(result.current.runs.more).toMatchObject({ hasMore: false, pending: false });
  });

  it("drops a deleted run and keeps the pages that were loaded", async () => {
    runsServer();
    const { result } = hook(use, {});
    await waitFor(() => expect(result.current.runs.data).toHaveLength(100));
    act(() => result.current.runs.more.onLoad());
    await waitFor(() => expect(result.current.runs.data).toHaveLength(130));
    act(() => result.current.remove.mutate(40));
    await waitFor(() => expect(result.current.runs.data).toHaveLength(129));
    expect(result.current.runs.data!.some((r) => r.number === 40)).toBe(false);
  });

  it("keeps the loaded rows when a later page fails, and loads it on the next press", async () => {
    const server = runsServer();
    const { result } = hook(use, {});
    await waitFor(() => expect(result.current.runs.data).toHaveLength(100));
    server.fail(true);
    act(() => result.current.runs.more.onLoad());
    await waitFor(() => expect(result.current.runs.more.error).toBeTruthy());
    expect(result.current.runs.failed).toBe(false);
    expect(result.current.runs.data).toHaveLength(100);
    server.fail(false);
    act(() => result.current.runs.more.onLoad());
    await waitFor(() => expect(result.current.runs.data).toHaveLength(130));
    expect(result.current.runs.more.error).toBeNull();
  });

  it("keeps the loaded rows while they are read again, also after a page that failed", async () => {
    const server = runsServer();
    const seen: boolean[] = [];
    const { result } = hook((filters: RunFilters) => { const all = use(filters); seen.push(all.runs.failed); return all; }, {});
    await waitFor(() => expect(result.current.runs.data).toHaveLength(100));
    server.fail(true);
    act(() => result.current.runs.more.onLoad());
    await waitFor(() => expect(result.current.runs.more.error).toBeTruthy());
    await act(() => result.current.runs.refetch()); // as when the window gets the focus again
    await waitFor(() => expect(result.current.runs.more.error).toBeNull());
    server.fail(false);
    act(() => result.current.runs.more.onLoad());
    await waitFor(() => expect(result.current.runs.data).toHaveLength(130));
    server.fail(true); // the second loaded page cannot be read again
    await act(() => result.current.runs.refetch());
    await waitFor(() => expect(result.current.runs.error).toBeTruthy());
    expect(result.current.runs.data).toHaveLength(130);
    expect(seen).not.toContain(true);
  });

  it("waits for a refresh that is running, so that no deleted run stays", async () => {
    const server = runsServer();
    const { result } = hook(use, {});
    await waitFor(() => expect(result.current.runs.data).toHaveLength(100));
    server.remove(120);
    const release = server.hold();
    act(() => void result.current.runs.refetch());
    await waitFor(() => expect(result.current.runs.isRefetching).toBe(true));
    act(() => result.current.runs.more.onLoad());
    expect(result.current.runs.more.pending).toBe(true);
    release();
    await waitFor(() => expect(result.current.runs.data).toHaveLength(129));
    expect(result.current.runs.data!.some((r) => r.number === 120)).toBe(false);
  });

  it("says the list failed when its first page did", async () => {
    fakeApi({ [`GET ${P}/runs`]: refusal(500, "internal_error", "No.") });
    const { result } = hook(use, {});
    await waitFor(() => expect(result.current.runs.failed).toBe(true));
    expect(result.current.runs.more).toMatchObject({ hasMore: false, error: null });
  });
});

describe("useBuilds", () => {
  it("asks for the builds before the last one of a full page, and stops at a page that is not full", async () => {
    const versions = Array.from({ length: 200 }, (_, i) => `1.0.${199 - i}`);
    const asked: (string | null)[] = [];
    fakeApi({ [`GET ${P}/builds`]: (url: URL) => {
      const before = url.searchParams.get("before");
      asked.push(before);
      const from = before ? versions.indexOf(before) + 1 : 0;
      return { body: versions.slice(from, from + 100).map((version) => ({ version })) };
    } });
    const { result } = hook(() => useBuilds("sample-project"), undefined);
    await waitFor(() => expect(result.current.data).toHaveLength(100));
    act(() => result.current.more.onLoad());
    await waitFor(() => expect(result.current.data).toHaveLength(200));
    expect(result.current.more.hasMore).toBe(true); // 200 is two full pages: only asking tells that there is no third
    act(() => result.current.more.onLoad());
    await waitFor(() => expect(result.current.more.hasMore).toBe(false));
    expect(result.current.data!.map((b) => b.version)).toEqual(versions);
    expect(asked).toEqual([null, "1.0.100", "1.0.0"]);
  });

  it("goes on after the build it would start from was deleted by someone else", async () => {
    let versions = Array.from({ length: 130 }, (_, i) => `1.0.${129 - i}`);
    fakeApi({ [`GET ${P}/builds`]: (url: URL): Answer => {
      const before = url.searchParams.get("before");
      if (before && !versions.includes(before)) return refusal(404, "not_found", `There is no build '${before}'.`);
      const from = before ? versions.indexOf(before) + 1 : 0;
      return { body: versions.slice(from, from + 100).map((version) => ({ version })) };
    } });
    const seen: boolean[] = [];
    const { result } = hook(() => { const all = useBuilds("sample-project"); seen.push(all.failed); return all; }, undefined);
    await waitFor(() => expect(result.current.data).toHaveLength(100));
    versions = versions.filter((v) => v !== "1.0.30"); // the last one of the loaded page
    act(() => result.current.more.onLoad());
    await waitFor(() => expect(result.current.more.error).toBeTruthy());
    act(() => result.current.more.onLoad());
    await waitFor(() => expect(result.current.data).toHaveLength(129));
    expect(result.current.data!.map((b) => b.version)).toEqual(versions);
    expect(seen).not.toContain(true); // the list never gave way to an error screen
  });

  it("shows no build twice when the last loaded version was published again", async () => {
    let versions = Array.from({ length: 130 }, (_, i) => `1.0.${129 - i}`);
    fakeApi({ [`GET ${P}/builds`]: (url: URL): Answer => {
      const before = url.searchParams.get("before");
      const from = before ? versions.indexOf(before) + 1 : 0;
      return { body: versions.slice(from, from + 100).map((version) => ({ version })) };
    } });
    const { result } = hook(() => useBuilds("sample-project"), undefined);
    await waitFor(() => expect(result.current.data).toHaveLength(100));
    versions = ["1.0.30", ...versions.filter((v) => v !== "1.0.30")];
    act(() => result.current.more.onLoad());
    await waitFor(() => expect(result.current.more.pending).toBe(false));
    const shown = result.current.data!.map((b) => b.version);
    expect(new Set(shown).size).toBe(shown.length);
  });
});

describe("useActivity", () => {
  it("refreshes every 30 s with one page, and not any more with two", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    let asked = 0;
    fakeApi({ [`GET ${P}/activity`]: (url: URL) => {
      asked += 1;
      const older = url.searchParams.has("cursor");
      return { body: { entries: [{ id: older ? 1 : 2 }], next_cursor: older ? null : "next" } };
    } });
    const { result } = hook(() => useActivity("sample-project", {}), undefined);
    await waitFor(() => expect(result.current.data).toHaveLength(1));
    await act(() => vi.advanceTimersByTimeAsync(31_000));
    await waitFor(() => expect(asked).toBe(2));
    act(() => result.current.more.onLoad());
    await waitFor(() => expect(result.current.data!.map((e) => e.id)).toEqual([2, 1]));
    await act(() => vi.advanceTimersByTimeAsync(95_000));
    expect(asked).toBe(3);
  });
});
