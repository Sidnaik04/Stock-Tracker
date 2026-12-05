import { Loader2 } from "lucide-react";
import { Navigate, Outlet, useLocation } from "react-router";

import { ErrorState } from "@/components/common/States";
import { useSession } from "@/hooks/useAuth";

export function RequireAuth() {
  const session = useSession();
  const location = useLocation();

  if (session.authenticated === false) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  if (session.authenticated === undefined) {
    if (session.isError) {
      return (
        <ErrorState
          message="Can't reach the server."
          onRetry={() => void session.refetch()}
          className="min-h-dvh"
        />
      );
    }
    return (
      <div className="flex min-h-dvh items-center justify-center">
        <Loader2 className="text-muted-foreground size-6 animate-spin" aria-label="Loading" />
      </div>
    );
  }
  return <Outlet />;
}
