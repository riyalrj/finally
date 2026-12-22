"use client";

import type { Position, PriceUpdate } from "@/lib/types";
import { formatPrice, formatCurrency, formatPercent, formatQuantity } from "@/lib/format";

interface PositionsTableProps {
  positions: Position[];
  prices: Map<string, PriceUpdate>;
}

export function PositionsTable({ positions, prices }: PositionsTableProps) {
  const enriched = positions.map((pos) => {
    const livePrice = prices.get(pos.ticker)?.price ?? pos.current_price;
    const unrealizedPnl = (livePrice - pos.avg_cost) * pos.quantity;
    const pnlPercent = pos.avg_cost > 0 ? ((livePrice - pos.avg_cost) / pos.avg_cost) * 100 : 0;
    return { ...pos, current_price: livePrice, unrealized_pnl: unrealizedPnl, pnl_percent: pnlPercent };
  });

  return (
    <div className="flex flex-col h-full bg-terminal-panel rounded-lg border-2 border-terminal-border">
      <div className="px-4 py-2 border-b-2 border-terminal-border">
        <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">Positions</h2>
      </div>
      <div className="flex-1 overflow-y-auto">
        {enriched.length === 0 ? (
          <div className="flex items-center justify-center h-full text-gray-600 text-sm">
            No positions yet
          </div>
        ) : (
          <table className="w-full text-xs font-mono">
            <thead>
              <tr className="text-gray-500 border-b border-terminal-border">
                <th className="text-left px-3 py-1.5">Ticker</th>
                <th className="text-right px-3 py-1.5">Qty</th>
                <th className="text-right px-3 py-1.5">Avg Cost</th>
                <th className="text-right px-3 py-1.5">Price</th>
                <th className="text-right px-3 py-1.5">P&L</th>
                <th className="text-right px-3 py-1.5">%</th>
              </tr>
            </thead>
            <tbody>
              {enriched.map((pos) => (
                <tr key={pos.ticker} className="border-b border-terminal-border/50 hover:bg-terminal-card">
                  <td className="px-3 py-1.5 font-semibold text-white">{pos.ticker}</td>
                  <td className="text-right px-3 py-1.5 text-gray-400">{formatQuantity(pos.quantity)}</td>
                  <td className="text-right px-3 py-1.5 text-gray-400">{formatPrice(pos.avg_cost)}</td>
                  <td className="text-right px-3 py-1.5 text-white">{formatPrice(pos.current_price)}</td>
                  <td className={`text-right px-3 py-1.5 ${pos.unrealized_pnl >= 0 ? "text-price-up" : "text-price-down"}`}>
                    {formatCurrency(pos.unrealized_pnl)}
                  </td>
                  <td className={`text-right px-3 py-1.5 ${pos.pnl_percent >= 0 ? "text-price-up" : "text-price-down"}`}>
                    {formatPercent(pos.pnl_percent)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
