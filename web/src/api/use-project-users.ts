// The users of a project and their roles: list, change a role, remove a user, leave.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap } from "../lib/api";
import { keys } from "./keys";
import type { Role } from "./types";

export function useProjectUsers(project: string) {
  return useQuery({
    queryKey: keys.users(project),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async () => unwrap(await api.GET("/api/v1/projects/{project}/users", { params: { path: { project } } })),
  });
}

export function useSetUserRole(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async ({ userId, role }: { userId: string; role: Role }) =>
      unwrap(await api.PUT("/api/v1/projects/{project}/users/{user_id}", {
        params: { path: { project, user_id: userId } }, body: { role },
      })),
    onSuccess: (users) => {
      client.setQueryData(keys.users(project), users);
      // My own role may have changed: the list and the project carry my role and permissions.
      void client.invalidateQueries({ queryKey: keys.projects });
      return client.invalidateQueries({ queryKey: keys.project(project), exact: true });
    },
  });
}

export function useRemoveUser(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (userId: string) =>
      unwrap(await api.DELETE("/api/v1/projects/{project}/users/{user_id}", {
        params: { path: { project, user_id: userId } },
      })),
    onSuccess: (users) => client.setQueryData(keys.users(project), users),
  });
}

export function useLeaveProject(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async () => unwrap(await api.POST("/api/v1/projects/{project}/leave", { params: { path: { project } } })),
    onSuccess: () => {
      // As after a delete: drop it from the list first, so the page moves to another project without 404s.
      client.setQueryData(keys.projects, (old: { name: string }[] | undefined) => old?.filter((x) => x.name !== project));
      return client.invalidateQueries({ queryKey: keys.projects, exact: true });
    },
  });
}
