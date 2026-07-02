from flask import Blueprint, jsonify, request

from services.db import get_db

bp = Blueprint("clinics", __name__, url_prefix="/api/clinics")


def _row_to_dict(row):
    d = dict(row)
    d["active"] = bool(d["active"])
    return d


@bp.get("")
def list_clinics():
    db = get_db()
    active_only = request.args.get("active")
    if active_only:
        rows = db.execute("SELECT * FROM clinics ORDER BY sort_order, name").fetchall()
        rows = [r for r in rows if r["active"]]
    else:
        rows = db.execute("SELECT * FROM clinics ORDER BY sort_order, name").fetchall()
    return jsonify([_row_to_dict(r) for r in rows])


@bp.post("")
def create_clinic():
    data = request.get_json(force=True)
    db = get_db()
    cur = db.execute(
        "INSERT INTO clinics (name, country, pay_percentage, active, sort_order, notes) VALUES (?, ?, ?, ?, ?, ?) RETURNING id",
        (
            data["name"].strip(),
            data.get("country", "Israel"),
            float(data.get("pay_percentage", 0.5)),
            1 if data.get("active", True) else 0,
            int(data.get("sort_order", 0)),
            data.get("notes"),
        ),
    )
    new_id = cur.fetchone()["id"]
    db.commit()
    row = db.execute("SELECT * FROM clinics WHERE id = ?", (new_id,)).fetchone()
    return jsonify(_row_to_dict(row)), 201


@bp.get("/<int:clinic_id>")
def get_clinic(clinic_id):
    db = get_db()
    row = db.execute("SELECT * FROM clinics WHERE id = ?", (clinic_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    return jsonify(_row_to_dict(row))


@bp.put("/<int:clinic_id>")
def update_clinic(clinic_id):
    data = request.get_json(force=True)
    db = get_db()
    row = db.execute("SELECT * FROM clinics WHERE id = ?", (clinic_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    db.execute(
        """UPDATE clinics SET name=?, country=?, pay_percentage=?, active=?, sort_order=?, notes=?
           WHERE id=?""",
        (
            data.get("name", row["name"]).strip(),
            data.get("country", row["country"]),
            float(data.get("pay_percentage", row["pay_percentage"])),
            1 if data.get("active", bool(row["active"])) else 0,
            int(data.get("sort_order", row["sort_order"])),
            data.get("notes", row["notes"]),
            clinic_id,
        ),
    )
    db.commit()
    row = db.execute("SELECT * FROM clinics WHERE id = ?", (clinic_id,)).fetchone()
    return jsonify(_row_to_dict(row))


@bp.delete("/<int:clinic_id>")
def delete_clinic(clinic_id):
    db = get_db()
    in_use = db.execute(
        "SELECT COUNT(*) AS c FROM israel_entries WHERE clinic_id = ?", (clinic_id,)
    ).fetchone()["c"]
    if in_use:
        db.execute("UPDATE clinics SET active = 0 WHERE id = ?", (clinic_id,))
        db.commit()
        return jsonify({"deactivated": True, "reason": "clinic has existing entries, soft-deleted instead"})
    db.execute("DELETE FROM clinics WHERE id = ?", (clinic_id,))
    db.commit()
    return jsonify({"deleted": True})
