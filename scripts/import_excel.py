"""One-time importer: reads the source Excel workbook and populates the Postgres DB
(connects via DATABASE_URL, same as the running app -- see services/db.py).

Usage:
    python scripts/import_excel.py [path-to-xlsx] [--force]

--force wipes and reimports even if israel_entries already has rows (the
default is to skip import if data already exists, so app.py can safely call
this on every startup without duplicating data).
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import argparse
import datetime

import openpyxl

import config
from services import db as db_module
from scripts.import_map import USA_TRIP_MONTH_TO_DATE

ISRAEL_SHEET = "Production by Date (Israel)"
TOTALS_SHEET = "Production totals (Israel)"
USA_SHEET = "USA Production"
BUDGET_SHEET = "Budget "
GOALS_SHEET = "Financial Goals"


def _clinic_lookup(conn):
    rows = conn.execute("SELECT id, name FROM clinics").fetchall()
    return {row["name"].strip(): row["id"] for row in rows}


def _fmt_time(value):
    if value is None:
        return None
    if isinstance(value, datetime.time):
        return value.strftime("%H:%M")
    return None


def _fmt_date(value):
    if value is None:
        return None
    if isinstance(value, datetime.datetime):
        return value.strftime("%Y-%m-%d")
    return None


def import_israel_entries(wb, conn, clinics):
    ws = wb[ISRAEL_SHEET]
    imported = 0
    skipped = []
    overridden = []
    r = 2
    while ws.cell(row=r, column=1).value is not None:
        date_val = ws.cell(row=r, column=1).value
        production = ws.cell(row=r, column=3).value
        clinic_name_raw = ws.cell(row=r, column=5).value
        shift_start = ws.cell(row=r, column=8).value
        shift_end = ws.cell(row=r, column=9).value
        notes = ws.cell(row=r, column=12).value
        status = ws.cell(row=r, column=13).value
        file_link = ws.cell(row=r, column=14).value
        source_wage = ws.cell(row=r, column=7).value

        entry_date = _fmt_date(date_val)
        clinic_name = (clinic_name_raw or "").strip()
        clinic_id = clinics.get(clinic_name)

        if not entry_date or clinic_id is None:
            skipped.append((r, clinic_name_raw, entry_date))
            r += 1
            continue

        gross_production = float(production) if production is not None else 0.0
        wage_override = None
        if gross_production == 0 and source_wage not in (None, 0):
            wage_override = float(source_wage)
            overridden.append((r, clinic_name, wage_override))

        conn.execute(
            """INSERT INTO israel_entries
               (clinic_id, entry_date, gross_production, wage_override,
                shift_start, shift_end, status, notes, file_link)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                clinic_id,
                entry_date,
                gross_production,
                wage_override,
                _fmt_time(shift_start),
                _fmt_time(shift_end),
                (status or "").strip() or None,
                (notes or "").strip() or None,
                (file_link or "").strip() or None,
            ),
        )
        imported += 1
        r += 1

    print(f"[israel_entries] imported {imported} rows")
    if skipped:
        print(f"[israel_entries] skipped {len(skipped)} unmapped rows: {skipped}")
    if overridden:
        total = sum(v for _, _, v in overridden)
        print(f"[israel_entries] {len(overridden)} wage-only overrides preserved, total NIS {total:.2f}: {overridden}")


