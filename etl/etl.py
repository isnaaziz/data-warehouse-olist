"""ETL Olist ke star schema PostgreSQL.

Pemakaian: python etl/etl.py path/ke/archive.zip   (atau folder berisi CSV)
Setiap kali dijalankan, skema dw dibangun ulang dari awal dalam satu transaksi.
"""
import io
import sys
import time
import unicodedata
import zipfile
from pathlib import Path

import holidays
import pandas as pd
import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from koneksi import DATABASE_URL

AKAR = Path(__file__).resolve().parent.parent
BERKAS = {
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "geo": "olist_geolocation_dataset.csv",
    "translation": "product_category_name_translation.csv",
}
STATUS_TIDAK_SAH = ["canceled", "unavailable"]
PERIODE_LENGKAP = ("2017-01-01", "2018-08-31")

NEGARA_BAGIAN = {
    "AC": ("Acre", "Norte"), "AL": ("Alagoas", "Nordeste"), "AM": ("Amazonas", "Norte"),
    "AP": ("Amapa", "Norte"), "BA": ("Bahia", "Nordeste"), "CE": ("Ceara", "Nordeste"),
    "DF": ("Distrito Federal", "Centro-Oeste"), "ES": ("Espirito Santo", "Sudeste"),
    "GO": ("Goias", "Centro-Oeste"), "MA": ("Maranhao", "Nordeste"),
    "MG": ("Minas Gerais", "Sudeste"), "MS": ("Mato Grosso do Sul", "Centro-Oeste"),
    "MT": ("Mato Grosso", "Centro-Oeste"), "PA": ("Para", "Norte"),
    "PB": ("Paraiba", "Nordeste"), "PE": ("Pernambuco", "Nordeste"),
    "PI": ("Piaui", "Nordeste"), "PR": ("Parana", "Sul"), "RJ": ("Rio de Janeiro", "Sudeste"),
    "RN": ("Rio Grande do Norte", "Nordeste"), "RO": ("Rondonia", "Norte"),
    "RR": ("Roraima", "Norte"), "RS": ("Rio Grande do Sul", "Sul"),
    "SC": ("Santa Catarina", "Sul"), "SE": ("Sergipe", "Nordeste"),
    "SP": ("Sao Paulo", "Sudeste"), "TO": ("Tocantins", "Norte"),
}
METODE = {"credit_card": "Kartu kredit", "boleto": "Boleto", "voucher": "Voucher",
          "debit_card": "Kartu debit", "not_defined": "Tidak diketahui"}
# Dua kategori yang tidak ada di tabel terjemahan sumber
TERJEMAHAN_TAMBAHAN = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "portable_kitchen_food_processors",
}
# Salah ketik di tabel terjemahan sumber
PERBAIKAN_EJAAN = {"costruction": "construction", "fashio": "fashion", "confort": "comfort"}
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember"]
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


# ---------- Extract ----------
def extract(sumber: Path) -> dict[str, pd.DataFrame]:
    teks = {"geolocation_zip_code_prefix": str, "customer_zip_code_prefix": str,
            "seller_zip_code_prefix": str}
    tanggal = {
        "orders": ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
                   "order_delivered_customer_date", "order_estimated_delivery_date"],
        "items": ["shipping_limit_date"],
        "reviews": ["review_creation_date", "review_answer_timestamp"],
    }
    arsip = zipfile.ZipFile(sumber) if sumber.is_file() else None
    hasil = {}
    for nama, berkas in BERKAS.items():
        asal = arsip.open(berkas) if arsip else open(sumber / berkas, "rb")
        with asal:
            hasil[nama] = pd.read_csv(asal, dtype=teks, parse_dates=tanggal.get(nama, []))
    return hasil


# ---------- Transform ----------
def rapikan_kota(s: pd.Series) -> pd.Series:
    def bersih(x):
        x = unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode()
        return " ".join(x.lower().split())
    unik = s.unique()
    return s.map(dict(zip(unik, map(bersih, unik))))


