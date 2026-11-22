"""db/db_apply.py — Idempotent Database Initializer for KnowVault V3."""
import os
import sqlite3
from pathlib import Path
from services.common.config import settings
from services.common.db import db


def apply_migrations():
    print(f"[DB] Initializing database in SIMULATE={settings.SIMULATE} mode...")
    db._init_schema()
    db._seed_golden_data()
    print("[DB] Tables and golden seeds applied successfully.")


if __name__ == "__main__":
    apply_migrations()
