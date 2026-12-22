"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import type { PriceUpdate } from "@/lib/types";
import { SparklineChart } from "./SparklineChart";
import { formatPrice, formatPercent } from "@/lib/format";

interface WatchlistPanelProps {
  prices: Map<string, PriceUpdate>;
  priceHistory: Map<string, number[]>;
  watchlistTickers: string[];
  selectedTicker: string | null;
  onSelectTicker: (ticker: string) => void;
  onAddTicker: (ticker: string) => Promise<void>;
  onRemoveTicker: (ticker: string) => Promise<void>;
}

export function WatchlistPanel({
  prices,
  priceHistory,
  watchlistTickers,
  selectedTicker,
  onSelectTicker,
  onAddTicker,
  onRemoveTicker,
}: WatchlistPanelProps) {
  const [addInput, setAddInput] = useState("");
  const [flashKeys, setFlashKeys] = useState<Map<string, "up" | "down">>(new Map());
  const prevPrices = useRef<Map<string, number>>(new Map());

  useEffect(() => {
    const newFlashes = new Map<string, "up" | "down">();
    prices.forEach((update, ticker) => {
      const prev = prevPrices.current.get(ticker);
      if (prev !== undefined && prev !== update.price) {
        newFlashes.set(ticker, update.price > prev ? "up" : "down");
      }
      prevPrices.current.set(ticker, update.price);
    });

    if (newFlashes.size > 0) {
      setFlashKeys(newFlashes);
      const timer = setTimeout(() => setFlashKeys(new Map()), 500);
      return () => clearTimeout(timer);
    }
  }, [prices]);

  const handleAdd = useCallback(async () => {
    const ticker = addInput.trim().toUpperCase();
    if (!ticker) return;
    try {
      await onAddTicker(ticker);
      setAddInput("");
    } catch {
      // let parent handle error
    }
  }, [addInput, onAddTicker]);

  return (
    <div className="flex flex-col h-full bg-terminal-panel rounded-lg border-2 border-terminal-border">
      <div className="flex items-center justify-between px-4 py-2 border-b-2 border-terminal-border">
        <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">Watchlist</h2>
      </div>

      <div className="px-3 py-2 border-b-2 border-terminal-border">
        <div className="flex gap-2">
          <input
            type="text"
            value={addInput}
            onChange={(e) => setAddInput(e.target.value.toUpperCase())}
            onKeyDown={(e) => e.key === "Enter" && handleAdd()}
            placeholder="Add ticker..."
            className="flex-1 px-2 py-1 text-xs font-mono bg-terminal-bg border border-terminal-border rounded text-white placeholder-gray-600 focus:outline-none focus:border-accent-blue"
          />
          <button
            onClick={handleAdd}
            className="px-3 py-1 text-xs font-semibold bg-accent-blue text-white rounded hover:opacity-80"
          >
            Add
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto">
        <table className="w-full text-xs font-mono">
          <thead>
            <tr className="text-gray-500 border-b border-terminal-border">
              <th className="text-left px-3 py-1.5">Ticker</th>
              <th className="text-right px-2 py-1.5">Price</th>
              <th className="text-right px-2 py-1.5">Chg%</th>
              <th className="px-2 py-1.5 w-[80px]"></th>
              <th className="px-1 py-1.5 w-6"></th>
            </tr>
          </thead>
          <tbody>
            {watchlistTickers.map((ticker) => {
              const update = prices.get(ticker);
              const history = priceHistory.get(ticker) || [];
              const flash = flashKeys.get(ticker);
              const isSelected = ticker === selectedTicker;

              return (
                <tr
                  key={ticker}
                  onClick={() => onSelectTicker(ticker)}
                  className={`cursor-pointer border-b border-terminal-border/50 hover:bg-terminal-card transition-colors ${
                    isSelected ? "bg-terminal-card" : ""
                  } ${flash === "up" ? "price-flash-up" : flash === "down" ? "price-flash-down" : ""}`}
                >
                  <td className="px-3 py-1.5 font-semibold text-white">{ticker}</td>
                  <td className={`text-right px-2 py-1.5 ${
                    update?.direction === "up" ? "text-price-up" :
                    update?.direction === "down" ? "text-price-down" : "text-gray-400"
                  }`}>
                    {update ? formatPrice(update.price) : "--"}
                  </td>
                  <td className={`text-right px-2 py-1.5 ${
                    update && update.change_percent >= 0 ? "text-price-up" : "text-price-down"
                  }`}>
                    {update ? formatPercent(update.change_percent) : "--"}
                  </td>
                  <td className="px-2 py-1.5">
                    <SparklineChart data={history} width={72} height={20} />
                  </td>
                  <td className="px-1 py-1.5">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        onRemoveTicker(ticker);
                      }}
                      className="text-gray-600 hover:text-price-down text-sm leading-none"
                      title="Remove"
                    >
                      x
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