def label_kategori(nama: str) -> str:
    kata = [PERBAIKAN_EJAAN.get(k, k) for k in nama.split("_")]
    return " ".join(kata).capitalize()


def buat_dim_waktu(o: pd.DataFrame) -> pd.DataFrame:
    t = pd.date_range("2016-01-01", "2018-12-31")
    libur = holidays.Brazil(years=sorted(set(t.year)))
    nama = [libur.get(x.date()) for x in t]
    d = pd.DataFrame({
        "waktu_key": t.strftime("%Y%m%d").astype(int), "tanggal": t.date, "tahun": t.year,
        "kuartal": t.quarter, "bulan": t.month, "nama_bulan": [BULAN[m - 1] for m in t.month],
        "tahun_bulan": t.strftime("%Y-%m"), "hari_ke": t.day_of_week + 1,
        "nama_hari": [HARI[h] for h in t.day_of_week], "akhir_pekan": t.day_of_week >= 5,
        "hari_libur": [n is not None for n in nama], "nama_libur": nama,
        "bulan_lengkap": (t >= PERIODE_LENGKAP[0]) & (t <= PERIODE_LENGKAP[1]),
    })
    assert o.order_purchase_timestamp.between(t[0], t[-1] + pd.Timedelta(days=1)).all()
    return d


def buat_dim_lokasi(c, s, geo) -> pd.DataFrame:
    # Koordinat di luar batas Brasil dibuang, lalu diambil median per kode pos
    g = geo.drop_duplicates()
    g = g[g.geolocation_lat.between(-33.76, 5.28) & g.geolocation_lng.between(-73.99, -34.79)]
    titik = g.groupby("geolocation_zip_code_prefix")[["geolocation_lat", "geolocation_lng"]].median()
    lok = pd.concat([c[["kode_pos", "kota", "negara_bagian"]], s[["kode_pos", "kota", "negara_bagian"]]])
    lok = lok.drop_duplicates().sort_values(["kode_pos", "kota", "negara_bagian"]).reset_index(drop=True)
    lok.insert(0, "lokasi_key", lok.index + 1)
    lok["nama_negara_bagian"] = lok.negara_bagian.map(lambda x: NEGARA_BAGIAN[x][0])
    lok["wilayah"] = lok.negara_bagian.map(lambda x: NEGARA_BAGIAN[x][1])
    lok["lintang"] = lok.kode_pos.map(titik.geolocation_lat)
    lok["bujur"] = lok.kode_pos.map(titik.geolocation_lng)
    return lok


def buat_dim_produk(p, tr) -> pd.DataFrame:
    peta = {**dict(zip(tr.product_category_name, tr.product_category_name_english)), **TERJEMAHAN_TAMBAHAN}
    hilang = set(p.product_category_name.dropna()) - set(peta)
    assert not hilang, f"Kategori tanpa terjemahan: {hilang}"
    d = pd.DataFrame({
        "produk_key": range(1, len(p) + 1), "product_id": p.product_id,
        "kategori_asli": p.product_category_name,
        "kategori": p.product_category_name.map(lambda x: label_kategori(peta[x]) if pd.notna(x) else "Unknown"),
        "berat_gram": p.product_weight_g.where(p.product_weight_g > 0),
        "panjang_cm": p.product_length_cm, "tinggi_cm": p.product_height_cm,
        "lebar_cm": p.product_width_cm,
        "volume_cm3": p.product_length_cm * p.product_height_cm * p.product_width_cm,
        "jumlah_foto": p.product_photos_qty,
    })
    for k in ["berat_gram", "panjang_cm", "tinggi_cm", "lebar_cm", "volume_cm3", "jumlah_foto"]:
        d[k] = d[k].astype("Int64")
    return d


