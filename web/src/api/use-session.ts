// Who is signed in, sign in and sign out, server meta and readiness.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap } from "../lib/api";
import { keys } from "./keys";

/** Who is signed in on this browser, or null. Asks `GET /api/v1/auth/session`, which answers 200 either way, so a
 * signed-out page (login, join, connect) logs no 401 (plan 003 I27); `GET /me` is for devices. */
export function useMe() {
  return useQuery({
    queryKey: keys.me,
    queryFn: async () => unwrap(await api.GET("/api/v1/auth/session")).user ?? null,
    staleTime: 60_000,
  });
}

export function useMeta() {
  return useQuery({ queryKey: keys.meta, queryFn: async () => unwrap(await api.GET("/api/v1/meta")), staleTime: Infinity });
}

/** Whether the server can reach its database (`/api/ready`, public); shown on the sign-in page. */
export function useReady() {
  return useQuery({
    queryKey: keys.ready,
    queryFn: async () => unwrap(await api.GET("/api/ready")),
    retry: false,
    staleTime: 30_000,
  });
}

export function useLogin() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (body: { email: string; password: string }) =>
      unwrap(await api.POST("/api/v1/auth/login", { body })),
    onSuccess: (me) => client.setQueryData(keys.me, me),
  });
}

export function useLogout() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async () => unwrap(await api.POST("/api/v1/auth/logout")),
    onSettled: () => {
      client.clear();
      client.setQueryData(keys.me, null);
    },
  });
}
