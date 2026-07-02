import csv
import io

from flask import Blueprint, jsonify, request, Response

from services.db import get_db
from services import aggregations as agg

bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@bp.get("/dashboard")
def dashboard():
    db = get_db()
    return jsonify(agg.dashboard_snapshot(
        db,
        date_from=request.args.get("date_from"),
        date_to=request.args.get("date_to"),
        trend_from=request.args.get("trend_from"),
        trend_to=request.args.get("trend_to"),
    ))


@bp.get("/monthly")
def monthly():
    db = get_db()
    rows = agg.monthly_clinic_rollup(
        db,
        date_from=request.args.get("date_from"),
        date_to=request.args.get("date_to"),
        clinic_id=request.args.get("clinic_id"),
    )
    return jsonify(rows)


@bp.get("/opportunity-cost")
def opportunity_cost():
    db = get_db()
    month = request.args.get("month")
    if month:
        return jsonify(agg.usa_israel_comparison(db, month))

    months = [r["trip_month"] for r in db.execute("SELECT DISTINCT trip_month FROM usa_trips ORDER BY trip_month").fetchall()]
    return jsonify([agg.usa_israel_comparison(db, m) for m in months])


@bp.get("/bank-reconciliation")
def bank_reconciliation():
    db = get_db()
    rows = agg.bank_deposit_reconciliation(
        db,
        date_from=request.args.get("date_from"),
        date_to=request.args.get("date_to"),
        clinic_id=request.args.get("clinic_id"),
    )
    return jsonify(rows)


def _csv_response(fieldnames, rows, filename):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@bp.get("/export/israel-entries.csv")
def export_israel_entries():
    from blueprints.israel_entries import _filtered_query, _row_to_dict
    from services.db import get_settings_dict

    db = get_db()
    sql, params = _filtered_query(request.args)
    rows = db.execute(sql, params).fetchall()
    clinics = {c["id"]: c for c in db.execute("SELECT * FROM clinics").fetchall()}
    settings = get_settings_dict(db)
    out = []
    for r in rows:
        d = _row_to_dict(r, clinics[r["clinic_id"]]["pay_percentage"], settings["vat_rate"])
        d["clinic_name"] = clinics[r["clinic_id"]]["name"]
        out.append(d)
    fields = ["entry_date", "clinic_name", "gross_production", "net_production", "wage",
              "total_hours", "hourly_wage", "shift_start", "shift_end", "status", "notes"]
    return _csv_response(fields, out, "israel_entries.csv")


@bp.get("/export/usa-trips.csv")
def export_usa_trips():
    from blueprints.usa_trips import _row_to_dict
    from services.db import get_settings_dict

    db = get_db()
    rows = db.execute("SELECT * FROM usa_trips ORDER BY trip_month DESC").fetchall()
    settings = get_settings_dict(db)
    out = [_row_to_dict(r, settings["usa_wage_percentage"]) for r in rows]
    fields = ["trip_month", "trip_label", "trip_days", "gross_production", "total", "wage",
              "daily_average", "house_reimbursement", "house_cost", "flight", "lab",
              "check1", "check2", "check3"]
    return _csv_response(fields, out, "usa_trips.csv")


@bp.get("/export/monthly.csv")
def export_monthly():
    db = get_db()
    rows = agg.monthly_clinic_rollup(
        db,
        date_from=request.args.get("date_from"),
        date_to=request.args.get("date_to"),
        clinic_id=request.args.get("clinic_id"),
    )
    fields = ["month", "clinic_name", "gross_production", "net_production", "wage",
              "total_hours", "days_worked", "hourly_rate"]
    return _csv_response(fields, rows, "monthly_report.csv")
