import { QueryCache, QueryClient } from "@tanstack/react-query";

import { isUnauthorized } from "./api";

/** Any 401 from a data query means the session ended: go to the login page. */
export const queryClient = new QueryClient({
  queryCache: new QueryCache({
    onError: (err, query) => {
      const isMe = query.queryKey[0] === "auth";
      if (isUnauthorized(err) && !isMe && window.location.pathname !== "/login") {
        window.location.assign("/login");
      }
    },
  }),
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      refetchOnWindowFocus: true,
      retry: (count, err) => !isUnauthorized(err) && count < 2,
    },
  },
});
