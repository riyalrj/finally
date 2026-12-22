"""Database layer for FinAlly.

Public API:
    get_db          - Get a SQLite connection (configurable path, WAL mode)
    init_db         - Create tables and seed default data (idempotent)
    repositories    - CRUD operations for all tables
"""

from .connection import get_db
from .schema import init_db

__all__ = [
    "get_db",
    "init_db",
]
