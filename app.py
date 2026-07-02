import os

from flask import Flask, render_template

import config
from services import db as db_module

PAGES = [
    ("dashboard", "/", "Dashboard"),
    ("israel_entries", "/israel-entries", "Israel Entries"),
    ("usa_trips", "/usa-trips", "USA Trips"),
    ("monthly_reports", "/monthly-reports", "Monthly Reports"),
    ("opportunity_cost", "/opportunity-cost", "USA + Israel Opportunity Cost"),
    ("bank_deposits", "/bank-deposits", "Bank Deposits"),
    ("financial_goals", "/financial-goals", "Financial Goals & Budget"),
    ("settings", "/settings", "Settings"),
]


def create_app():
    app = Flask(__name__)
    db_module.init_app(app)

    from blueprints.clinics import bp as clinics_bp
    from blueprints.israel_entries import bp as israel_entries_bp
    from blueprints.usa_trips import bp as usa_trips_bp
    from blueprints.exchange_rates import bp as exchange_rates_bp
    from blueprints.bank_deposits import bp as bank_deposits_bp
    from blueprints.settings import bp as settings_bp
    from blueprints.budget import bp as budget_bp
    from blueprints.reports import bp as reports_bp

    for bp in (clinics_bp, israel_entries_bp, usa_trips_bp, exchange_rates_bp,
               bank_deposits_bp, settings_bp, budget_bp, reports_bp):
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


def ensure_db_ready():
    needs_init = not os.path.exists(config.DB_PATH)
    db_module.init_db()
    if needs_init and os.path.exists(config.SOURCE_XLSX_PATH):
        from scripts.import_excel import main as import_main
        import sys
        old_argv = sys.argv
        sys.argv = ["import_excel.py"]
        try:
            import_main()
        finally:
            sys.argv = old_argv


app = create_app()

if __name__ == "__main__":
    ensure_db_ready()
    app.run(debug=True, port=5151)
