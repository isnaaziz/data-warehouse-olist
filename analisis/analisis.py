"""Menghitung KPI dan menggambar 9 visualisasi dari data warehouse.

Pemakaian: python analisis/analisis.py
Hasil: analisis/kpi.csv, analisis/seller.csv, dan analisis/grafik/*.png
"""
import base64
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import psycopg
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter

DI_SINI = Path(__file__).resolve().parent
sys.path.insert(0, str(DI_SINI.parent / "etl"))
from koneksi import DATABASE_URL

BIRU, ORANYE, HIJAU, KUNING, ABU = "#257de0", "#f47230", "#00b894", "#f2a600", "#c9ced4"
TINTA, TINTA2 = "#191919", "#666666"
RAMP = LinearSegmentedColormap.from_list("biru", ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": TINTA, "axes.labelcolor": TINTA2,
    "xtick.color": TINTA2, "ytick.color": TINTA2, "axes.edgecolor": "#d9d9d9", "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#ececec", "grid.linewidth": 1,
    "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0})
BULAN = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()


def koma(x, d=0):
    return f"{x:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def bln(tb):
    return f"{BULAN[int(tb[5:]) - 1]} {tb[2:4]}"


def simpan(fig, nama, judul, sub):
    """Judul berisi pesan utama; sub berisi satuan dan cakupan data."""
    t = fig.get_figheight()
    fig.subplots_adjust(top=1 - 1.05 / t)
    fig.text(.012, 1 - .18 / t, judul, fontsize=13.5, weight="bold", va="top")
    fig.text(.012, 1 - .5 / t, sub, fontsize=9.5, color=TINTA2, va="top")
    fig.savefig(DI_SINI / "grafik" / f"{nama}.png", dpi=150, facecolor="white")
    plt.close(fig)


def batang(ax, label, nilai, warna=BIRU, fmt=lambda v: koma(v), tebal=.62):
    y = np.arange(len(label))[::-1]
    ax.barh(y, nilai, height=tebal, color=warna)
    ax.set_yticks(y, label, color=TINTA)
    ax.grid(False)
    ax.spines["bottom"].set_visible(False)
    ax.set_xticks([])
    m = max(nilai)
    for a, v in zip(y, nilai):
        ax.text(v + m * .012, a, fmt(v), va="center", fontsize=9)
    ax.set_xlim(0, m * 1.16)
    return y


with psycopg.connect(DATABASE_URL) as k:
    def q(s):
        c = k.execute(s)
        d = pd.DataFrame(c.fetchall(), columns=[x.name for x in c.description])
        for kol in d:
            if d[kol].map(lambda v: type(v).__name__ == "Decimal").any():
                d[kol] = d[kol].astype(float)
        return d

    bulanan = q("""SELECT tahun_bulan, count(*) pesanan, sum(total_harga) pendapatan, avg(terlambat::int) telat,
        avg(skor_ulasan) skor FROM dw.fakta_pesanan JOIN dw.dim_waktu USING (waktu_key)
        WHERE pesanan_sah AND bulan_lengkap GROUP BY tahun_bulan ORDER BY tahun_bulan""")
    kpi = q("""SELECT tahun, sum(total_harga) pendapatan, count(*) pesanan, avg(total_harga) aov,
        1 - avg(terlambat::int) tepat_waktu, avg(selisih_estimasi_hari) FILTER (WHERE terlambat) hari_terlambat,
        avg(skor_ulasan) skor_ulasan, count(DISTINCT pelanggan_key) pelanggan_aktif
        FROM dw.fakta_pesanan JOIN dw.dim_waktu USING (waktu_key)
        WHERE pesanan_sah AND bulan_lengkap AND bulan <= 8 GROUP BY tahun ORDER BY tahun""")
    # Repeat rate per periode: pelanggan yang pada periode itu membeli dan sebelumnya sudah pernah membeli
    ulang = q("""WITH p AS (SELECT pelanggan_key, tahun, bulan, bulan_lengkap,
          row_number() OVER (PARTITION BY pelanggan_key ORDER BY waktu_beli, order_id) ke
          FROM dw.fakta_pesanan JOIN dw.dim_waktu USING (waktu_key) WHERE pesanan_sah)
        SELECT tahun, count(DISTINCT pelanggan_key) FILTER (WHERE ke > 1)::float / count(DISTINCT pelanggan_key) pelanggan_kembali
        FROM p WHERE bulan_lengkap AND bulan <= 8 GROUP BY tahun ORDER BY tahun""")
    total = q("""SELECT count(*) FILTER (WHERE frequency > 1) ulang, count(*) FILTER (WHERE frequency > 0) semua
        FROM dw.dim_pelanggan""").iloc[0]
    kategori = q("""SELECT kategori, sum(harga) pendapatan,
        sum(harga) FILTER (WHERE tahun_bulan BETWEEN '2018-03' AND '2018-05') lalu,
        sum(harga) FILTER (WHERE tahun_bulan BETWEEN '2018-06' AND '2018-08') kini,
        sum(ongkir) / sum(harga) beban_ongkir
        FROM dw.fakta_penjualan JOIN dw.dim_produk USING (produk_key) JOIN dw.dim_waktu USING (waktu_key)
        WHERE pesanan_sah GROUP BY kategori ORDER BY pendapatan DESC""")
    wilayah = q("""SELECT nama_negara_bagian || ' (' || negara_bagian || ')' nama, sum(total_harga) pendapatan
        FROM dw.fakta_pesanan JOIN dw.dim_lokasi USING (lokasi_key) WHERE pesanan_sah
        GROUP BY 1 ORDER BY 2 DESC""")
    titik = q("""SELECT kode_pos, avg(lintang) lintang, avg(bujur) bujur, sum(total_harga) pendapatan
        FROM dw.fakta_pesanan JOIN dw.dim_lokasi USING (lokasi_key)
        WHERE pesanan_sah AND lintang IS NOT NULL GROUP BY 1 ORDER BY 4""")
    rfm = q("""SELECT segmen_rfm segmen, count(*) pelanggan, sum(monetary) pendapatan FROM dw.dim_pelanggan
        WHERE frequency > 0 GROUP BY 1 ORDER BY 3 DESC""")
    kohort = q("""SELECT kohort, (left(w.tahun_bulan,4)::int - left(kohort,4)::int) * 12
          + right(w.tahun_bulan,2)::int - right(kohort,2)::int bulan_ke, count(DISTINCT pelanggan_key) n
        FROM dw.fakta_pesanan f JOIN dw.dim_pelanggan USING (pelanggan_key) JOIN dw.dim_waktu w USING (waktu_key)
        WHERE pesanan_sah AND bulan_lengkap AND kohort BETWEEN '2017-01' AND '2018-07' GROUP BY 1, 2""")
    ulasan = q("""SELECT CASE WHEN selisih_estimasi_hari <= 0 THEN 'Tepat waktu' WHEN selisih_estimasi_hari <= 3 THEN 'Telat 1-3 hari'
          WHEN selisih_estimasi_hari <= 7 THEN 'Telat 4-7 hari' WHEN selisih_estimasi_hari <= 14 THEN 'Telat 8-14 hari'
          ELSE 'Telat 15+ hari' END kelompok, count(skor_ulasan) n, avg(skor_ulasan) skor,
          avg((skor_ulasan <= 2)::int) buruk
        FROM dw.fakta_pesanan WHERE pesanan_sah AND terlambat IS NOT NULL GROUP BY 1 ORDER BY min(selisih_estimasi_hari)""")
    seller = q("""WITH o AS (SELECT seller_key, f.order_id, sum(harga) r, bool_or(telat_serah) serah,
          bool_or(terlambat) telat, max(skor_ulasan) skor
          FROM dw.fakta_penjualan f JOIN dw.fakta_pesanan p USING (order_id) WHERE p.pesanan_sah GROUP BY 1, 2)
        SELECT seller_id, negara_bagian, count(*) pesanan, sum(r) pendapatan, avg(skor) skor,
          avg(serah::int) telat_serah, avg(telat::int) telat_tiba
        FROM o JOIN dw.dim_seller USING (seller_key) GROUP BY 1, 2 ORDER BY pendapatan DESC""")
    metode = q("""SELECT metode, sum(nilai_bayar) nilai FROM dw.fakta_pembayaran JOIN dw.dim_metode_pembayaran USING (metode_key)
        WHERE pesanan_sah GROUP BY 1 ORDER BY 2 DESC""")
    cicilan = q("""SELECT kelompok_cicilan, count(*) n, avg(total_harga) aov FROM dw.fakta_pesanan
        JOIN dw.dim_metode_pembayaran USING (metode_key) WHERE pesanan_sah AND metode = 'Kartu kredit'
        GROUP BY 1 ORDER BY min(jumlah_cicilan)""")
    target = q("""WITH r AS (SELECT kategori, sum(harga) realisasi FROM dw.fakta_penjualan
          JOIN dw.dim_produk USING (produk_key) JOIN dw.dim_waktu USING (waktu_key)
          WHERE pesanan_sah AND tahun = 2018 AND bulan <= 8 GROUP BY 1),
        t AS (SELECT kategori, sum(target) target FROM dw.fakta_target GROUP BY 1)
        SELECT kategori, coalesce(realisasi, 0) realisasi, target FROM t LEFT JOIN r USING (kategori) ORDER BY target DESC""")

# ---------- KPI ----------
kpi = kpi.merge(ulang, on="tahun").set_index("tahun")
ringkas = kpi.T.assign(perubahan=lambda d: d[2018] / d[2017] - 1)
ringkas.to_csv(DI_SINI / "kpi.csv", index_label="kpi")
bulanan["mom"] = bulanan.pendapatan.pct_change()
bulanan["yoy"] = bulanan.pendapatan.pct_change(12)
bulanan.to_csv(DI_SINI / "kpi_bulanan.csv", index=False)

# ---------- 1. Tren ----------
fig, sumbu = plt.subplots(2, 1, figsize=(10, 6.2), sharex=True)
x = np.arange(len(bulanan))
for ax, kol, bagi, warna, nama in [(sumbu[0], "pendapatan", 1e3, BIRU, "Pendapatan (ribu BRL)"),
                                  (sumbu[1], "pesanan", 1, ORANYE, "Jumlah pesanan")]:
    y = bulanan[kol] / bagi
    ax.plot(x, y, color=warna, lw=2, solid_capstyle="round")
    p = int(y.argmax())
    for i in (p, len(x) - 1):
        ax.plot(i, y[i], "o", ms=8, color=warna, mec="white", mew=2)
        ax.annotate(koma(y[i]), (i, y[i]), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=9)
    ax.set_ylim(0, y.max() * 1.2)
    ax.set_title(nama, loc="left", fontsize=10, color=TINTA2)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: koma(v)))
    ax.grid(axis="x", visible=False)
