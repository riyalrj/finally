import type {
  Portfolio,
  TradeRequest,
  TradeResponse,
  WatchlistItem,
  PortfolioSnapshot,
  ChatResponse,
} from "./types";

const API_BASE = "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `API error: ${res.status}`);
  }
  return res.json();
}

export async function fetchPortfolio(): Promise<Portfolio> {
  return request<Portfolio>("/portfolio");
}

export async function executeTrade(trade: TradeRequest): Promise<TradeResponse> {
  return request<TradeResponse>("/portfolio/trade", {
    method: "POST",
    body: JSON.stringify(trade),
  });
}

export async function fetchPortfolioHistory(): Promise<PortfolioSnapshot[]> {
  const data = await request<{ snapshots: PortfolioSnapshot[] }>("/portfolio/history");
  return data.snapshots;
}

export async function fetchWatchlist(): Promise<WatchlistItem[]> {
  const data = await request<{ tickers: WatchlistItem[] }>("/watchlist");
  return data.tickers;
}

export async function addToWatchlist(ticker: string): Promise<void> {
  await request("/watchlist", {
    method: "POST",
    body: JSON.stringify({ ticker }),
  });
}

export async function removeFromWatchlist(ticker: string): Promise<void> {
  await request(`/watchlist/${ticker}`, { method: "DELETE" });
}

export async function sendChatMessage(message: string): Promise<ChatResponse> {
  return request<ChatResponse>("/chat", {
    method: "POST",
    body: JSON.stringify({ message }),
  });
}
