import { Link } from "react-router";

import { MarketBadge } from "@/components/common/MarketBadge";
import { PriceChange } from "@/components/common/PriceChange";
import { SourceDot } from "@/components/common/SourceDot";
import { formatMoney } from "@/lib/format";
import type { WatchlistRow as Row } from "@/lib/types";

export function WatchlistRow({ row }: { row: Row }) {
  const { stock, quote } = row;
  return (
    <li className="hover:bg-accent/50 flex items-center pr-2 transition-colors">
      <Link
        to={`/stock/${encodeURIComponent(stock.symbol)}`}
        className="flex min-w-0 flex-1 items-center gap-3 py-3 pl-4"
      >
        <div className="min-w-0 flex-1">
          <div className="truncate font-medium">{stock.name}</div>
          <div className="text-muted-foreground mt-1 flex items-center gap-1.5 text-xs">
            <span>{stock.symbol}</span>
            <MarketBadge stock={stock} />
          </div>
        </div>
        <div className="text-right">
          <div className="font-medium tabular-nums">
            {quote ? formatMoney(quote.price, quote.currency) : "—"}
          </div>
          {quote && (
            <PriceChange change={quote.change} changePct={quote.change_pct} currency={quote.currency} />
          )}
        </div>
      </Link>
      <div className="w-6 pl-1">
        {quote && <SourceDot source={quote.source} asOf={quote.as_of} provider={quote.provider} />}
      </div>
    </li>
  );
}