sumbu[1].set_xticks(x[::2], [bln(t) for t in bulanan.tahun_bulan[::2]])
fig.subplots_adjust(left=.08, right=.97, bottom=.07, hspace=.28)
simpan(fig, "1_tren_bulanan", "Penjualan melonjak pada November 2017, lalu berhenti tumbuh pada 2018",
       "Pesanan sah per bulan, Januari 2017 sampai Agustus 2018")

# ---------- 2. Kategori ----------
top = kategori.head(10)
bagian = top.pendapatan.sum() / kategori.pendapatan.sum()
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 5.4), width_ratios=[1.5, 1])
batang(a, top.kategori, top.pendapatan / 1e3)
a.set_title("Pendapatan (ribu BRL)", loc="left", fontsize=10, color=TINTA2)
ubah = (top.kini / top.lalu - 1) * 100
y = np.arange(10)[::-1]
b.barh(y, ubah, height=.62, color=[BIRU if v >= 0 else ORANYE for v in ubah])
b.axvline(0, color="#999", lw=1)
for i, v in zip(y, ubah):
    b.text(v + (1.5 if v >= 0 else -1.5), i, f"{'+' if v > 0 else ''}{koma(v)}%", va="center", ha="left" if v >= 0 else "right", fontsize=9)
b.set(yticks=[], xticks=[], xlim=(-62, 42), ylim=a.get_ylim())
b.grid(False)
for s in b.spines.values():
    s.set_visible(False)
