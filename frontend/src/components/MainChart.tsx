"use client";

import { useRef, useEffect, useState } from "react";

interface MainChartProps {
  ticker: string | null;
  priceHistory: Map<string, number[]>;
}

export function MainChart({ ticker, priceHistory }: MainChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const chartRef = useRef<any>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const seriesRef = useRef<any>(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    if (!containerRef.current) return;

    let cancelled = false;

    import("lightweight-charts").then((lc) => {
      if (cancelled || !containerRef.current) return;

      if (chartRef.current) {
        chartRef.current.remove();
      }

      const chart = lc.createChart(containerRef.current!, {
        layout: {
          background: { color: "#161b22" },
          textColor: "#8b949e",
          fontSize: 11,
        },
        grid: {
          vertLines: { color: "#21262d" },
          horzLines: { color: "#21262d" },
        },
        crosshair: {
          vertLine: { color: "#484f58", width: 1, style: 2 },
          horzLine: { color: "#484f58", width: 1, style: 2 },
        },
        timeScale: {
          borderColor: "#30363d",
          timeVisible: true,
        },
        rightPriceScale: {
          borderColor: "#30363d",
        },
        autoSize: true,
      });

      const series = chart.addSeries(lc.LineSeries, {
        color: "#209dd7",
        lineWidth: 2,
        priceLineVisible: true,
        priceLineColor: "#209dd7",
        lastValueVisible: true,
      });

      chartRef.current = chart;
      seriesRef.current = series;
      setLoaded(true);
    });

    return () => {
      cancelled = true;
      if (chartRef.current) {
        chartRef.current.remove();
        chartRef.current = null;
        seriesRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    if (!seriesRef.current || !ticker || !loaded) return;

    const data = priceHistory.get(ticker) || [];
    const now = Math.floor(Date.now() / 1000);

    const chartData = data.map((price, i) => ({
      time: now - (data.length - 1 - i),
      value: price,
    }));

    seriesRef.current.setData(chartData);
    chartRef.current?.timeScale().fitContent();
  }, [ticker, priceHistory, loaded]);

  return (
    <div className="flex flex-col h-full bg-terminal-panel rounded-lg border-2 border-terminal-border">
      <div className="flex items-center justify-between px-4 py-2 border-b-2 border-terminal-border">
        <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
          {ticker ? `${ticker} Chart` : "Select a Ticker"}
        </h2>
      </div>
      <div ref={containerRef} className="flex-1 min-h-[200px]" />
    </div>
  );
}
