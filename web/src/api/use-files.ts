// Project files: tree at a revision, revisions, versions of a file, numbered lines, search, delete.
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap } from "../lib/api";
import { keys } from "./keys";
import type { FileEntry, Lines, Revision, Tree } from "./types";

/** The whole tree and every revision are loaded, up to these limits; `truncated` says that one was reached (plan 009 D5.9). */
const TREE_PAGE = 1000;
export const MAX_TREE_PAGES = 20;
const REVISIONS_PAGE = 200;
export const MAX_REVISION_PAGES = 5;

export function useTree(project: string, revision?: number) {
  return useQuery({
    queryKey: keys.tree(project, revision),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async ({ signal }) => {
      const files: FileEntry[] = [];
      let at = revision;
      let cursor: string | undefined;
      for (let page = 0; page < MAX_TREE_PAGES; page += 1) {
        const part: Tree = unwrap(await api.GET("/api/v1/projects/{project}/tree", {
          params: { path: { project }, query: { revision: at, limit: TREE_PAGE, cursor } }, signal,
        }));
        files.push(...part.files);
        at = part.revision; // a push between two pages must not mix two revisions
        cursor = part.next_cursor ?? undefined;
        if (!cursor) break;
      }
      return { revision: at ?? 0, files, truncated: cursor !== undefined };
    },
    placeholderData: keepPreviousData,
  });
}

export function useRevisions(project: string) {
  return useQuery({
    queryKey: keys.revisions(project),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async ({ signal }) => {
      const revisions: Revision[] = [];
      let full = true;
      for (let page = 0; full && page < MAX_REVISION_PAGES; page += 1) {
        const part: Revision[] = unwrap(await api.GET("/api/v1/projects/{project}/revisions", {
          params: { path: { project }, query: { limit: REVISIONS_PAGE, before: revisions.at(-1)?.number } }, signal,
        }));
        revisions.push(...part);
        full = part.length === REVISIONS_PAGE && part.at(-1)!.number > 1;
      }
      return { revisions, truncated: full };
    },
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
