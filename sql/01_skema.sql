-- Data warehouse Nusa Market (sumber: Olist). Skema dw = star schema.
DROP SCHEMA IF EXISTS dw CASCADE;
CREATE SCHEMA dw;

CREATE TABLE dw.dim_waktu (
  waktu_key    integer PRIMARY KEY,
  tanggal      date NOT NULL UNIQUE,
  tahun        smallint NOT NULL,
  kuartal      smallint NOT NULL,
  bulan        smallint NOT NULL,
  nama_bulan   text NOT NULL,
  tahun_bulan  char(7) NOT NULL,
  hari_ke      smallint NOT NULL,
  nama_hari    text NOT NULL,
  akhir_pekan  boolean NOT NULL,
  hari_libur   boolean NOT NULL,
  nama_libur   text,
  bulan_lengkap boolean NOT NULL
);
COMMENT ON TABLE dw.dim_waktu IS 'Kalender harian, satu baris per tanggal';
COMMENT ON COLUMN dw.dim_waktu.waktu_key IS 'Kunci tanggal berformat YYYYMMDD';
COMMENT ON COLUMN dw.dim_waktu.tanggal IS 'Tanggal kalender';
COMMENT ON COLUMN dw.dim_waktu.tahun IS 'Tahun';
COMMENT ON COLUMN dw.dim_waktu.kuartal IS 'Kuartal 1 sampai 4';
COMMENT ON COLUMN dw.dim_waktu.bulan IS 'Nomor bulan 1 sampai 12';
COMMENT ON COLUMN dw.dim_waktu.nama_bulan IS 'Nama bulan dalam bahasa Indonesia';
COMMENT ON COLUMN dw.dim_waktu.tahun_bulan IS 'Tahun dan bulan, YYYY-MM';
COMMENT ON COLUMN dw.dim_waktu.hari_ke IS 'Hari dalam minggu, 1 = Senin sampai 7 = Minggu';
COMMENT ON COLUMN dw.dim_waktu.nama_hari IS 'Nama hari dalam bahasa Indonesia';
COMMENT ON COLUMN dw.dim_waktu.akhir_pekan IS 'Benar bila Sabtu atau Minggu';
COMMENT ON COLUMN dw.dim_waktu.hari_libur IS 'Benar bila hari libur nasional Brasil (sumber pendukung)';
COMMENT ON COLUMN dw.dim_waktu.nama_libur IS 'Nama hari libur nasional, kosong bila bukan libur';
COMMENT ON COLUMN dw.dim_waktu.bulan_lengkap IS 'Benar untuk Januari 2017 sampai Agustus 2018, periode yang datanya utuh untuk analisis tren';

CREATE TABLE dw.dim_lokasi (
  lokasi_key   integer PRIMARY KEY,
  kode_pos     char(5) NOT NULL,
  kota         text NOT NULL,
  negara_bagian char(2) NOT NULL,
  nama_negara_bagian text NOT NULL,
  wilayah      text NOT NULL,
  lintang      double precision,
  bujur        double precision,
  UNIQUE (kode_pos, kota, negara_bagian)
);
COMMENT ON TABLE dw.dim_lokasi IS 'Kombinasi kode pos, kota, dan negara bagian yang dipakai pelanggan atau seller';
COMMENT ON COLUMN dw.dim_lokasi.lokasi_key IS 'Kunci pengganti lokasi';
COMMENT ON COLUMN dw.dim_lokasi.kode_pos IS 'Lima digit awal kode pos, nol di depan dipertahankan';
COMMENT ON COLUMN dw.dim_lokasi.kota IS 'Nama kota, huruf kecil tanpa aksen';
COMMENT ON COLUMN dw.dim_lokasi.negara_bagian IS 'Singkatan negara bagian Brasil, misalnya SP';
COMMENT ON COLUMN dw.dim_lokasi.nama_negara_bagian IS 'Nama lengkap negara bagian';
COMMENT ON COLUMN dw.dim_lokasi.wilayah IS 'Wilayah resmi: Norte, Nordeste, Centro-Oeste, Sudeste, Sul';
COMMENT ON COLUMN dw.dim_lokasi.lintang IS 'Median lintang kode pos, kosong bila tidak ada di tabel geolocation';
COMMENT ON COLUMN dw.dim_lokasi.bujur IS 'Median bujur kode pos, kosong bila tidak ada di tabel geolocation';

