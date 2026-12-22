"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import type { PriceUpdate, ConnectionStatus } from "@/lib/types";

const MAX_HISTORY = 60;
const SSE_URL = "/api/stream/prices";

export function useMarketData() {
  const [prices, setPrices] = useState<Map<string, PriceUpdate>>(new Map());
  const [priceHistory, setPriceHistory] = useState<Map<string, number[]>>(new Map());
  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus>("disconnected");
  const eventSourceRef = useRef<EventSource | null>(null);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const connect = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    const es = new EventSource(SSE_URL);
    eventSourceRef.current = es;

    es.onopen = () => {
      setConnectionStatus("connected");
    };

    es.onmessage = (event) => {
      try {
        const updates: PriceUpdate[] = JSON.parse(event.data);
        setPrices((prev) => {
          const next = new Map(prev);
          for (const update of updates) {
            next.set(update.ticker, update);
          }
          return next;
        });
        setPriceHistory((prev) => {
          const next = new Map(prev);
          for (const update of updates) {
            const history = next.get(update.ticker) || [];
            const updated = [...history, update.price].slice(-MAX_HISTORY);
            next.set(update.ticker, updated);
          }
          return next;
        });
      } catch {
        // ignore malformed events
      }
    };

    es.onerror = () => {
      setConnectionStatus("reconnecting");
      es.close();
      eventSourceRef.current = null;
      reconnectTimeoutRef.current = setTimeout(() => {
        connect();
      }, 3000);
    };
  }, []);

  useEffect(() => {
    connect();
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
        eventSourceRef.current = null;
      }
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
    };
  }, [connect]);

  return { prices, priceHistory, connectionStatus };
}
