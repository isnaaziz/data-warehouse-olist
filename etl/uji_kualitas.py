"""Uji hasil ETL. Angka pembanding dihitung ulang langsung dari CSV tanpa pandas,
sehingga kesalahan di etl.py tidak ikut terbawa.

Pemakaian: python etl/uji_kualitas.py path/ke/archive.zip
"""
import csv
import io
import sys
import zipfile
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

import psycopg

from koneksi import DATABASE_URL

sumber = Path(sys.argv[1])
arsip = zipfile.ZipFile(sumber) if sumber.is_file() else None


def baca(nama):
    f = arsip.open(nama) if arsip else open(sumber / nama, "rb")
    with io.TextIOWrapper(f, encoding="utf-8-sig", newline="") as t:
        yield from csv.DictReader(t)


pelanggan = {r["customer_id"]: r["customer_unique_id"] for r in baca("olist_customers_dataset.csv")}
orders = {r["order_id"]: r for r in baca("olist_orders_dataset.csv")}
telat_serah = 0
harga, ongkir, n_item = defaultdict(Decimal), defaultdict(Decimal), defaultdict(int)
for r in baca("olist_order_items_dataset.csv"):
    harga[r["order_id"]] += Decimal(r["price"])
    ongkir[r["order_id"]] += Decimal(r["freight_value"])
    n_item[r["order_id"]] += 1
    telat_serah += orders[r["order_id"]]["order_delivered_carrier_date"] > r["shipping_limit_date"]
bayar = sum(Decimal(r["payment_value"]) for r in baca("olist_order_payments_dataset.csv"))
ulasan = {}
for r in baca("olist_order_reviews_dataset.csv"):
    k = (r["review_answer_timestamp"], r["review_creation_date"], r["review_id"])
    if r["order_id"] not in ulasan or k > ulasan[r["order_id"]][0]:
        ulasan[r["order_id"]] = (k, int(r["review_score"]))

sah = [o for o, r in orders.items() if n_item[o] and r["order_status"] not in ("canceled", "unavailable")]
per_orang = defaultdict(int)
for o in sah:
    per_orang[pelanggan[orders[o]["customer_id"]]] += 1
tiba = [r for r in orders.values() if r["order_status"] == "delivered" and r["order_delivered_customer_date"]]
telat = sum(date.fromisoformat(r["order_delivered_customer_date"][:10])
            > date.fromisoformat(r["order_estimated_delivery_date"][:10]) for r in tiba)

# (nama uji, query, nilai yang diharapkan)
UJI = [
    ("Jumlah pesanan", "SELECT count(*) FROM dw.fakta_pesanan", len(orders)),
    ("Jumlah item", "SELECT count(*) FROM dw.fakta_penjualan", sum(n_item.values())),
    ("Total harga semua item", "SELECT sum(harga) FROM dw.fakta_penjualan", sum(harga.values())),
    ("Total ongkir semua item", "SELECT sum(ongkir) FROM dw.fakta_penjualan", sum(ongkir.values())),
    ("Total pembayaran", "SELECT sum(nilai_bayar) FROM dw.fakta_pembayaran", bayar),
    ("Pesanan sah", "SELECT count(*) FROM dw.fakta_pesanan WHERE pesanan_sah", len(sah)),
    ("Pendapatan sah", "SELECT sum(harga) FROM dw.fakta_penjualan WHERE pesanan_sah", sum(harga[o] for o in sah)),
    ("Pelanggan dengan pesanan sah", "SELECT count(*) FROM dw.dim_pelanggan WHERE frequency > 0", len(per_orang)),
    ("Pelanggan membeli ulang", "SELECT count(*) FROM dw.dim_pelanggan WHERE frequency > 1",
     sum(v > 1 for v in per_orang.values())),
    ("Pesanan terkirim bertanggal", "SELECT count(terlambat) FROM dw.fakta_pesanan", len(tiba)),
    ("Pesanan terlambat", "SELECT count(*) FROM dw.fakta_pesanan WHERE terlambat", telat),
    ("Pesanan dengan ulasan", "SELECT count(skor_ulasan) FROM dw.fakta_pesanan", len(ulasan)),
    ("Jumlah skor ulasan terbaru", "SELECT sum(skor_ulasan) FROM dw.fakta_pesanan", sum(v[1] for v in ulasan.values())),
    ("Item telat diserahkan ke kurir", "SELECT count(*) FROM dw.fakta_penjualan WHERE telat_serah", telat_serah),
    ("Total per pesanan = jumlah itemnya", """SELECT count(*) FROM dw.fakta_pesanan p LEFT JOIN
        (SELECT order_id, sum(harga) h, sum(ongkir) k, count(*) n FROM dw.fakta_penjualan GROUP BY 1) i USING (order_id)
        WHERE p.total_harga <> coalesce(h,0) OR p.total_ongkir <> coalesce(k,0) OR p.jumlah_item <> coalesce(n,0)""", 0),
    ("Join semua dimensi tidak menambah atau membuang baris", """SELECT count(*) FROM dw.fakta_penjualan
        JOIN dw.dim_waktu USING (waktu_key) JOIN dw.dim_pelanggan USING (pelanggan_key)
        JOIN dw.dim_produk USING (produk_key) JOIN dw.dim_seller USING (seller_key)
        JOIN dw.dim_lokasi l ON l.lokasi_key = fakta_penjualan.lokasi_key
        JOIN dw.dim_metode_pembayaran USING (metode_key)""", sum(n_item.values())),
    ("Tanggal kalender tanpa celah", "SELECT max(tanggal) - min(tanggal) + 1 - count(*) FROM dw.dim_waktu", 0),
    ("Kategori kosong", "SELECT count(*) FROM dw.dim_produk WHERE kategori IS NULL OR kategori = ''", 0),
    ("Kolom tanpa keterangan di kamus data", """SELECT count(*) FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid
        WHERE c.relnamespace = 'dw'::regnamespace AND c.relkind = 'r' AND a.attnum > 0
        AND col_description(c.oid, a.attnum) IS NULL""", 0),
]

gagal = 0
with psycopg.connect(DATABASE_URL) as k:
    for nama, q, harap in UJI:
        dapat = k.execute(q).fetchone()[0]
        lulus = dapat == harap
        gagal += not lulus
        print(f"{'LULUS' if lulus else 'GAGAL'}  {nama}: {dapat}" + ("" if lulus else f" (seharusnya {harap})"))
print(f"\n{len(UJI) - gagal} dari {len(UJI)} uji lulus")
sys.exit(bool(gagal))
