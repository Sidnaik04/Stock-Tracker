import { Outlet, useLocation } from "react-router";

import { BottomTabBar, TABS } from "./BottomTabBar";
import { Header } from "./Header";

function titleFor(pathname: string): string {
  if (pathname === "/settings") return "Settings";
  if (pathname.startsWith("/stock/")) return decodeURIComponent(pathname.slice("/stock/".length));
  return TABS.find((t) => t.to === pathname)?.label ?? "Stock Tracker";
}

export function AppShell() {
  const { pathname } = useLocation();
  return (
    <div className="min-h-dvh">
      <Header title={titleFor(pathname)} />
      <main className="mx-auto max-w-2xl pb-[calc(5rem+env(safe-area-inset-bottom))]">
        <Outlet />
      </main>
      <BottomTabBar />
    </div>
  );
}
