"use client";

import type { Portfolio } from "@/lib/types";
import type { ConnectionStatus as Status } from "@/lib/types";
import { ConnectionStatus } from "./ConnectionStatus";
import { formatCurrency } from "@/lib/format";

interface HeaderProps {
  portfolio: Portfolio | null;
  connectionStatus: Status;
}

export function Header({ portfolio, connectionStatus }: HeaderProps) {
  const totalValue = portfolio?.total_value ?? 0;
  const cash = portfolio?.cash_balance ?? 0;

  return (
    <header className="flex items-center justify-between px-6 py-3 bg-terminal-panel border-b-2 border-terminal-border">
      <div className="flex items-center gap-3">
        <h1 className="text-xl font-bold tracking-tight">
          <span className="text-accent-yellow">Fin</span>
          <span className="text-white">Ally</span>
        </h1>
        <span className="text-xs text-gray-500 font-mono">AI Trading Workstation</span>
      </div>
      <div className="flex items-center gap-8">
        <div className="text-right">
          <div className="text-xs text-gray-500 uppercase tracking-wider">Portfolio Value</div>
          <div className="text-lg font-mono font-semibold text-white">
            {formatCurrency(totalValue)}
          </div>
        </div>
        <div className="text-right">
          <div className="text-xs text-gray-500 uppercase tracking-wider">Cash</div>
          <div className="text-lg font-mono font-semibold text-accent-yellow">
            {formatCurrency(cash)}
          </div>
        </div>
        <ConnectionStatus status={connectionStatus} />
      </div>
    </header>
  );
}
