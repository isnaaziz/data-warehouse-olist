"""Menggambar docs/star_schema.png dari struktur tabel di PostgreSQL."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import psycopg
from matplotlib.patches import Rectangle

from koneksi import DATABASE_URL

POS = {"dim_waktu": (0, 15), "dim_pelanggan": (0, 7.6), "dim_seller": (0, .8), "fakta_penjualan": (5.6, 8.2),
       "dim_produk": (11.2, 15), "dim_lokasi": (11.2, 8.4), "dim_metode_pembayaran": (11.2, 2.2)}
LEBAR, TINGGI = 3.8, .42
with psycopg.connect(DATABASE_URL) as k:
    kolom = {t: [r[0] for r in k.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='dw' "
                                        "AND table_name=%s ORDER BY ordinal_position", (t,))] for t in POS}
fig, ax = plt.subplots(figsize=(15, 11))
for t, (x, y) in POS.items():
    kl, fakta = kolom[t], t.startswith("fakta")
    warna, h = ("#1f4e79" if fakta else "#5b7083"), TINGGI * len(kl)
    atas = y + h / 2
    ax.add_patch(Rectangle((x, atas - h), LEBAR, h, fc="white", ec=warna, lw=1.5, zorder=3))
    ax.add_patch(Rectangle((x, atas), LEBAR, .6, fc=warna, ec=warna, lw=1.5, zorder=3))
    ax.text(x + .12, atas + .3, t, color="white", weight="bold", va="center", fontsize=11, zorder=4)
    for n, c in enumerate(kl):
        kunci = c.endswith("_key")
        ax.text(x + .12, atas - TINGGI * (n + .5), c, va="center", fontsize=9.5, zorder=4,
                weight="bold" if kunci else "normal", color="#222")
    POS[t] = (x, y, atas)
fx, _, fa = POS["fakta_penjualan"]
for t, (x, y, atas) in POS.items():
    if t.startswith("fakta"):
        continue
    kunci = kolom[t][0]
    yf = fa - TINGGI * (kolom["fakta_penjualan"].index(kunci) + .5)
    yd = atas - TINGGI / 2
    kiri = x < fx
    a, b = (x + LEBAR, fx) if kiri else (x, fx + LEBAR)
    ax.plot([a, b], [yd, yf], color="#8a97a3", lw=1.3, zorder=1)
    ax.text(a + (.12 if kiri else -.12), yd + .2, "1", ha="left" if kiri else "right", fontsize=10, color="#444")
    ax.text(b + (-.12 if kiri else .12), yf + .12, "N", ha="right" if kiri else "left", fontsize=10, color="#444")
ax.text(0, 19.3, "Star schema penjualan Nusa Market: satu baris fakta per item pesanan", fontsize=15, weight="bold")
ax.text(5.6, .2, "Tabel fakta lain memakai dimensi yang sama:\n"
        "fakta_pesanan (per pesanan): waktu, pelanggan, lokasi, metode\n"
        "fakta_pembayaran (per pembayaran): waktu, pelanggan, lokasi, metode\n"
        "dim_seller juga merujuk ke dim_lokasi", fontsize=9, va="center", color="#444")
ax.set_xlim(-.3, 15.3); ax.set_ylim(-1.2, 19.9); ax.axis("off")
fig.savefig(Path(__file__).resolve().parent.parent / "docs/star_schema.png", dpi=150, bbox_inches="tight")
