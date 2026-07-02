from flask import Blueprint, jsonify, request

from services.db import get_db, get_settings_dict
from services import calculations as calc

bp = Blueprint("israel_entries", __name__, url_prefix="/api/israel-entries")


def _row_to_dict(row, clinic_pct, vat_rate):
    d = dict(row)
    computed = calc.israel_entry_computed(
        d["gross_production"], clinic_pct, d["shift_start"], d["shift_end"], vat_rate,
        wage_override=d["wage_override"],
    )
    d.update(computed)
    return d


def _filtered_query(args):
    where = []
    params = []
    if args.get("date_from"):
        where.append("entry_date >= ?")
        params.append(args["date_from"])
    if args.get("date_to"):
        where.append("entry_date <= ?")
        params.append(args["date_to"])
    if args.get("clinic_id"):
        where.append("clinic_id = ?")
        params.append(int(args["clinic_id"]))
    if args.get("status"):
        where.append("status = ?")
        params.append(args["status"])
    sql = "SELECT * FROM israel_entries"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY entry_date DESC, id DESC"
    return sql, params


@bp.get("")
def list_entries():
    db = get_db()
    sql, params = _filtered_query(request.args)
    rows = db.execute(sql, params).fetchall()
    clinics = {c["id"]: c["pay_percentage"] for c in db.execute("SELECT id, pay_percentage FROM clinics").fetchall()}
    settings = get_settings_dict(db)
    vat_rate = settings["vat_rate"]
    return jsonify([_row_to_dict(r, clinics.get(r["clinic_id"], 0), vat_rate) for r in rows])


@bp.post("")
def create_entry():
    data = request.get_json(force=True)
    db = get_db()
    cur = db.execute(
        """INSERT INTO israel_entries
           (clinic_id, entry_date, gross_production, wage_override, shift_start, shift_end, status, notes, file_link)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id""",
        (
            int(data["clinic_id"]),
            data["entry_date"],
            float(data.get("gross_production", 0) or 0),
            float(data["wage_override"]) if data.get("wage_override") not in (None, "") else None,
            data.get("shift_start") or None,
            data.get("shift_end") or None,
            data.get("status") or None,
            data.get("notes") or None,
            data.get("file_link") or None,
        ),
    )
    new_id = cur.fetchone()["id"]
    db.commit()
    row = db.execute("SELECT * FROM israel_entries WHERE id = ?", (new_id,)).fetchone()
    clinic = db.execute("SELECT pay_percentage FROM clinics WHERE id = ?", (row["clinic_id"],)).fetchone()
    settings = get_settings_dict(db)
    return jsonify(_row_to_dict(row, clinic["pay_percentage"], settings["vat_rate"])), 201


@bp.get("/<int:entry_id>")
def get_entry(entry_id):
    db = get_db()
    row = db.execute("SELECT * FROM israel_entries WHERE id = ?", (entry_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    clinic = db.execute("SELECT pay_percentage FROM clinics WHERE id = ?", (row["clinic_id"],)).fetchone()
    settings = get_settings_dict(db)
    return jsonify(_row_to_dict(row, clinic["pay_percentage"], settings["vat_rate"]))


@bp.put("/<int:entry_id>")
def update_entry(entry_id):
    data = request.get_json(force=True)
    db = get_db()
    row = db.execute("SELECT * FROM israel_entries WHERE id = ?", (entry_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    db.execute(
        """UPDATE israel_entries SET clinic_id=?, entry_date=?, gross_production=?, wage_override=?,
           shift_start=?, shift_end=?, status=?, notes=?, file_link=?, updated_at=TO_CHAR(NOW(), 'YYYY-MM-DD HH24:MI:SS')
           WHERE id=?""",
        (
            int(data.get("clinic_id", row["clinic_id"])),
            data.get("entry_date", row["entry_date"]),
            float(data.get("gross_production", row["gross_production"]) or 0),
            float(data["wage_override"]) if data.get("wage_override") not in (None, "") else None,
            data.get("shift_start", row["shift_start"]) or None,
            data.get("shift_end", row["shift_end"]) or None,
            data.get("status", row["status"]) or None,
            data.get("notes", row["notes"]) or None,
            data.get("file_link", row["file_link"]) or None,
            entry_id,
        ),
    )
    db.commit()
    row = db.execute("SELECT * FROM israel_entries WHERE id = ?", (entry_id,)).fetchone()
    clinic = db.execute("SELECT pay_percentage FROM clinics WHERE id = ?", (row["clinic_id"],)).fetchone()
    settings = get_settings_dict(db)
    return jsonify(_row_to_dict(row, clinic["pay_percentage"], settings["vat_rate"]))


@bp.delete("/<int:entry_id>")
def delete_entry(entry_id):
    db = get_db()
    db.execute("DELETE FROM israel_entries WHERE id = ?", (entry_id,))
    db.commit()
    return jsonify({"deleted": True})
