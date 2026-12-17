// Builds (list, detail, pin) and runs (list with filters, detail, log slices), plus the activity feed.
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap } from "../lib/api";
import { keys } from "./keys";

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

export type ActivityFilters = { machine?: string; kind?: string; refused?: boolean };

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
