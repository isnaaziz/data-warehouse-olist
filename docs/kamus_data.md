# Kamus data

Dibuat otomatis dari komentar di database, skema `dw`.

## fakta_pembayaran

Satu baris per pembayaran; satu pesanan bisa dibayar dengan beberapa cara.

| Kolom | Tipe | Kunci | Boleh kosong | Deskripsi |
|---|---|---|---|---|
| order_id | character(32) | PK, FK ke dw.fakta_pesanan | tidak | ID pesanan |
| urutan_bayar | smallint | PK | tidak | Nomor urut pembayaran di dalam pesanan |
| waktu_key | integer | FK ke dw.dim_waktu | tidak | Tanggal pembelian |
| pelanggan_key | integer | FK ke dw.dim_pelanggan | tidak | Pelanggan |
| lokasi_key | integer | FK ke dw.dim_lokasi | tidak | Lokasi pelanggan saat memesan |
| metode_key | integer | FK ke dw.dim_metode_pembayaran | tidak | Metode bayar dan jumlah cicilan |
| pesanan_sah | boolean |  | tidak | Sama dengan fakta_pesanan.pesanan_sah |
| nilai_bayar | numeric(12,2) |  | tidak | Nilai yang dibayar (BRL), termasuk ongkos kirim |

## fakta_penjualan

Tabel fakta utama, satu baris per item pesanan.

| Kolom | Tipe | Kunci | Boleh kosong | Deskripsi |
|---|---|---|---|---|
| order_id | character(32) | PK, FK ke dw.fakta_pesanan | tidak | ID pesanan |
| nomor_item | smallint | PK | tidak | Nomor urut item di dalam pesanan |
| waktu_key | integer | FK ke dw.dim_waktu | tidak | Tanggal pembelian |
| pelanggan_key | integer | FK ke dw.dim_pelanggan | tidak | Pelanggan |
| produk_key | integer | FK ke dw.dim_produk | tidak | Produk |
| seller_key | integer | FK ke dw.dim_seller | tidak | Seller |
| lokasi_key | integer | FK ke dw.dim_lokasi | tidak | Lokasi pelanggan saat memesan |
| metode_key | integer | FK ke dw.dim_metode_pembayaran | tidak | Metode bayar utama pesanan |
| pesanan_sah | boolean |  | tidak | Sama dengan fakta_pesanan.pesanan_sah |
| batas_serah | timestamp without time zone |  | tidak | Batas waktu seller menyerahkan barang ke kurir |
| telat_serah | boolean |  | ya | Benar bila barang diserahkan ke kurir setelah batas waktu; kosong bila belum diserahkan |
| harga | numeric(10,2) |  | tidak | Harga barang (BRL), dasar perhitungan pendapatan |
| ongkir | numeric(10,2) |  | tidak | Ongkos kirim item (BRL) |

## fakta_pesanan

Satu baris per pesanan, untuk pengiriman, ulasan, AOV, dan repeat purchase.