def import_usa_trips(wb, conn):
    ws = wb[USA_SHEET]
    header_row = 3
    imported = 0
    col = 2  # column B = first month
    while True:
        month_label = ws.cell(row=header_row, column=col).value
        if month_label is None:
            break
        trip_month = USA_TRIP_MONTH_TO_DATE.get(str(month_label).strip())
        if trip_month is None:
            print(f"[usa_trips] unmapped month label '{month_label}' in column {col}, skipping")
            col += 1
            continue

        def cell(row):
            v = ws.cell(row=row, column=col).value
            return float(v) if v is not None else 0.0

        # gross production only reliably known for the most recent trip (row 2
        # duplicates it); historical months have no separate production row.
        gross_production = 0.0
        if col == 2:  # January column matches row 2's scratch entry
            row2_production = ws.cell(row=2, column=3).value
            if row2_production is not None:
                gross_production = float(row2_production)

        conn.execute(
            """INSERT INTO usa_trips
               (trip_month, trip_label, trip_days, gross_production,
                house_reimbursement, house_cost, health_insurance,
                gas_reimbursement, gas_cost, flight, bag_fee, lab,
                adjustments, check1, check2, check3)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                trip_month,
                str(month_label).strip(),
                5,
                gross_production,
                cell(5), cell(6), cell(7), cell(8), cell(9), cell(10),
                cell(11), cell(12), cell(13), cell(14), cell(15), cell(16),
            ),
        )
        imported += 1
        if gross_production == 0.0:
            print(f"[usa_trips] '{month_label}': no gross production figure available in source, imported as 0 -- backfill manually if known")
        col += 1

    print(f"[usa_trips] imported {imported} rows")


def import_exchange_rates(wb, conn):
    ws = wb[USA_SHEET]
    imported = 0
    col = 2
    while True:
        month_label = ws.cell(row=3, column=col).value
        if month_label is None:
            break
        trip_month = USA_TRIP_MONTH_TO_DATE.get(str(month_label).strip())
        total_usd = ws.cell(row=18, column=col).value
        total_nis = ws.cell(row=19, column=col).value
        if trip_month and total_usd and total_nis:
            rate = round(total_nis / total_usd, 4)
            conn.execute(
                "INSERT INTO exchange_rates (month, usd_to_nis) VALUES (?, ?) "
                "ON CONFLICT (month) DO UPDATE SET usd_to_nis = excluded.usd_to_nis",
                (trip_month, rate),
            )
            imported += 1
            print(f"[exchange_rates] {trip_month}: derived rate {rate} from source (USD {total_usd} -> NIS {total_nis})")
        col += 1
    print(f"[exchange_rates] imported {imported} rows")


def import_bank_deposits(wb, conn, clinics):
    ws = wb[TOTALS_SHEET]
    month_row = 5
    row_to_clinic = {34: "Dana Dental", 35: "Shen Barama", 36: "Perfect Smile"}
    imported = 0
    for row, clinic_name in row_to_clinic.items():
        clinic_id = clinics.get(clinic_name)
        if clinic_id is None:
            continue
        for col in range(3, 11):  # C..J = Dec2025..Jul2026
            month_val = ws.cell(row=month_row, column=col).value
            amount = ws.cell(row=row, column=col).value
            if month_val is None or amount is None:
                continue
            month_str = _fmt_date(month_val)
            conn.execute(
                "INSERT INTO bank_deposits (clinic_id, month, amount) VALUES (?, ?, ?) "
                "ON CONFLICT (clinic_id, month) DO UPDATE SET amount = excluded.amount",
                (clinic_id, month_str, float(amount)),
            )
            imported += 1
    print(f"[bank_deposits] imported {imported} rows")


def import_budget_items(wb, conn):
    ws = wb[BUDGET_SHEET]
    imported = 0
    for r in range(1, 5):
        label = ws.cell(row=r, column=1).value
        amount = ws.cell(row=r, column=2).value
        if label is None:
            continue
        conn.execute(
            "INSERT INTO budget_items (label, amount, sort_order) VALUES (?, ?, ?)",
            (str(label).strip(), float(amount) if amount is not None else 0.0, r),
        )
        imported += 1
    print(f"[budget_items] imported {imported} rows")


def import_goal_items(wb, conn):
    ws = wb[GOALS_SHEET]
    imported = 0
    for r in range(2, 8):  # rows 2-7, row 8 'Gross' is a derived total, skipped
        category = ws.cell(row=r, column=1).value
        amount = ws.cell(row=r, column=2).value
        if category is None:
            continue
        conn.execute(
            "INSERT INTO financial_goal_items (category, amount_type, amount, sort_order) VALUES (?, 'fixed', ?, ?)",
            (str(category).strip(), float(amount) if amount is not None else 0.0, r),
        )
        imported += 1
    print(f"[goal_items] imported {imported} rows")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("xlsx_path", nargs="?", default=config.SOURCE_XLSX_PATH)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    db_module.init_db()
    conn = db_module.connect()

    existing = conn.execute("SELECT COUNT(*) AS c FROM israel_entries").fetchone()["c"]
    if existing and not args.force:
        print(f"israel_entries already has {existing} rows -- skipping import (use --force to reimport).")
        conn.close()
        return

    if args.force:
        for table in ("israel_entries", "usa_trips", "exchange_rates", "bank_deposits", "budget_items", "financial_goal_items"):
            conn.execute(f"DELETE FROM {table}")

    wb = openpyxl.load_workbook(args.xlsx_path, data_only=True)
    clinics = _clinic_lookup(conn)

    import_israel_entries(wb, conn, clinics)
    import_usa_trips(wb, conn)
    import_exchange_rates(wb, conn)
    import_bank_deposits(wb, conn, clinics)
    import_budget_items(wb, conn)
    import_goal_items(wb, conn)

    conn.commit()
    conn.close()
    print("Import complete.")


if __name__ == "__main__":
    main()
