import { Loader2, LineChart } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useLogin, useSession } from "@/hooks/useAuth";
import { ApiError } from "@/lib/api";

export function LoginPage() {
  const [password, setPassword] = useState("");
  const login = useLogin();
  const session = useSession();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? "/";

  if (session.authenticated) return <Navigate to={from} replace />;

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    login.mutate(password, { onSuccess: () => navigate(from, { replace: true }) });
  };

  const error =
    login.error instanceof ApiError
      ? login.error.status === 429
        ? "Too many failed attempts. Try again in 15 minutes."
        : login.error.status === 401
          ? "Wrong password."
          : login.error.message
      : login.error
        ? "Can't reach the server."
        : null;

  return (
    <div className="flex min-h-dvh items-center justify-center p-4">
      <Card className="w-full max-w-sm">
        <CardHeader className="text-center">
          <LineChart className="mx-auto mb-2 size-8" />
          <CardTitle className="text-xl">Stock Tracker</CardTitle>
          <CardDescription>Enter your password to continue.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="flex flex-col gap-3">
            <Input
              type="password"
              autoComplete="current-password"
              autoFocus
              placeholder="Password"
              aria-label="Password"
              aria-invalid={error ? true : undefined}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            {error && (
              <p role="alert" className="text-destructive text-sm">
                {error}
              </p>
            )}
            <Button type="submit" disabled={!password || login.isPending}>
              {login.isPending && <Loader2 className="animate-spin" />}
              Log in
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