b.set_title("Perubahan Jun-Agu 2018 terhadap Mar-Mei 2018", loc="left", fontsize=10, color=TINTA2)
fig.subplots_adjust(left=.17, right=.98, bottom=.03, wspace=.08)
simpan(fig, "2_kategori", f"Sepuluh kategori menyumbang {koma(bagian * 100)}% pendapatan, tetapi tujuh di antaranya sedang menurun",
       f"Pendapatan pesanan sah seluruh periode. {len(kategori) - 10} kategori lain menyumbang {koma(100 - bagian * 100)}% sisanya")
assert (ubah < -1).sum() == 7, ubah

# ---------- 3. Wilayah ----------
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 5.6), width_ratios=[1.15, 1])
pct = wilayah.pendapatan / wilayah.pendapatan.sum() * 100
batang(a, [*wilayah.nama[:10], f"{len(wilayah) - 10} negara bagian lain"], [*pct[:10], pct[10:].sum()],
       [BIRU] * 10 + [ABU], lambda v: koma(v, 1) + "%")
a.set_title("Bagian dari pendapatan", loc="left", fontsize=10, color=TINTA2)
b.scatter(titik.bujur, titik.lintang, s=np.sqrt(titik.pendapatan) * .12, color=BIRU, alpha=.35, lw=0)
b.set_aspect("equal")
b.axis("off")
b.set_title("Pendapatan menurut kode pos pelanggan", loc="left", fontsize=10, color=TINTA2)
fig.subplots_adjust(left=.21, right=.99, bottom=.03, wspace=.04)
simpan(fig, "3_wilayah", f"Tiga negara bagian di tenggara Brasil menyumbang {koma(pct[:3].sum())}% pendapatan",
       "Pendapatan pesanan sah menurut lokasi pelanggan, seluruh periode")

