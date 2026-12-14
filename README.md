# NusaCommerce – E-Commerce Inventory & Order Processing System

## 1. Identitas Proyek
| | |
|---|---|
| Nama aplikasi | NusaCommerce |
| Bidang | E-Commerce Inventory & Order Processing System |
| Arsitektur | Object-Oriented Programming (Python + Flask + JSON) |

## 2. Tujuan Aplikasi
Website sederhana untuk mengelola perdagangan: data produk, harga, stok, pelanggan, pesanan, detail pesanan, pembayaran simulasi, perhitungan subtotal–pajak–total, serta penyimpanan permanen ke JSON. Fokus utama: penerapan konsep PBO yang jelas dan mudah dijelaskan.

## 3. Teknologi
- **Backend:** Python 3.12 + Flask
- **Frontend:** HTML5, CSS3, JavaScript (tanpa framework)
- **Penyimpanan:** file JSON (`json` + `pathlib.Path`)
- **Konsep PBO:** `abc`/`ABC`/`@abstractmethod`, inheritance, composition, aggregation, encapsulation, getter/setter, `@classmethod`, `@staticmethod`, custom exception, type hints
- **Pengujian:** `unittest`

## 4. Instalasi
```powershell
cd capstone_project
py -3.12 -m venv .venv          # atau: python -m venv .venv
.\.venv\Scripts\activate         # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
```

## 5. Menjalankan Aplikasi
```powershell
python main.py
```
Buka **http://127.0.0.1:5000**.

| Peran | Cara masuk |
|---|---|
| Admin | Kata sandi `admin123` |
| Customer | Pilih akun (C001 Budi Santoso / C002 Siti Rahma) atau daftar baru |

Menjalankan pengujian:
```powershell
python -m unittest discover -s tests -v
```

## 6. Struktur Direktori
```
capstone_project/
├── models/        base.py, domain.py, services.py
├── exceptions/    custom_exceptions.py
├── storage/       persistence.py
├── data/          app_data.json
├── templates/     base, index, products, customers, orders, checkout, receipt (.html)
├── static/        css/style.css, js/script.js, images/
├── tests/         test_nusacommerce.py
├── documentation/ class_diagram.md, struktur_program.md, penjelasan_konsep_pbo.md, panduan_video.md
├── main.py
├── requirements.txt
└── README.md
```

## 7. Fungsi Setiap File Python
| File | Fungsi |
|---|---|
| `models/base.py` | Kelas abstrak `PaymentGateway` (kontrak pembayaran). |
| `models/domain.py` | Kelas domain: `Product`, `Customer`, `OrderItem`, `Order`, `CreditCardPayment`, `EWalletPayment`. |
| `models/services.py` | Proses bisnis: `ProductService`, `CustomerService`, `PaymentService`, `OrderService`. |
| `exceptions/custom_exceptions.py` | `InsufficientStockError`, `InvalidProductError`, `PaymentFailedError`, `DataStorageError`. |
| `storage/persistence.py` | `JsonStorage` (baca/tulis JSON, serialization/deserialization) dan `AppData` (wadah objek). |
| `main.py` | Flask: routing, membaca form, memanggil service, menampilkan template. |
| `tests/test_nusacommerce.py` | 24 pengujian otomatis. |

## 8. Fungsi Setiap Kelas
| Kelas | Tanggung jawab |
|---|---|
| `PaymentGateway` | Kontrak abstrak: wajib punya `process_payment(amount) -> bool`. |
| `CreditCardPayment` | Pembayaran simulasi kartu kredit, limit Rp 20.000.000. |
| `EWalletPayment` | Pembayaran simulasi e-wallet, saldo Rp 10.000.000. |
| `Product` | Data produk; `__price` & `__stock` terenkapsulasi; `create_discounted_product()`. |
| `Customer` | Data pelanggan. |
| `OrderItem` | Satu baris barang dalam pesanan (produk, jumlah, harga satuan, subtotal). |
| `Order` | Pesanan: membuat/mengelola `OrderItem`, menghitung subtotal, pajak (`calculate_tax()`), total, status. |
| `ProductService` | Tambah, ubah, ubah harga, kelola stok, hapus produk. |
| `CustomerService` | Lihat & daftarkan pelanggan. |
| `PaymentService` | Membuat objek pembayaran sesuai pilihan dan memprosesnya. |
| `OrderService` | Membuat pesanan dan menjalankan checkout (try-except-else-finally). |
| `AppData` | Menampung seluruh objek yang dimuat dari JSON. |
| `JsonStorage` | Membaca/menulis JSON dan konversi objek ↔ dictionary. |

## 9. Alur Bisnis
1. Admin menambahkan produk → disimpan ke `data/app_data.json`.
2. Customer membuka katalog, mengisi jumlah, klik **Lanjut ke Checkout**.
3. Sistem memeriksa stok, membuat `Order` + `OrderItem`, menghitung subtotal, pajak 11%, total.
4. Customer memilih **Credit Card** atau **E-Wallet** lalu **Bayar Sekarang**.
5. Sistem memproses pembayaran melalui `PaymentGateway`.
6. **Berhasil:** stok dikurangi, pesanan disimpan (status Berhasil), struk ditampilkan.
7. **Gagal** (stok kurang / pembayaran ditolak): pesan kesalahan tampil, stok **tidak** berubah. Pembayaran yang ditolak dicatat sebagai pesanan berstatus Gagal.

Skenario demo cepat: Laptop (Rp 12.500.000) × 1 → total Rp 13.875.000 → **gagal** dengan E-Wallet, **berhasil** dengan Credit Card.

## 10. Konsep PBO yang Diterapkan
| Konsep | Lokasi |
|---|---|
| Abstraction | `models/base.py` – `PaymentGateway(ABC)`, `@abstractmethod process_payment()` |
| Inheritance | `models/domain.py` – `CreditCardPayment`, `EWalletPayment` + `super().__init__()` |
| Polymorphism / Overriding | `process_payment()` di kedua kelas; dipanggil di `PaymentService.process()` |
| Encapsulation | `Product.__price`, `Product.__stock` + getter/setter, `increase_stock()`, `decrease_stock()` |
| Composition | `Order.add_item()` membuat `OrderItem` yang disimpan di `Order.__items` |
| Aggregation | `Order(order_id, customer)` dan `order.add_item(product, qty)` |
| Class Method | `Product.create_discounted_product()` (juga `from_dict()`) |
| Static Method | `Order.calculate_tax(amount, tax_rate)` |
| Custom Exception | `exceptions/custom_exceptions.py` |
| try-except-else-finally | `OrderService.checkout()` di `models/services.py` |
| Persistensi JSON | `storage/persistence.py` – `JsonStorage` (pathlib.Path + json) |
| Type Hints | Seluruh fungsi dan metode |

Penjelasan lengkap: [documentation/penjelasan_konsep_pbo.md](documentation/penjelasan_konsep_pbo.md).
