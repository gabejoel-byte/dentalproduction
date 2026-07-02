from flask import g
import psycopg
from psycopg.rows import dict_row

import config


class DB:
    """Wraps a psycopg3 connection with a sqlite3.Connection-like .execute()
    API (translating '?' placeholders to psycopg's '%s') so the rest of the
    app's query code didn't need to change when moving off SQLite."""

    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, params=()):
        return self._conn.execute(sql.replace("?", "%s"), params)

    def commit(self):
        self._conn.commit()

    def close(self):
        self._conn.close()


def connect():
    conn = psycopg.connect(config.DATABASE_URL, row_factory=dict_row, autocommit=False)
    return DB(conn)


def get_db():
    if "db" not in g:
        g.db = connect()
    return g.db


def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = connect()
    with open(config.SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()
    for statement in schema_sql.split(";"):
        statement = statement.strip()
        if statement:
            db.execute(statement)
    db.commit()
    db.close()


def init_app(app):
    app.teardown_appcontext(close_db)


DEFAULT_SETTINGS = {
    "vat_rate": 1.18,
    "missed_hours_per_day": 7.0,
    "days_away_per_trip": 7.0,
    "max_monthly_hours": 140.0,
    "usa_wage_percentage": 0.5,
}


def get_settings_dict(db):
    """Returns all settings as a dict of floats, defaults filled in for missing keys."""
    rows = db.execute("SELECT key, value FROM settings").fetchall()
    settings = dict(DEFAULT_SETTINGS)
    for row in rows:
        try:
            settings[row["key"]] = float(row["value"])
        except (TypeError, ValueError):
            settings[row["key"]] = row["value"]
    return settings
