"""Shared fixtures for route tests."""

import sqlite3
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.db.schema import init_db
from app.market.cache import PriceCache
from app.routes.health import router as health_router
from app.routes.portfolio import router as portfolio_router
from app.routes.watchlist import router as watchlist_router


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:", check_same_thread=False)
    c.row_factory = sqlite3.Row
    init_db(c)
    return c


@pytest.fixture
def cache():
    pc = PriceCache()
    pc.update("AAPL", 150.0)
    pc.update("GOOGL", 175.0)
    pc.update("MSFT", 400.0)
    pc.update("AMZN", 185.0)
    pc.update("TSLA", 200.0)
    pc.update("NVDA", 500.0)
    pc.update("META", 350.0)
    pc.update("JPM", 190.0)
    pc.update("V", 275.0)
    pc.update("NFLX", 450.0)
    return pc


@pytest.fixture
def market_source():
    source = AsyncMock()
    source.add_ticker = AsyncMock()
    source.remove_ticker = AsyncMock()
    return source


@pytest.fixture
def app(conn, cache, market_source):
    test_app = FastAPI()
    test_app.state.db = conn
    test_app.state.price_cache = cache
    test_app.state.market_source = market_source
    test_app.include_router(health_router)
    test_app.include_router(portfolio_router)
    test_app.include_router(watchlist_router)
    return test_app


@pytest.fixture
def client(app):
    return TestClient(app)
