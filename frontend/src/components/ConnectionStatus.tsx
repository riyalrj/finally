"use client";

import type { ConnectionStatus as Status } from "@/lib/types";

const statusColors: Record<Status, string> = {
  connected: "bg-price-up",
  reconnecting: "bg-accent-yellow",
  disconnected: "bg-price-down",
};

const statusLabels: Record<Status, string> = {
  connected: "Live",
  reconnecting: "Reconnecting...",
  disconnected: "Disconnected",
};

export function ConnectionStatus({ status }: { status: Status }) {
  return (
    <div className="flex items-center gap-2 text-xs text-gray-400">
      <span className={`inline-block h-2 w-2 rounded-full ${statusColors[status]}`} />
      <span>{statusLabels[status]}</span>
    </div>
  );
}