# ---------- 4. RFM ----------
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.4))
batang(a, rfm.segmen, rfm.pelanggan / rfm.pelanggan.sum() * 100, ABU, lambda v: koma(v, 1) + "%")
batang(b, [""] * len(rfm), rfm.pendapatan / rfm.pendapatan.sum() * 100, BIRU, lambda v: koma(v, 1) + "%")
a.set_title("Bagian dari jumlah pelanggan", loc="left", fontsize=10, color=TINTA2)
b.set_title("Bagian dari pendapatan", loc="left", fontsize=10, color=TINTA2)
for ax in (a, b):
    ax.set_xlim(0, 56)
fig.subplots_adjust(left=.23, right=.99, bottom=.03, wspace=.06)
s = rfm.set_index("segmen")
tinggi = s.loc[["Bernilai tinggi, tidak aktif", "Baru bernilai tinggi"]].sum()
simpan(fig, "4_rfm", f"Pembeli sekali bernilai tinggi hanya {koma(tinggi.pelanggan / s.pelanggan.sum() * 100)}% pelanggan, "
       f"tetapi menyumbang {koma(tinggi.pendapatan / s.pendapatan.sum() * 100)}% pendapatan",
       "Segmen RFM. Aktif = membeli dalam 180 hari terakhir. Bernilai tinggi = 20% teratas total belanja")

# ---------- 5. Kohort ----------
m = kohort.pivot(index="kohort", columns="bulan_ke", values="n").fillna(0)
ukuran = m[0]
r = m.div(ukuran, axis=0)[list(range(1, 13))] * 100
akhir = 2018 * 12 + 8
for koh in r.index:
    sisa = akhir - (int(koh[:4]) * 12 + int(koh[5:]))
    r.loc[koh, [c for c in r.columns if c > sisa]] = np.nan
maks_kohort = np.nanmax(r.values)
bulan1 = m[1].sum() / ukuran.sum() * 100
fig, ax = plt.subplots(figsize=(11, 7.2))
im = ax.pcolormesh(np.ma.masked_invalid(r.values), cmap=RAMP, vmin=0, edgecolor="white", lw=2)
ax.invert_yaxis()
for i in range(r.shape[0]):
    for j in range(r.shape[1]):
        v = r.iat[i, j]
        if not np.isnan(v):
            ax.text(j + .5, i + .5, koma(v, 1), ha="center", va="center", fontsize=8.5, color="white" if v > maks_kohort * .5 else TINTA)
ax.set_yticks(np.arange(len(r)) + .5, [f"{bln(c)}  (n={koma(n)})" for c, n in ukuran.items()], color=TINTA)
ax.set_xticks(np.arange(12) + .5, range(1, 13))
ax.set_xlabel("Bulan ke- setelah pembelian pertama")
ax.grid(False)
for sp in ax.spines.values():
    sp.set_visible(False)
fig.subplots_adjust(left=.15, right=.98, bottom=.08)
simpan(fig, "5_kohort", f"Di setiap kohort, paling banyak {koma(maks_kohort, 1)}% pelanggan kembali membeli pada satu bulan tertentu",
       "Persentase pelanggan yang membeli lagi, menurut bulan pembelian pertama. Kotak kosong = belum terjadi")

