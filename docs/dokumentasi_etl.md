# Dokumentasi ETL dan kualitas data

## Jumlah data sebelum dan sesudah

| Tabel hasil | Baris sumber | Baris hasil | Penjelasan |
|---|---:|---:|---|
| fakta_penjualan | 112.650 | 112.650 | Semua item dipertahankan |
| fakta_pesanan | 99.441 | 99.441 | Semua pesanan dipertahankan |
| fakta_pembayaran | 103.886 | 103.886 | Semua pembayaran dipertahankan |
| dim_pelanggan | 99.441 | 96.096 | `customer_id` berganti di tiap pesanan, jadi digabung per `customer_unique_id` |
| dim_produk | 32.951 | 32.951 | Semua dipertahankan |
| dim_seller | 3.095 | 3.095 | Semua dipertahankan |
| dim_lokasi | 1.000.163 | 15.246 | Diringkas ke kode pos dan kota yang dipakai pelanggan atau seller |
| fakta_target | 576 | 576 | Target simulasi: 72 kategori x 8 bulan |
| dim_waktu | - | 1.096 | Kalender 2016 sampai 2018 |
| dim_metode_pembayaran | - | 28 | Kombinasi metode dan jumlah cicilan |

Tabel `order_reviews` berisi 99.224 baris. Setelah diambil satu ulasan terbaru per pesanan, tersisa 98.673 skor yang disimpan di `fakta_pesanan`.

## Aturan pembersihan

| Masalah di sumber | Jumlah | Penanganan |
|---|---:|---|
| Baris geolocation duplikat | 261.831 | Dihapus |
| Koordinat di luar batas Brasil | 33 | Dihapus sebelum menghitung median per kode pos |
| Lokasi tanpa koordinat | 163 | Dipertahankan, koordinat dikosongkan |
| Produk tanpa kategori | 610 | Kategori diisi `Unknown` |
| Produk berkategori tanpa terjemahan | 13 | Dua kategori diterjemahkan manual |
| Salah ketik nama kategori (costruction, fashio, confort) | 3 kata | Dibetulkan |
| Berat produk 0 gram | 4 | Dikosongkan |
| Pesanan dengan lebih dari satu ulasan | 547 | Diambil ulasan terbaru |
| Pembayaran dengan cicilan 0 | 2 | Dianggap 1 (bayar penuh) |
| Metode bayar `not_defined` | 3 | Menjadi `Tidak diketahui` |
| Pesanan tanpa data pembayaran | 1 | Metode `Tidak ada data`, total bayar kosong |
| Pesanan tanpa item | 775 | Dipertahankan, `pesanan_sah` = false |
| Urutan tanggal tidak masuk akal | 189 | Dipertahankan, ditandai `anomali_tanggal` |
| Pesanan delivered tanpa tanggal tiba | 8 | Status terlambat dikosongkan |

## Definisi

- **Pesanan sah:** punya item dan statusnya bukan `canceled` atau `unavailable`. Ada 98.199 pesanan sah.
- **Pendapatan:** jumlah `harga` dari pesanan sah, tanpa ongkos kirim. Totalnya R$ 13.494.400,74. Ini nilai penjualan di marketplace, bukan komisi yang diterima perusahaan.
- **Terlambat:** tanggal tiba melewati tanggal estimasi. Tiba tepat di tanggal estimasi dihitung tepat waktu.
- **Telat serah:** seller menyerahkan barang ke kurir setelah batas waktu (`shipping_limit_date`).
- **Pesanan per bulan:** untuk tren dan pertumbuhan, gunakan `bulan_lengkap` = true (Januari 2017 sampai Agustus 2018). Di luar periode itu hanya ada 294 pesanan sah.

## Aturan segmen RFM

Tanggal acuan adalah sehari setelah pesanan sah terakhir. Aktif berarti membeli dalam 180 hari terakhir. Bernilai tinggi berarti masuk 20% teratas total belanja. Kuintil frequency tidak dipakai karena sekitar 97% pelanggan hanya membeli sekali.

| Segmen | Pesanan sah | Aktif | Bernilai tinggi | Pelanggan |
|---|---|---|---|---:|
| Pembeli ulang aktif | 2 atau lebih | ya | semua | 1.213 |
| Pembeli ulang, berisiko hilang | 2 atau lebih | tidak | semua | 1.674 |
| Baru bernilai tinggi | 1 | ya | ya | 6.963 |
| Pelanggan baru | 1 | ya | tidak | 29.145 |
| Bernilai tinggi, tidak aktif | 1 | tidak | ya | 10.772 |
| Sekali beli, tidak aktif | 1 | tidak | tidak | 45.216 |
| Tanpa pesanan sah | 0 | - | - | 1.113 |

Batas 180 hari dan 20% adalah pilihan analisis yang bisa diubah di fungsi `segmentasi` pada `etl/etl.py`.

## Sumber data

- **Utama:** Brazilian E-Commerce Public Dataset by Olist (Kaggle).
- **Pendukung 1:** hari libur nasional Brasil dari pustaka Python `holidays`.
- **Pendukung 2:** target penjualan simulasi di `data/target_penjualan.csv`. Target bulanan per kategori = rata-rata pendapatan bulanan Juli-Desember 2017 ditambah 25%.

## Pengujian

`etl/uji_kualitas.py` menghitung ulang total dari CSV tanpa memakai kode ETL, lalu membandingkannya dengan isi database. Hasil terakhir: 19 dari 19 uji lulus.

## Keterbatasan

- Olist tidak menyediakan data biaya, jadi profit tidak bisa dihitung dari data ini.
- Kategori `Unknown` mencakup penjualan R$ 179.535,28 dari semua item.
- Segmen dan kohort dihitung atas seluruh periode data, jadi nilainya tidak berubah ketika dashboard difilter per periode.
