from flask import Blueprint, jsonify, request

from services.db import get_db

bp = Blueprint("treatments", __name__, url_prefix="/api/treatments")


@bp.get("")
def list_treatments():
    db = get_db()
    active_only = request.args.get("active")
    sql = "SELECT * FROM treatments"
    if active_only:
        sql += " WHERE active = 1"
    sql += " ORDER BY sort_order, name"
    rows = db.execute(sql).fetchall()
    return jsonify([dict(r) for r in rows])


@bp.post("")
def create_treatment():
    data = request.get_json(force=True)
    db = get_db()
    cur = db.execute(
        "INSERT INTO treatments (name, price, sort_order) VALUES (?, ?, ?) RETURNING id",
        (
            data["name"].strip(),
            float(data["price"]) if data.get("price") not in (None, "") else None,
            int(data.get("sort_order", 0)),
        ),
    )
    new_id = cur.fetchone()["id"]
    db.commit()
    row = db.execute("SELECT * FROM treatments WHERE id = ?", (new_id,)).fetchone()
    return jsonify(dict(row)), 201


@bp.put("/<int:treatment_id>")
def update_treatment(treatment_id):
    data = request.get_json(force=True)
    db = get_db()
    row = db.execute("SELECT * FROM treatments WHERE id = ?", (treatment_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    price = data.get("price", row["price"])
    db.execute(
        "UPDATE treatments SET name=?, price=?, sort_order=?, active=? WHERE id=?",
        (
            data.get("name", row["name"]).strip(),
            float(price) if price not in (None, "") else None,
            int(data.get("sort_order", row["sort_order"])),
            1 if data.get("active", bool(row["active"])) else 0,
            treatment_id,
        ),
    )
    db.commit()
    row = db.execute("SELECT * FROM treatments WHERE id = ?", (treatment_id,)).fetchone()
    return jsonify(dict(row))


@bp.delete("/<int:treatment_id>")
def delete_treatment(treatment_id):
    db = get_db()
    in_use = db.execute(
        "SELECT COUNT(*) AS c FROM daily_procedures WHERE treatment_id = ?", (treatment_id,)
    ).fetchone()["c"]
    if in_use:
        db.execute("UPDATE treatments SET active = 0 WHERE id = ?", (treatment_id,))
        db.commit()
        return jsonify({"deactivated": True, "reason": "treatment has logged procedures, soft-deleted instead"})
    db.execute("DELETE FROM treatments WHERE id = ?", (treatment_id,))
    db.commit()
    return jsonify({"deleted": True})
