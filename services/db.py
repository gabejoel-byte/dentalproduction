import sqlite3

from flask import g

import config


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(config.DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    with open(config.SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()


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
