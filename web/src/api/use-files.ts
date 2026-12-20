// Project files: tree at a revision, revisions, versions of a file, numbered lines, search, delete.
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap } from "../lib/api";
import { keys } from "./keys";
import type { Lines } from "./types";

export function useTree(project: string, revision?: number) {
  return useQuery({
    queryKey: keys.tree(project, revision),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async () =>
      unwrap(await api.GET("/api/v1/projects/{project}/tree", {
        params: { path: { project }, query: { revision, limit: 1000 } },
      })),
    placeholderData: keepPreviousData,
  });
}

export function useRevisions(project: string) {
  return useQuery({
    queryKey: keys.revisions(project),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async () =>
      unwrap(await api.GET("/api/v1/projects/{project}/revisions", { params: { path: { project }, query: { limit: 50 } } })),
  });
}

export function useVersions(project: string, path: string | undefined) {
  return useQuery({
    queryKey: keys.versions(project, path ?? ""),
    enabled: Boolean(path),
    queryFn: async () =>
      unwrap(await api.GET("/api/v1/projects/{project}/files/versions", {
        params: { path: { project }, query: { path: path ?? "" } },
      })),
  });
}

/** All lines of a text file (slices of 400, up to MAX_LINES), so Markdown renders whole. */
export const MAX_LINES = 4000;

export function useLines(project: string, path: string | undefined, version?: number, enabled = true) {
  return useQuery({
    queryKey: keys.lines(project, path ?? "", version),
    enabled: Boolean(path) && enabled,
    queryFn: async () => {
      let from: number | null = 1;
      let first: Lines | undefined;
      const lines: Lines["lines"] = [];
      while (from !== null && lines.length < MAX_LINES) {
        const page: Lines = unwrap(await api.GET("/api/v1/projects/{project}/files/lines", {
          params: { path: { project }, query: { path: path ?? "", version, from, limit: 400 } },
        }));
        first ??= page;
        lines.push(...page.lines);
        from = page.next_from_line ?? null;
      }
      return { ...first!, lines, truncated: from !== null };
    },
  });
}

export function useSearch(project: string, q: string, revision?: number) {
  return useQuery({
    queryKey: keys.search(project, q, revision),
    enabled: q.trim().length >= 2,
    queryFn: async () =>
      unwrap(await api.GET("/api/v1/projects/{project}/search", {
        params: { path: { project }, query: { q, revision, limit: 50 } },
      })),
  });
}

export function useDeleteFiles(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (paths: string[]) =>
      unwrap(await api.POST("/api/v1/projects/{project}/files:delete", {
        params: { path: { project } },
        body: { paths, client_key: crypto.randomUUID(), message: "deleted in the web" },
      })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.project(project) }),
  });
}

/** Moves files to other paths in one revision (ADR 0020): each keeps its content and history. */
export function useMoveFiles(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (moves: { from_path: string; to_path: string }[]) =>
      unwrap(await api.POST("/api/v1/projects/{project}/files:move", {
        params: { path: { project } },
        body: { moves, client_key: crypto.randomUUID(), message: "moved in the web" },
      })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.project(project) }),
  });
}
