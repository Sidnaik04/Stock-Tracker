import { Badge } from "@/components/ui/badge";
import type { Stock } from "@/lib/types";
import { cn } from "@/lib/utils";

/** NSE / BSE / US badge. */
export function MarketBadge({ stock, className }: { stock: Pick<Stock, "market" | "exchange">; className?: string }) {
  const label = stock.market === "US" ? "US" : stock.exchange;
  return (
    <Badge
      variant="outline"
      className={cn(
        stock.market === "US"
          ? "border-sky-500/40 text-sky-700 dark:text-sky-300"
          : "border-orange-500/40 text-orange-700 dark:text-orange-300",
        className,
      )}
    >
      {label}
    </Badge>
  );
}
