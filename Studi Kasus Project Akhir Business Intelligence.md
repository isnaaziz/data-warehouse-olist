# **Studi Kasus Project Akhir Business Intelligence** 

_Analisis Kinerja Penjualan dan Retensi Pelanggan E-Commerce Berbasis Data Warehouse dan Dashboard Interaktif_ 

# **1. Gambaran Umum** 

Project akhir ini meminta mahasiswa menjalankan siklus BI secara utuh: mengidentifikasi masalah bisnis, mengumpulkan data dari beberapa sumber, membangun data warehouse sederhana (ETL), menganalisis, memvisualisasikan, dan menyajikan hasilnya dalam dashboard yang dipakai untuk mengambil keputusan manajemen. 

# **Capaian pembelajaran yang diuji:** 

- Merumuskan kebutuhan informasi dan KPI dari masalah bisnis. 

- Mengintegrasikan dan membersihkan data dari banyak tabel atau sumber (ETL). 

- Merancang model data dimensional (star schema). 

- Membuat visualisasi yang tepat guna dan tidak menyesatkan. 

- Menyusun dashboard interaktif dan rekomendasi keputusan berbasis data. 

# **2. Latar Belakang Kasus** 

**Nusa Market** adalah perusahaan e-commerce marketplace yang menghubungkan ribuan penjual (seller) dengan pelanggan di banyak wilayah. Dalam dua tahun terakhir, jumlah pesanan naik, tetapi manajemen mengamati beberapa gejala: 

- Pertumbuhan pendapatan tidak sebanding dengan pertumbuhan jumlah pesanan. 

- Sebagian besar pelanggan hanya membeli satu kali dan tidak kembali. 

- Keluhan keterlambatan pengiriman dan ulasan rendah meningkat di beberapa wilayah. 

- Belum ada satu tampilan terpadu yang dapat dipakai direksi untuk memantau kinerja. 

Sebagai **tim analis BI** , mahasiswa diminta membangun solusi BI yang menjawab pertanyaan manajemen dan merekomendasikan tindakan. 

# **3. Rumusan Masalah Bisnis** 

1. Kategori produk, wilayah, dan periode mana yang menyumbang pendapatan dan profit terbesar, dan mana yang menurun? 

2. Seberapa besar tingkat pelanggan yang kembali membeli (repeat purchase), dan segmen pelanggan mana yang paling bernilai? 

3. Apakah keterlambatan pengiriman berhubungan dengan skor ulasan pelanggan? 

4. Seller mana yang berkinerja baik dan mana yang perlu dibina atau dievaluasi? 

5. Metode pembayaran dan cicilan apa yang dominan, dan bagaimana pengaruhnya terhadap nilai transaksi? 

# **4. Sumber Data** 

# **4.1 Sumber utama (wajib)** 

**Brazilian E-Commerce Public Dataset by Olist** https://www.kaggle.com/datasets/olistbr/brazilianecommerce?resource=download (tersedia di Kaggle). Dataset ini berisi sekitar 100 ribu pesanan periode 2016 sampai 2018 dalam beberapa tabel relasional: 

|**Tabel**|**Isi utama**|**Peran dalam model**|
|---|---|---|
|orders|status pesanan, tanggal beli, kirim, tiba,<br>estimasi tiba|Fact (header)|
|order_items|produk, seller, harga, ongkos kirim|Fact (detail)|
|order_payments|metode bayar, jumlah cicilan, nilai bayar|Fact|
|order_reviews|skor ulasan 1 sampai 5, komentar|Fact|
|customers|ID pelanggan, kota, negara bagian|Dimensi Pelanggan|
|products|kategori, ukuran, berat|Dimensi Produk|
|sellers|ID seller, kota, negara bagian|Dimensi Seller|
|geolocation|kode pos, koordinat|Dimensi Lokasi<br>(opsional)|
|product_category_name_translatio<br>n|terjemahan nama kategori|Referensi|



# **4.2 Sumber pendukung (pilih minimal satu)** 

- Data kalender hari libur nasional untuk melihat pengaruh musim dan hari besar terhadap penjualan. 

- Data kurs atau indeks ekonomi publik untuk konteks daya beli. 

- Data tambahan buatan mahasiswa (misalnya target penjualan per kategori dalam file Excel atau CSV) untuk membandingkan realisasi dengan target. 

