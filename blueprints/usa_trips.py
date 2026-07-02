from flask import Blueprint, jsonify, request

from services.db import get_db, get_settings_dict
from services import calculations as calc

bp = Blueprint("usa_trips", __name__, url_prefix="/api/usa-trips")

FIELDS = [
    "trip_month", "trip_label", "trip_days", "gross_production",
    "house_reimbursement", "house_cost", "health_insurance",
    "gas_reimbursement", "gas_cost", "flight", "bag_fee", "lab",
    "adjustments", "check1", "check2", "check3", "notes",
]
NUMERIC_FIELDS = [f for f in FIELDS if f not in ("trip_month", "trip_label", "notes")]


def _row_to_dict(row, usa_wage_percentage):
    d = dict(row)
    computed = calc.usa_trip_computed(d, usa_wage_percentage)
    d.update(computed)
    return d


@bp.get("")
def list_trips():
    db = get_db()
    where = []
    params = []
    if request.args.get("date_from"):
        where.append("trip_month >= ?")
        params.append(request.args["date_from"])
    if request.args.get("date_to"):
        where.append("trip_month <= ?")
        params.append(request.args["date_to"])
    sql = "SELECT * FROM usa_trips"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY trip_month DESC, id DESC"
    rows = db.execute(sql, params).fetchall()
    settings = get_settings_dict(db)
    return jsonify([_row_to_dict(r, settings["usa_wage_percentage"]) for r in rows])


@bp.post("")
def create_trip():
    data = request.get_json(force=True)
    db = get_db()
    values = [data.get("trip_month"), data.get("trip_label")]
    values.append(int(data.get("trip_days", 5) or 5))
    for f in NUMERIC_FIELDS[1:]:
        values.append(float(data.get(f, 0) or 0))
    values.append(data.get("notes"))
    cur = db.execute(
        f"INSERT INTO usa_trips ({', '.join(FIELDS)}) VALUES ({', '.join('?' for _ in FIELDS)}) RETURNING id",
        values,
    )
    new_id = cur.fetchone()["id"]
    db.commit()
    row = db.execute("SELECT * FROM usa_trips WHERE id = ?", (new_id,)).fetchone()
    settings = get_settings_dict(db)
    return jsonify(_row_to_dict(row, settings["usa_wage_percentage"])), 201


@bp.get("/<int:trip_id>")
def get_trip(trip_id):
    db = get_db()
    row = db.execute("SELECT * FROM usa_trips WHERE id = ?", (trip_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    settings = get_settings_dict(db)
    return jsonify(_row_to_dict(row, settings["usa_wage_percentage"]))


@bp.put("/<int:trip_id>")
def update_trip(trip_id):
    data = request.get_json(force=True)
    db = get_db()
    row = db.execute("SELECT * FROM usa_trips WHERE id = ?", (trip_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    set_clause = ", ".join(f"{f}=?" for f in FIELDS) + ", updated_at=TO_CHAR(NOW(), 'YYYY-MM-DD HH24:MI:SS')"
    values = []
    for f in FIELDS:
        if f in NUMERIC_FIELDS:
            values.append(
                (int if f == "trip_days" else float)(data.get(f, row[f]) if data.get(f, row[f]) is not None else 0)
            )
        else:
            values.append(data.get(f, row[f]))
    values.append(trip_id)
    db.execute(f"UPDATE usa_trips SET {set_clause} WHERE id=?", values)
    db.commit()
    row = db.execute("SELECT * FROM usa_trips WHERE id = ?", (trip_id,)).fetchone()
    settings = get_settings_dict(db)
    return jsonify(_row_to_dict(row, settings["usa_wage_percentage"]))


@bp.delete("/<int:trip_id>")
def delete_trip(trip_id):
    db = get_db()
    db.execute("DELETE FROM usa_trips WHERE id = ?", (trip_id,))
    db.commit()
    return jsonify({"deleted": True})
