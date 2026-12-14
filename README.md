# NusaCommerce – E-Commerce Inventory & Order Processing System

## 1. Tentang Aplikasi
**NusaCommerce** adalah aplikasi CLI (Command-Line Interface) berbasis Python 3.12 untuk mengelola inventaris produk, pelanggan, pemrosesan pesanan, dan simulasi pembayaran dengan penyimpanan data permanen berbasis JSON.

## 2. Teknologi
- **Bahasa:** Python 3.12 (hanya menggunakan *standard library*, tanpa dependensi eksternal)
- **Penyimpanan:** JSON (`json` dan `pathlib.Path`)
- **Konsep PBO:** `abc` (`ABC`, `@abstractmethod`), Inheritance, Polymorphism/Method Overriding, Composition, Aggregation, Encapsulation (`__price`, `__stock`, getter/setter), `@classmethod`, `@staticmethod`, Custom Exception bertingkat, `try-except-else-finally`, dan Type Hints.

## 3. Struktur Direktori
```text
capstone_project/
├── main.py
├── README.md
├── data/
│   └── app_data.json
├── exceptions/
│   ├── __init__.py
│   └── custom_exceptions.py
├── models/
│   ├── __init__.py
│   ├── base.py
│   ├── domain.py
│   └── services.py
└── storage/
    ├── __init__.py
    └── persistence.py
```

## 4. Cara Menjalankan
Tidak perlu instalasi paket tambahan. Jalankan langsung dari folder proyek:
```powershell
cd capstone_project
python main.py
```

## 5. Fitur Menu CLI
1. **Lihat Daftar Produk** – Menampilkan ID, nama, kategori, harga, dan stok.
2. **Tambah Produk (Normal / Diskon)** – Menambah produk biasa atau produk diskon melalui `Product.create_discounted_product()`.
3. **Ubah Harga / Stok / Hapus Produk** – Validasi setter memastikan harga dan stok tidak negatif.
4. **Lihat & Tambah Pelanggan** – Menampilkan dan mendaftarkan pelanggan baru.
5. **Buat Pesanan & Proses Pembayaran** – Memilih pelanggan, menambahkan item pesanan, menghitung subtotal + pajak 11% (`Order.calculate_tax()`), lalu memproses pembayaran simulasi (*Credit Card* atau *E-Wallet*).
6. **Lihat Riwayat Pesanan** – Menampilkan daftar pesanan yang tersimpan di `data/app_data.json`.
7. **Simulasi Error & Konsep PBO** – Mendemonstrasikan penolakan harga/stok negatif, produk diskon & pajak, `InsufficientStockError`, serta `PaymentFailedError` dengan `try-except-else-finally`.

## 6. Pemetaan Konsep PBO
| Konsep | File & Implementasi |
|---|---|
| Abstraction | `models/base.py` – `PaymentGateway(ABC)`, `@abstractmethod process_payment()` |
| Inheritance | `models/domain.py` – `CreditCardPayment`, `EWalletPayment` dengan `super().__init__()` |
| Polymorphism / Overriding | `process_payment()` pada `CreditCardPayment` & `EWalletPayment`, dipanggil di `PaymentService.process()` |
| Composition | `Order` membuat dan mengelola `list[OrderItem]` (`__items`) di `Order.add_item()` |
| Aggregation | `Order` menerima referensi objek `Customer` dan `Product` dari luar |
| Encapsulation | `Product.__price` & `Product.__stock` dengan getter/setter tervalidasi |
| Class Method | `Product.create_discounted_product()` (serta `from_dict()`) |
| Static Method | `Order.calculate_tax(amount, tax_rate)` |
| Custom Exception | `exceptions/custom_exceptions.py` – `ECommerceError` → `InvalidProductError`, `InsufficientStockError`, `PaymentFailedError`, `DataStorageError` |
| Exception Handling | `OrderService.checkout()` di `models/services.py` menggunakan `try-except-else-finally` |
| Persistensi JSON | `storage/persistence.py` – `JsonStorage` menggunakan `pathlib.Path` dan `json` |
