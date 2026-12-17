// Projects, overview, members, structure (folders) and machines.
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

export function useMembers(project: string) {
  return useQuery({
    queryKey: keys.members(project),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async () => unwrap(await api.GET("/api/v1/projects/{project}/members", p(project))),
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
    mutationFn: async (body: { name: string; description: string }) =>
      unwrap(await api.POST("/api/v1/projects", { body })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.projects }),
  });
}

export function useSetMember(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async ({ machineId, role }: { machineId: string; role: "owner" | "member" }) =>
      unwrap(await api.PUT("/api/v1/projects/{project}/members/{machine_id}", {
        params: { path: { project, machine_id: machineId } }, body: { role },
      })),
    onSuccess: (members) => client.setQueryData(keys.members(project), members),
  });
}

export function useRemoveMember(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (machineId: string) =>
      unwrap(await api.DELETE("/api/v1/projects/{project}/members/{machine_id}", {
        params: { path: { project, machine_id: machineId } },
      })),
    onSuccess: (members) => client.setQueryData(keys.members(project), members),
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
    mutationFn: async ({ id, ...body }: { id: string; description?: string; allowed_extensions?: string[]; is_open?: boolean }) =>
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

export function useMachines(enabled = true) {
  return useQuery({ queryKey: keys.machines, enabled, queryFn: async () => unwrap(await api.GET("/api/v1/machines")) });
}

export function useCreateMachine() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: { name: string; workspace_role: "owner" | "member" }) =>
      unwrap(await api.POST("/api/v1/machines", { body })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.machines }),
  });
}

export function useRotateToken() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) =>
      unwrap(await api.POST("/api/v1/machines/{machine_id}/rotate-token", { params: { path: { machine_id: id } } })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.machines }),
  });
}

export function useRevokeMachine() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) =>
      unwrap(await api.POST("/api/v1/machines/{machine_id}/revoke", { params: { path: { machine_id: id } } })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.machines }),
  });
}

/** Owner only: deletes the project with its files, builds and runs; `confirm` is the name typed again. */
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
