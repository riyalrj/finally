"use client";

import { useState, useCallback } from "react";
import { executeTrade } from "@/lib/api";

interface TradeBarProps {
  watchlistTickers: string[];
  onTradeComplete: () => void;
}

export function TradeBar({ watchlistTickers, onTradeComplete }: TradeBarProps) {
  const [ticker, setTicker] = useState("");
  const [quantity, setQuantity] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);

  const filtered = ticker
    ? watchlistTickers.filter((t) => t.startsWith(ticker.toUpperCase()))
    : [];

  const handleTrade = useCallback(async (side: "buy" | "sell") => {
    const t = ticker.trim().toUpperCase();
    const q = parseFloat(quantity);
    if (!t || isNaN(q) || q <= 0) {
      setError("Enter a valid ticker and quantity");
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await executeTrade({ ticker: t, quantity: q, side });
      setTicker("");
      setQuantity("");
      onTradeComplete();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Trade failed");
    } finally {
      setSubmitting(false);
    }
  }, [ticker, quantity, onTradeComplete]);

  return (
    <div className="bg-terminal-panel border-2 border-terminal-border rounded-lg px-4 py-3">
      <div className="flex items-center gap-3">
        <div className="relative">
          <input
            type="text"
            value={ticker}
            onChange={(e) => {
              setTicker(e.target.value.toUpperCase());
              setShowSuggestions(true);
            }}
            onBlur={() => setTimeout(() => setShowSuggestions(false), 150)}
            onFocus={() => setShowSuggestions(true)}
            placeholder="Ticker"
            className="w-28 px-3 py-2 text-sm font-mono bg-terminal-bg border border-terminal-border rounded text-white placeholder-gray-600 focus:outline-none focus:border-accent-blue"
          />
          {showSuggestions && filtered.length > 0 && (
            <div className="absolute top-full left-0 mt-1 w-28 bg-terminal-card border border-terminal-border rounded shadow-lg z-10">
              {filtered.slice(0, 5).map((t) => (
                <button
                  key={t}
                  onMouseDown={() => {
                    setTicker(t);
                    setShowSuggestions(false);
                  }}
                  className="block w-full text-left px-3 py-1.5 text-xs font-mono text-white hover:bg-terminal-panel"
                >
                  {t}
                </button>
              ))}
            </div>
          )}
        </div>

        <input
          type="number"
          value={quantity}
          onChange={(e) => setQuantity(e.target.value)}
          placeholder="Qty"
          min="0"
          step="any"
          className="w-24 px-3 py-2 text-sm font-mono bg-terminal-bg border border-terminal-border rounded text-white placeholder-gray-600 focus:outline-none focus:border-accent-blue"
        />

        <button
          onClick={() => handleTrade("buy")}
          disabled={submitting}
          className="px-5 py-2 text-sm font-semibold bg-price-up text-white rounded hover:opacity-80 disabled:opacity-50"
        >
          Buy
        </button>

        <button
          onClick={() => handleTrade("sell")}
          disabled={submitting}
          className="px-5 py-2 text-sm font-semibold bg-accent-purple text-white rounded hover:opacity-80 disabled:opacity-50"
        >
          Sell
        </button>

        {error && (
          <span className="text-xs text-price-down ml-2">{error}</span>
        )}
      </div>
    </div>
  );
}
