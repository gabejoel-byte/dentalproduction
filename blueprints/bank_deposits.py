from flask import Blueprint, jsonify, request

from services.db import get_db

bp = Blueprint("bank_deposits", __name__, url_prefix="/api/bank-deposits")


@bp.get("")
def list_deposits():
    db = get_db()
    where = []
    params = []
    if request.args.get("month_from"):
        where.append("month >= ?")
        params.append(request.args["month_from"])
    if request.args.get("month_to"):
        where.append("month <= ?")
        params.append(request.args["month_to"])
    if request.args.get("clinic_id"):
        where.append("clinic_id = ?")
        params.append(int(request.args["clinic_id"]))
    sql = "SELECT bd.*, c.name AS clinic_name FROM bank_deposits bd JOIN clinics c ON c.id = bd.clinic_id"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY month DESC, clinic_name"
    rows = db.execute(sql, params).fetchall()
    return jsonify([dict(r) for r in rows])


@bp.put("")
def upsert_deposit():
    data = request.get_json(force=True)
    db = get_db()
    db.execute(
        "INSERT INTO bank_deposits (clinic_id, month, amount, notes) VALUES (?, ?, ?, ?) "
        "ON CONFLICT(clinic_id, month) DO UPDATE SET amount=excluded.amount, notes=excluded.notes",
        (int(data["clinic_id"]), data["month"], float(data["amount"]), data.get("notes")),
    )
    db.commit()
    row = db.execute(
        "SELECT * FROM bank_deposits WHERE clinic_id = ? AND month = ?",
        (int(data["clinic_id"]), data["month"]),
    ).fetchone()
    return jsonify(dict(row))


@bp.delete("/<int:deposit_id>")
def delete_deposit(deposit_id):
    db = get_db()
    db.execute("DELETE FROM bank_deposits WHERE id = ?", (deposit_id,))
    db.commit()
    return jsonify({"deleted": True})