CREATE TABLE dw.dim_pelanggan (
  pelanggan_key integer PRIMARY KEY,
  customer_unique_id char(32) NOT NULL UNIQUE,
  kota         text NOT NULL,
  negara_bagian char(2) NOT NULL,
  pesanan_pertama date,
  pesanan_terakhir date,
  kohort       char(7),
  recency_hari integer,
  frequency    integer NOT NULL,
  monetary     numeric(12,2) NOT NULL,
  segmen_rfm   text NOT NULL
);
COMMENT ON TABLE dw.dim_pelanggan IS 'Satu baris per orang (customer_unique_id), bukan per customer_id';
COMMENT ON COLUMN dw.dim_pelanggan.pelanggan_key IS 'Kunci pengganti pelanggan';
COMMENT ON COLUMN dw.dim_pelanggan.customer_unique_id IS 'ID anonim yang tetap sama di semua pesanan orang tersebut';
COMMENT ON COLUMN dw.dim_pelanggan.kota IS 'Kota pada pesanan terakhir';
COMMENT ON COLUMN dw.dim_pelanggan.negara_bagian IS 'Negara bagian pada pesanan terakhir';
COMMENT ON COLUMN dw.dim_pelanggan.pesanan_pertama IS 'Tanggal pesanan sah pertama';
COMMENT ON COLUMN dw.dim_pelanggan.pesanan_terakhir IS 'Tanggal pesanan sah terakhir';
COMMENT ON COLUMN dw.dim_pelanggan.kohort IS 'Bulan pesanan sah pertama, YYYY-MM';
COMMENT ON COLUMN dw.dim_pelanggan.recency_hari IS 'Jarak hari dari pesanan sah terakhir ke tanggal acuan';
COMMENT ON COLUMN dw.dim_pelanggan.frequency IS 'Jumlah pesanan sah';
COMMENT ON COLUMN dw.dim_pelanggan.monetary IS 'Total harga barang dari pesanan sah, tanpa ongkos kirim (BRL)';
COMMENT ON COLUMN dw.dim_pelanggan.segmen_rfm IS 'Segmen pelanggan berdasarkan aturan RFM di dokumentasi ETL';

CREATE TABLE dw.dim_produk (
  produk_key   integer PRIMARY KEY,
  product_id   char(32) NOT NULL UNIQUE,
  kategori_asli text,
  kategori     text NOT NULL,
  berat_gram   integer,
  panjang_cm   integer,
  tinggi_cm    integer,
  lebar_cm     integer,
  volume_cm3   integer,
  jumlah_foto  integer
);
COMMENT ON TABLE dw.dim_produk IS 'Satu baris per produk';
COMMENT ON COLUMN dw.dim_produk.produk_key IS 'Kunci pengganti produk';
COMMENT ON COLUMN dw.dim_produk.product_id IS 'ID produk dari sumber';
COMMENT ON COLUMN dw.dim_produk.kategori_asli IS 'Nama kategori asli berbahasa Portugis, kosong bila tidak ada di sumber';
COMMENT ON COLUMN dw.dim_produk.kategori IS 'Nama kategori berbahasa Inggris yang sudah dirapikan, atau Unknown';
COMMENT ON COLUMN dw.dim_produk.berat_gram IS 'Berat (gram), nilai 0 dianggap kosong';
COMMENT ON COLUMN dw.dim_produk.panjang_cm IS 'Panjang (cm)';
COMMENT ON COLUMN dw.dim_produk.tinggi_cm IS 'Tinggi (cm)';
COMMENT ON COLUMN dw.dim_produk.lebar_cm IS 'Lebar (cm)';
COMMENT ON COLUMN dw.dim_produk.volume_cm3 IS 'Panjang x tinggi x lebar';
COMMENT ON COLUMN dw.dim_produk.jumlah_foto IS 'Jumlah foto produk';