# **4.3 Alternatif dataset (jika dosen ingin variasi antar kelompok)** 

- Superstore Sales (penjualan retail dan profit). 

- Online Retail (UCI Machine Learning Repository, transaksi retail Inggris). 

- Data pendaftaran atau akademik kampus yang sudah dianonimkan, untuk kasus BI pendidikan. 

Catatan: periksa kembali ketersediaan, lisensi, dan ketentuan penggunaan tiap dataset sebelum dipakai, serta pastikan tidak ada data pribadi yang tidak dianonimkan. 

# **5. Tahapan Pengerjaan** 

# **Tahap 1: Analisis kebutuhan dan KPI** 

Turunkan rumusan masalah menjadi kebutuhan informasi dan KPI. Contoh KPI minimal: 

- Total pendapatan, jumlah pesanan, dan Average Order Value (AOV). 

- Pertumbuhan pendapatan bulanan (MoM) dan tahunan (YoY). 

- Repeat purchase rate dan jumlah pelanggan aktif. 

- On-time delivery rate dan rata-rata hari keterlambatan. 

- Rata-rata skor ulasan. 

- Kontribusi 10 kategori produk dan 10 seller teratas. 

# **Tahap 2: Perancangan data warehouse** 

Buat model **star schema** dengan: 

- Tabel fakta: penjualan (granularitas satu baris per item pesanan). 

- Dimensi: Waktu, Pelanggan, Produk, Seller, Lokasi, Metode Pembayaran. 

- Diagram model data dan kamus data (nama kolom, tipe, deskripsi). 

# **Tahap 3: ETL dan kualitas data** 

- **Extract:** muat seluruh file sumber. 

- **Transform:** bersihkan nilai kosong, duplikat, dan tipe data; standarkan nama kategori; hitung kolom turunan (lama pengiriman, selisih estimasi, status terlambat, segmen pelanggan). 

- **Load:** simpan ke database atau data mart (misalnya PostgreSQL, MySQL, SQLite, atau file terstruktur). 

- Dokumentasikan aturan pembersihan dan jumlah data sebelum dan sesudah proses. 

# **Tahap 4: Analisis dan visualisasi** 

Buat analisis deskriptif dan diagnostik, dengan tambahan analisis lanjutan (opsional untuk nilai ekstra): segmentasi RFM, analisis kohort retensi, atau peramalan penjualan sederhana. 

# **Tahap 5: Dashboard dan rekomendasi keputusan** 

Susun dashboard interaktif dan rumuskan rekomendasi yang didukung angka. 

# **6. Visualisasi Minimal yang Wajib Dihasilkan** 

|**No **|**Visualisasi**|**Jenis grafik yang**<br>**disarankan**|**Keputusan yang didukung**|
|---|---|---|---|
|1|Tren pendapatan dan jumlah pesanan<br>per bulan|Line chart|Perencanaan stok dan<br>promosi musiman|
|2|Kontribusi pendapatan per kategori|Bar chart terurut,|Prioritas kategori yang|



||produk|treemap|diperkuat|
|---|---|---|---|
|3|Sebaran penjualan per wilayah|Peta (choropleth) atau<br>bar chart|Ekspansi logistik dan<br>pemasaran wilayah|
|4|Segmentasi pelanggan (RFM)|Scatter atau tabel<br>segmen|Program loyalitas dan retensi|
|5|Retensi pelanggan per kohort|Heatmap kohort|Evaluasi efektivitas retensi|
|6|Hubungan keterlambatan pengiriman<br>dan skor ulasan|Boxplot atau bar chart|Perbaikan layanan logistik|
|7|Peringkat dan kinerja seller|Bar chart, tabel dengan<br>indikator|Pembinaan atau evaluasi<br>seller|
|8|Komposisi metode pembayaran dan<br>cicilan|Donut atau stacked bar|Kebijakan promosi<br>pembayaran|
|9|Realisasi versus target|Bullet chart atau gauge|Pemantauan kinerja<br>manajemen|



**Kaidah visualisasi:** setiap grafik memiliki judul yang menyatakan pesan (insight), satuan jelas, warna konsisten, tidak memakai grafik 3D atau pie chart dengan terlalu banyak irisan, dan disertai satu kalimat interpretasi. 

# **7. Spesifikasi Dashboard** 

