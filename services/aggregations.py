"""SQL-backed rollups and comparisons, built on top of services.calculations.

Convention: all "month" values used across this module and its API consumers
are ISO date strings on the first of the month, e.g. '2026-01-01'.
"""

import calendar
import datetime

from services.db import get_settings_dict
from services import calculations as calc


def _month_key(entry_date):
    return entry_date[:7] + "-01"


def add_months(month_str, n):
    d = datetime.date.fromisoformat(month_str)
    total = d.month - 1 + n
    year = d.year + total // 12
    month = total % 12 + 1
    return datetime.date(year, month, 1).isoformat()


def month_end(month_str):
    d = datetime.date.fromisoformat(month_str)
    last_day = calendar.monthrange(d.year, d.month)[1]
    return d.replace(day=last_day).isoformat()


def monthly_clinic_rollup(db, date_from=None, date_to=None, clinic_id=None):
    """Per-clinic, per-month totals. Always includes every active clinic for
    every month that has any activity in the filtered range (fixes the
    source spreadsheet's inconsistent clinic exclusion from totals)."""
    settings = get_settings_dict(db)
    vat_rate = settings["vat_rate"]

    clinic_rows = db.execute("SELECT * FROM clinics WHERE active = 1 ORDER BY sort_order").fetchall()
    if clinic_id:
        clinic_rows = [c for c in clinic_rows if c["id"] == int(clinic_id)]
    clinic_map = {c["id"]: c for c in clinic_rows}

    where = []
    params = []
    if date_from:
        where.append("entry_date >= ?")
        params.append(date_from)
    if date_to:
        where.append("entry_date <= ?")
        params.append(date_to)
    if clinic_id:
        where.append("clinic_id = ?")
        params.append(int(clinic_id))
    sql = "SELECT * FROM israel_entries"
    if where:
        sql += " WHERE " + " AND ".join(where)
    entries = db.execute(sql, params).fetchall()

    months = sorted({_month_key(e["entry_date"]) for e in entries})
    if not months:
        return []

    buckets = {
        (c["id"], m): {"gross_production": 0.0, "net_production": 0.0, "wage": 0.0, "hours": 0.0, "days": 0}
        for c in clinic_rows
        for m in months
    }

    for e in entries:
        cid = e["clinic_id"]
        if cid not in clinic_map:
            continue
        m = _month_key(e["entry_date"])
        computed = calc.israel_entry_computed(
            e["gross_production"], clinic_map[cid]["pay_percentage"],
            e["shift_start"], e["shift_end"], vat_rate,
            wage_override=e["wage_override"],
        )
        b = buckets[(cid, m)]
        b["gross_production"] += e["gross_production"] or 0
        b["net_production"] += computed["net_production"] or 0
        b["wage"] += computed["wage"] or 0
        if computed["total_hours"]:
            b["hours"] += computed["total_hours"]
        b["days"] += 1

    results = []
    for c in clinic_rows:
        for m in months:
            b = buckets[(c["id"], m)]
            hourly_rate = b["wage"] / b["hours"] if b["hours"] else None
            results.append({
                "clinic_id": c["id"],
                "clinic_name": c["name"],
                "month": m,
                "gross_production": b["gross_production"],
                "net_production": b["net_production"],
                "wage": b["wage"],
                "total_hours": b["hours"],
                "days_worked": b["days"],
                "hourly_rate": hourly_rate,
            })
    results.sort(key=lambda r: (r["month"], r["clinic_name"]))
    return results


