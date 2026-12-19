// Projects, overview and structure (folders); their users are in use-project-users.ts.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap } from "../lib/api";
import { keys } from "./keys";
import type { FolderIn } from "./types";

const p = (project: string) => ({ params: { path: { project } } });

export function useProjects() {
  return useQuery({ queryKey: keys.projects, queryFn: async () => unwrap(await api.GET("/api/v1/projects")) });
}

export function useProject(project: string) {
  return useQuery({
    queryKey: keys.project(project),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async () => unwrap(await api.GET("/api/v1/projects/{project}", p(project))),
  });
}

export function useOverview(project: string) {
  return useQuery({
    queryKey: keys.overview(project),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async () => unwrap(await api.GET("/api/v1/projects/{project}/overview", p(project))),
    refetchInterval: 30_000,
  });
}

export function useFolders(project: string) {
  return useQuery({
    queryKey: keys.folders(project),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async () => unwrap(await api.GET("/api/v1/projects/{project}/folders", p(project))),
  });
}

export function useCreateProject() {
  const client = useQueryClient();
  return useMutation({
    // push_creates_folders is on unless the dialog says otherwise (the server's default too).
    mutationFn: async (body: { name: string; description: string; push_creates_folders?: boolean }) =>
      unwrap(await api.POST("/api/v1/projects", { body: { push_creates_folders: true, ...body } })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.projects }),
  });
}

/** Owners only: the project's setting "Pushes create folders" (PATCH /projects/{project}). */
export function useUpdateProject(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: { push_creates_folders: boolean }) =>
      unwrap(await api.PATCH("/api/v1/projects/{project}", { ...p(project), body })),
    onSuccess: (data) => {
      client.setQueryData(keys.project(project), data);
      return client.invalidateQueries({ queryKey: keys.project(project) });
    },
  });
}

export function useCreateFolder(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: FolderIn) =>
      unwrap(await api.POST("/api/v1/projects/{project}/folders", { ...p(project), body })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.folders(project) }),
  });
}

export function useUpdateFolder(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, ...body }: { id: string; description?: string; allowed_extensions?: string[] }) =>
      unwrap(await api.PATCH("/api/v1/projects/{project}/folders/{folder_id}", {
        params: { path: { project, folder_id: id } }, body,
      })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.folders(project) }),
  });
}

export function useDeleteFolder(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) =>
      unwrap(await api.DELETE("/api/v1/projects/{project}/folders/{folder_id}", {
        params: { path: { project, folder_id: id } },
      })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.folders(project) }),
  });
}

/** Owners only: deletes the project with its files, builds and runs; `confirm` is the name typed again. */
export function useDeleteProject() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async ({ project, confirm }: { project: string; confirm: string }) =>
      unwrap(await api.DELETE("/api/v1/projects/{project}", { params: { path: { project }, query: { confirm } } })),
    onSuccess: (_, { project }) => {
      // Drop it from the list first so the page moves to another project; its own queries are then unused and
      // expire (removing them while its panels are still shown would refetch them and get 404s).
      client.setQueryData(keys.projects, (old: { name: string }[] | undefined) => old?.filter((x) => x.name !== project));
      return client.invalidateQueries({ queryKey: keys.projects, exact: true });
    },
  });
}
