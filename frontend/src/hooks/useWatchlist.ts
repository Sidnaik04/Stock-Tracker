import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { WatchlistRow } from "@/lib/types";

export const watchlistKey = ["watchlist"] as const;

/** Re-reads every 60 s while the app is open; the server decides whether to fetch fresh data. */
export function useWatchlist() {
  return useQuery({
    queryKey: watchlistKey,
    queryFn: () => api.get<WatchlistRow[]>("/api/watchlist"),
    refetchInterval: 60_000,
  });
}