Dashboard dibangun dengan salah satu alat berikut: Power BI, Tableau Public, Looker Studio, Metabase, Apache Superset, atau Python (Streamlit atau Dash). 

# **Persyaratan:** 

- **Halaman Ringkasan Eksekutif:** kartu KPI (pendapatan, pesanan, AOV, repeat rate, on-time rate, skor ulasan) beserta perbandingan periode sebelumnya. 

- **Halaman Penjualan:** tren, kategori, dan wilayah. 

- **Halaman Pelanggan:** segmentasi RFM dan retensi. 

- **Halaman Operasional:** pengiriman, ulasan, dan kinerja seller. 

- **Interaktivitas:** minimal filter periode, wilayah, dan kategori; fitur drill-down atau tooltip. 

- **Penyegaran data:** jelaskan cara data diperbarui (manual atau terjadwal) dan kapan terakhir diperbarui. 

- **Keterbacaan:** tata letak rapi, hierarki informasi jelas, dan dapat dipahami manajer non-teknis dalam waktu singkat. 

- **Akses:** tautan dashboard publik atau berkas dashboard beserta tangkapan layar tiap halaman. 

# **8. Skenario Pengambilan Keputusan** 

Pada bagian akhir laporan, setiap kelompok wajib menyajikan **minimal tiga rekomendasi keputusan** dengan format berikut: 

|**Temuan (didukung data)**|**Keputusan yang**<br>**direkomendasikan**|**Dampak yang**<br>**diharapkan**|**Indikator**<br>**keberhasilan**|
|---|---|---|---|
|Contoh: pelanggan dengan<br>keterlambatan lebih dari 5 hari<br>memberi skor ulasan jauh lebih<br>rendah|Renegosiasi SLA dengan<br>mitra logistik di wilayah<br>bermasalah|Skor ulasan<br>naik, keluhan<br>turun|On-time rate naik<br>dari X% ke Y%|



# **9. Luaran yang Dikumpulkan** 

1. **Laporan** (maksimal 25 halaman): latar belakang, kebutuhan informasi dan KPI, sumber data, model data, proses ETL, hasil analisis, rekomendasi, dan keterbatasan. 

2. **Data warehouse atau data mart** beserta skrip ETL dan kamus data. 

3. **Dashboard interaktif** dengan tautan atau berkas. 

~~4.~~ **~~Video demonstrasi~~** ~~singkat (maksimal 7 menit) atau presentasi langsung.~~ 

5. **Slide presentasi** (maksimal 15 slide). 

# **10. Jadwal yang Disarankan (6 Minggu)** 

|**Mingg**<br>**u**|**Kegiatan**|
|---|---|
|1|Pembentukan kelompok, pemahaman kasus, kebutuhan informasi dan KPI|
|2|Eksplorasi data, perancangan star schema|
|3|ETL dan pemeriksaan kualitas data|
|4|Analisis dan pembuatan visualisasi|
|5|Pembangunan dashboard dan penyusunan rekomendasi|
|6|Finalisasi, presentasi, dan tanya jawab|



# **11. Rubrik Penilaian** 

|**Komponen**|**Bobot**|
|---|---|
|Perumusan masalah, kebutuhan informasi, dan KPI|10%|



|Model data dan kualitas proses ETL|20%|
|---|---|
|Kualitas analisis dan visualisasi|20%|
|Dashboard (fungsi, interaktivitas, desain)|20%|
|Rekomendasi keputusan berbasis data|20%|
|Laporan, presentasi, dan kerja sama tim|10%|



**Kriteria nilai tinggi:** data terintegrasi dari lebih dari satu tabel atau sumber, KPI terdefinisi jelas, setiap grafik berujung pada keputusan nyata, dan keterbatasan data dibahas secara jujur. 

# **12. Catatan untuk Dosen** 

- Kasus dapat diubah menjadi kasus kampus (misalnya konversi pendaftar atau retensi mahasiswa) bila dosen ingin memakai data internal yang telah dianonimkan. 

- Tingkat kesulitan dapat disesuaikan: untuk kelas S1, cukup tiga halaman dashboard tanpa analisis kohort; untuk S2, wajibkan RFM, kohort, dan peramalan. 

- Sediakan contoh dashboard referensi dan template laporan agar standar antar kelompok seragam. 