# ---------- 6. Keterlambatan dan ulasan ----------
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4))
w = [BIRU] + [ORANYE] * 4
batang(a, [f"{g}  (n={koma(n)})" for g, n in zip(ulasan.kelompok, ulasan.n)], ulasan.skor, w, lambda v: koma(v, 2))
batang(b, [""] * 5, ulasan.buruk * 100, w, lambda v: koma(v) + "%")
a.set_xlim(0, 5.4)
a.set_title("Rata-rata skor ulasan (1 sampai 5)", loc="left", fontsize=10, color=TINTA2)
b.set_title("Pesanan yang diberi skor 1 atau 2", loc="left", fontsize=10, color=TINTA2)
fig.subplots_adjust(left=.22, right=.98, bottom=.03, wspace=.06)
simpan(fig, "6_keterlambatan_ulasan", "Pesanan yang telat lebih dari tiga hari diberi skor sekitar 2 atau kurang, "
       f"bukan {koma(ulasan.skor[0], 1)}",
       "Pesanan terkirim, dikelompokkan menurut selisih tanggal tiba dari tanggal estimasi")

# ---------- 7. Seller ----------
layak = seller[seller.pesanan >= 30].copy()
rendah, lambat = layak.skor < 3.8, layak.telat_serah >= .10
layak["status"] = np.select([rendah & lambat, rendah | lambat, layak.skor >= 4.2], ["Evaluasi", "Perlu dibina", "Baik"], "Cukup")
layak.to_csv(DI_SINI / "seller.csv", index=False)
jml = layak.status.value_counts()
WARNA_ST = {"Baik": "#0aac23", "Cukup": "#8c959e", "Perlu dibina": "#fbb315", "Evaluasi": "#dc3c3d"}
TANDA = {"Baik": "o", "Cukup": "s", "Perlu dibina": "^", "Evaluasi": "X"}
t10 = layak.head(10)
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 5.2), width_ratios=[1.25, 1])
y = batang(a, [f"{i[:8]} ({n})" for i, n in zip(t10.seller_id, t10.negara_bagian)], t10.pendapatan / 1e3)
a.set_title("Pendapatan 10 seller teratas (ribu BRL)", loc="left", fontsize=10, color=TINTA2)
b.axis("off")
b.set(xlim=(0, 1), ylim=a.get_ylim())
for px, teks in [(.12, "Skor ulasan"), (.42, "Telat serah"), (.62, "Status")]:
    b.text(px, 9.75, teks, fontsize=9.5, color=TINTA2, ha="left" if teks == "Status" else "center")
for yy, d in zip(y, t10.itertuples()):
    b.text(.12, yy, koma(d.skor, 2), ha="center", va="center")
    b.text(.42, yy, koma(d.telat_serah * 100, 1) + "%", ha="center", va="center")
    b.plot(.65, yy, TANDA[d.status], ms=9, color=WARNA_ST[d.status])
    b.text(.70, yy, d.status, va="center")
fig.subplots_adjust(left=.13, right=.99, bottom=.03, wspace=.05)
simpan(fig, "7_seller", f"Dari {koma(len(layak))} seller dengan minimal 30 pesanan, {jml['Evaluasi']} perlu dievaluasi dan {jml['Perlu dibina']} perlu dibina",
       "Evaluasi = skor < 3,8 dan telat serah ≥ 10%. Perlu dibina = salah satunya. Baik = skor ≥ 4,2 tanpa masalah telat serah")

# ---------- 8. Pembayaran ----------
bag = metode.nilai / metode.nilai.sum() * 100
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.4))
a.pie(bag, colors=[BIRU, ORANYE, HIJAU, KUNING][:len(bag)], startangle=90, counterclock=False, radius=1,
      wedgeprops={"width": .36, "edgecolor": "white", "linewidth": 2})
a.legend([f"{n}  {koma(v, 1)}%" for n, v in zip(metode.metode, bag)], loc="center left", bbox_to_anchor=(.98, .5), frameon=False, labelcolor=TINTA)
a.set_title("Bagian dari nilai pembayaran", loc="left", fontsize=10, color=TINTA2)
batang(b, [f"{g}  (n={koma(n)})" for g, n in zip(cicilan.kelompok_cicilan, cicilan.n)], cicilan.aov)
b.set_title("AOV kartu kredit menurut jumlah cicilan (BRL)", loc="left", fontsize=10, color=TINTA2)
fig.subplots_adjust(left=.0, right=.98, bottom=.04, wspace=.75)
simpan(fig, "8_pembayaran", f"Kartu kredit mendominasi {koma(bag[0], 1)}% pembayaran, dan cicilan panjang dipakai untuk pesanan besar",
       "Pesanan sah seluruh periode. Nilai pembayaran termasuk ongkos kirim, sedangkan AOV tidak")

