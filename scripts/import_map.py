"""Constants used only by the one-time Excel importer."""

# The 'USA Production' sheet's monthly pivot (rows 3-21) labels columns by
# month name only (no year). Real data currently only exists for
# January/February, both anchored to 2026 based on the Israel log's timeline
# (which runs Dec 2025 - Jul 2026). Extend this if more months get real data
# before the next import.
USA_TRIP_MONTH_TO_DATE = {
    "January": "2026-01-01",
    "February": "2026-02-01",
    "March": "2026-03-01",
    "April": "2026-04-01",
    "May": "2026-05-01",
    "June": "2026-06-01",
    "July": "2026-07-01",
    "August": "2025-08-01",
    "September": "2025-09-01",
    "October": "2025-10-01",
    "November": "2025-11-01",
    "December": "2025-12-01",
}

# 'Production totals (Israel)' Bank Deposit rows (34-36) use slightly
# different clinic labels (trailing spaces) than the clinics table -- matched
# via .strip() at import time, no explicit map needed beyond this comment.
