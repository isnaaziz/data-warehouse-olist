"""Koneksi PostgreSQL, diatur lewat variabel lingkungan seperti proyek try-out:
DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_DATABASE, dan opsional DB_SSLMODE.
Bila DB_HOST kosong, dipakai DATABASE_URL (cara lama), lalu nilai bawaan lokal."""
import os

from psycopg.conninfo import make_conninfo

if os.environ.get("DB_HOST"):
    DATABASE_URL = make_conninfo(
        host=os.environ["DB_HOST"],
        port=os.environ.get("DB_PORT", "5432"),
        user=os.environ["DB_USER"],
        password=os.environ.get("DB_PASSWORD", ""),
        dbname=os.environ["DB_DATABASE"],
        sslmode=os.environ.get("DB_SSLMODE", "disable"),
    )
else:
    DATABASE_URL = os.environ.get(
        "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/olist_dw"
    )
