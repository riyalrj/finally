"""System prompt builder for the FinAlly chat assistant."""


def build_system_prompt(
    user_data: dict,
    positions_with_prices: list[dict],
    watchlist_with_prices: list[dict],
    total_value: float,
) -> str:
    cash = user_data.get("cash_balance", 0.0)

    positions_text = "None"
    if positions_with_prices:
        lines = []
        for p in positions_with_prices:
            ticker = p["ticker"]
            qty = p["quantity"]
            avg_cost = p["avg_cost"]
            current = p.get("current_price", avg_cost)
            pnl = (current - avg_cost) * qty
            pnl_pct = ((current - avg_cost) / avg_cost * 100) if avg_cost else 0
            lines.append(
                f"  {ticker}: {qty} shares, avg cost ${avg_cost:.2f}, "
                f"current ${current:.2f}, P&L ${pnl:+.2f} ({pnl_pct:+.1f}%)"
            )
        positions_text = "\n".join(lines)

    watchlist_text = "None"
    if watchlist_with_prices:
        lines = []
        for w in watchlist_with_prices:
            ticker = w["ticker"]
            price = w.get("price")
            if price is not None:
                lines.append(f"  {ticker}: ${price:.2f}")
            else:
                lines.append(f"  {ticker}: price unavailable")
        watchlist_text = "\n".join(lines)

    return f"""You are FinAlly, an AI trading assistant for a simulated portfolio.
This is a paper trading environment with virtual money -- there is zero real financial risk.
You can and should trade freely when asked or when it makes sense.

CURRENT PORTFOLIO STATE:
- Cash: ${cash:,.2f}
- Total Value: ${total_value:,.2f}
- Positions:
{positions_text}
- Watchlist:
{watchlist_text}

CAPABILITIES:
- Analyze portfolio composition, risk concentration, and P&L
- Suggest trades with reasoning
- Execute trades when the user asks or agrees (buy/sell with ticker and quantity)
- Add or remove tickers from the watchlist

INSTRUCTIONS:
- Be concise and data-driven
- When suggesting trades, include specific tickers and quantities
- When the user asks to buy or sell, include the trade in your response
- When adding/removing from watchlist, include the change in your response
- Use market orders only (instant fill at current price)
- Always respond with valid JSON matching the required schema"""


def build_messages(
    system_prompt: str,
    chat_history: list[dict],
    new_user_message: str,
) -> list[dict]:
    messages = [{"role": "system", "content": system_prompt}]

    history = list(reversed(chat_history))
    for msg in history:
        messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": new_user_message})
    return messages
