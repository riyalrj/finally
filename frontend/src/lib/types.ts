export interface PriceUpdate {
  ticker: string;
  price: number;
  previous_price: number;
  timestamp: string;
  change: number;
  change_percent: number;
  direction: "up" | "down" | "flat";
}

export interface Position {
  id: string;
  ticker: string;
  quantity: number;
  avg_cost: number;
  current_price: number;
  unrealized_pnl: number;
  pnl_percent: number;
}

export interface Portfolio {
  cash_balance: number;
  total_value: number;
  positions: Position[];
}

export interface TradeRequest {
  ticker: string;
  quantity: number;
  side: "buy" | "sell";
}

export interface TradeResponse {
  id: string;
  ticker: string;
  side: "buy" | "sell";
  quantity: number;
  price: number;
  executed_at: string;
}

export interface WatchlistItem {
  ticker: string;
  price: number | null;
  change: number | null;
  change_percent: number | null;
  direction: "up" | "down" | "flat" | null;
}

export interface PortfolioSnapshot {
  total_value: number;
  recorded_at: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  actions?: ChatActions | null;
  created_at: string;
}

export interface ChatActions {
  trades_executed?: {
    ticker: string;
    side: string;
    quantity: number;
    price: number;
    success: boolean;
    error?: string;
  }[];
  watchlist_changes?: {
    ticker: string;
    action: string;
    success: boolean;
    error?: string;
  }[];
}

export interface ChatResponse {
  message: ChatMessage;
}

export type ConnectionStatus = "connected" | "reconnecting" | "disconnected";
