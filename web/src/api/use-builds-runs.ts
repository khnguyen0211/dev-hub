// Builds (list, detail, pin) and runs (list with filters, detail, log slices), plus the activity feed.
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap } from "../lib/api";
import { keys } from "./keys";
import type { BuildFileLines } from "./types";

export function useBuilds(project: string) {
  return useQuery({
    queryKey: keys.builds(project),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async () =>
      unwrap(await api.GET("/api/v1/projects/{project}/builds", { params: { path: { project }, query: { limit: 100 } } })),
  });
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
  return useQuery({
    queryKey: keys.runs(project, filters),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async () =>
      unwrap(await api.GET("/api/v1/projects/{project}/runs", {
        params: { path: { project }, query: { ...filters, limit: 100 } },
      })),
    placeholderData: keepPreviousData,
  });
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
  return useQuery({
    queryKey: keys.activity(project, filters),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async () =>
      unwrap(await api.GET("/api/v1/projects/{project}/activity", {
        params: { path: { project }, query: { ...filters, limit: 200 } },
      })),
    refetchInterval: 30_000,
    placeholderData: keepPreviousData,
  });
}
