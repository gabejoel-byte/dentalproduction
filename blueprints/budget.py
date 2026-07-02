from flask import Blueprint, jsonify, request

from services.db import get_db

bp = Blueprint("budget", __name__, url_prefix="/api")


# ---- budget_items ----

@bp.get("/budget-items")
def list_budget_items():
    db = get_db()
    rows = db.execute("SELECT * FROM budget_items ORDER BY sort_order, id").fetchall()
    return jsonify([dict(r) for r in rows])


@bp.post("/budget-items")
def create_budget_item():
    data = request.get_json(force=True)
    db = get_db()
    cur = db.execute(
        "INSERT INTO budget_items (label, amount, sort_order) VALUES (?, ?, ?) RETURNING id",
        (data["label"].strip(), float(data.get("amount", 0) or 0), int(data.get("sort_order", 0))),
    )
    new_id = cur.fetchone()["id"]
    db.commit()
    row = db.execute("SELECT * FROM budget_items WHERE id = ?", (new_id,)).fetchone()
    return jsonify(dict(row)), 201


@bp.put("/budget-items/<int:item_id>")
def update_budget_item(item_id):
    data = request.get_json(force=True)
    db = get_db()
    row = db.execute("SELECT * FROM budget_items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    db.execute(
        "UPDATE budget_items SET label=?, amount=?, sort_order=? WHERE id=?",
        (
            data.get("label", row["label"]).strip(),
            float(data.get("amount", row["amount"]) or 0),
            int(data.get("sort_order", row["sort_order"])),
            item_id,
        ),
    )
    db.commit()
    row = db.execute("SELECT * FROM budget_items WHERE id = ?", (item_id,)).fetchone()
    return jsonify(dict(row))


@bp.delete("/budget-items/<int:item_id>")
def delete_budget_item(item_id):
    db = get_db()
    db.execute("DELETE FROM budget_items WHERE id = ?", (item_id,))
    db.commit()
    return jsonify({"deleted": True})


# ---- financial_goal_items ----

@bp.get("/goal-items")
def list_goal_items():
    db = get_db()
    rows = db.execute("SELECT * FROM financial_goal_items ORDER BY sort_order, id").fetchall()
    return jsonify([dict(r) for r in rows])


@bp.post("/goal-items")
def create_goal_item():
    data = request.get_json(force=True)
    db = get_db()
    cur = db.execute(
        "INSERT INTO financial_goal_items (category, amount_type, amount, percent_of_item_id, sort_order) "
        "VALUES (?, ?, ?, ?, ?) RETURNING id",
        (
            data["category"].strip(),
            data.get("amount_type", "fixed"),
            float(data.get("amount", 0) or 0),
            data.get("percent_of_item_id"),
            int(data.get("sort_order", 0)),
        ),
    )
    new_id = cur.fetchone()["id"]
    db.commit()
    row = db.execute("SELECT * FROM financial_goal_items WHERE id = ?", (new_id,)).fetchone()
    return jsonify(dict(row)), 201


@bp.put("/goal-items/<int:item_id>")
def update_goal_item(item_id):
    data = request.get_json(force=True)
    db = get_db()
    row = db.execute("SELECT * FROM financial_goal_items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        return jsonify({"error": "not found"}), 404
    db.execute(
        "UPDATE financial_goal_items SET category=?, amount_type=?, amount=?, percent_of_item_id=?, sort_order=? WHERE id=?",
        (
            data.get("category", row["category"]).strip(),
            data.get("amount_type", row["amount_type"]),
            float(data.get("amount", row["amount"]) or 0),
            data.get("percent_of_item_id", row["percent_of_item_id"]),
            int(data.get("sort_order", row["sort_order"])),
            item_id,
        ),
    )
    db.commit()
    row = db.execute("SELECT * FROM financial_goal_items WHERE id = ?", (item_id,)).fetchone()
    return jsonify(dict(row))


@bp.delete("/goal-items/<int:item_id>")
def delete_goal_item(item_id):
    db = get_db()
    db.execute("DELETE FROM financial_goal_items WHERE id = ?", (item_id,))
    db.commit()
    return jsonify({"deleted": True})


@bp.get("/goal-items/summary")
def goal_items_summary():
    """Computes gross target, daily rate needed, and actual comparison for a given month."""
    from services.db import get_settings_dict
    from services import aggregations as agg

    db = get_db()
    month = request.args.get("month")

    items = db.execute("SELECT * FROM financial_goal_items ORDER BY sort_order, id").fetchall()
    resolved = {}
    gross = 0.0
    for item in items:
        if item["amount_type"] == "percent_of_category" and item["percent_of_item_id"]:
            base = resolved.get(item["percent_of_item_id"], 0.0)
            value = base * (item["amount"] / 100.0)
        else:
            value = item["amount"]
        resolved[item["id"]] = value
        gross += value

    settings = get_settings_dict(db)
    exchange_rate = None
    if month:
        rate_row = db.execute("SELECT usd_to_nis FROM exchange_rates WHERE month = ?", (month,)).fetchone()
        exchange_rate = rate_row["usd_to_nis"] if rate_row else None

    working_days_per_month = 20
    daily_rate_needed = gross / working_days_per_month

    actual_avg_hourly = None
    if month:
        rollup = agg.monthly_clinic_rollup(db, month, agg.month_end(month))
        total_wage = sum(r["wage"] for r in rollup)
        total_hours = sum(r["total_hours"] for r in rollup)
        actual_avg_hourly = total_wage / total_hours if total_hours else None

    return jsonify({
        "gross_target": gross,
        "daily_rate_needed": daily_rate_needed,
        "actual_avg_hourly": actual_avg_hourly,
        "difference": (daily_rate_needed - actual_avg_hourly) if actual_avg_hourly is not None else None,
        "items": [{"id": i["id"], "category": i["category"], "resolved_amount": resolved[i["id"]]} for i in items],
    })
