"use client";

import { useState, useEffect, useCallback } from "react";
import type { WatchlistItem } from "@/lib/types";
import { fetchWatchlist, addToWatchlist, removeFromWatchlist } from "@/lib/api";

export function useWatchlist() {
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([]);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      const data = await fetchWatchlist();
      setWatchlist(data);
    } catch {
      // silent — watchlist will show as empty
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const addTicker = useCallback(async (ticker: string) => {
    try {
      await addToWatchlist(ticker.toUpperCase());
      await refresh();
    } catch (err) {
      throw err;
    }
  }, [refresh]);

  const removeTicker = useCallback(async (ticker: string) => {
    try {
      await removeFromWatchlist(ticker.toUpperCase());
      await refresh();
    } catch (err) {
      throw err;
    }
  }, [refresh]);

  return { watchlist, loading, refresh, addTicker, removeTicker };
}
