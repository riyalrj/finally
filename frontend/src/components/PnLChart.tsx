"use client";

import { useState, useEffect } from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import type { PortfolioSnapshot } from "@/lib/types";
import { fetchPortfolioHistory } from "@/lib/api";

export function PnLChart() {
  const [data, setData] = useState<PortfolioSnapshot[]>([]);

  useEffect(() => {
    const load = async () => {
      try {
        const history = await fetchPortfolioHistory();
        setData(history);
      } catch {
        // silent
      }
    };
    load();
    const interval = setInterval(load, 30000);
    return () => clearInterval(interval);
  }, []);

  const chartData = data.map((s) => ({
    time: new Date(s.recorded_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    value: s.total_value,
  }));

  const startValue = chartData.length > 0 ? chartData[0].value : 10000;
  const currentValue = chartData.length > 0 ? chartData[chartData.length - 1].value : 10000;
  const isUp = currentValue >= startValue;

  return (
    <div className="h-full w-full">
      {chartData.length < 2 ? (
        <div className="flex items-center justify-center h-full text-gray-600 text-sm">
          Collecting portfolio data...
        </div>
      ) : (
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData} margin={{ top: 5, right: 10, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id="pnlGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={isUp ? "#22c55e" : "#ef4444"} stopOpacity={0.3} />
                <stop offset="100%" stopColor={isUp ? "#22c55e" : "#ef4444"} stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#21262d" strokeDasharray="3 3" />
            <XAxis
              dataKey="time"
              tick={{ fill: "#8b949e", fontSize: 10 }}
              stroke="#30363d"
            />
            <YAxis
              tick={{ fill: "#8b949e", fontSize: 10 }}
              stroke="#30363d"
              domain={["auto", "auto"]}
              tickFormatter={(v: number) => `$${(v / 1000).toFixed(1)}k`}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#1a1a2e",
                border: "1px solid #30363d",
                borderRadius: "4px",
                fontSize: "12px",
              }}
              labelStyle={{ color: "#8b949e" }}
              itemStyle={{ color: isUp ? "#22c55e" : "#ef4444" }}
              formatter={(value) => [`$${Number(value).toFixed(2)}`, "Value"]}
            />
            <Area
              type="monotone"
              dataKey="value"
              stroke={isUp ? "#22c55e" : "#ef4444"}
              strokeWidth={2}
              fill="url(#pnlGradient)"
            />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
