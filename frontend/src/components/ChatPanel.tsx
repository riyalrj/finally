"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import type { ChatMessage, TradeResult, WatchlistChangeResult } from "@/lib/types";
import { sendChatMessage } from "@/lib/api";

interface ChatPanelProps {
  onTradeExecuted: () => void;
  onWatchlistChanged: () => void;
}

function ActionBadges({ trades, watchlistChanges }: { trades?: TradeResult[]; watchlistChanges?: WatchlistChangeResult[] }) {
  if ((!trades || trades.length === 0) && (!watchlistChanges || watchlistChanges.length === 0)) {
    return null;
  }
  return (
    <div className="flex flex-wrap gap-1 mt-1">
      {trades?.map((trade, i) => (
        <span
          key={i}
          className={`inline-block px-2 py-0.5 rounded text-[10px] font-mono ${
            trade.status === "success"
              ? trade.side === "buy"
                ? "bg-price-up/20 text-price-up"
                : "bg-accent-purple/20 text-accent-purple"
              : "bg-price-down/20 text-price-down"
          }`}
        >
          {trade.status !== "success" ? "FAILED: " : ""}
          {trade.side.toUpperCase()} {trade.quantity} {trade.ticker}
          {trade.price ? ` @ $${trade.price.toFixed(2)}` : ""}
          {trade.error ? ` - ${trade.error}` : ""}
        </span>
      ))}
      {watchlistChanges?.map((change, i) => (
        <span
          key={`w${i}`}
          className={`inline-block px-2 py-0.5 rounded text-[10px] font-mono ${
            change.status === "success"
              ? "bg-accent-blue/20 text-accent-blue"
              : "bg-price-down/20 text-price-down"
          }`}
        >
          {change.action.toUpperCase()} {change.ticker}
          {change.error ? ` - ${change.error}` : ""}
        </span>
      ))}
    </div>
  );
}

export function ChatPanel({ onTradeExecuted, onWatchlistChanged }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = useCallback(async () => {
    const text = input.trim();
    if (!text || loading) return;

    const userMsg: ChatMessage = {
      id: `temp-${Date.now()}`,
      role: "user",
      content: text,
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const response = await sendChatMessage(text);
      const assistantMsg: ChatMessage = {
        id: `assistant-${Date.now()}`,
        role: "assistant",
        content: response.message,
        trades_executed: response.trades_executed,
        watchlist_changes: response.watchlist_changes,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMsg]);

      if (response.trades_executed?.some((t) => t.status === "success")) {
        onTradeExecuted();
      }
      if (response.watchlist_changes?.some((w) => w.status === "success")) {
        onWatchlistChanged();
      }
    } catch (err) {
      const errorMsg: ChatMessage = {
        id: `error-${Date.now()}`,
        role: "assistant",
        content: `Error: ${err instanceof Error ? err.message : "Failed to get response"}`,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setLoading(false);
    }
  }, [input, loading, onTradeExecuted, onWatchlistChanged]);

  if (collapsed) {
    return (
      <button
        onClick={() => setCollapsed(false)}
        className="fixed right-4 bottom-4 px-4 py-2 bg-accent-purple text-white rounded-lg shadow-lg text-sm font-semibold hover:opacity-80 z-20"
      >
        AI Chat
      </button>
    );
  }

  return (
    <div className="flex flex-col h-full bg-terminal-panel rounded-lg border-2 border-terminal-border">
      <div className="flex items-center justify-between px-4 py-2 border-b-2 border-terminal-border">
        <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">AI Assistant</h2>
        <button
          onClick={() => setCollapsed(true)}
          className="text-gray-500 hover:text-gray-300 text-xs"
        >
          Minimize
        </button>
      </div>

      <div ref={scrollRef} className="flex-1 overflow-y-auto px-3 py-2 space-y-3">
        {messages.length === 0 && (
          <div className="text-center text-gray-600 text-xs mt-8 space-y-1">
            <p className="text-accent-yellow font-semibold">FinAlly AI</p>
            <p>Ask about your portfolio, get analysis,</p>
            <p>or have me execute trades for you.</p>
          </div>
        )}
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`${msg.role === "user" ? "ml-8" : "mr-4"}`}
          >
            <div
              className={`rounded-lg px-3 py-2 text-sm ${
                msg.role === "user"
                  ? "bg-accent-blue/20 text-gray-200"
                  : "bg-terminal-card text-gray-300"
              }`}
            >
              <div className="whitespace-pre-wrap">{msg.content}</div>
              <ActionBadges trades={msg.trades_executed} watchlistChanges={msg.watchlist_changes} />
            </div>
          </div>
        ))}
        {loading && (
          <div className="mr-4">
            <div className="bg-terminal-card rounded-lg px-3 py-2 text-sm text-gray-500">
              <span className="inline-block animate-pulse">Thinking...</span>
            </div>
          </div>
        )}
      </div>

      <div className="px-3 py-2 border-t-2 border-terminal-border">
        <div className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
            placeholder="Ask FinAlly AI..."
            disabled={loading}
            className="flex-1 px-3 py-2 text-sm bg-terminal-bg border border-terminal-border rounded text-white placeholder-gray-600 focus:outline-none focus:border-accent-purple disabled:opacity-50"
          />
          <button
            onClick={handleSend}
            disabled={loading || !input.trim()}
            className="px-4 py-2 text-sm font-semibold bg-accent-purple text-white rounded hover:opacity-80 disabled:opacity-50"
          >
            Send
          </button>
        </div>
      </div>
    </div>
  );
}
