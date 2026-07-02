import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "db", "dental_production.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "db", "schema.sql")
SOURCE_XLSX_PATH = os.path.join(BASE_DIR, "Dental Production (1).xlsx")
