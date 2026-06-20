"""数据持久化层：SQLite 嵌入式数据库，存储用户档案与演练历史。"""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from app.core.config import DB_PATH


_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    age_group TEXT NOT NULL DEFAULT 'adult',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS drill_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    scenario_id TEXT NOT NULL,
    scenario_title TEXT NOT NULL,
    final_risk INTEGER NOT NULL,
    level_name TEXT NOT NULL,
    end_type TEXT NOT NULL,
    passed INTEGER NOT NULL,
    steps_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_drill_user ON drill_records(user_id);
CREATE INDEX IF NOT EXISTS idx_drill_scenario ON drill_records(scenario_id);
"""


@dataclass
class UserProfile:
    id: Optional[int]
    name: str
    age_group: str = "adult"
    created_at: str = ""


@dataclass
class DrillRecord:
    id: Optional[int]
    user_id: int
    scenario_id: str
    scenario_title: str
    final_risk: int
    level_name: str
    end_type: str
    passed: bool
    steps: List[dict] = field(default_factory=list)
    created_at: str = ""


class Database:
    """线程安全的 SQLite 数据访问对象。"""

    def __init__(self, db_path: str = DB_PATH) -> None:
        self._db_path = db_path
        self._lock = threading.Lock()
        self._init_schema()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._lock, self._conn() as conn:
            conn.executescript(_SCHEMA)

    def add_user(self, name: str, age_group: str = "adult") -> int:
        with self._lock, self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO users(name, age_group, created_at) VALUES(?,?,?)",
                (name, age_group, datetime.now().isoformat(timespec="seconds")),
            )
            return int(cur.lastrowid)

    def list_users(self) -> List[UserProfile]:
        with self._lock, self._conn() as conn:
            rows = conn.execute("SELECT * FROM users ORDER BY id DESC").fetchall()
        return [
            UserProfile(
                id=r["id"],
                name=r["name"],
                age_group=r["age_group"],
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def get_user(self, user_id: int) -> Optional[UserProfile]:
        with self._lock, self._conn() as conn:
            r = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if r is None:
            return None
        return UserProfile(id=r["id"], name=r["name"], age_group=r["age_group"], created_at=r["created_at"])

    def save_drill(self, record: DrillRecord) -> int:
        with self._lock, self._conn() as conn:
            cur = conn.execute(
                """INSERT INTO drill_records
                   (user_id, scenario_id, scenario_title, final_risk, level_name,
                    end_type, passed, steps_json, created_at)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (
                    record.user_id,
                    record.scenario_id,
                    record.scenario_title,
                    record.final_risk,
                    record.level_name,
                    record.end_type,
                    1 if record.passed else 0,
                    json.dumps(record.steps, ensure_ascii=False),
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
            return int(cur.lastrowid)

    def list_drills(self, user_id: Optional[int] = None, limit: int = 50) -> List[DrillRecord]:
        sql = "SELECT * FROM drill_records"
        params: List = []
        if user_id is not None:
            sql += " WHERE user_id=?"
            params.append(user_id)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        with self._lock, self._conn() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [
            DrillRecord(
                id=r["id"],
                user_id=r["user_id"],
                scenario_id=r["scenario_id"],
                scenario_title=r["scenario_title"],
                final_risk=r["final_risk"],
                level_name=r["level_name"],
                end_type=r["end_type"],
                passed=bool(r["passed"]),
                steps=json.loads(r["steps_json"]),
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def stats(self) -> Dict[str, int]:
        with self._lock, self._conn() as conn:
            total = conn.execute("SELECT COUNT(*) AS c FROM drill_records").fetchone()["c"]
            passed = conn.execute("SELECT COUNT(*) AS c FROM drill_records WHERE passed=1").fetchone()["c"]
        return {"total": total, "passed": passed, "failed": total - passed}
