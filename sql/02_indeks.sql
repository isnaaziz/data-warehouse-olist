CREATE INDEX ON dw.fakta_penjualan (waktu_key);
CREATE INDEX ON dw.fakta_penjualan (produk_key);
CREATE INDEX ON dw.fakta_penjualan (seller_key);
CREATE INDEX ON dw.fakta_pesanan (waktu_key);
CREATE INDEX ON dw.fakta_pesanan (pelanggan_key);
CREATE INDEX ON dw.fakta_pembayaran (metode_key);
ANALYZE;
