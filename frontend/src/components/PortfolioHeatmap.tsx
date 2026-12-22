"use client";

import type { Position, PriceUpdate } from "@/lib/types";
import { formatCurrency, formatPercent } from "@/lib/format";

interface PortfolioHeatmapProps {
  positions: Position[];
  prices: Map<string, PriceUpdate>;
}

function getColor(pnlPercent: number): string {
  if (pnlPercent > 5) return "#166534";
  if (pnlPercent > 2) return "#15803d";
  if (pnlPercent > 0) return "#16a34a33";
  if (pnlPercent > -2) return "#dc262633";
  if (pnlPercent > -5) return "#b91c1c";
  return "#991b1b";
}

export function PortfolioHeatmap({ positions, prices }: PortfolioHeatmapProps) {
  const enriched = positions.map((pos) => {
    const livePrice = prices.get(pos.ticker)?.price ?? pos.current_price;
    const marketValue = livePrice * pos.quantity;
    const pnlPercent = pos.avg_cost > 0 ? ((livePrice - pos.avg_cost) / pos.avg_cost) * 100 : 0;
    const unrealizedPnl = (livePrice - pos.avg_cost) * pos.quantity;
    return { ...pos, marketValue, pnlPercent, unrealizedPnl };
  });

  const totalMarketValue = enriched.reduce((sum, p) => sum + p.marketValue, 0);

  if (enriched.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-gray-600 text-sm">
        No positions to display
      </div>
    );
  }

  return (
    <div className="flex flex-wrap gap-1 p-2 h-full content-start">
      {enriched
        .sort((a, b) => b.marketValue - a.marketValue)
        .map((pos) => {
          const weight = totalMarketValue > 0 ? (pos.marketValue / totalMarketValue) * 100 : 0;
          const minWidth = Math.max(weight * 2.5, 60);

          return (
            <div
              key={pos.ticker}
              className="flex flex-col items-center justify-center rounded px-2 py-1.5 text-white"
              style={{
                backgroundColor: getColor(pos.pnlPercent),
                flexBasis: `${minWidth}px`,
                flexGrow: Math.max(1, Math.round(weight / 10)),
                minHeight: "50px",
              }}
            >
              <div className="text-xs font-bold">{pos.ticker}</div>
              <div className="text-[10px] opacity-80">{formatPercent(pos.pnlPercent)}</div>
              <div className="text-[10px] opacity-60">{formatCurrency(pos.unrealizedPnl)}</div>
            </div>
          );
        })}
    </div>
  );
}
