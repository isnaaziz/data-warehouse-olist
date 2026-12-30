"""Dashboard interaktif Nusa Market.

Jalankan dari folder proyek:  streamlit run dashboard/app.py
Data dibaca dari skema dw yang diisi etl/etl.py. Setelah ETL dijalankan ulang, klik "Muat ulang data".
"""
import sys
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import psycopg
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "etl"))
from koneksi import DATABASE_URL

BIRU, ORANYE, HIJAU, KUNING, ABU = "#257de0", "#f47230", "#00b894", "#f2a600", "#c9ced4"
WARNA_STATUS = {"Baik": "#0aac23", "Cukup": "#8c959e", "Perlu dibina": "#fbb315", "Evaluasi": "#dc3c3d"}
IKON_STATUS = {"Baik": "🟢", "Cukup": "⚪", "Perlu dibina": "🟡", "Evaluasi": "🔴"}
BULAN = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()

# Aturan penilaian seller, sama dengan analisis/analisis.py
MIN_PESANAN_SELLER, SKOR_RENDAH, SKOR_BAIK, BATAS_TELAT_SERAH = 30, 3.8, 4.2, 0.10


# ---------- Format angka gaya Indonesia ----------
def angka(x, desimal=0):
    if pd.isna(x):
        return "–"
    return f"{x:,.{desimal}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def persen(x, desimal=1):
    return "–" if pd.isna(x) else angka(x * 100, desimal) + "%"


def nama_bulan(tahun_bulan):
    return f"{BULAN[int(tahun_bulan[5:]) - 1]} {tahun_bulan[:4]}"


def indeks_bulan(tahun_bulan: pd.Series) -> pd.Series:
    """'2018-03' -> nomor bulan berurutan, supaya selisih bulan mudah dihitung."""
    return tahun_bulan.str[:4].astype(int) * 12 + tahun_bulan.str[5:7].astype(int)


# ---------- Membaca data warehouse ----------
def query(sql: str) -> pd.DataFrame:
    with psycopg.connect(DATABASE_URL) as koneksi:
        hasil = koneksi.execute(sql)
        return pd.DataFrame(hasil.fetchall(), columns=[kolom.name for kolom in hasil.description])


@st.cache_data(show_spinner="Membaca data warehouse...")
def muat_data() -> dict:
    """Semua data dibaca sekali lalu disimpan di cache. Hanya pesanan sah (tidak batal)."""
    pesanan = query("""
        SELECT p.order_id, w.tahun_bulan, w.bulan_lengkap,
               l.negara_bagian, l.nama_negara_bagian, l.kota, l.lintang, l.bujur,
               p.pelanggan_key, c.kohort, p.total_harga::float AS pendapatan,
               p.terlambat, p.selisih_estimasi_hari, p.skor_ulasan::float AS skor,
               m.metode, m.kelompok_cicilan, m.jumlah_cicilan,
               row_number() OVER (PARTITION BY p.pelanggan_key ORDER BY p.waktu_beli, p.order_id) AS pesanan_ke
        FROM dw.fakta_pesanan p
        JOIN dw.dim_waktu w USING (waktu_key)
        JOIN dw.dim_lokasi l USING (lokasi_key)
        JOIN dw.dim_pelanggan c USING (pelanggan_key)
        JOIN dw.dim_metode_pembayaran m USING (metode_key)
        WHERE p.pesanan_sah""")
    pesanan["terlambat"] = pesanan.terlambat.astype("boolean")

    item = query("""
        SELECT f.order_id, pr.kategori, s.seller_id, s.negara_bagian AS negara_bagian_seller,
               f.harga::float AS harga, f.ongkir::float AS ongkir, f.telat_serah
        FROM dw.fakta_penjualan f
        JOIN dw.dim_produk pr USING (produk_key)
        JOIN dw.dim_seller s USING (seller_key)
        WHERE f.pesanan_sah""")
    item["telat_serah"] = item.telat_serah.astype("boolean")
    item = item.merge(pesanan[["order_id", "tahun_bulan", "negara_bagian"]], on="order_id")

    return {
        "pesanan": pesanan,
        "item": item,
        "pembayaran": query("""
            SELECT b.order_id, m.metode, b.nilai_bayar::float AS nilai
            FROM dw.fakta_pembayaran b JOIN dw.dim_metode_pembayaran m USING (metode_key)
            WHERE b.pesanan_sah"""),
        "pelanggan": query("""
            SELECT negara_bagian, segmen_rfm AS segmen, frequency, monetary::float AS monetary
            FROM dw.dim_pelanggan WHERE frequency > 0"""),
        "target": query("SELECT tahun_bulan, kategori, target::float AS target FROM dw.fakta_target"),
        "terakhir_etl": query("SELECT max(dijalankan) AS waktu FROM dw.etl_log").waktu[0],
    }