def period_clinic_summary(db, date_from, date_to, clinic_id=None):
    """Per-clinic totals collapsed across the whole [date_from, date_to] range
    (a single month, a year, or any custom span), including hourly rate and
    daily averages. Always includes every active clinic, zero-filled."""
    rollup = monthly_clinic_rollup(db, date_from=date_from, date_to=date_to, clinic_id=clinic_id)

    clinic_rows = db.execute("SELECT * FROM clinics WHERE active = 1 ORDER BY sort_order").fetchall()
    if clinic_id:
        clinic_rows = [c for c in clinic_rows if c["id"] == int(clinic_id)]

    totals = {
        c["id"]: {
            "clinic_id": c["id"], "clinic_name": c["name"],
            "gross_production": 0.0, "net_production": 0.0, "wage": 0.0,
            "total_hours": 0.0, "days_worked": 0,
        }
        for c in clinic_rows
    }
    for r in rollup:
        t = totals.get(r["clinic_id"])
        if t is None:
            continue
        t["gross_production"] += r["gross_production"]
        t["net_production"] += r["net_production"]
        t["wage"] += r["wage"]
        t["total_hours"] += r["total_hours"]
        t["days_worked"] += r["days_worked"]

    results = []
    for c in clinic_rows:
        t = totals[c["id"]]
        hourly_rate = t["wage"] / t["total_hours"] if t["total_hours"] else None
        daily_avg_wage = t["wage"] / t["days_worked"] if t["days_worked"] else None
        daily_avg_production = t["gross_production"] / t["days_worked"] if t["days_worked"] else None
        results.append({
            **t,
            "hourly_rate": hourly_rate,
            "daily_avg_wage": daily_avg_wage,
            "daily_avg_production": daily_avg_production,
        })
    return results


def israel_period_days_worked(db, date_from=None, date_to=None, clinic_id=None):
    """Count of distinct calendar dates with at least one Israel entry in the
    period. A day worked at two clinics still counts as one day -- unlike
    summing each clinic's row count, which double-counts it."""
    where = []
    params = []
    if date_from:
        where.append("entry_date >= ?")
        params.append(date_from)
    if date_to:
        where.append("entry_date <= ?")
        params.append(date_to)
    if clinic_id:
        where.append("clinic_id = ?")
        params.append(int(clinic_id))
    sql = "SELECT COUNT(DISTINCT entry_date) AS c FROM israel_entries"
    if where:
        sql += " WHERE " + " AND ".join(where)
    row = db.execute(sql, params).fetchone()
    return row["c"] or 0


def monthly_totals_trend(db, date_from, date_to):
    """Month-by-month totals (summed across clinics) for charting, zero-filled
    for months with no activity so gaps don't disappear from the trend line."""
    rollup = monthly_clinic_rollup(db, date_from=date_from, date_to=date_to)
    by_month = {}
    for r in rollup:
        bm = by_month.setdefault(r["month"], {"gross_production": 0.0, "wage": 0.0, "hours": 0.0})
        bm["gross_production"] += r["gross_production"]
        bm["wage"] += r["wage"]
        bm["hours"] += r["total_hours"]

    start = datetime.date.fromisoformat(date_from).replace(day=1)
    end = datetime.date.fromisoformat(date_to).replace(day=1)
    m = start.isoformat()
    while m <= end.isoformat():
        by_month.setdefault(m, {"gross_production": 0.0, "wage": 0.0, "hours": 0.0})
        m = add_months(m, 1)

    return [{"month": m, **v} for m, v in sorted(by_month.items())]


def usa_period_summary(db, date_from, date_to):
    trips = db.execute(
        "SELECT * FROM usa_trips WHERE trip_month >= ? AND trip_month <= ?", (date_from, date_to)
    ).fetchall()
    settings = get_settings_dict(db)
    total = sum(calc.usa_trip_total(dict(t)) for t in trips)
    wage = sum(calc.usa_trip_wage(t["gross_production"], settings["usa_wage_percentage"]) for t in trips)
    return {"total": total, "wage": wage, "trip_count": len(trips)}


