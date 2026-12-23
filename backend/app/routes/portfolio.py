"""Portfolio API routes."""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.db import repositories as repo
from app.services.trade import execute_trade

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


class TradeRequest(BaseModel):
    ticker: str
    quantity: float
    side: str


def _build_portfolio(request: Request, user_id: str = "default") -> dict:
    conn = request.app.state.db
    price_cache = request.app.state.price_cache
    user = repo.get_user(conn, user_id)
    cash = user["cash_balance"] if user else 0.0

    positions = repo.get_positions(conn, user_id)
    enriched = []
    positions_value = 0.0
    for pos in positions:
        current_price = price_cache.get_price(pos["ticker"])
        if current_price is None:
            current_price = pos["avg_cost"]
        market_value = pos["quantity"] * current_price
        unrealized_pnl = (current_price - pos["avg_cost"]) * pos["quantity"]
        pnl_percent = (
            ((current_price - pos["avg_cost"]) / pos["avg_cost"] * 100)
            if pos["avg_cost"] > 0
            else 0.0
        )
        positions_value += market_value
        enriched.append({
            "ticker": pos["ticker"],
            "quantity": pos["quantity"],
            "avg_cost": round(pos["avg_cost"], 2),
            "current_price": round(current_price, 2),
            "market_value": round(market_value, 2),
            "unrealized_pnl": round(unrealized_pnl, 2),
            "pnl_percent": round(pnl_percent, 2),
        })

    return {
        "cash": round(cash, 2),
        "total_value": round(cash + positions_value, 2),
        "positions": enriched,
    }


@router.get("")
async def get_portfolio(request: Request) -> dict:
    return _build_portfolio(request)


@router.post("/trade")
async def trade(request: Request, body: TradeRequest) -> dict:
    conn = request.app.state.db
    price_cache = request.app.state.price_cache
    try:
        trade_result = execute_trade(
            conn, price_cache, "default", body.ticker, body.side, body.quantity
        )
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})

    portfolio = _build_portfolio(request)
    return {"trade": trade_result, "portfolio": portfolio}


@router.get("/history")
async def portfolio_history(request: Request) -> dict:
    conn = request.app.state.db
    snapshots = repo.get_snapshots(conn)
    return {
        "snapshots": [
            {"total_value": s["total_value"], "recorded_at": s["recorded_at"]}
            for s in reversed(snapshots)
        ]
    }
