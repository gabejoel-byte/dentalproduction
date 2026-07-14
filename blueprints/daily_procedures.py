from flask import Blueprint, jsonify, request

from services.db import get_db

bp = Blueprint("daily_procedures", __name__, url_prefix="/api/daily-procedures")


@bp.get("")
def list_procedures():
    db = get_db()
    date = request.args.get("date")
    where = []
    params = []
    if date:
        where.append("entry_date = ?")
        params.append(date)
    if request.args.get("date_from"):
        where.append("entry_date >= ?")
        params.append(request.args["date_from"])
    if request.args.get("date_to"):
        where.append("entry_date <= ?")
        params.append(request.args["date_to"])
    sql = "SELECT * FROM daily_procedures"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY entry_date, sort_order, id"
    rows = db.execute(sql, params).fetchall()
    return jsonify([dict(r) for r in rows])


@bp.get("/history")
def history():
    """One row per day that has any logged procedures, newest first, with
    per-day totals — powers the 'Past Daily Reports' list on the calculator."""
    db = get_db()
    rows = db.execute(
        """SELECT entry_date,
                  COUNT(*) AS line_count,
                  COUNT(DISTINCT patient_name) AS patient_count,
                  COALESCE(SUM(price), 0) AS total
           FROM daily_procedures
           GROUP BY entry_date
           ORDER BY entry_date DESC"""
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@bp.post("")
def create_procedure():
    data = request.get_json(force=True)
    db = get_db()
    max_sort = db.execute(
        "SELECT COALESCE(MAX(sort_order), 0) AS m FROM daily_procedures WHERE entry_date = ?",
        (data["entry_date"],),
    ).fetchone()["m"]
    cur = db.execute(
        """INSERT INTO daily_procedures
           (entry_date, patient_name, treatment_id, treatment_name, price, comparison_note, sort_order)
           VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING id""",
        (
            data["entry_date"],
            data.get("patient_name") or None,
            data.get("treatment_id"),
            data.get("treatment_name") or None,
            float(data.get("price", 0) or 0),
            data.get("comparison_note") or None,
            max_sort + 1,
        ),
    )
    new_id = cur.fetchone()["id"]
    db.commit()
    row = db.execute("SELECT * FROM daily_procedures WHERE id = ?", (new_id,)).fetchone()
    return jsonify(dict(row)), 201


@bp.put("/<int:proc_id>")
def update_procedure(proc_id):
    data = request.get_json(force=True)
    db = get_db()
    row = db.execute("SELECT * FROM daily_procedures WHERE id = ?", (proc_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    db.execute(
        """UPDATE daily_procedures SET patient_name=?, treatment_id=?, treatment_name=?, price=?, comparison_note=?
           WHERE id=?""",
        (
            data.get("patient_name", row["patient_name"]),
            data.get("treatment_id", row["treatment_id"]),
            data.get("treatment_name", row["treatment_name"]),
            float(data.get("price", row["price"]) or 0),
            data.get("comparison_note", row["comparison_note"]),
            proc_id,
        ),
    )
    db.commit()
    row = db.execute("SELECT * FROM daily_procedures WHERE id = ?", (proc_id,)).fetchone()
    return jsonify(dict(row))


@bp.delete("/<int:proc_id>")
def delete_procedure(proc_id):
    db = get_db()
    db.execute("DELETE FROM daily_procedures WHERE id = ?", (proc_id,))
    db.commit()
    return jsonify({"deleted": True})