CREATE TABLE dw.dim_seller (
  seller_key   integer PRIMARY KEY,
  seller_id    char(32) NOT NULL UNIQUE,
  lokasi_key   integer NOT NULL REFERENCES dw.dim_lokasi,
  kota         text NOT NULL,
  negara_bagian char(2) NOT NULL
);
COMMENT ON TABLE dw.dim_seller IS 'Satu baris per seller';
COMMENT ON COLUMN dw.dim_seller.seller_key IS 'Kunci pengganti seller';
COMMENT ON COLUMN dw.dim_seller.seller_id IS 'ID seller dari sumber';
COMMENT ON COLUMN dw.dim_seller.lokasi_key IS 'Lokasi seller';
COMMENT ON COLUMN dw.dim_seller.kota IS 'Kota seller';
COMMENT ON COLUMN dw.dim_seller.negara_bagian IS 'Negara bagian seller';

CREATE TABLE dw.dim_metode_pembayaran (
  metode_key   integer PRIMARY KEY,
  metode       text NOT NULL,
  jumlah_cicilan smallint NOT NULL,
  kelompok_cicilan text NOT NULL,
  UNIQUE (metode, jumlah_cicilan)
);
COMMENT ON TABLE dw.dim_metode_pembayaran IS 'Kombinasi metode bayar dan jumlah cicilan';
COMMENT ON COLUMN dw.dim_metode_pembayaran.metode_key IS 'Kunci pengganti metode bayar, 0 = tidak ada data pembayaran';
COMMENT ON COLUMN dw.dim_metode_pembayaran.metode IS 'Kartu kredit, Boleto, Voucher, Kartu debit, atau Tidak diketahui';
COMMENT ON COLUMN dw.dim_metode_pembayaran.jumlah_cicilan IS 'Jumlah cicilan, 1 = bayar penuh';
COMMENT ON COLUMN dw.dim_metode_pembayaran.kelompok_cicilan IS '1x, 2-3x, 4-6x, 7-10x, atau >10x';

CREATE TABLE dw.fakta_pesanan (
  order_id     char(32) PRIMARY KEY,
  waktu_key    integer NOT NULL REFERENCES dw.dim_waktu,
  pelanggan_key integer NOT NULL REFERENCES dw.dim_pelanggan,
  lokasi_key   integer NOT NULL REFERENCES dw.dim_lokasi,
  metode_key   integer NOT NULL REFERENCES dw.dim_metode_pembayaran,
  status       text NOT NULL,
  pesanan_sah  boolean NOT NULL,
  waktu_beli   timestamp NOT NULL,
  waktu_dikirim timestamp,
  waktu_tiba   timestamp,
  tanggal_estimasi date NOT NULL,
  lama_kirim_hari numeric(8,2),
  selisih_estimasi_hari integer,
  terlambat    boolean,
  anomali_tanggal boolean NOT NULL,
  jumlah_item  integer NOT NULL,
  total_harga  numeric(12,2) NOT NULL,
  total_ongkir numeric(12,2) NOT NULL,
  total_bayar  numeric(12,2),
  skor_ulasan  smallint CHECK (skor_ulasan BETWEEN 1 AND 5),
  ada_komentar boolean
);
COMMENT ON TABLE dw.fakta_pesanan IS 'Satu baris per pesanan, untuk pengiriman, ulasan, AOV, dan repeat purchase';
COMMENT ON COLUMN dw.fakta_pesanan.order_id IS 'ID pesanan dari sumber';
COMMENT ON COLUMN dw.fakta_pesanan.waktu_key IS 'Tanggal pembelian';
COMMENT ON COLUMN dw.fakta_pesanan.pelanggan_key IS 'Pelanggan';
COMMENT ON COLUMN dw.fakta_pesanan.lokasi_key IS 'Lokasi pelanggan saat memesan';
COMMENT ON COLUMN dw.fakta_pesanan.metode_key IS 'Metode bayar utama, yaitu pembayaran dengan nilai terbesar di pesanan';
COMMENT ON COLUMN dw.fakta_pesanan.status IS 'Status pesanan dari sumber';
COMMENT ON COLUMN dw.fakta_pesanan.pesanan_sah IS 'Benar bila punya item dan status bukan canceled atau unavailable; dasar semua KPI penjualan';
COMMENT ON COLUMN dw.fakta_pesanan.waktu_beli IS 'Waktu pembelian';
COMMENT ON COLUMN dw.fakta_pesanan.waktu_dikirim IS 'Waktu diserahkan ke kurir';
COMMENT ON COLUMN dw.fakta_pesanan.waktu_tiba IS 'Waktu tiba di pelanggan';
COMMENT ON COLUMN dw.fakta_pesanan.tanggal_estimasi IS 'Tanggal tiba yang dijanjikan';
COMMENT ON COLUMN dw.fakta_pesanan.lama_kirim_hari IS 'Hari dari pembelian sampai tiba, hanya untuk pesanan delivered';
COMMENT ON COLUMN dw.fakta_pesanan.selisih_estimasi_hari IS 'Tanggal tiba dikurangi tanggal estimasi, positif berarti terlambat';
COMMENT ON COLUMN dw.fakta_pesanan.terlambat IS 'Benar bila tanggal tiba melewati tanggal estimasi; kosong bila belum tiba';
COMMENT ON COLUMN dw.fakta_pesanan.anomali_tanggal IS 'Benar bila urutan tanggal tidak masuk akal (dikirim sebelum dibeli atau tiba sebelum dikirim)';
COMMENT ON COLUMN dw.fakta_pesanan.jumlah_item IS 'Jumlah item, 0 bila pesanan tidak punya item';
COMMENT ON COLUMN dw.fakta_pesanan.total_harga IS 'Jumlah harga barang (BRL)';
COMMENT ON COLUMN dw.fakta_pesanan.total_ongkir IS 'Jumlah ongkos kirim (BRL)';
COMMENT ON COLUMN dw.fakta_pesanan.total_bayar IS 'Jumlah semua pembayaran (BRL)';
COMMENT ON COLUMN dw.fakta_pesanan.skor_ulasan IS 'Skor ulasan 1 sampai 5, diambil dari ulasan terbaru';
COMMENT ON COLUMN dw.fakta_pesanan.ada_komentar IS 'Benar bila ulasan berisi komentar; kosong bila tidak ada ulasan';

