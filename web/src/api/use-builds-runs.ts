// Builds (list, detail, pin) and runs (list with filters, detail, log slices), plus the activity feed.
// The three lists are loaded page by page (plan 009 D5.9): `data` is every loaded row, `more` is what `LoadMore` needs.
import {
  keepPreviousData, useInfiniteQuery, useMutation, useQuery, useQueryClient, type InfiniteData,
} from "@tanstack/react-query";
import { useState } from "react";
import { api, ApiError, unwrap } from "../lib/api";
import { keys } from "./keys";
import type { ActivityPage, Build, BuildFileLines, RunPage } from "./types";

const BUILDS_PAGE = 100;
const RUNS_PAGE = 100;
const ACTIVITY_PAGE = 200;

// Outside the hooks: a new function on each render would flatten the pages again each time.
// A deleted build's version may be published again: then a page can start from the new one and repeat what is loaded.
const allBuilds = (data: InfiniteData<Build[]>) => [...new Map(data.pages.flat().reverse().map((b) => [b.version, b])).values()].reverse();
const allRuns = (data: InfiniteData<RunPage>) => data.pages.flatMap((page) => page.runs);
const allEntries = (data: InfiniteData<ActivityPage>) => data.pages.flatMap((page) => page.entries);

type Pages = {
  hasNextPage: boolean; isFetchingNextPage: boolean; isPlaceholderData: boolean; isFetchNextPageError: boolean;
  isLoadingError: boolean; isRefetchError: boolean; isRefetching: boolean; error: Error | null;
  fetchNextPage: () => Promise<unknown>; refetch: (options: { cancelRefetch: boolean }) => Promise<{ isError: boolean }>;
};

/** `failed`: there is nothing to show. A refresh or a later page that fails is not that: the loaded rows stay on screen. */
function usePaged(query: Pages) {
  const [refreshing, setRefreshing] = useState(false);
  const anchorGone = query.isFetchNextPageError && query.error instanceof ApiError && query.error.status === 404;
  const load = async () => {
    // The loaded pages come first when they are being read again (asking for the next page would cancel that and keep the old
    // rows), when that failed, or when the row the next page starts from was deleted since (404).
    if (query.isRefetching || query.isRefetchError || anchorGone) {
      setRefreshing(true);
      const { isError } = await query.refetch({ cancelRefetch: false }).finally(() => setRefreshing(false));
      if (isError) return;
    }
    await query.fetchNextPage();
  };
  return {
    failed: query.isLoadingError,
    more: {
      hasMore: query.hasNextPage,
      // While another filter's rows are still shown, the next page would be the next one of the old filter.
      pending: refreshing || query.isFetchingNextPage || query.isPlaceholderData,
      error: query.isLoadingError ? null : query.error,
      onLoad: () => void load(),
    },
  };
}

export function useBuilds(project: string) {
  const query = useInfiniteQuery({
    queryKey: keys.builds(project),
    enabled: Boolean(project), // no request before the project name is known
    initialPageParam: undefined as string | undefined,
    queryFn: async ({ pageParam }) =>
      unwrap(await api.GET("/api/v1/projects/{project}/builds", {
        params: { path: { project }, query: { limit: BUILDS_PAGE, before: pageParam } },
      })),
    // The answer is a plain list: a full page may have a next one, which may be empty.
    getNextPageParam: (last) => (last.length === BUILDS_PAGE ? last.at(-1)?.version : undefined),
    select: allBuilds,
  });
  return { ...query, ...usePaged(query) };
}

export function useBuild(project: string, version: string | undefined) {
  return useQuery({
    queryKey: keys.build(project, version ?? ""),
    enabled: Boolean(version),
    queryFn: async () =>
      unwrap(await api.GET("/api/v1/projects/{project}/builds/{version}", {
        params: { path: { project, version: version ?? "" } },
      })),
  });
}

export function usePinBuild(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async ({ version, pinned }: { version: string; pinned: boolean }) =>
      unwrap(await api.POST("/api/v1/projects/{project}/builds/{version}/pin", {
        params: { path: { project, version } }, body: { pinned },
      })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.project(project) }),
  });
}

