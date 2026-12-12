"""Seed isolated, local-only user sessions for the k6 concurrency test."""
import hashlib
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.main import init_db

data_dir = Path(os.environ["CS240_DATA_DIR"])
data_dir.mkdir(parents=True, exist_ok=True)
init_db()
db_path = data_dir / "controlsystem240.sqlite3"
expires_at = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()

with sqlite3.connect(db_path) as connection:
    for user_number in range(1, 121):
        token = f"qa-session-{user_number}"
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        connection.execute(
            """INSERT OR REPLACE INTO web_sessions
               (token_hash, user_id, username, admin, expires_at, supabase_token, selected_business_id)
               VALUES (?, ?, ?, 0, ?, ?, NULL)""",
            (
                token_hash,
                f"qa-user-id-{user_number}",
                f"qa-user-{user_number}",
                expires_at,
                f"qa-supabase-session-{user_number}",
            ),
        )
print(f"Seeded 120 isolated QA sessions in {db_path}")