| Kolom | Tipe | Kunci | Boleh kosong | Deskripsi |
|---|---|---|---|---|
| order_id | character(32) | PK | tidak | ID pesanan dari sumber |
| waktu_key | integer | FK ke dw.dim_waktu | tidak | Tanggal pembelian |
| pelanggan_key | integer | FK ke dw.dim_pelanggan | tidak | Pelanggan |
| lokasi_key | integer | FK ke dw.dim_lokasi | tidak | Lokasi pelanggan saat memesan |
| metode_key | integer | FK ke dw.dim_metode_pembayaran | tidak | Metode bayar utama, yaitu pembayaran dengan nilai terbesar di pesanan |
| status | text |  | tidak | Status pesanan dari sumber |
| pesanan_sah | boolean |  | tidak | Benar bila punya item dan status bukan canceled atau unavailable; dasar semua KPI penjualan |
| waktu_beli | timestamp without time zone |  | tidak | Waktu pembelian |
| waktu_dikirim | timestamp without time zone |  | ya | Waktu diserahkan ke kurir |
| waktu_tiba | timestamp without time zone |  | ya | Waktu tiba di pelanggan |
| tanggal_estimasi | date |  | tidak | Tanggal tiba yang dijanjikan |
| lama_kirim_hari | numeric(8,2) |  | ya | Hari dari pembelian sampai tiba, hanya untuk pesanan delivered |
| selisih_estimasi_hari | integer |  | ya | Tanggal tiba dikurangi tanggal estimasi, positif berarti terlambat |
| terlambat | boolean |  | ya | Benar bila tanggal tiba melewati tanggal estimasi; kosong bila belum tiba |
| anomali_tanggal | boolean |  | tidak | Benar bila urutan tanggal tidak masuk akal (dikirim sebelum dibeli atau tiba sebelum dikirim) |
| jumlah_item | integer |  | tidak | Jumlah item, 0 bila pesanan tidak punya item |
| total_harga | numeric(12,2) |  | tidak | Jumlah harga barang (BRL) |
| total_ongkir | numeric(12,2) |  | tidak | Jumlah ongkos kirim (BRL) |
| total_bayar | numeric(12,2) |  | ya | Jumlah semua pembayaran (BRL) |
| skor_ulasan | smallint |  | ya | Skor ulasan 1 sampai 5, diambil dari ulasan terbaru |
| ada_komentar | boolean |  | ya | Benar bila ulasan berisi komentar; kosong bila tidak ada ulasan |

## fakta_target

Target penjualan simulasi per kategori per bulan, dimuat dari data/target_penjualan.csv.

| Kolom | Tipe | Kunci | Boleh kosong | Deskripsi |
|---|---|---|---|---|
| tahun_bulan | character(7) | PK | tidak | Bulan target, YYYY-MM |
| kategori | text | PK | tidak | Nama kategori, sama dengan dim_produk.kategori |
| target | numeric(12,2) |  | tidak | Target pendapatan (BRL) |

## etl_log

Jumlah baris sebelum dan sesudah ETL serta waktu penyegaran terakhir.

| Kolom | Tipe | Kunci | Boleh kosong | Deskripsi |
|---|---|---|---|---|
| tabel | text | PK | tidak | Nama tabel hasil |
| baris_sumber | integer |  | ya | Jumlah baris di berkas sumber, kosong bila tabel dibentuk oleh ETL |
| baris_hasil | integer |  | tidak | Jumlah baris yang dimuat |
| catatan | text |  | ya | Penjelasan perbedaan jumlah |
| dijalankan | timestamp with time zone |  | tidak | Waktu ETL dijalankan |

## dim_lokasi

Kombinasi kode pos, kota, dan negara bagian yang dipakai pelanggan atau seller.

| Kolom | Tipe | Kunci | Boleh kosong | Deskripsi |
|---|---|---|---|---|
| lokasi_key | integer | PK | tidak | Kunci pengganti lokasi |
| kode_pos | character(5) |  | tidak | Lima digit awal kode pos, nol di depan dipertahankan |
| kota | text |  | tidak | Nama kota, huruf kecil tanpa aksen |
| negara_bagian | character(2) |  | tidak | Singkatan negara bagian Brasil, misalnya SP |
| nama_negara_bagian | text |  | tidak | Nama lengkap negara bagian |
| wilayah | text |  | tidak | Wilayah resmi: Norte, Nordeste, Centro-Oeste, Sudeste, Sul |
| lintang | double precision |  | ya | Median lintang kode pos, kosong bila tidak ada di tabel geolocation |
| bujur | double precision |  | ya | Median bujur kode pos, kosong bila tidak ada di tabel geolocation |

## dim_metode_pembayaran

Kombinasi metode bayar dan jumlah cicilan.

| Kolom | Tipe | Kunci | Boleh kosong | Deskripsi |
|---|---|---|---|---|
| metode_key | integer | PK | tidak | Kunci pengganti metode bayar, 0 = tidak ada data pembayaran |
| metode | text |  | tidak | Kartu kredit, Boleto, Voucher, Kartu debit, atau Tidak diketahui |
| jumlah_cicilan | smallint |  | tidak | Jumlah cicilan, 1 = bayar penuh |
| kelompok_cicilan | text |  | tidak | 1x, 2-3x, 4-6x, 7-10x, atau >10x |

## dim_pelanggan

