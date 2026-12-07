"""Application settings.

The database connection is resolved in this order:

1. `DATABASE_URL` environment variable (Streamlit Cloud passes it from secrets);
2. `postgres_url.txt` next to `app.py` (what a student double-clicks);
3. the local SQLite demo file.

So the application reaches the cloud database however it is started - through
START.bat, through `streamlit run app.py`, or from Streamlit Cloud.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SQLITE_PATH = PROJECT_ROOT / "data" / "family_budget.db"
SQL_DIR = PROJECT_ROOT / "sql"
URL_FILE = PROJECT_ROOT / "postgres_url.txt"


@dataclass(frozen=True)
class Settings:
    app_name: str = "Family Budget Tracker"
    team: str = "Team 38"
    currency: str = "KZT"
    database_url: str | None = None
    sqlite_path: Path = DEFAULT_SQLITE_PATH
    max_login_attempts: int = 5
    lockout_seconds: int = 60

    @property
    def backend(self) -> str:
        return "PostgreSQL" if self.database_url else "SQLite (demo mode)"


def _url_from_file() -> str | None:
    try:
        if URL_FILE.exists():
            text = URL_FILE.read_text(encoding="utf-8").strip()
            return text or None
    except OSError:
        return None
    return None


def load_settings() -> Settings:
    # The demo launcher sets FBT_FORCE_SQLITE=1 so the local file is used even
    # when postgres_url.txt is present. No file renaming, so a closed window
    # can never leave the project without its cloud connection.
    if os.getenv("FBT_FORCE_SQLITE", "").strip() == "1":
        database_url = None
    else:
        database_url = (os.getenv("DATABASE_URL") or "").strip() or _url_from_file()
    return Settings(
        currency=os.getenv("FBT_CURRENCY", "KZT").strip().upper() or "KZT",
        database_url=database_url,
        sqlite_path=Path(os.getenv("FBT_SQLITE_PATH", str(DEFAULT_SQLITE_PATH))),
        app_name=os.getenv("FBT_APP_NAME", "Family Budget Tracker"),
    )
