// My devices: where an agent or the CLI is connected as me. Only I see them.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap } from "../lib/api";
import { keys } from "./keys";

export function useMyDevices() {
  return useQuery({ queryKey: keys.myDevices, queryFn: async () => unwrap(await api.GET("/api/v1/me/devices")) });
}

export function useRevokeDevice() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) =>
      unwrap(await api.POST("/api/v1/me/devices/{device_id}/revoke", { params: { path: { device_id: id } } })),
    onSettled: () => client.invalidateQueries({ queryKey: keys.myDevices }),
  });
}
