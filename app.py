import datetime

from flask import Flask, render_template, request

from services import db as db_module

PAGES = [
    ("dashboard", "/", "Dashboard"),
    ("israel_entries", "/israel-entries", "Israel Entries"),
    ("daily_calculator", "/daily-calculator", "Daily Calculator"),
    ("usa_trips", "/usa-trips", "USA Trips"),
    ("monthly_reports", "/monthly-reports", "Monthly Reports"),
    ("opportunity_cost", "/opportunity-cost", "USA + Israel Opportunity Cost"),
    ("bank_deposits", "/bank-deposits", "Bank Deposits"),
    ("financial_goals", "/financial-goals", "Financial Goals & Budget"),
    ("settings", "/settings", "Settings"),
]


def create_app():
    app = Flask(__name__)
    # avoid stale cached JS/CSS in the browser across edits during local use
    app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
    app.config["TEMPLATES_AUTO_RELOAD"] = True
    db_module.init_app(app)
    db_module.init_db()  # idempotent: safe to run on every startup/cold start

    from blueprints.clinics import bp as clinics_bp
    from blueprints.israel_entries import bp as israel_entries_bp
    from blueprints.usa_trips import bp as usa_trips_bp
    from blueprints.exchange_rates import bp as exchange_rates_bp
    from blueprints.bank_deposits import bp as bank_deposits_bp
    from blueprints.settings import bp as settings_bp
    from blueprints.budget import bp as budget_bp
    from blueprints.reports import bp as reports_bp
    from blueprints.treatments import bp as treatments_bp
    from blueprints.daily_procedures import bp as daily_procedures_bp

    for bp in (clinics_bp, israel_entries_bp, usa_trips_bp, exchange_rates_bp,
               bank_deposits_bp, settings_bp, budget_bp, reports_bp,
               treatments_bp, daily_procedures_bp):
        app.register_blueprint(bp)

    @app.context_processor
    def inject_nav():
        return {"nav_pages": PAGES}

    @app.route("/")
    def dashboard():
        return render_template("dashboard.html")

    @app.route("/israel-entries")
    def israel_entries_page():
        return render_template("israel_entries.html")

    @app.route("/daily-calculator")
    def daily_calculator_page():
        return render_template("daily_calculator.html")

    @app.route("/daily-calculator/print")
    def daily_calculator_print():
        from services.db import get_db

        date = request.args.get("date")
        clinic_id = request.args.get("clinic_id")
        db = get_db()

        rows = db.execute(
            "SELECT * FROM daily_procedures WHERE entry_date = ? ORDER BY sort_order, id", (date,)
        ).fetchall()
        total = sum(r["price"] for r in rows)

        clinic_name = None
        if clinic_id:
            clinic = db.execute("SELECT name FROM clinics WHERE id = ?", (clinic_id,)).fetchone()
            clinic_name = clinic["name"] if clinic else None

        day_name = datetime.date.fromisoformat(date).strftime("%A") if date else ""

        return render_template(
            "daily_report_print.html",
            date=date, day_name=day_name, clinic_name=clinic_name, rows=rows, total=total,
        )

    @app.route("/usa-trips")
    def usa_trips_page():
        return render_template("usa_trips.html")

    @app.route("/monthly-reports")
    def monthly_reports_page():
        return render_template("monthly_reports.html")

    @app.route("/opportunity-cost")
    def opportunity_cost_page():
        return render_template("opportunity_cost.html")

    @app.route("/bank-deposits")
    def bank_deposits_page():
        return render_template("bank_deposits.html")

    @app.route("/financial-goals")
    def financial_goals_page():
        return render_template("financial_goals.html")

    @app.route("/settings")
    def settings_page():
        return render_template("settings.html")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5151)
