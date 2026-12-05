import { useEffect, useRef, useState } from "react";

import { formatIST, formatRelative } from "@/lib/time";
import type { Source } from "@/lib/types";
import { cn } from "@/lib/utils";

const LABELS: Record<Source, string> = {
  live: "Live data",
  cached: "Cached data (provider unavailable)",
  sample: "Sample data (not real prices)",
};

const COLORS: Record<Source, string> = {
  live: "bg-live",
  cached: "bg-cached",
  sample: "bg-sample",
};

/** Small coloured dot showing where data came from. Tap to see the source and as-of time. */
export function SourceDot({ source, asOf, provider }: { source: Source; asOf: string; provider?: string }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!open) return;
    const close = (e: PointerEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, [open]);

  return (
    <span ref={ref} className="relative inline-flex">
      <button
        type="button"
        aria-label={`${LABELS[source]}, as of ${formatIST(asOf)}`}
        onClick={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setOpen((o) => !o);
        }}
        className="flex size-5 items-center justify-center"
      >
        <span className={cn("size-2 rounded-full", COLORS[source])} />
      </button>
      {open && (
        <span
          role="tooltip"
          className="bg-popover text-popover-foreground absolute top-6 right-0 z-20 w-max max-w-60 rounded-md border px-3 py-2 text-xs shadow-md"
        >
          <span className="block font-medium">{LABELS[source]}</span>
          <span className="text-muted-foreground block">
            As of {formatIST(asOf)} ({formatRelative(asOf)})
          </span>
          {provider && <span className="text-muted-foreground block">Provider: {provider}</span>}
        </span>
      )}
    </span>
  );
}
