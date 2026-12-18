// The connect request of a client (OAuth): who asks, and my answer.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError, unwrap } from "../lib/api";
import { keys } from "./keys";

const path = (request: string) => ({ params: { path: { request_id: request } } });

/** The request; null when it can no longer be answered (expired, used or unknown). */
export function useConnectRequest(request: string, signedIn: boolean) {
  return useQuery({
    queryKey: keys.connect(request),
    enabled: signedIn && Boolean(request),
    staleTime: Infinity, // asked once: after the decision the request is gone, and the page still names the client
    queryFn: async () => {
      try {
        return unwrap(await api.GET("/api/v1/connect/{request_id}", path(request)));
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) return null;
        throw error;
      }
    },
  });
}

/** Allows with a device name, or denies (null); answers the address that tells the waiting client. */
export function useDecideConnect(request: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (deviceName: string | null) => {
      const answer = deviceName === null
        ? unwrap(await api.POST("/api/v1/connect/{request_id}/deny", path(request)))
        : unwrap(await api.POST("/api/v1/connect/{request_id}/allow", { ...path(request), body: { device_name: deviceName } }));
      return answer.redirect_to;
    },
    onSuccess: () => client.invalidateQueries({ queryKey: keys.myDevices }),
  });
}
