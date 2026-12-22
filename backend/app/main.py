"""FinAlly backend -- FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.db import get_db, init_db
from app.db import repositories as repo
from app.market import PriceCache, create_market_data_source, create_stream_router
from app.routes.chat import router as chat_router
from app.routes.health import router as health_router
from app.routes.portfolio import router as portfolio_router
from app.routes.watchlist import router as watchlist_router
from app.services.snapshot import start_snapshot_task

logger = logging.getLogger(__name__)

price_cache = PriceCache()
stream_router = create_stream_router(price_cache)


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = get_db()
    init_db(conn)
    app.state.db = conn
    app.state.price_cache = price_cache

    tickers = repo.get_watchlist(conn)
    source = create_market_data_source(price_cache)
    await source.start(tickers)
    app.state.market_source = source

    snapshot_task = start_snapshot_task(conn, price_cache)
    app.state.snapshot_task = snapshot_task

    logger.info("FinAlly started with %d tickers", len(tickers))
    yield

    snapshot_task.cancel()
    await source.stop()
    conn.close()
    logger.info("FinAlly shut down")


app = FastAPI(title="FinAlly", version="0.1.0", lifespan=lifespan)

app.include_router(chat_router)
app.include_router(health_router)
app.include_router(portfolio_router)
app.include_router(watchlist_router)
app.include_router(stream_router)

static_dir = Path(__file__).parent.parent / "static"
if static_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")