Satu baris per orang (customer_unique_id), bukan per customer_id.

| Kolom | Tipe | Kunci | Boleh kosong | Deskripsi |
|---|---|---|---|---|
| pelanggan_key | integer | PK | tidak | Kunci pengganti pelanggan |
| customer_unique_id | character(32) |  | tidak | ID anonim yang tetap sama di semua pesanan orang tersebut |
| kota | text |  | tidak | Kota pada pesanan terakhir |
| negara_bagian | character(2) |  | tidak | Negara bagian pada pesanan terakhir |
| pesanan_pertama | date |  | ya | Tanggal pesanan sah pertama |
| pesanan_terakhir | date |  | ya | Tanggal pesanan sah terakhir |
| kohort | character(7) |  | ya | Bulan pesanan sah pertama, YYYY-MM |
| recency_hari | integer |  | ya | Jarak hari dari pesanan sah terakhir ke tanggal acuan |
| frequency | integer |  | tidak | Jumlah pesanan sah |
| monetary | numeric(12,2) |  | tidak | Total harga barang dari pesanan sah, tanpa ongkos kirim (BRL) |
| segmen_rfm | text |  | tidak | Segmen pelanggan berdasarkan aturan RFM di dokumentasi ETL |

## dim_produk

Satu baris per produk.

| Kolom | Tipe | Kunci | Boleh kosong | Deskripsi |
|---|---|---|---|---|
| produk_key | integer | PK | tidak | Kunci pengganti produk |
| product_id | character(32) |  | tidak | ID produk dari sumber |
| kategori_asli | text |  | ya | Nama kategori asli berbahasa Portugis, kosong bila tidak ada di sumber |
| kategori | text |  | tidak | Nama kategori berbahasa Inggris yang sudah dirapikan, atau Unknown |
| berat_gram | integer |  | ya | Berat (gram), nilai 0 dianggap kosong |
| panjang_cm | integer |  | ya | Panjang (cm) |
| tinggi_cm | integer |  | ya | Tinggi (cm) |
| lebar_cm | integer |  | ya | Lebar (cm) |
| volume_cm3 | integer |  | ya | Panjang x tinggi x lebar |
| jumlah_foto | integer |  | ya | Jumlah foto produk |

## dim_seller

Satu baris per seller.

| Kolom | Tipe | Kunci | Boleh kosong | Deskripsi |
|---|---|---|---|---|
| seller_key | integer | PK | tidak | Kunci pengganti seller |
| seller_id | character(32) |  | tidak | ID seller dari sumber |
| lokasi_key | integer | FK ke dw.dim_lokasi | tidak | Lokasi seller |
| kota | text |  | tidak | Kota seller |
| negara_bagian | character(2) |  | tidak | Negara bagian seller |

## dim_waktu

Kalender harian, satu baris per tanggal.

| Kolom | Tipe | Kunci | Boleh kosong | Deskripsi |
|---|---|---|---|---|
| waktu_key | integer | PK | tidak | Kunci tanggal berformat YYYYMMDD |
| tanggal | date |  | tidak | Tanggal kalender |
| tahun | smallint |  | tidak | Tahun |
| kuartal | smallint |  | tidak | Kuartal 1 sampai 4 |
| bulan | smallint |  | tidak | Nomor bulan 1 sampai 12 |
| nama_bulan | text |  | tidak | Nama bulan dalam bahasa Indonesia |
| tahun_bulan | character(7) |  | tidak | Tahun dan bulan, YYYY-MM |
| hari_ke | smallint |  | tidak | Hari dalam minggu, 1 = Senin sampai 7 = Minggu |
| nama_hari | text |  | tidak | Nama hari dalam bahasa Indonesia |
| akhir_pekan | boolean |  | tidak | Benar bila Sabtu atau Minggu |
| hari_libur | boolean |  | tidak | Benar bila hari libur nasional Brasil (sumber pendukung) |
| nama_libur | text |  | ya | Nama hari libur nasional, kosong bila bukan libur |
| bulan_lengkap | boolean |  | tidak | Benar untuk Januari 2017 sampai Agustus 2018, periode yang datanya utuh untuk analisis tren |