# ---------- 9. Target ----------
ts = target.head(10)
capai = ts.realisasi / ts.target * 100
total_capai = target.realisasi.sum() / target.target.sum() * 100
fig, ax = plt.subplots(figsize=(10, 5.6))
y = np.arange(len(ts))[::-1]
ax.barh(y, ts.realisasi / 1e3, height=.5, color=[BIRU if c >= 100 else ORANYE for c in capai])
ax.vlines(ts.target / 1e3, y - .36, y + .36, color=TINTA, lw=2.5)
batas = max(ts.realisasi.max(), ts.target.max()) / 1e3
for yy, c in zip(y, capai):
    ax.text(batas * 1.04, yy, koma(c) + "%", va="center")
ax.text(batas * 1.04, len(ts) - .35, "Tercapai", color=TINTA2, fontsize=9.5)
ax.set_yticks(y, ts.kategori, color=TINTA)
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: koma(v)))
ax.set_xlabel("Ribu BRL. Garis tegak = target, biru = tercapai, oranye = di bawah target")
ax.grid(axis="y", visible=False)
ax.set_xlim(0, batas * 1.14)
fig.subplots_adjust(left=.19, right=.98, bottom=.11)
simpan(fig, "9_target", f"Total penjualan mencapai {koma(total_capai)}% target simulasi, tetapi {(capai < 100).sum()} dari 10 kategori besar tertinggal",
       "Januari-Agustus 2018. Target simulasi = rata-rata bulanan Juli-Desember 2017 ditambah 25%")

# ---------- Dashboard HTML (satu file, gambar disematkan, bisa dibuka tanpa internet) ----------
KARTU = [("pendapatan", "Pendapatan (BRL)", 0, False), ("pesanan", "Pesanan", 0, False), ("aov", "AOV (BRL)", 2, False),
         ("pelanggan_aktif", "Pelanggan aktif", 0, False), ("pelanggan_kembali", "Pelanggan yang pernah membeli sebelumnya", 1, True),
         ("tepat_waktu", "Tiba tepat waktu", 1, True), ("hari_terlambat", "Rata-rata keterlambatan (hari)", 1, False),
         ("skor_ulasan", "Skor ulasan", 2, False)]
kartu = ""
for kol, nama, d, persen in KARTU:
    a, b = ringkas.loc[kol, 2017], ringkas.loc[kol, 2018]
    nilai = (lambda v: koma(v * 100, d) + "%") if persen else (lambda v: koma(v, d))
    ubah = f"{'+' if b >= a else ''}{koma((b - a) * 100, 1)} poin" if persen else f"{'+' if b >= a else ''}{koma((b / a - 1) * 100, 1)}%"
    kartu += f'<div class="k"><p>{nama}</p><b>{nilai(b)}</b><small>2017: {nilai(a)} · {ubah}</small></div>'
gambar = "".join(f'<img src="data:image/png;base64,{base64.b64encode(f.read_bytes()).decode()}" alt="{f.stem}">'
                 for f in sorted((DI_SINI / "grafik").glob("*.png")))
(DI_SINI / "dashboard.html").write_text(f"""<!doctype html><html lang="id"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Dashboard Nusa Market</title>
<style>body{{font-family:system-ui,sans-serif;margin:0;padding:24px;background:#f6f7f9;color:#191919}}
main{{max-width:1180px;margin:auto}}h1{{margin:0 0 4px}}.sub{{color:#666;margin:0 0 20px}}
.kpi{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-bottom:24px}}
.k{{background:#fff;border-radius:10px;padding:14px 16px}}.k p{{margin:0;color:#666;font-size:13px}}
.k b{{display:block;font-size:26px;margin:6px 0}}.k small{{color:#666}}
img{{width:100%;background:#fff;border-radius:10px;margin-bottom:16px}}</style>
<main><h1>Dashboard Nusa Market</h1><p class="sub">KPI Januari-Agustus 2018 dibanding periode yang sama 2017. Sumber: Olist.</p>
<div class="kpi">{kartu}</div>{gambar}</main></html>""", encoding="utf-8")

pd.set_option("display.width", 200, "display.max_columns", 20)
print(kpi.T, "\n", bulanan[["tahun_bulan", "mom", "yoy"]].round(3).T.to_string(), "\n", kategori.head(10), "\nulang", total.to_dict(),
      total.ulang / total.semua, "\nretensi bulan1", bulan1, "\n", jml, layak.groupby("status").pendapatan.sum() / seller.pendapatan.sum(),
      "\ntop10 seller", seller.pendapatan.head(10).sum() / seller.pendapatan.sum(), "\n", ts.assign(c=capai), total_capai)
