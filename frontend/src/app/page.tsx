"use client";

import { useState, useCallback } from "react";
import { Header } from "@/components/Header";
import { WatchlistPanel } from "@/components/WatchlistPanel";
import { MainChart } from "@/components/MainChart";
import { PositionsTable } from "@/components/PositionsTable";
import { TradeBar } from "@/components/TradeBar";
import { PortfolioHeatmap } from "@/components/PortfolioHeatmap";
import { PnLChart } from "@/components/PnLChart";
import { ChatPanel } from "@/components/ChatPanel";
import { useMarketData } from "@/hooks/useMarketData";
import { usePortfolio } from "@/hooks/usePortfolio";
import { useWatchlist } from "@/hooks/useWatchlist";

export default function Home() {
  const { prices, priceHistory, connectionStatus } = useMarketData();
  const { portfolio, refresh: refreshPortfolio } = usePortfolio();
  const { watchlist, refresh: refreshWatchlist, addTicker, removeTicker } = useWatchlist();
  const [selectedTicker, setSelectedTicker] = useState<string | null>(null);
  const [bottomTab, setBottomTab] = useState<"heatmap" | "pnl">("heatmap");

  const watchlistTickers = watchlist.map((w) => w.ticker);

  const handleTradeComplete = useCallback(() => {
    refreshPortfolio();
  }, [refreshPortfolio]);

  const handleWatchlistChanged = useCallback(() => {
    refreshWatchlist();
  }, [refreshWatchlist]);

  return (
    <div className="flex flex-col h-screen overflow-hidden">
      <Header portfolio={portfolio} connectionStatus={connectionStatus} />

      <div className="flex-1 flex overflow-hidden">
        {/* Left column — Watchlist */}
        <div className="w-[320px] min-w-[280px] p-2 overflow-hidden flex flex-col">
          <WatchlistPanel
            prices={prices}
            priceHistory={priceHistory}
            watchlistTickers={watchlistTickers}
            selectedTicker={selectedTicker}
            onSelectTicker={setSelectedTicker}
            onAddTicker={addTicker}
            onRemoveTicker={removeTicker}
          />
        </div>

        {/* Center column — Chart + Positions + Trade */}
        <div className="flex-1 flex flex-col p-2 gap-2 overflow-hidden min-w-0">
          {/* Main chart */}
          <div className="flex-1 min-h-[200px]">
            <MainChart ticker={selectedTicker} priceHistory={priceHistory} />
          </div>

          {/* Positions table */}
          <div className="h-[200px] min-h-[150px]">
            <PositionsTable
              positions={portfolio?.positions ?? []}
              prices={prices}
            />
          </div>

          {/* Trade bar */}
          <TradeBar
            watchlistTickers={watchlistTickers}
            onTradeComplete={handleTradeComplete}
          />

          {/* Bottom tabs — Heatmap / P&L */}
          <div className="h-[180px] bg-terminal-panel rounded-lg border-2 border-terminal-border overflow-hidden">
            <div className="flex border-b-2 border-terminal-border">
              <button
                onClick={() => setBottomTab("heatmap")}
                className={`px-4 py-1.5 text-xs font-semibold uppercase tracking-wider ${
                  bottomTab === "heatmap"
                    ? "text-accent-yellow border-b-2 border-accent-yellow"
                    : "text-gray-500 hover:text-gray-300"
                }`}
              >
                Heatmap
              </button>
              <button
                onClick={() => setBottomTab("pnl")}
                className={`px-4 py-1.5 text-xs font-semibold uppercase tracking-wider ${
                  bottomTab === "pnl"
                    ? "text-accent-yellow border-b-2 border-accent-yellow"
                    : "text-gray-500 hover:text-gray-300"
                }`}
              >
                P&L Chart
              </button>
            </div>
            <div className="h-[calc(100%-32px)]">
              {bottomTab === "heatmap" ? (
                <PortfolioHeatmap positions={portfolio?.positions ?? []} prices={prices} />
              ) : (
                <PnLChart />
              )}
            </div>
          </div>
        </div>

        {/* Right column — Chat */}
        <div className="w-[300px] min-w-[260px] p-2 overflow-hidden flex flex-col">
          <ChatPanel
            onTradeExecuted={handleTradeComplete}
            onWatchlistChanged={handleWatchlistChanged}
          />
        </div>
      </div>
    </div>
  );
}
