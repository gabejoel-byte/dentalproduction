CREATE TABLE IF NOT EXISTS clinics (
    id              SERIAL PRIMARY KEY,
    name            TEXT NOT NULL UNIQUE,
    country         TEXT NOT NULL CHECK (country IN ('Israel', 'USA')),
    pay_percentage  REAL NOT NULL DEFAULT 0.5,
    active          INTEGER NOT NULL DEFAULT 1,
    sort_order      INTEGER NOT NULL DEFAULT 0,
    notes           TEXT
);

CREATE TABLE IF NOT EXISTS israel_entries (
    id                  SERIAL PRIMARY KEY,
    clinic_id           INTEGER NOT NULL REFERENCES clinics(id),
    entry_date          TEXT NOT NULL,
    gross_production    REAL NOT NULL DEFAULT 0,
    wage_override        REAL,
    shift_start         TEXT,
    shift_end           TEXT,
    status              TEXT,
    notes               TEXT,
    file_link            TEXT,
    created_at          TEXT NOT NULL DEFAULT TO_CHAR(NOW(), 'YYYY-MM-DD HH24:MI:SS'),
    updated_at          TEXT NOT NULL DEFAULT TO_CHAR(NOW(), 'YYYY-MM-DD HH24:MI:SS')
);
CREATE INDEX IF NOT EXISTS idx_israel_entries_date ON israel_entries(entry_date);
CREATE INDEX IF NOT EXISTS idx_israel_entries_clinic ON israel_entries(clinic_id);

CREATE TABLE IF NOT EXISTS usa_trips (
    id                  SERIAL PRIMARY KEY,
    trip_month          TEXT NOT NULL,
    trip_label          TEXT,
    trip_days           INTEGER NOT NULL DEFAULT 5,
    gross_production    REAL NOT NULL DEFAULT 0,
    house_reimbursement REAL NOT NULL DEFAULT 0,
    house_cost          REAL NOT NULL DEFAULT 0,
    health_insurance    REAL NOT NULL DEFAULT 0,
    gas_reimbursement   REAL NOT NULL DEFAULT 0,
    gas_cost            REAL NOT NULL DEFAULT 0,
    flight              REAL NOT NULL DEFAULT 0,
    bag_fee             REAL NOT NULL DEFAULT 0,
    lab                 REAL NOT NULL DEFAULT 0,
    adjustments         REAL NOT NULL DEFAULT 0,
    check1              REAL NOT NULL DEFAULT 0,
    check2              REAL NOT NULL DEFAULT 0,
    check3              REAL NOT NULL DEFAULT 0,
    notes               TEXT,
    created_at          TEXT NOT NULL DEFAULT TO_CHAR(NOW(), 'YYYY-MM-DD HH24:MI:SS'),
    updated_at          TEXT NOT NULL DEFAULT TO_CHAR(NOW(), 'YYYY-MM-DD HH24:MI:SS')
);
CREATE INDEX IF NOT EXISTS idx_usa_trips_month ON usa_trips(trip_month);

CREATE TABLE IF NOT EXISTS exchange_rates (
    month           TEXT PRIMARY KEY,
    usd_to_nis      REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS bank_deposits (
    id              SERIAL PRIMARY KEY,
    clinic_id       INTEGER NOT NULL REFERENCES clinics(id),
    month           TEXT NOT NULL,
    amount          REAL NOT NULL DEFAULT 0,
    notes           TEXT,
    UNIQUE(clinic_id, month)
);

CREATE TABLE IF NOT EXISTS settings (
    key             TEXT PRIMARY KEY,
    value           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS financial_goal_items (
    id                  SERIAL PRIMARY KEY,
    category            TEXT NOT NULL,
    amount_type         TEXT NOT NULL CHECK (amount_type IN ('fixed', 'percent_of_category')),
    amount              REAL NOT NULL DEFAULT 0,
    percent_of_item_id  INTEGER REFERENCES financial_goal_items(id),
    sort_order          INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS budget_items (
    id              SERIAL PRIMARY KEY,
    label           TEXT NOT NULL,
    amount          REAL NOT NULL DEFAULT 0,
    sort_order      INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS treatments (
    id              SERIAL PRIMARY KEY,
    name            TEXT NOT NULL UNIQUE,
    price           REAL,
    sort_order      INTEGER NOT NULL DEFAULT 0,
    active          INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS daily_procedures (
    id                  SERIAL PRIMARY KEY,
    entry_date          TEXT NOT NULL,
    patient_name        TEXT,
    treatment_id        INTEGER REFERENCES treatments(id),
    treatment_name      TEXT,
    price               REAL NOT NULL DEFAULT 0,
    comparison_note     TEXT,
    sort_order          INTEGER NOT NULL DEFAULT 0,
    created_at          TEXT NOT NULL DEFAULT TO_CHAR(NOW(), 'YYYY-MM-DD HH24:MI:SS')
);
CREATE INDEX IF NOT EXISTS idx_daily_procedures_date ON daily_procedures(entry_date);

INSERT INTO clinics (name, country, pay_percentage, sort_order) VALUES
    ('Shen Barama', 'Israel', 0.40, 1),
    ('Perfect Smile', 'Israel', 0.50, 2),
    ('Dana Dental', 'Israel', 0.50, 3),
    ('Dana Dental Kochava', 'Israel', 0.50, 4),
    ('RBS-UDC', 'Israel', 1.00, 5)
ON CONFLICT (name) DO NOTHING;

INSERT INTO settings (key, value) VALUES
    ('vat_rate', '1.18'),
    ('missed_hours_per_day', '7'),
    ('days_away_per_trip', '7'),
    ('max_monthly_hours', '140'),
    ('usa_wage_percentage', '0.5')
ON CONFLICT (key) DO NOTHING;

INSERT INTO treatments (name, price, sort_order) VALUES
    ('בדיקה', 180, 1),
    ('עזרה ראשונה', 250, 2),
    ('עקירת שן בינה', 900, 3),
    ('טיפול שורש תעלה 1', 900, 4),
    ('טיפול שורש תעלה 2', 1300, 5),
    ('טיפול שורש תעלה 3', 1700, 6),
    ('חצי שתל', 1050, 7),
    ('מבנה על שתל', 800, 8),
    ('כתר על שתל', 2000, 9),
    ('מבנה מיידי', 650, 10),
    ('כתר', 2200, 11),
    ('כתר זמני', 250, 12),
    ('סתימה משטח 1', 300, 13),
    ('סתימה משטח 2', 400, 14),
    ('סתימה משטח 3', 500, 15),
    ('עקירה רגילה', 500, 16),
    ('עקירה כירוגית', 750, 17),
    ('השתלת עצם', 2500, 18),
    ('סריקה', 250, 19),
    ('הדבקת כתר של רופא אחר', 250, 20),
    ('השלמת שן קדמית', 1000, 21),
    ('הרמת סינוס סגורה', 2000, 22),
    ('חידוש טיפול שורש 1', NULL, 23),
    ('חידוש טיפול שורש 2', 1800, 24),
    ('חידוש טיפול שורש 3', NULL, 25)
ON CONFLICT (name) DO NOTHING;
