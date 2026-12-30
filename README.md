# Data warehouse Nusa Market (Olist)

Python membaca sembilan CSV Olist, membersihkannya, lalu memuatnya ke PostgreSQL sebagai star schema di skema `dw`.

| Berkas | Isi |
|---|---|
| `etl/etl.py` | Extract, transform, load |
| `etl/uji_kualitas.py` | Menguji hasil terhadap CSV asli |
| `etl/buat_kamus.py`, `etl/buat_diagram.py` | Membuat ulang kamus data dan diagram dari database |
| `etl/buat_target.py`, `data/target_penjualan.csv` | Target penjualan simulasi per kategori |
| `analisis/analisis.py` | Menghitung KPI dan menggambar 9 visualisasi ke `analisis/grafik` |
| `dashboard/app.py` | Dashboard interaktif Streamlit: 4 halaman, filter periode, wilayah, dan kategori |
| `sql/01_skema.sql`, `sql/02_indeks.sql` | Definisi tabel, keterangan kolom, dan indeks |
| `docs/dokumentasi_etl.md` | Aturan pembersihan dan jumlah data sebelum dan sesudah |
| `docs/kamus_data.md`, `docs/star_schema.png` | Kamus data dan diagram model |
| `olist_dw.dump` | Cadangan database yang sudah terisi (PostgreSQL 16) |

## Cara menjalankan

Butuh Python 3.11 atau lebih baru dan PostgreSQL yang sudah berjalan. Jalankan dari folder ini, dengan `archive.zip` dari Kaggle di folder yang sama.

```
pip install -r requirements.txt
```

Isi alamat database sesuai kata sandi PostgreSQL di komputermu.

```
# Windows (PowerShell)
$env:DATABASE_URL = "postgresql://postgres:KATA_SANDI@localhost:5432/olist_dw"

# macOS atau Linux
export DATABASE_URL="postgresql://postgres:KATA_SANDI@localhost:5432/olist_dw"
```

```
python etl/etl.py archive.zip
python etl/uji_kualitas.py archive.zip
python analisis/analisis.py
streamlit run dashboard/app.py   # dashboard di http://localhost:8501
```

Database `olist_dw` dibuat otomatis bila belum ada. Skema `dw` dihapus dan dibangun ulang setiap kali ETL dijalankan, jadi jangan menyimpan tabel buatan sendiri di skema itu.

Alternatif tanpa ETL: buat database `olist_dw`, lalu jalankan `pg_restore --no-owner -d olist_dw olist_dw.dump`.

## Penyegaran data

Penyegaran dilakukan manual dengan menjalankan ulang `etl.py`. Waktu terakhirnya tercatat di `dw.etl_log` dan tampil di sidebar dashboard. Setelah ETL selesai, klik Muat ulang data di dashboard.
