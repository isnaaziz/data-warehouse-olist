"""Membuat data/target_penjualan.csv: target penjualan SIMULASI Januari-Agustus 2018.

Aturan: target bulanan kategori = rata-rata pendapatan bulanan Juli-Desember 2017 x (1 + KENAIKAN).
Hanya data 2017 yang dipakai, supaya target tidak disusun dari hasil yang mau dinilai.
Ubah KENAIKAN atau isi CSV secara manual, lalu jalankan ulang etl.py.
"""
import csv
from pathlib import Path

import psycopg

from koneksi import DATABASE_URL

KENAIKAN = 0.25
Q = """SELECT kategori, sum(harga) / 6 FROM dw.fakta_penjualan JOIN dw.dim_produk USING (produk_key)
JOIN dw.dim_waktu USING (waktu_key) WHERE pesanan_sah AND tahun = 2017 AND bulan >= 7 GROUP BY 1 ORDER BY 1"""
with psycopg.connect(DATABASE_URL) as k:
    dasar = k.execute(Q).fetchall()
with open(Path(__file__).resolve().parent.parent / "data/target_penjualan.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["tahun_bulan", "kategori", "target"])
    for b in range(1, 9):
        w.writerows([f"2018-{b:02d}", kat, round(float(r) * (1 + KENAIKAN), 2)] for kat, r in dasar)
