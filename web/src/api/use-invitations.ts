// Invitations: those of a project (its owners), those waiting for me, and the public join link.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError, unwrap } from "../lib/api";
import { keys } from "./keys";
import type { Role } from "./types";

// ---- a project's invitations
export function useInvitations(project: string) {
  return useQuery({
    queryKey: keys.invitations(project),
    enabled: Boolean(project), // no request before the project name is known
    queryFn: async () => unwrap(await api.GET("/api/v1/projects/{project}/invitations", { params: { path: { project } } })),
  });
}

export function useInvite(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: { email: string; role: Role }) =>
      unwrap(await api.POST("/api/v1/projects/{project}/invitations", { params: { path: { project } }, body })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.invitations(project) }),
  });
}

export function useNewInvitationLink(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) =>
      unwrap(await api.POST("/api/v1/projects/{project}/invitations/{invitation_id}/link", {
        params: { path: { project, invitation_id: id } },
      })),
    onSettled: () => client.invalidateQueries({ queryKey: keys.invitations(project) }),
  });
}

export function useWithdrawInvitation(project: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) =>
      unwrap(await api.DELETE("/api/v1/projects/{project}/invitations/{invitation_id}", {
        params: { path: { project, invitation_id: id } },
      })),
    onSettled: () => client.invalidateQueries({ queryKey: keys.invitations(project) }),
  });
}

// ---- waiting for me
const fetchMine = async () => unwrap(await api.GET("/api/v1/me/invitations"));

export function useMyInvitations() {
  return useQuery({ queryKey: keys.myInvitations, queryFn: fetchMine });
}

/** Where to go after signing in: the invitations when one waits (FR-3), else the page asked for. */
export function useLanding() {
  const client = useQueryClient();
  return async (wanted: string): Promise<string> => {
    const waiting = await client.fetchQuery({ queryKey: keys.myInvitations, queryFn: fetchMine }).catch(() => []);
    return waiting.length > 0 ? "/invitations" : wanted;
  };
}

export function useAnswerInvitation() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, accept }: { id: string; accept: boolean }) => {
      const params = { params: { path: { invitation_id: id } } };
      if (accept) return unwrap(await api.POST("/api/v1/me/invitations/{invitation_id}/accept", params)).name;
      unwrap(await api.POST("/api/v1/me/invitations/{invitation_id}/decline", params));
      return null;
    },
    onSettled: () => {
      void client.invalidateQueries({ queryKey: keys.myInvitations });
      return client.invalidateQueries({ queryKey: keys.projects, exact: true });
    },
  });
}

// ---- the link, without an account
/** The invitation behind a link; null when the link opens nothing (unknown or replaced). */
export function useJoinPreview(token: string) {
  return useQuery({
    queryKey: keys.join(token),
    queryFn: async () => {
      try {
        return unwrap(await api.GET("/api/v1/join/{token}", { params: { path: { token } } }));
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) return null;
        throw error;
      }
    },
  });
}

export function useJoin(token: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: { display_name: string; password: string }) =>
      unwrap(await api.POST("/api/v1/join/{token}", { params: { path: { token } }, body })),
    onSuccess: (me) => {
      client.clear(); // nothing of an earlier visitor stays
      client.setQueryData(keys.me, me);
    },
  });
}

export function useDeclineByLink(token: string) {
  return useMutation({
    mutationFn: async () => unwrap(await api.POST("/api/v1/join/{token}/decline", { params: { path: { token } } })),
  });
}
