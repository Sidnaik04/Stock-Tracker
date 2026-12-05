import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, isUnauthorized } from "@/lib/api";

export const meKey = ["auth", "me"] as const;

/** `authenticated` is undefined while loading. */
export function useSession() {
  const q = useQuery({
    queryKey: meKey,
    queryFn: () => api.get<{ authenticated: boolean }>("/api/auth/me"),
    retry: (count, err) => !isUnauthorized(err) && count < 2,
    staleTime: 5 * 60_000,
  });
  const authenticated = q.isSuccess ? true : isUnauthorized(q.error) ? false : undefined;
  return { ...q, authenticated };
}

export function useLogin() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (password: string) => api.post<void>("/api/auth/login", { password }),
    onSuccess: () => qc.invalidateQueries({ queryKey: meKey }),
  });
}

export function useLogout() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api.post<void>("/api/auth/logout"),
    onSettled: () => {
      qc.clear(); // drop every cached response from the old session
      qc.setQueryData(meKey, undefined);
      window.location.assign("/login");
    },
  });
}
