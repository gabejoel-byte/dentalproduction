from flask import Blueprint, jsonify, request

from services.db import get_db

bp = Blueprint("exchange_rates", __name__, url_prefix="/api/exchange-rates")


@bp.get("")
def list_rates():
    db = get_db()
    rows = db.execute("SELECT * FROM exchange_rates ORDER BY month DESC").fetchall()
    return jsonify([dict(r) for r in rows])


@bp.get("/suggest")
def suggest_rate():
    """Returns the most recent prior month's rate, for pre-filling a new month's form."""
    db = get_db()
    before = request.args.get("before")
    if before:
        row = db.execute(
            "SELECT * FROM exchange_rates WHERE month < ? ORDER BY month DESC LIMIT 1", (before,)
        ).fetchone()
    else:
        row = db.execute("SELECT * FROM exchange_rates ORDER BY month DESC LIMIT 1").fetchone()
    if row is None:
        return jsonify({"usd_to_nis": None})
    return jsonify(dict(row))


@bp.get("/<month>")
def get_rate(month):
    db = get_db()
    row = db.execute("SELECT * FROM exchange_rates WHERE month = ?", (month,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    return jsonify(dict(row))


@bp.put("/<month>")
def upsert_rate(month):
    data = request.get_json(force=True)
    db = get_db()
    db.execute(
        "INSERT INTO exchange_rates (month, usd_to_nis) VALUES (?, ?) "
        "ON CONFLICT(month) DO UPDATE SET usd_to_nis=excluded.usd_to_nis",
        (month, float(data["usd_to_nis"])),
    )
    db.commit()
    row = db.execute("SELECT * FROM exchange_rates WHERE month = ?", (month,)).fetchone()
    return jsonify(dict(row))


@bp.delete("/<month>")
def delete_rate(month):
    db = get_db()
    db.execute("DELETE FROM exchange_rates WHERE month = ?", (month,))
    db.commit()
    return jsonify({"deleted": True})
