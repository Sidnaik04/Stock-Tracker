import { List } from "lucide-react";

import { EmptyState, ErrorState } from "@/components/common/States";
import { WatchlistRow } from "@/components/watchlist/WatchlistRow";
import { useWatchlist } from "@/hooks/useWatchlist";

function SkeletonRows() {
  return (
    <ul aria-hidden className="divide-y">
      {Array.from({ length: 6 }, (_, i) => (
        <li key={i} className="flex items-center gap-3 px-4 py-3">
          <div className="flex-1 space-y-2">
            <div className="bg-muted h-4 w-40 animate-pulse rounded" />
            <div className="bg-muted h-3 w-24 animate-pulse rounded" />
          </div>
          <div className="bg-muted h-8 w-20 animate-pulse rounded" />
        </li>
      ))}
    </ul>
  );
}

export function WatchlistPage() {
  const { data, isPending, isError, refetch } = useWatchlist();

  if (isPending) return <SkeletonRows />;
  if (isError && !data) return <ErrorState message="Couldn't load the watchlist." onRetry={() => void refetch()} />;
  if (data.length === 0) {
    return (
      <EmptyState icon={List} title="Your watchlist is empty">
        Search for a stock to add it. (Search arrives in the next update.)
      </EmptyState>
    );
  }

  const usingSample = data.some((r) => r.quote?.source === "sample");
  return (
    <>
      {usingSample && (
        <p className="bg-sample/10 text-muted-foreground border-b px-4 py-2 text-xs">
          Showing <span className="text-foreground font-medium">sample data</span> for some symbols
          (purple dot). These are not real prices.
        </p>
      )}
      <ul className="divide-y">
        {data.map((row) => (
          <WatchlistRow key={row.id} row={row} />
        ))}
      </ul>
    </>
  );
}