def segmentasi(d: pd.DataFrame) -> pd.Series:
    """Aturan RFM. Skor kuintil frequency tidak dipakai karena sekitar 97% pelanggan membeli sekali."""
    batas_nilai = d.loc[d.frequency > 0, "monetary"].quantile(0.8)
    aktif, tinggi, ulang = d.recency_hari <= 180, d.monetary >= batas_nilai, d.frequency >= 2
    seg = pd.Series("Sekali beli, tidak aktif", index=d.index)
    seg[~ulang & ~aktif & tinggi] = "Bernilai tinggi, tidak aktif"
    seg[~ulang & aktif] = "Pelanggan baru"
    seg[~ulang & aktif & tinggi] = "Baru bernilai tinggi"
    seg[ulang & ~aktif] = "Pembeli ulang, berisiko hilang"
    seg[ulang & aktif] = "Pembeli ulang aktif"
    seg[d.frequency == 0] = "Tanpa pesanan sah"
    return seg


def transform(src: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], dict]:
    o, i, p, r = (src[k].drop_duplicates().copy() for k in ["orders", "items", "payments", "reviews"])
    c = src["customers"].drop_duplicates().rename(columns={
        "customer_zip_code_prefix": "kode_pos", "customer_city": "kota", "customer_state": "negara_bagian"})
    s = src["sellers"].drop_duplicates().rename(columns={
        "seller_zip_code_prefix": "kode_pos", "seller_city": "kota", "seller_state": "negara_bagian"})
    for d in (c, s):
        d["kode_pos"] = d.kode_pos.str.zfill(5)
        d["kota"] = rapikan_kota(d.kota)
    kunci_lok = ["kode_pos", "kota", "negara_bagian"]

    waktu = buat_dim_waktu(o)
    lokasi = buat_dim_lokasi(c, s, src["geo"])
    c = c.merge(lokasi[["lokasi_key", *kunci_lok]], on=kunci_lok, validate="m:1")
    s = s.merge(lokasi[["lokasi_key", *kunci_lok]], on=kunci_lok, validate="m:1")
    produk = buat_dim_produk(src["products"].drop_duplicates(), src["translation"])
    seller = s.assign(seller_key=range(1, len(s) + 1))[
        ["seller_key", "seller_id", "lokasi_key", "kota", "negara_bagian"]]

    # Metode bayar: cicilan 0 di sumber diperlakukan sebagai 1 (bayar penuh)
    p["metode"] = p.payment_type.map(METODE)
    p["jumlah_cicilan"] = p.payment_installments.clip(lower=1)
    metode = p[["metode", "jumlah_cicilan"]].drop_duplicates().sort_values(["metode", "jumlah_cicilan"])
    metode.insert(0, "metode_key", range(1, len(metode) + 1))
    # Baris 0 untuk pesanan yang tidak punya data pembayaran sama sekali
    metode = pd.concat([pd.DataFrame([{"metode_key": 0, "metode": "Tidak ada data", "jumlah_cicilan": 1}]), metode])
    metode["kelompok_cicilan"] = pd.cut(
        metode.jumlah_cicilan, [0, 1, 3, 6, 10, 99], labels=["1x", "2-3x", "4-6x", "7-10x", ">10x"]).astype(str)
    p = p.merge(metode[["metode_key", "metode", "jumlah_cicilan"]], on=["metode", "jumlah_cicilan"], validate="m:1")
    utama = p.sort_values(["payment_value", "payment_sequential"], ascending=[False, True]).drop_duplicates("order_id")

    # Satu ulasan per pesanan: yang terbaru
    r = r.sort_values(["review_answer_timestamp", "review_creation_date", "review_id"])
    ulasan = r.drop_duplicates("order_id", keep="last").set_index("order_id")

    # Fakta pesanan
    f = o.merge(c[["customer_id", "customer_unique_id", "lokasi_key", "kota", "negara_bagian"]],
                on="customer_id", validate="1:1")
    agg = i.groupby("order_id").agg(jumlah_item=("price", "size"), total_harga=("price", "sum"),
                                     total_ongkir=("freight_value", "sum"))
    f = f.merge(agg, on="order_id", how="left")
    f["jumlah_item"] = f.jumlah_item.fillna(0).astype(int)
    f[["total_harga", "total_ongkir"]] = f[["total_harga", "total_ongkir"]].fillna(0).round(2)
    f["total_bayar"] = f.order_id.map(p.groupby("order_id").payment_value.sum()).round(2)
    f["metode_key"] = f.order_id.map(utama.set_index("order_id").metode_key).fillna(0).astype(int)
    f["pesanan_sah"] = (f.jumlah_item > 0) & ~f.order_status.isin(STATUS_TIDAK_SAH)
    f["waktu_key"] = f.order_purchase_timestamp.dt.strftime("%Y%m%d").astype(int)
    beli, kirim, tiba, est = (f[k] for k in ["order_purchase_timestamp", "order_delivered_carrier_date",
                                             "order_delivered_customer_date", "order_estimated_delivery_date"])
    sampai = (f.order_status == "delivered") & tiba.notna()
    f["lama_kirim_hari"] = ((tiba - beli).dt.total_seconds() / 86400).round(2).where(sampai)
    f["selisih_estimasi_hari"] = (tiba.dt.normalize() - est.dt.normalize()).dt.days.where(sampai).astype("Int64")
    f["terlambat"] = (f.selisih_estimasi_hari > 0).astype("boolean").where(sampai)
    f["anomali_tanggal"] = (kirim < beli) | (tiba < kirim)
    f["skor_ulasan"] = f.order_id.map(ulasan.review_score).astype("Int64")
    f["ada_komentar"] = f.order_id.map(ulasan.review_comment_message.notna()).astype("boolean")

    # Dimensi pelanggan, satu baris per orang
    sah = f[f.pesanan_sah]
    acuan = sah.order_purchase_timestamp.max().normalize() + pd.Timedelta(days=1)
    pel = f.sort_values("order_purchase_timestamp").drop_duplicates("customer_unique_id", keep="last")
    pel = pel[["customer_unique_id", "kota", "negara_bagian"]].sort_values("customer_unique_id").reset_index(drop=True)
    pel.insert(0, "pelanggan_key", pel.index + 1)
    rfm = sah.groupby("customer_unique_id").agg(
        pesanan_pertama=("order_purchase_timestamp", "min"), pesanan_terakhir=("order_purchase_timestamp", "max"),
        frequency=("order_id", "size"), monetary=("total_harga", "sum"))
    pel = pel.merge(rfm, on="customer_unique_id", how="left")
    pel["kohort"] = pel.pesanan_pertama.dt.strftime("%Y-%m")
    pel["recency_hari"] = (acuan - pel.pesanan_terakhir.dt.normalize()).dt.days.astype("Int64")
    pel["frequency"] = pel.frequency.fillna(0).astype(int)
    pel["monetary"] = pel.monetary.fillna(0).round(2)
    pel["segmen_rfm"] = segmentasi(pel)
    for k in ["pesanan_pertama", "pesanan_terakhir"]:
        pel[k] = pel[k].dt.date
    f = f.merge(pel[["customer_unique_id", "pelanggan_key"]], on="customer_unique_id", validate="m:1")

    f = f.rename(columns={"order_status": "status", "order_purchase_timestamp": "waktu_beli",
                          "order_delivered_carrier_date": "waktu_dikirim",
                          "order_delivered_customer_date": "waktu_tiba",
                          "order_estimated_delivery_date": "tanggal_estimasi"})
    f["tanggal_estimasi"] = f.tanggal_estimasi.dt.date
    ikut = f[["order_id", "waktu_key", "pelanggan_key", "lokasi_key", "pesanan_sah"]]

    jual = (i.merge(ikut.merge(f[["order_id", "metode_key", "waktu_dikirim"]], on="order_id"), on="order_id", validate="m:1")
            .merge(produk[["product_id", "produk_key"]], on="product_id", validate="m:1")
            .merge(seller[["seller_id", "seller_key"]], on="seller_id", validate="m:1")
            .rename(columns={"order_item_id": "nomor_item", "price": "harga", "freight_value": "ongkir",
                             "shipping_limit_date": "batas_serah"}))
    jual["telat_serah"] = (jual.waktu_dikirim > jual.batas_serah).astype("boolean").where(jual.waktu_dikirim.notna())
    bayar = p.merge(ikut, on="order_id", validate="m:1").rename(
        columns={"payment_sequential": "urutan_bayar", "payment_value": "nilai_bayar"})

    dw = {"dim_waktu": waktu, "dim_lokasi": lokasi, "dim_pelanggan": pel, "dim_produk": produk,
          "dim_seller": seller, "dim_metode_pembayaran": metode, "fakta_pesanan": f,
          "fakta_penjualan": jual, "fakta_pembayaran": bayar,
          "fakta_target": pd.read_csv(AKAR / "data/target_penjualan.csv")}
    tak_dikenal = set(dw["fakta_target"].kategori) - set(produk.kategori)
    assert not tak_dikenal, f"Kategori target tidak dikenal: {tak_dikenal}"
    n = {k: len(v) for k, v in src.items()}
    catatan = {
        "dim_waktu": (None, "Dibentuk ETL: kalender 2016-2018 dan hari libur nasional Brasil"),
        "dim_lokasi": (n["geo"], "Hanya kode pos yang dipakai pelanggan atau seller; koordinat diringkas ke median"),
        "dim_pelanggan": (n["customers"], "customer_id berbeda di tiap pesanan, digabung per customer_unique_id"),
        "dim_produk": (n["products"], "Semua dipertahankan; kategori kosong menjadi Unknown"),
        "dim_seller": (n["sellers"], "Semua dipertahankan"),
        "dim_metode_pembayaran": (None, "Dibentuk ETL dari kombinasi metode dan cicilan"),
        "fakta_pesanan": (n["orders"], "Semua dipertahankan; ulasan terbaru per pesanan digabung ke sini"),
        "fakta_penjualan": (n["items"], "Semua dipertahankan; pesanan batal ditandai pesanan_sah = false"),
        "fakta_pembayaran": (n["payments"], "Semua dipertahankan"),
        "fakta_target": (len(dw["fakta_target"]), "Target simulasi dari data/target_penjualan.csv"),
    }
    return dw, catatan