CREATE TABLE dw.fakta_penjualan (
  order_id     char(32) NOT NULL REFERENCES dw.fakta_pesanan,
  nomor_item   smallint NOT NULL,
  waktu_key    integer NOT NULL REFERENCES dw.dim_waktu,
  pelanggan_key integer NOT NULL REFERENCES dw.dim_pelanggan,
  produk_key   integer NOT NULL REFERENCES dw.dim_produk,
  seller_key   integer NOT NULL REFERENCES dw.dim_seller,
  lokasi_key   integer NOT NULL REFERENCES dw.dim_lokasi,
  metode_key   integer NOT NULL REFERENCES dw.dim_metode_pembayaran,
  pesanan_sah  boolean NOT NULL,
  batas_serah  timestamp NOT NULL,
  telat_serah  boolean,
  harga        numeric(10,2) NOT NULL CHECK (harga >= 0),
  ongkir       numeric(10,2) NOT NULL CHECK (ongkir >= 0),
  PRIMARY KEY (order_id, nomor_item)
);
COMMENT ON TABLE dw.fakta_penjualan IS 'Tabel fakta utama, satu baris per item pesanan';
COMMENT ON COLUMN dw.fakta_penjualan.order_id IS 'ID pesanan';
COMMENT ON COLUMN dw.fakta_penjualan.nomor_item IS 'Nomor urut item di dalam pesanan';
COMMENT ON COLUMN dw.fakta_penjualan.waktu_key IS 'Tanggal pembelian';
COMMENT ON COLUMN dw.fakta_penjualan.pelanggan_key IS 'Pelanggan';
COMMENT ON COLUMN dw.fakta_penjualan.produk_key IS 'Produk';
COMMENT ON COLUMN dw.fakta_penjualan.seller_key IS 'Seller';
COMMENT ON COLUMN dw.fakta_penjualan.lokasi_key IS 'Lokasi pelanggan saat memesan';
COMMENT ON COLUMN dw.fakta_penjualan.metode_key IS 'Metode bayar utama pesanan';
COMMENT ON COLUMN dw.fakta_penjualan.pesanan_sah IS 'Sama dengan fakta_pesanan.pesanan_sah';
COMMENT ON COLUMN dw.fakta_penjualan.batas_serah IS 'Batas waktu seller menyerahkan barang ke kurir';
COMMENT ON COLUMN dw.fakta_penjualan.telat_serah IS 'Benar bila barang diserahkan ke kurir setelah batas waktu; kosong bila belum diserahkan';
COMMENT ON COLUMN dw.fakta_penjualan.harga IS 'Harga barang (BRL), dasar perhitungan pendapatan';
COMMENT ON COLUMN dw.fakta_penjualan.ongkir IS 'Ongkos kirim item (BRL)';