# ---------- Filter ----------
@dataclass(frozen=True)
class Filter:
    awal: str
    akhir: str
    negara_bagian: tuple
    kategori: tuple

    def tahun_lalu(self) -> "Filter":
        mundur = lambda t: f"{int(t[:4]) - 1}{t[4:]}"
        return replace(self, awal=mundur(self.awal), akhir=mundur(self.akhir))

    @property
    def label_periode(self):
        return f"{nama_bulan(self.awal)} – {nama_bulan(self.akhir)}"


def saring(data: dict, f: Filter, pakai_periode=True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Kembalikan (pesanan, item) sesuai filter. Filter kategori menyisakan pesanan yang memuat kategori itu."""
    pesanan, item = data["pesanan"], data["item"]
    if pakai_periode:
        pesanan = pesanan[pesanan.tahun_bulan.between(f.awal, f.akhir)]
        item = item[item.tahun_bulan.between(f.awal, f.akhir)]
    if f.negara_bagian:
        pesanan = pesanan[pesanan.negara_bagian.isin(f.negara_bagian)]
        item = item[item.negara_bagian.isin(f.negara_bagian)]
    if f.kategori:
        item = item[item.kategori.isin(f.kategori)]
        pesanan = pesanan[pesanan.order_id.isin(item.order_id)]
    return pesanan, item


def sidebar(data: dict) -> Filter:
    pesanan = data["pesanan"]
    bulan = sorted(pesanan.loc[pesanan.bulan_lengkap, "tahun_bulan"].unique())
    negara = pesanan.drop_duplicates("negara_bagian").set_index("negara_bagian").nama_negara_bagian.sort_index()
    kategori = data["item"].groupby("kategori").harga.sum().sort_values(ascending=False).index

    st.sidebar.header("Filter")
    awal, akhir = st.sidebar.select_slider("Periode", bulan, value=("2018-01", bulan[-1]), format_func=nama_bulan)
    pilih_negara = st.sidebar.multiselect("Wilayah (negara bagian pelanggan)", negara.index,
                                          format_func=lambda k: f"{k} – {negara[k]}", placeholder="Semua wilayah")
    pilih_kategori = st.sidebar.multiselect("Kategori produk", kategori, placeholder="Semua kategori")
    st.sidebar.caption("Kosongkan filter untuk melihat semua. Hanya bulan dengan data lengkap yang bisa dipilih.")

    st.sidebar.divider()
    st.sidebar.markdown(f"**Data terakhir diperbarui**  \n{data['terakhir_etl']:%d %b %Y, %H:%M}")
    st.sidebar.caption("Penyegaran manual: jalankan `python etl/etl.py archive.zip`, lalu klik tombol di bawah.")
    if st.sidebar.button("Muat ulang data"):
        st.cache_data.clear()
        st.rerun()
    return Filter(awal, akhir, tuple(pilih_negara), tuple(pilih_kategori))


# ---------- Perhitungan ----------
def hitung_kpi(pesanan: pd.DataFrame, item: pd.DataFrame) -> dict:
    pendapatan = item.harga.sum()
    pelanggan = pesanan.pelanggan_key.nunique()
    return {
        "pendapatan": pendapatan,
        "pesanan": len(pesanan),
        "aov": pendapatan / len(pesanan) if len(pesanan) else np.nan,
        "pelanggan_aktif": pelanggan,
        # Pelanggan pada periode ini yang sebelumnya sudah pernah membeli
        "repeat_rate": pesanan.loc[pesanan.pesanan_ke > 1, "pelanggan_key"].nunique() / pelanggan if pelanggan else np.nan,
        "tepat_waktu": 1 - pesanan.terlambat.mean(),
        "hari_terlambat": pesanan.loc[pesanan.terlambat.fillna(False), "selisih_estimasi_hari"].mean(),
        "skor": pesanan.skor.mean(),
    }


def per_bulan(pesanan: pd.DataFrame, item: pd.DataFrame) -> pd.DataFrame:
    hasil = (item.groupby("tahun_bulan").harga.sum().rename("pendapatan").to_frame()
             .join(pesanan.groupby("tahun_bulan").size().rename("pesanan"))
             .join(pesanan.groupby("tahun_bulan").terlambat.mean().rename("terlambat")))
    hasil["mom"] = hasil.pendapatan.pct_change()
    hasil["yoy"] = hasil.pendapatan.pct_change(12)
    return hasil.reset_index()


def kelompok_keterlambatan(hari: pd.Series) -> pd.Series:
    return pd.cut(hari, [-np.inf, 0, 3, 7, 14, np.inf],
                  labels=["Tepat waktu", "Telat 1-3 hari", "Telat 4-7 hari", "Telat 8-14 hari", "Telat 15+ hari"])


def nilai_seller(pesanan: pd.DataFrame, item: pd.DataFrame) -> pd.DataFrame:
    """Satu baris per seller dengan status Baik, Cukup, Perlu dibina, atau Evaluasi."""
    per_pesanan = (item.merge(pesanan[["order_id", "terlambat", "skor"]], on="order_id")
                   .astype({"telat_serah": "Float64", "terlambat": "Float64"})
                   .groupby(["seller_id", "negara_bagian_seller", "order_id"])
                   .agg(pendapatan=("harga", "sum"), telat_serah=("telat_serah", "max"),
                        telat_tiba=("terlambat", "max"), skor=("skor", "max")))
    seller = (per_pesanan.groupby(["seller_id", "negara_bagian_seller"])
              .agg(pesanan=("pendapatan", "size"), pendapatan=("pendapatan", "sum"), skor=("skor", "mean"),
                   telat_serah=("telat_serah", "mean"), telat_tiba=("telat_tiba", "mean"))
              .astype(float).reset_index().sort_values("pendapatan", ascending=False))
    seller = seller[seller.pesanan >= MIN_PESANAN_SELLER]
    rendah, lambat = seller.skor < SKOR_RENDAH, seller.telat_serah >= BATAS_TELAT_SERAH
    seller["status"] = np.select([rendah & lambat, rendah | lambat, seller.skor >= SKOR_BAIK],
                                 ["Evaluasi", "Perlu dibina", "Baik"], "Cukup")
    return seller


def tabel_kohort(pesanan: pd.DataFrame, bulan_terakhir: str) -> tuple[pd.DataFrame, pd.Series]:
    """Persentase pelanggan tiap kohort yang membeli lagi pada bulan ke-1 sampai ke-12."""
    d = pesanan[pesanan.bulan_lengkap & pesanan.kohort.between("2017-01", "2018-07")]
    d = d.assign(bulan_ke=indeks_bulan(d.tahun_bulan) - indeks_bulan(d.kohort))
    jumlah = d.groupby(["kohort", "bulan_ke"]).pelanggan_key.nunique().unstack(fill_value=0)
    ukuran = jumlah[0]
    retensi = jumlah.div(ukuran, axis=0).reindex(columns=range(1, 13)) * 100
    # Kosongkan bulan yang belum terjadi, misalnya bulan ke-3 untuk kohort Juli 2018
    sisa_bulan = indeks_bulan(pd.Series([bulan_terakhir]))[0] - indeks_bulan(retensi.index.to_series()).values
    belum_terjadi = retensi.columns.values[None, :] > sisa_bulan[:, None]
    return retensi.mask(belum_terjadi), ukuran


# ---------- Tampilan ----------
def judul_grafik(judul, keterangan):
    st.subheader(judul)
    st.caption(keterangan)


def tampilkan(fig, tinggi=380):
    fig.update_layout(height=tinggi, margin=dict(l=0, r=10, t=10, b=0), separators=",.",
                      legend_title_text="", hoverlabel=dict(bgcolor="white", font_color="#14202E"), plot_bgcolor="white")
    fig.update_xaxes(gridcolor="#ececec")
    fig.update_yaxes(gridcolor="#ececec")
    st.plotly_chart(fig, width="stretch")


def kartu_kpi(kolom, label, kini, lalu, format_nilai, satuan_poin=False, kecil_lebih_baik=False):
    if pd.isna(lalu) or pd.isna(kini):
        perubahan = None
    elif satuan_poin:
        perubahan = f"{'+' if kini >= lalu else ''}{angka((kini - lalu) * 100, 1)} poin"
    else:
        perubahan = f"{'+' if kini >= lalu else ''}{angka((kini / lalu - 1) * 100, 1)}%"
    kolom.metric(label, format_nilai(kini), perubahan, delta_color="inverse" if kecil_lebih_baik else "normal",
                 border=True, help="Perubahan dibanding bulan yang sama tahun sebelumnya")


def kosong(pesanan) -> bool:
    if pesanan.empty:
        st.warning("Tidak ada pesanan untuk filter ini. Coba longgarkan filter di samping.")
        return True
    return False


# ---------- Halaman 1: Ringkasan eksekutif ----------
def halaman_ringkasan(data: dict, f: Filter):
    st.title("Ringkasan eksekutif")
    st.caption(f"{f.label_periode}, dibanding periode yang sama tahun sebelumnya ({f.tahun_lalu().label_periode}).")
    pesanan, item = saring(data, f)
    if kosong(pesanan):
        return
    kini, lalu = hitung_kpi(pesanan, item), hitung_kpi(*saring(data, f.tahun_lalu()))

    baris1, baris2 = st.columns(4), st.columns(4)
    kartu_kpi(baris1[0], "Pendapatan (BRL)", kini["pendapatan"], lalu["pendapatan"], angka)
    kartu_kpi(baris1[1], "Pesanan", kini["pesanan"], lalu["pesanan"], angka)
    kartu_kpi(baris1[2], "AOV (BRL)", kini["aov"], lalu["aov"], lambda v: angka(v, 2))
    kartu_kpi(baris1[3], "Pelanggan aktif", kini["pelanggan_aktif"], lalu["pelanggan_aktif"], angka)
    kartu_kpi(baris2[0], "Repeat rate", kini["repeat_rate"], lalu["repeat_rate"], persen, satuan_poin=True)
    kartu_kpi(baris2[1], "Tiba tepat waktu", kini["tepat_waktu"], lalu["tepat_waktu"], persen, satuan_poin=True)
    kartu_kpi(baris2[2], "Rata-rata keterlambatan (hari)", kini["hari_terlambat"], lalu["hari_terlambat"],
              lambda v: angka(v, 1), kecil_lebih_baik=True)
    kartu_kpi(baris2[3], "Skor ulasan (1-5)", kini["skor"], lalu["skor"], lambda v: angka(v, 2))

    st.divider()
    kiri, kanan = st.columns([2, 1])
    with kiri:
        bulanan = per_bulan(*saring(data, f, pakai_periode=False))
        bulanan = bulanan[bulanan.tahun_bulan.between("2017-01", f.akhir)]
        judul_grafik("Tren pendapatan bulanan", "Ribu BRL. Area biru = periode yang dipilih.")
        fig = px.line(bulanan, x="tahun_bulan", y=bulanan.pendapatan / 1e3, markers=True, color_discrete_sequence=[BIRU],
                      labels={"tahun_bulan": "", "y": "Ribu BRL"})
        fig.add_vrect(x0=f.awal, x1=f.akhir, fillcolor=BIRU, opacity=.07, line_width=0)
        fig.update_traces(hovertemplate="%{x}<br>%{y:,.0f} ribu BRL<extra></extra>")
        tampilkan(fig, 300)
    with kanan:
        st.subheader("Konsentrasi")
        per_kategori = item.groupby("kategori").harga.sum().sort_values(ascending=False)
        per_seller = item.groupby("seller_id").harga.sum().sort_values(ascending=False)
        st.metric("Kontribusi 10 kategori teratas", persen(per_kategori.head(10).sum() / per_kategori.sum()), border=True)
        st.metric("Kontribusi 10 seller teratas", persen(per_seller.head(10).sum() / per_seller.sum()), border=True)
        st.caption("Bagian dari pendapatan periode ini.")


# ---------- Halaman 2: Penjualan ----------
def halaman_penjualan(data: dict, f: Filter):
    st.title("Penjualan")
    st.caption(f.label_periode)
    pesanan, item = saring(data, f)
    if kosong(pesanan):
        return

    # Tren bulanan
    bulanan = per_bulan(*saring(data, f, pakai_periode=False))
    bulanan = bulanan[bulanan.tahun_bulan.between(f.awal, f.akhir)]
    puncak = bulanan.loc[bulanan.pendapatan.idxmax()]
    judul_grafik(f"Pendapatan tertinggi pada {nama_bulan(puncak.tahun_bulan)}: {angka(puncak.pendapatan / 1e3)} ribu BRL",
                 "Pendapatan (ribu BRL) dan jumlah pesanan per bulan. Arahkan kursor untuk melihat angka, MoM, dan YoY.")
    kiri, kanan = st.columns(2)
    for kolom, nilai, warna, label in [(kiri, bulanan.pendapatan / 1e3, BIRU, "Pendapatan (ribu BRL)"),
                                       (kanan, bulanan.pesanan, ORANYE, "Pesanan")]:
        with kolom:
            fig = px.line(bulanan, x="tahun_bulan", y=nilai, markers=True, color_discrete_sequence=[warna],
                          labels={"tahun_bulan": "", "y": label}, custom_data=[bulanan.mom * 100, bulanan.yoy * 100])
            fig.update_traces(hovertemplate="%{x}<br>%{y:,.0f}<br>MoM %{customdata[0]:+.1f}%<br>YoY %{customdata[1]:+.1f}%<extra></extra>")
            tampilkan(fig, 280)

    # Kategori + drill-down
    st.divider()
    per_kategori = (item.groupby("kategori").agg(pendapatan=("harga", "sum"), ongkir=("ongkir", "sum"))
                    .sort_values("pendapatan", ascending=False))
    per_kategori["bagian"] = per_kategori.pendapatan / per_kategori.pendapatan.sum()
    top = per_kategori.head(10).iloc[::-1]
    judul_grafik(f"{top.index[-1]} adalah kategori terbesar ({persen(top.bagian.iloc[-1])} pendapatan)",
                 "10 kategori teratas, ribu BRL. Pilih kategori di kanan untuk melihat tren bulanannya.")
    kiri, kanan = st.columns([3, 2])
    with kiri:
        fig = px.bar(top, x=top.pendapatan / 1e3, y=top.index, orientation="h", color_discrete_sequence=[BIRU],
                     labels={"x": "Ribu BRL", "y": ""}, custom_data=[top.bagian * 100, top.ongkir / top.pendapatan * 100])
        fig.update_traces(hovertemplate="%{y}<br>%{x:,.0f} ribu BRL<br>%{customdata[0]:.1f}% pendapatan"
                                        "<br>Ongkir %{customdata[1]:.0f}% dari harga<extra></extra>")
        tampilkan(fig, 380)
    with kanan:
        pilihan = st.selectbox("Drill-down kategori", per_kategori.index)
        tren = per_bulan(*saring(data, replace(f, kategori=(pilihan,)), pakai_periode=False))
        tren = tren[tren.tahun_bulan.between("2017-01", f.akhir)]
        fig = px.line(tren, x="tahun_bulan", y=tren.pendapatan / 1e3, markers=True, color_discrete_sequence=[BIRU],
                      labels={"tahun_bulan": "", "y": "Ribu BRL"})
        fig.add_vrect(x0=f.awal, x1=f.akhir, fillcolor=BIRU, opacity=.07, line_width=0)
        tampilkan(fig, 300)

    # Wilayah + drill-down
    st.divider()
    per_negara = (pesanan.groupby(["negara_bagian", "nama_negara_bagian"]).agg(pendapatan=("pendapatan", "sum"),
                  pesanan=("order_id", "size")).reset_index().sort_values("pendapatan", ascending=False))
    per_negara["bagian"] = per_negara.pendapatan / per_negara.pendapatan.sum()
    judul_grafik(f"Tiga negara bagian teratas menyumbang {persen(per_negara.bagian.head(3).sum())} pendapatan",
                 "Menurut lokasi pelanggan. Ukuran titik di peta = pendapatan per kode pos.")
    kiri, tengah, kanan = st.columns([2, 2, 2])
    with kiri:
        top = per_negara.head(10).iloc[::-1]
        fig = px.bar(top, x=top.bagian * 100, y="negara_bagian", orientation="h", color_discrete_sequence=[BIRU],
                     labels={"x": "% pendapatan", "negara_bagian": ""}, custom_data=["nama_negara_bagian", "pesanan"])
        fig.update_traces(hovertemplate="%{customdata[0]}<br>%{x:.1f}% pendapatan<br>%{customdata[1]:,} pesanan<extra></extra>")
        tampilkan(fig, 380)
    with tengah:
        titik = (pesanan.dropna(subset=["lintang"]).groupby(["kota", "negara_bagian"])
                 .agg(lintang=("lintang", "mean"), bujur=("bujur", "mean"), pendapatan=("pendapatan", "sum")).reset_index())
        fig = px.scatter_geo(titik, lat="lintang", lon="bujur", size="pendapatan", hover_name="kota",
                             hover_data={"negara_bagian": True, "pendapatan": ":,.0f", "lintang": False, "bujur": False},
                             color_discrete_sequence=[BIRU], opacity=.4, size_max=25)
        fig.update_geos(scope="south america", fitbounds="locations", showcountries=True, landcolor="#f6f7f9")
        tampilkan(fig, 380)
    with kanan:
        pilih = st.selectbox("Drill-down negara bagian", per_negara.negara_bagian)
        kota = (pesanan[pesanan.negara_bagian == pilih].groupby("kota").pendapatan.sum()
                .sort_values(ascending=False).head(10).iloc[::-1])
        fig = px.bar(kota, x=kota / 1e3, y=kota.index, orientation="h", color_discrete_sequence=[BIRU],
                     labels={"x": "Ribu BRL", "y": ""})
        tampilkan(fig, 320)

    # Pembayaran
    st.divider()
    bayar = data["pembayaran"][data["pembayaran"].order_id.isin(pesanan.order_id)].groupby("metode").nilai.sum()
    bayar = bayar.sort_values(ascending=False)
    judul_grafik(f"{bayar.index[0]} mendominasi {persen(bayar.iloc[0] / bayar.sum())} nilai pembayaran",
                 "Kiri: bagian dari nilai pembayaran (termasuk ongkir). Kanan: AOV kartu kredit menurut jumlah cicilan.")
    kiri, kanan = st.columns(2)
    with kiri:
        fig = px.pie(values=bayar, names=bayar.index, hole=.55,
                     color_discrete_sequence=[BIRU, ORANYE, HIJAU, KUNING, ABU, "#999"])
        fig.update_traces(sort=False, hovertemplate="%{label}<br>%{value:,.0f} BRL<br>%{percent}<extra></extra>")
        tampilkan(fig, 320)
    with kanan:
        kredit = pesanan[pesanan.metode == "Kartu kredit"]
        cicilan = (kredit.groupby("kelompok_cicilan").agg(aov=("pendapatan", "mean"), n=("order_id", "size"),
                   urut=("jumlah_cicilan", "min")).sort_values("urut"))
        fig = px.bar(cicilan, x=cicilan.index, y="aov", color_discrete_sequence=[BIRU], custom_data=["n"],
                     labels={"kelompok_cicilan": "Jumlah cicilan", "aov": "AOV (BRL)"})
        fig.update_traces(hovertemplate="%{x}<br>AOV %{y:,.2f} BRL<br>%{customdata[0]:,} pesanan<extra></extra>")
        tampilkan(fig, 320)

    # Realisasi vs target
    st.divider()
    target = data["target"][data["target"].tahun_bulan.between(f.awal, f.akhir)]
    if f.kategori:
        target = target[target.kategori.isin(f.kategori)]
    if target.empty:
        st.info("Target simulasi hanya tersedia untuk Januari–Agustus 2018. Pilih periode di rentang itu.")
        return
    banding = (target.groupby("kategori").target.sum().to_frame()
               .join(item.groupby("kategori").harga.sum().rename("realisasi")).fillna(0)
               .sort_values("target", ascending=False))
    banding["capai"] = banding.realisasi / banding.target * 100
    top = banding.head(10).iloc[::-1]
    if f.negara_bagian:
        st.caption("Catatan: target berlaku nasional, sedangkan realisasi mengikuti filter wilayah.")
    judul_grafik(f"Total penjualan mencapai {angka(banding.realisasi.sum() / banding.target.sum() * 100)}% target, "
                 f"{(top.capai < 100).sum()} dari {len(top)} kategori besar tertinggal",
                 "Ribu BRL. Batang = realisasi (biru tercapai, oranye di bawah target), garis tegak = target. "
                 "Target simulasi = rata-rata bulanan Jul–Des 2017 + 25%.")
    fig = go.Figure(go.Bar(x=top.realisasi / 1e3, y=top.index, orientation="h", name="Realisasi",
                           marker_color=[BIRU if c >= 100 else ORANYE for c in top.capai], customdata=top.capai,
                           hovertemplate="%{y}<br>Realisasi %{x:,.0f} ribu BRL<br>Tercapai %{customdata:.0f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=top.target / 1e3, y=top.index, mode="markers", name="Target",
                             marker=dict(symbol="line-ns", size=26, line=dict(width=3, color="#191919")),
                             hovertemplate="%{y}<br>Target %{x:,.0f} ribu BRL<extra></extra>"))
    fig.update_layout(xaxis_title="Ribu BRL", showlegend=False)
    tampilkan(fig, 420)


# ---------- Halaman 3: Pelanggan ----------
def halaman_pelanggan(data: dict, f: Filter):
    st.title("Pelanggan")
    pesanan, item = saring(data, f)
    if kosong(pesanan):
        return
    pelanggan = data["pelanggan"]
    if f.negara_bagian:
        pelanggan = pelanggan[pelanggan.negara_bagian.isin(f.negara_bagian)]

    # Pembelian ulang
    kpi = hitung_kpi(pesanan, item)
    kiri, tengah, kanan = st.columns(3)
    kiri.metric("Pelanggan aktif periode ini", angka(kpi["pelanggan_aktif"]), border=True)
    tengah.metric("Repeat rate periode ini", persen(kpi["repeat_rate"]), border=True,
                  help="Pelanggan pada periode ini yang sebelumnya sudah pernah membeli")
    kanan.metric("Pernah membeli lebih dari sekali (seluruh data)",
                 persen((pelanggan.frequency > 1).mean()), border=True)

    # RFM
    st.divider()
    rfm = (pelanggan.groupby("segmen").agg(pelanggan=("segmen", "size"), pendapatan=("monetary", "sum"),
           rata_belanja=("monetary", "mean")).sort_values("pendapatan", ascending=False))
    rfm["bagian_pelanggan"] = rfm.pelanggan / rfm.pelanggan.sum() * 100
    rfm["bagian_pendapatan"] = rfm.pendapatan / rfm.pendapatan.sum() * 100
    tinggi = rfm.reindex(["Bernilai tinggi, tidak aktif", "Baru bernilai tinggi"]).sum()
    judul_grafik(f"Pembeli sekali bernilai tinggi: {angka(tinggi.bagian_pelanggan)}% pelanggan, "
                 f"{angka(tinggi.bagian_pendapatan)}% pendapatan",
                 "Segmen RFM per akhir data (Agustus 2018), mengikuti filter wilayah saja. "
                 "Aktif = membeli dalam 180 hari terakhir. Bernilai tinggi = 20% teratas total belanja.")
    kiri, kanan = st.columns([3, 2])
    with kiri:
        urut = rfm.iloc[::-1]
        fig = go.Figure([go.Bar(x=urut.bagian_pelanggan, y=urut.index, orientation="h", name="% pelanggan", marker_color=ABU),
                         go.Bar(x=urut.bagian_pendapatan, y=urut.index, orientation="h", name="% pendapatan", marker_color=BIRU)])
        fig.update_traces(hovertemplate="%{y}<br>%{x:.1f}%<extra>%{fullData.name}</extra>")
        fig.update_layout(barmode="group", xaxis_title="%", legend=dict(orientation="h", y=-.15))
        tampilkan(fig, 400)
    with kanan:
        st.dataframe(rfm[["pelanggan", "pendapatan", "rata_belanja"]], width="stretch",
                     column_config={"pelanggan": st.column_config.NumberColumn("Pelanggan", format="localized"),
                                    "pendapatan": st.column_config.NumberColumn("Pendapatan (BRL)", format="localized"),
                                    "rata_belanja": st.column_config.NumberColumn("Rata-rata belanja (BRL)", format="%.2f")})

    # Kohort
    st.divider()
    bulan_terakhir = data["pesanan"].loc[data["pesanan"].bulan_lengkap, "tahun_bulan"].max()
    tanpa_kategori = replace(f, kategori=())
    retensi, ukuran = tabel_kohort(saring(data, tanpa_kategori, pakai_periode=False)[0], bulan_terakhir)
    judul_grafik(f"Di setiap kohort, paling banyak {angka(np.nanmax(retensi.values), 1)}% pelanggan kembali pada satu bulan",
                 "% pelanggan yang membeli lagi, menurut bulan pembelian pertama. Kotak kosong = belum terjadi. "
                 "Mengikuti filter wilayah saja.")
    label = [f"{nama_bulan(k)} (n={angka(n)})" for k, n in ukuran.items()]
    fig = px.imshow(retensi.values, x=[str(b) for b in retensi.columns], y=label, text_auto=".1f", aspect="auto",
                    color_continuous_scale=["#eaf3fe", "#338ced", "#0e3d7e"],
                    labels={"x": "Bulan ke- setelah pembelian pertama", "y": "", "color": "%"})
    fig.update_traces(hovertemplate="%{y}<br>Bulan ke-%{x}: %{z:.2f}%<extra></extra>")
    tampilkan(fig, 560)


# ---------- Halaman 4: Operasional ----------
def halaman_operasional(data: dict, f: Filter):
    st.title("Operasional")
    st.caption(f.label_periode)
    pesanan, item = saring(data, f)
    if kosong(pesanan):
        return

    # Keterlambatan dan ulasan
    terkirim = pesanan.dropna(subset=["terlambat"])
    ulasan = (terkirim.assign(kelompok=kelompok_keterlambatan(terkirim.selisih_estimasi_hari))
              .groupby("kelompok", observed=True)
              .agg(skor=("skor", "mean"), buruk=("skor", lambda s: (s <= 2).mean() * 100), n=("skor", "count")))
    skor_tepat = ulasan.skor.get("Tepat waktu", np.nan)
    skor_telat = terkirim.loc[terkirim.terlambat, "skor"].mean()
    judul_grafik(f"Pesanan terlambat diberi skor {angka(skor_telat, 2)}, tepat waktu {angka(skor_tepat, 2)}",
                 "Pesanan terkirim, dikelompokkan menurut selisih tanggal tiba dari estimasi. Ini hubungan, bukan bukti sebab-akibat.")
    warna = [BIRU] + [ORANYE] * (len(ulasan) - 1)
    kiri, kanan = st.columns(2)
    for kolom, nilai, judul, format_hover in [(kiri, "skor", "Rata-rata skor ulasan (1-5)", "%{y:.2f}"),
                                              (kanan, "buruk", "% pesanan dengan skor 1 atau 2", "%{y:.0f}%")]:
        with kolom:
            st.markdown(f"**{judul}**")
            fig = px.bar(ulasan, x=ulasan.index, y=nilai, labels={"kelompok": "", nilai: ""}, custom_data=["n"])
            fig.update_traces(marker_color=warna, hovertemplate=f"%{{x}}<br>{format_hover}<br>%{{customdata[0]:,}} ulasan<extra></extra>")
            tampilkan(fig, 300)

    # Per negara bagian dan per bulan
    st.divider()
    per_negara = (terkirim.groupby(["negara_bagian", "nama_negara_bagian"])
                  .agg(tepat_waktu=("terlambat", lambda s: (1 - s.mean()) * 100), skor=("skor", "mean"),
                       pesanan=("order_id", "size")).reset_index())
    bulanan = per_bulan(*saring(data, f, pakai_periode=False))
    bulanan = bulanan[bulanan.tahun_bulan.between("2017-01", f.akhir)]
    judul_grafik("Wilayah dengan ketepatan rendah juga mendapat skor ulasan rendah",
                 "Kiri: tiap titik satu negara bagian, ukuran = jumlah pesanan. Kanan: % pesanan terlambat per bulan.")
    kiri, kanan = st.columns(2)
    with kiri:
        fig = px.scatter(per_negara, x="tepat_waktu", y="skor", size="pesanan", text="negara_bagian",
                         hover_name="nama_negara_bagian", color_discrete_sequence=[BIRU],
                         labels={"tepat_waktu": "% tiba tepat waktu", "skor": "Rata-rata skor ulasan"},
                         hover_data={"negara_bagian": False, "tepat_waktu": ":.1f", "skor": ":.2f", "pesanan": ":,"})
        fig.update_traces(textposition="top center", textfont_size=9)
        tampilkan(fig, 380)
    with kanan:
        fig = px.bar(bulanan, x="tahun_bulan", y=bulanan.terlambat * 100, color_discrete_sequence=[ORANYE],
                     labels={"tahun_bulan": "", "y": "% terlambat"})
        fig.add_vrect(x0=f.awal, x1=f.akhir, fillcolor=BIRU, opacity=.07, line_width=0)
        fig.update_traces(hovertemplate="%{x}<br>%{y:.1f}% terlambat<extra></extra>")
        tampilkan(fig, 380)

    # Seller
    st.divider()
    seller = nilai_seller(pesanan, item)
    if seller.empty:
        st.info(f"Belum ada seller dengan minimal {MIN_PESANAN_SELLER} pesanan pada filter ini.")
        return
    jumlah = seller.status.value_counts()
    judul_grafik(f"Dari {angka(len(seller))} seller, {jumlah.get('Evaluasi', 0)} perlu dievaluasi "
                 f"dan {jumlah.get('Perlu dibina', 0)} perlu dibina",
                 f"Seller dengan minimal {MIN_PESANAN_SELLER} pesanan pada filter ini. Evaluasi = skor < 3,8 dan telat serah ≥ 10%. "
                 "Perlu dibina = salah satunya. Baik = skor ≥ 4,2 tanpa masalah telat serah.")
    kiri, kanan = st.columns([1, 3])
    with kiri:
        ringkas = seller.groupby("status").agg(seller=("seller_id", "size"), pendapatan=("pendapatan", "sum"))
        ringkas = ringkas.reindex(WARNA_STATUS).dropna()
        fig = px.bar(ringkas, x=ringkas.index, y=ringkas.pendapatan / seller.pendapatan.sum() * 100,
                     color=ringkas.index, color_discrete_map=WARNA_STATUS, custom_data=["seller"],
                     labels={"x": "", "y": "% pendapatan seller", "color": ""})
        fig.update_traces(hovertemplate="%{x}<br>%{y:.1f}% pendapatan<br>%{customdata[0]} seller<extra></extra>")
        fig.update_layout(showlegend=False)
        tampilkan(fig, 380)
    with kanan:
        tampil_status = st.multiselect("Tampilkan status", list(WARNA_STATUS), default=list(WARNA_STATUS))
        tabel = seller[seller.status.isin(tampil_status)].assign(
            status=lambda d: d.status.map(lambda s: f"{IKON_STATUS[s]} {s}"),
            telat_serah=lambda d: d.telat_serah * 100, telat_tiba=lambda d: d.telat_tiba * 100)
        st.dataframe(tabel, hide_index=True, width="stretch", height=340,
                     column_order=["seller_id", "negara_bagian_seller", "pesanan", "pendapatan", "skor",
                                   "telat_serah", "telat_tiba", "status"],
                     column_config={
                         "seller_id": "Seller", "negara_bagian_seller": "Asal",
                         "pesanan": st.column_config.NumberColumn("Pesanan", format="localized"),
                         "pendapatan": st.column_config.NumberColumn("Pendapatan (BRL)", format="localized"),
                         "skor": st.column_config.NumberColumn("Skor", format="%.2f"),
                         "telat_serah": st.column_config.ProgressColumn("Telat serah ke kurir", format="%.1f%%",
                                                                        min_value=0, max_value=50),
                         "telat_tiba": st.column_config.NumberColumn("Tiba terlambat", format="%.1f%%"),
                         "status": "Status"})


# ---------- Rangka aplikasi ----------
def main():
    st.set_page_config(page_title="Dashboard Nusa Market", page_icon=":material/insights:", layout="wide")
    data = muat_data()
    f = sidebar(data)
    halaman = st.navigation([
        st.Page(lambda: halaman_ringkasan(data, f), title="Ringkasan", icon=":material/space_dashboard:", url_path="ringkasan", default=True),
        st.Page(lambda: halaman_penjualan(data, f), title="Penjualan", icon=":material/trending_up:", url_path="penjualan"),
        st.Page(lambda: halaman_pelanggan(data, f), title="Pelanggan", icon=":material/groups:", url_path="pelanggan"),
        st.Page(lambda: halaman_operasional(data, f), title="Operasional", icon=":material/local_shipping:", url_path="operasional"),
    ])
    halaman.run()


if __name__ == "__main__":
    main()