# ---------- Load ----------
def pastikan_database():
    info = conninfo_to_dict(DATABASE_URL)
    try:
        psycopg.connect(DATABASE_URL).close()
    except psycopg.OperationalError as e:
        if "does not exist" not in str(e):
            raise
        nama = info["dbname"]
        with psycopg.connect(make_conninfo(DATABASE_URL, dbname="postgres"), autocommit=True) as k:
            k.execute(sql.SQL("CREATE DATABASE {} ENCODING 'UTF8' TEMPLATE template0").format(sql.Identifier(nama)))


def load(dw, catatan):
    pastikan_database()
    with psycopg.connect(DATABASE_URL) as k, k.cursor() as cur:
        cur.execute((AKAR / "sql/01_skema.sql").read_text(encoding="utf-8"))
        for tabel, df in dw.items():
            cur.execute("SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema='dw' AND table_name=%s ORDER BY ordinal_position", (tabel,))
            kolom = [x[0] for x in cur.fetchall()]
            buf = io.StringIO()
            df[kolom].to_csv(buf, index=False, header=False)
            perintah = sql.SQL("COPY {} ({}) FROM STDIN (FORMAT csv)").format(
                sql.Identifier("dw", tabel), sql.SQL(",").join(map(sql.Identifier, kolom)))
            with cur.copy(perintah) as cp:
                cp.write(buf.getvalue())
            asal, ket = catatan[tabel]
            cur.execute("INSERT INTO dw.etl_log (tabel, baris_sumber, baris_hasil, catatan) VALUES (%s,%s,%s,%s)",
                        (tabel, asal, len(df), ket))
            print(f"  {tabel:<24}{asal if asal is not None else '-':>10} -> {len(df):>8}")
        cur.execute((AKAR / "sql/02_indeks.sql").read_text(encoding="utf-8"))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    t0 = time.time()
    print("Extract..."); src = extract(Path(sys.argv[1]))
    print("Transform..."); dw, catatan = transform(src)
    print("Load (baris sumber -> baris hasil)"); load(dw, catatan)
    print(f"Selesai dalam {time.time() - t0:.0f} detik")
