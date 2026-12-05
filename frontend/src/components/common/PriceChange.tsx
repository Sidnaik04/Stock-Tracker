import { direction, formatPercent, formatSigned } from "@/lib/format";
import type { Decimal } from "@/lib/types";
import { cn } from "@/lib/utils";

export function PriceChange({
  change,
  changePct,
  currency,
  className,
}: {
  change: Decimal | null;
  changePct: Decimal | null;
  currency: string;
  className?: string;
}) {
  const dir = direction(change ?? changePct);
  return (
    <span
      className={cn(
        "text-xs tabular-nums",
        dir === "up" && "text-gain",
        dir === "down" && "text-loss",
        dir === "flat" && "text-muted-foreground",
        className,
      )}
    >
      {formatSigned(change, currency)} ({formatPercent(changePct)})
    </span>
  );
}
