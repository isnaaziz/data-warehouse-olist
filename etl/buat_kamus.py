"""Membuat docs/kamus_data.md dari komentar tabel dan kolom di PostgreSQL."""
from pathlib import Path

import psycopg

from koneksi import DATABASE_URL

Q = """SELECT c.relname, obj_description(c.oid), a.attname, format_type(a.atttypid, a.atttypmod),
  a.attnotnull, col_description(c.oid, a.attnum),
  (SELECT string_agg(CASE x.contype WHEN 'p' THEN 'PK' ELSE 'FK ke ' || x.confrelid::regclass END, ', ' ORDER BY x.contype DESC)
   FROM pg_constraint x WHERE x.conrelid = c.oid AND x.contype IN ('p','f') AND a.attnum = ANY(x.conkey))
FROM pg_class c JOIN pg_attribute a ON a.attrelid = c.oid
WHERE c.relnamespace = 'dw'::regnamespace AND c.relkind = 'r' AND a.attnum > 0
ORDER BY c.relname LIKE 'dim%', c.relname = 'etl_log', c.relname, a.attnum"""
baris, tabel = ["# Kamus data", "", "Dibuat otomatis dari komentar di database, skema `dw`."], None
with psycopg.connect(DATABASE_URL) as k:
    for t, ket, kol, tipe, wajib, d, kunci in k.execute(Q):
        if t != tabel:
            baris += ["", f"## {t}", "", f"{ket}.", "", "| Kolom | Tipe | Kunci | Boleh kosong | Deskripsi |", "|---|---|---|---|---|"]
            tabel = t
        baris.append(f"| {kol} | {tipe} | {kunci or ''} | {'tidak' if wajib else 'ya'} | {d} |")
(Path(__file__).resolve().parent.parent / "docs/kamus_data.md").write_text("\n".join(baris) + "\n", encoding="utf-8")
