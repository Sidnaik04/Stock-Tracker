import { Bell, Briefcase, CalendarDays, List, Newspaper } from "lucide-react";
import { NavLink } from "react-router";

import { cn } from "@/lib/utils";

export const TABS = [
  { to: "/", label: "Watchlist", icon: List },
  { to: "/portfolio", label: "Portfolio", icon: Briefcase },
  { to: "/actions", label: "Actions", icon: CalendarDays },
  { to: "/news", label: "News", icon: Newspaper },
  { to: "/alerts", label: "Alerts", icon: Bell },
] as const;

export function BottomTabBar() {
  return (
    <nav
      aria-label="Main"
      className="bg-background/95 fixed inset-x-0 bottom-0 z-30 border-t pb-[env(safe-area-inset-bottom)] backdrop-blur"
    >
      <ul className="mx-auto grid h-16 max-w-2xl grid-cols-5">
        {TABS.map(({ to, label, icon: Icon }) => (
          <li key={to}>
            <NavLink
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                cn(
                  "flex h-full flex-col items-center justify-center gap-1 text-[11px] font-medium transition-colors",
                  isActive ? "text-foreground" : "text-muted-foreground hover:text-foreground",
                )
              }
            >
              <Icon className="size-5" />
              {label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );
}
