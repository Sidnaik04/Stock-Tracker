import { createBrowserRouter, Link } from "react-router";

import { EmptyState } from "@/components/common/States";
import { AppShell } from "@/components/layout/AppShell";
import { RequireAuth } from "@/components/layout/RequireAuth";
import { LoginPage } from "@/pages/LoginPage";
import { PlaceholderPage } from "@/pages/PlaceholderPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { WatchlistPage } from "@/pages/WatchlistPage";

export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  {
    element: <RequireAuth />,
    children: [
      {
        element: <AppShell />,
        children: [
          { index: true, element: <WatchlistPage /> },
          {
            path: "stock/:symbol",
            element: (
              <PlaceholderPage
                title="Stock detail"
                description="Chart, alert targets and Simulate Price arrive in a later phase."
              />
            ),
          },
          {
            path: "portfolio",
            element: <PlaceholderPage title="Portfolio" description="Holdings and P&L arrive in a later phase." />,
          },
          {
            path: "actions",
            element: (
              <PlaceholderPage title="Corporate actions" description="Dividends and bonus issues arrive in a later phase." />
            ),
          },
          {
            path: "news",
            element: <PlaceholderPage title="News" description="Stock news arrives in a later phase." />,
          },
          {
            path: "alerts",
            element: <PlaceholderPage title="Alerts" description="High/low alerts arrive in a later phase." />,
          },
          { path: "settings", element: <SettingsPage /> },
          {
            path: "*",
            element: (
              <EmptyState title="Page not found">
                <Link to="/" className="underline">
                  Back to the watchlist
                </Link>
              </EmptyState>
            ),
          },
        ],
      },
    ],
  },
]);