CREATE TABLE dw.fakta_pembayaran (
  order_id     char(32) NOT NULL REFERENCES dw.fakta_pesanan,
  urutan_bayar smallint NOT NULL,
  waktu_key    integer NOT NULL REFERENCES dw.dim_waktu,
  pelanggan_key integer NOT NULL REFERENCES dw.dim_pelanggan,
  lokasi_key   integer NOT NULL REFERENCES dw.dim_lokasi,
  metode_key   integer NOT NULL REFERENCES dw.dim_metode_pembayaran,
  pesanan_sah  boolean NOT NULL,
  nilai_bayar  numeric(12,2) NOT NULL CHECK (nilai_bayar >= 0),
  PRIMARY KEY (order_id, urutan_bayar)
);
COMMENT ON TABLE dw.fakta_pembayaran IS 'Satu baris per pembayaran; satu pesanan bisa dibayar dengan beberapa cara';
COMMENT ON COLUMN dw.fakta_pembayaran.order_id IS 'ID pesanan';
COMMENT ON COLUMN dw.fakta_pembayaran.urutan_bayar IS 'Nomor urut pembayaran di dalam pesanan';
COMMENT ON COLUMN dw.fakta_pembayaran.waktu_key IS 'Tanggal pembelian';
COMMENT ON COLUMN dw.fakta_pembayaran.pelanggan_key IS 'Pelanggan';
COMMENT ON COLUMN dw.fakta_pembayaran.lokasi_key IS 'Lokasi pelanggan saat memesan';
COMMENT ON COLUMN dw.fakta_pembayaran.metode_key IS 'Metode bayar dan jumlah cicilan';
COMMENT ON COLUMN dw.fakta_pembayaran.pesanan_sah IS 'Sama dengan fakta_pesanan.pesanan_sah';
COMMENT ON COLUMN dw.fakta_pembayaran.nilai_bayar IS 'Nilai yang dibayar (BRL), termasuk ongkos kirim';

CREATE TABLE dw.fakta_target (
  tahun_bulan  char(7) NOT NULL,
  kategori     text NOT NULL,
  target       numeric(12,2) NOT NULL CHECK (target > 0),
  PRIMARY KEY (tahun_bulan, kategori)
);
COMMENT ON TABLE dw.fakta_target IS 'Target penjualan simulasi per kategori per bulan, dimuat dari data/target_penjualan.csv';
COMMENT ON COLUMN dw.fakta_target.tahun_bulan IS 'Bulan target, YYYY-MM';
COMMENT ON COLUMN dw.fakta_target.kategori IS 'Nama kategori, sama dengan dim_produk.kategori';
COMMENT ON COLUMN dw.fakta_target.target IS 'Target pendapatan (BRL)';

CREATE TABLE dw.etl_log (
  tabel text PRIMARY KEY, baris_sumber integer, baris_hasil integer NOT NULL, catatan text, dijalankan timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE dw.etl_log IS 'Jumlah baris sebelum dan sesudah ETL serta waktu penyegaran terakhir';
COMMENT ON COLUMN dw.etl_log.tabel IS 'Nama tabel hasil';
COMMENT ON COLUMN dw.etl_log.baris_sumber IS 'Jumlah baris di berkas sumber, kosong bila tabel dibentuk oleh ETL';
COMMENT ON COLUMN dw.etl_log.baris_hasil IS 'Jumlah baris yang dimuat';
COMMENT ON COLUMN dw.etl_log.catatan IS 'Penjelasan perbedaan jumlah';
COMMENT ON COLUMN dw.etl_log.dijalankan IS 'Waktu ETL dijalankan';
