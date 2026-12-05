/** API types. Decimal values arrive as strings to keep exact precision. */

export type Market = "IN" | "US";
export type Source = "live" | "cached" | "sample";
export type Decimal = string;

export interface Stock {
  id: number;
  symbol: string;
  name: string;
  exchange: string;
  market: Market;
  currency: string;
}

export interface Quote {
  symbol: string;
  price: Decimal;
  prev_close: Decimal | null;
  change: Decimal | null;
  change_pct: Decimal | null;
  currency: string;
  as_of: string; // ISO-8601 UTC
  source: Source;
  provider: string;
}

export interface WatchlistRow {
  id: number;
  position: number;
  added_at: string;
  stock: Stock;
  quote: Quote | null;
}
