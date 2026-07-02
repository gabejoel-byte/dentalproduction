import os

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.join(BASE_DIR, "db", "schema.sql")
SOURCE_XLSX_PATH = os.path.join(BASE_DIR, "Dental Production (1).xlsx")
DATABASE_URL = os.environ["DATABASE_URL"]
