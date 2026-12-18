# Shared visit log: name + email from frontend OAuth, one row per open.
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel, Field

DATA = Path(__file__).resolve().parents[2] / "data"
DB = DATA / "views.db"

router = APIRouter(tags=["views"])


def connect():
    DATA.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS views (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            analogy TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


class ViewIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=200)
    analogy: str = Field(min_length=1, max_length=80)


@router.post("/views")
def record_view(body: ViewIn):
    now = datetime.now(timezone.utc).isoformat()
    conn = connect()
    conn.execute(
        "INSERT INTO views (name, email, analogy, created_at) VALUES (?, ?, ?, ?)",
        (body.name.strip(), body.email.strip().lower(), body.analogy.strip(), now),
    )
    conn.commit()
    conn.close()
    return {"ok": True}


@router.get("/views/summary")
def summary():
    conn = connect()
    rows = conn.execute(
        """
        SELECT analogy, COUNT(*) AS opens, COUNT(DISTINCT email) AS people
        FROM views
        GROUP BY analogy
        ORDER BY analogy
        """
    ).fetchall()
    total = conn.execute("SELECT COUNT(*) FROM views").fetchone()[0]
    conn.close()
    return {
        "total_opens": total,
        "by_analogy": [
            {"analogy": r[0], "opens": r[1], "people": r[2]} for r in rows
        ],
    }