def dashboard_snapshot(db, date_from=None, date_to=None, trend_from=None, trend_to=None):
    """Snapshot for an arbitrary period (defaults to the current month), plus
    a monthly trend series (defaults to the 6 months trailing the period)."""
    if not date_from or not date_to:
        current_month = datetime.date.today().replace(day=1).isoformat()
        date_from, date_to = current_month, month_end(current_month)
    if not trend_from:
        trend_from = add_months(_month_key(date_from), -5)
    if not trend_to:
        trend_to = date_to

    per_clinic = period_clinic_summary(db, date_from, date_to)
    israel_totals = {
        "gross_production": sum(c["gross_production"] for c in per_clinic),
        "wage": sum(c["wage"] for c in per_clinic),
        "hours": sum(c["total_hours"] for c in per_clinic),
        "days_worked": israel_period_days_worked(db, date_from, date_to),
    }
    usa = usa_period_summary(db, date_from, date_to)
    trend = monthly_totals_trend(db, trend_from, trend_to)

    return {
        "date_from": date_from,
        "date_to": date_to,
        "israel_totals": israel_totals,
        "per_clinic": per_clinic,
        "usa": usa,
        "combined_wage": israel_totals["wage"] + usa["wage"],
        "trend": trend,
    }


def usa_israel_comparison(db, month):
    settings = get_settings_dict(db)

    trips = db.execute("SELECT * FROM usa_trips WHERE trip_month = ?", (month,)).fetchall()
    usa_total_usd = sum(calc.usa_trip_total(dict(t)) for t in trips)

    rate_row = db.execute("SELECT usd_to_nis FROM exchange_rates WHERE month = ?", (month,)).fetchone()
    exchange_rate = rate_row["usd_to_nis"] if rate_row else None

    rollup = monthly_clinic_rollup(db, date_from=month, date_to=month_end(month))
    total_wage = sum(r["wage"] for r in rollup)
    total_hours = sum(r["total_hours"] for r in rollup)
    avg_hourly = total_wage / total_hours if total_hours else 0.0

    result = calc.opportunity_cost_for_month(
        usa_total_usd=usa_total_usd,
        exchange_rate=exchange_rate,
        israel_avg_hourly_wage=avg_hourly,
        missed_hours_per_day=settings["missed_hours_per_day"],
        days_away=settings["days_away_per_trip"],
        max_monthly_hours=settings["max_monthly_hours"],
        actual_israel_hours=total_hours,
    )
    result.update({
        "month": month,
        "usa_total_usd": usa_total_usd,
        "exchange_rate": exchange_rate,
        "israel_wage_total": total_wage,
        "israel_avg_hourly_wage": avg_hourly,
        "has_exchange_rate": exchange_rate is not None,
    })
    return result


def bank_deposit_reconciliation(db, date_from=None, date_to=None, clinic_id=None):
    rollup = monthly_clinic_rollup(db, date_from=date_from, date_to=date_to, clinic_id=clinic_id)
    wage_by_key = {(r["clinic_id"], r["month"]): r["wage"] for r in rollup}

    where = []
    params = []
    if date_from:
        where.append("month >= ?")
        params.append(date_from)
    if date_to:
        where.append("month <= ?")
        params.append(date_to)
    if clinic_id:
        where.append("bd.clinic_id = ?")
        params.append(int(clinic_id))
    sql = "SELECT bd.*, c.name AS clinic_name FROM bank_deposits bd JOIN clinics c ON c.id = bd.clinic_id"
    if where:
        sql += " WHERE " + " AND ".join(where)
    deposit_rows = db.execute(sql, params).fetchall()

    seen = set()
    results = []
    for d in deposit_rows:
        key = (d["clinic_id"], d["month"])
        seen.add(key)
        wage = wage_by_key.get(key, 0.0)
        results.append({
            "clinic_id": d["clinic_id"],
            "clinic_name": d["clinic_name"],
            "month": d["month"],
            "deposit_amount": d["amount"],
            "calculated_wage": wage,
            "discrepancy": d["amount"] - wage,
            "notes": d["notes"],
        })

    for r in rollup:
        key = (r["clinic_id"], r["month"])
        if key not in seen:
            results.append({
                "clinic_id": r["clinic_id"],
                "clinic_name": r["clinic_name"],
                "month": r["month"],
                "deposit_amount": None,
                "calculated_wage": r["wage"],
                "discrepancy": None,
                "notes": None,
            })

    results.sort(key=lambda r: (r["month"], r["clinic_name"]))
    return results
