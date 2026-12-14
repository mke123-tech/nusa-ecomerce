# Panduan Video Demonstrasi (15 Menit) – NusaCommerce

## Persiapan Sebelum Merekam
1. Buka terminal di folder proyek, aktifkan virtual environment, jalankan `python main.py`.
2. Buka `http://127.0.0.1:5000` di browser.
3. Buka VS Code berisi folder proyek dan file `data/app_data.json`.
4. (Opsional) Simpan salinan `data/app_data.json` agar data bisa dikembalikan setelah latihan.
5. Siapkan terminal kedua untuk menjalankan pengujian.

## Susunan Materi

| Waktu | Bagian | Yang ditampilkan / dijelaskan |
|---|---|---|
| 00:00 – 00:45 | **Pembukaan** | Salam, perkenalan tim, dan pengenalan aplikasi NusaCommerce (E-Commerce Inventory & Order Processing System). |
| 00:45 – 01:45 | **Perkenalan aplikasi** | Tujuan NusaCommerce, teknologi (Python, Flask, HTML/CSS/JS, JSON), dua peran: Admin dan Customer. Tunjukkan halaman beranda. |
| 01:45 – 03:00 | **Struktur folder** | Buka VS Code: `models/` (base, domain, services), `exceptions/`, `storage/`, `data/`, `templates/`, `static/`, `main.py`. Tekankan `main.py` hanya routing; logika bisnis ada di `models/`. |
| 03:00 – 04:30 | **Class diagram** | Buka `documentation/class_diagram.md`. Jelaskan PaymentGateway → CreditCardPayment/EWalletPayment (inheritance), Order ◆ OrderItem (composition), Order ◇ Customer/Product (aggregation). |
| 04:30 – 06:30 | **Pengelolaan produk (Admin)** | Login Admin (`admin123`). Tambah produk biasa. Tambah produk dengan **Diskon 20%** → jelaskan `create_discounted_product()`. Edit produk, ubah harga, tambah/kurangi stok. Coba harga **-100** → muncul pesan "Harga produk tidak boleh negatif" (setter/encapsulation). Hapus produk. Tunjukkan halaman Pelanggan. |
| 06:30 – 08:30 | **Transaksi (Customer)** | Keluar, login sebagai Budi Santoso (atau daftar pelanggan baru). Isi jumlah Mouse 2 dan Keyboard 1 → **Lanjut ke Checkout**. Tunjukkan subtotal, pajak 11% (`calculate_tax()`), total. Jelaskan harga dihitung ulang di server. |
| 08:30 – 10:00 | **Pembayaran** | Pilih **E-Wallet** → **Bayar Sekarang** → halaman hasil transaksi (kode `EW-...`). Cek stok berkurang di katalog. Lalu pesan Laptop 1 dengan **E-Wallet** → **gagal** karena total Rp 13.875.000 > saldo simulasi Rp 10.000.000. Tunjukkan stok laptop tidak berubah. Ulangi dengan **Credit Card** → berhasil (limit Rp 20 juta). Jelaskan polymorphism `process_payment()`. |
| 10:00 – 11:00 | **Kesalahan stok** | Isi jumlah Flashdisk melebihi stok (misal 10 saat stok 3) → pesan `InsufficientStockError`. Tunjukkan stok tidak berubah dan tidak ada pesanan baru. Buka **Pesanan Saya** dan **Riwayat Transaksi** (Admin) untuk melihat status Berhasil/Gagal. |
| 11:00 – 13:00 | **Konsep PBO di kode** | Buka `models/domain.py`: `__price`/`__stock` + getter/setter, `create_discounted_product` (`@classmethod`), `calculate_tax` (`@staticmethod`), `Order.add_item` (composition), `Order.__init__(customer)` (aggregation). Buka `models/base.py` (ABC). Buka `models/services.py` → `checkout()` dengan try-except-else-finally. Buka `exceptions/custom_exceptions.py`. |
| 13:00 – 14:15 | **Demonstrasi JSON** | Buka `data/app_data.json`, tunjukkan produk/pelanggan/pesanan (relasi disimpan sebagai ID). Hentikan server (Ctrl+C), jalankan lagi, refresh browser → data tetap ada. Jalankan `python -m unittest discover -s tests -v` → 24 tes OK. |
| 14:15 – 15:00 | **Kesimpulan** | Ringkas: seluruh konsep PBO wajib telah diterapkan, data tersimpan permanen, transaksi konsisten (stok hanya berkurang jika pembayaran berhasil). Ucapan terima kasih. |

## Tips
- Perbesar font VS Code dan zoom browser (± 125%) agar jelas di video.
- Ucapkan nama file dan nama metode saat menunjuk kode.
- Jika terjadi kesalahan saat merekam, jelaskan pesan error yang muncul — itu justru menunjukkan exception handling bekerja.