/** Deletes a build (its runs stay, unlinked) or a run, owner only (ADR 0020). */
export function useDeleteBuild(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (version: string) =>
      unwrap(await api.DELETE("/api/v1/projects/{project}/builds/{version}", { params: { path: { project, version } } })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.project(project) }),
  });
}

export function useDeleteRun(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (number: number) =>
      unwrap(await api.DELETE("/api/v1/projects/{project}/runs/{number}", { params: { path: { project, number } } })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.project(project) }),
  });
}

const MAX_BUILD_LINES = 4000; // release notes and manifests are short; the rest is a download away

/** The lines of a build's text file (release notes), read 400 at a time up to 4000. */
export function useBuildFileLines(project: string, version: string | undefined, file: string | undefined, enabled = true) {
  return useQuery({
    queryKey: keys.buildLines(project, version ?? "", file ?? ""),
    enabled: Boolean(version && file) && enabled,
    queryFn: async () => {
      let from: number | null = 1;
      const lines: { n: number; text: string }[] = [];
      let total = 0;
      while (from !== null && lines.length < MAX_BUILD_LINES) {
        const page: BuildFileLines = unwrap(await api.GET("/api/v1/projects/{project}/builds/{version}/files/{name}/lines", {
          params: { path: { project, version: version ?? "", name: file ?? "" }, query: { from, limit: 400 } },
        }));
        lines.push(...page.lines);
        total = page.total_lines;
        from = page.next_from_line ?? null;
      }
      return { lines, total, truncated: from !== null };
    },
  });
}

export type RunFilters = { build?: string; has_errors?: boolean; not_pulled?: boolean };

export function useRuns(project: string, filters: RunFilters) {
  const query = useInfiniteQuery({
    queryKey: keys.runs(project, filters),
    enabled: Boolean(project), // no request before the project name is known
    initialPageParam: undefined as string | undefined,
    queryFn: async ({ pageParam }) =>
      unwrap(await api.GET("/api/v1/projects/{project}/runs", {
        params: { path: { project }, query: { ...filters, limit: RUNS_PAGE, cursor: pageParam } },
      })),
    getNextPageParam: (last) => last.next_cursor ?? undefined,
    select: allRuns,
    placeholderData: keepPreviousData,
  });
  return { ...query, ...usePaged(query) };
}

export function useRun(project: string, number: number | undefined) {
  return useQuery({
    queryKey: keys.run(project, number ?? 0),
    enabled: number !== undefined,
    queryFn: async () =>
      unwrap(await api.GET("/api/v1/projects/{project}/runs/{number}", {
        params: { path: { project, number: number ?? 0 } },
      })),
  });
}

export function useLogSlice(project: string, number: number | undefined, file: string | undefined, from: number, grep: string) {
  return useQuery({
    queryKey: keys.log(project, number ?? 0, file ?? "", from, grep),
    enabled: number !== undefined && Boolean(file),
    queryFn: async () =>
      unwrap(await api.GET("/api/v1/projects/{project}/runs/{number}/files/{name}/lines", {
        params: { path: { project, number: number ?? 0, name: file ?? "" }, query: { from, limit: 400, grep: grep || undefined } },
      })),
    placeholderData: keepPreviousData,
  });
}

export type ActivityFilters = { who?: string; kind?: string; refused?: boolean };

export function useActivity(project: string, filters: ActivityFilters) {
  const query = useInfiniteQuery({
    queryKey: keys.activity(project, filters),
    enabled: Boolean(project), // no request before the project name is known
    initialPageParam: undefined as string | undefined,
    queryFn: async ({ pageParam }) =>
      unwrap(await api.GET("/api/v1/projects/{project}/activity", {
        params: { path: { project }, query: { ...filters, limit: ACTIVITY_PAGE, cursor: pageParam } },
      })),
    getNextPageParam: (last) => last.next_cursor ?? undefined,
    select: allEntries,
    // A refresh loads every loaded page again: only the newest page alone is worth that every 30 s.
    refetchInterval: (q) => ((q.state.data?.pages.length ?? 1) > 1 ? false : 30_000),
    placeholderData: keepPreviousData,
  });
  return { ...query, ...usePaged(query) };
}
