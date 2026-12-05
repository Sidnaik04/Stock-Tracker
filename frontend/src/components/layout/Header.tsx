import { Bell, Monitor, Moon, Settings, Sun } from "lucide-react";
import { Link } from "react-router";

import { Button } from "@/components/ui/button";
import { type Theme, useTheme } from "@/hooks/useTheme";

const NEXT: Record<Theme, Theme> = { light: "dark", dark: "system", system: "light" };
const ICON = { light: Sun, dark: Moon, system: Monitor };

export function Header({ title }: { title: string }) {
  const { theme, setTheme } = useTheme();
  const ThemeIcon = ICON[theme];
  return (
    <header className="bg-background/90 sticky top-0 z-30 border-b pt-[env(safe-area-inset-top)] backdrop-blur">
      <div className="mx-auto flex h-14 max-w-2xl items-center gap-1 px-4">
        <h1 className="flex-1 truncate text-lg font-semibold">{title}</h1>
        <Button
          variant="ghost"
          size="icon"
          aria-label={`Theme: ${theme}. Switch to ${NEXT[theme]}`}
          title={`Theme: ${theme}`}
          onClick={() => setTheme(NEXT[theme])}
        >
          <ThemeIcon />
        </Button>
        {/* Notification center arrives with alerts (Phase 3/4). */}
        <Button variant="ghost" size="icon" aria-label="Notifications" disabled>
          <Bell />
        </Button>
        <Button variant="ghost" size="icon" aria-label="Settings" asChild>
          <Link to="/settings">
            <Settings />
          </Link>
        </Button>
      </div>
    </header>
  );
}
