# Struktur Program – NusaCommerce

## 1. Struktur Direktori

```
capstone_project/
├── models/                 # Logika PBO (kelas abstrak, domain, service)
│   ├── __init__.py
│   ├── base.py             # PaymentGateway (abstrak)
│   ├── domain.py           # Product, Customer, Order, OrderItem, CreditCardPayment, EWalletPayment
│   └── services.py         # ProductService, CustomerService, PaymentService, OrderService
├── exceptions/
│   ├── __init__.py
│   └── custom_exceptions.py  # InsufficientStockError, InvalidProductError, PaymentFailedError, DataStorageError
├── storage/
│   ├── __init__.py
│   └── persistence.py      # AppData, JsonStorage (baca/tulis JSON, serialization)
├── data/
│   └── app_data.json       # Data permanen (produk, pelanggan, pesanan)
├── templates/              # Halaman HTML (Jinja2)
│   ├── base.html           # Kerangka halaman, navigasi, pesan notifikasi
│   ├── index.html          # Beranda: login Admin/Customer, daftar pelanggan baru, statistik
│   ├── products.html       # Admin: kelola produk | Customer: katalog
│   ├── customers.html      # Admin: data pelanggan
│   ├── orders.html         # Admin: riwayat transaksi | Customer: pesanan saya
│   ├── checkout.html       # Ringkasan pesanan & pilih metode pembayaran
│   └── receipt.html        # Hasil transaksi (struk)
├── static/
│   ├── css/style.css       # Tampilan putih-biru, responsif
│   ├── js/script.js        # Konfirmasi hapus, menu mobile, perkiraan subtotal
│   └── images/
├── tests/
│   └── test_nusacommerce.py  # 24 pengujian otomatis (unittest)
├── documentation/          # Dokumen pendukung presentasi
├── main.py                 # Flask: routing & penghubung frontend-backend
├── requirements.txt
└── README.md
```

## 2. Penjelasan Folder

| Folder | Fungsi |
|---|---|
| `models/` | Inti PBO. Semua logika bisnis ada di sini. |
| `exceptions/` | Definisi kesalahan khusus, terpisah dari logika bisnis. |
| `storage/` | Pengelolaan file JSON, terpisah dari logika transaksi. |
| `data/` | Tempat file data permanen. |
| `templates/` | Tampilan HTML yang diisi data oleh Flask. |
| `static/` | File CSS, JavaScript, dan gambar. |
| `tests/` | Pengujian otomatis. |
| `documentation/` | Class diagram, struktur program, konsep PBO, panduan video. |

## 3. Tanggung Jawab Setiap File Python

| File | Tanggung jawab |
|---|---|
| `models/base.py` | Kontrak pembayaran `PaymentGateway` (ABC + `@abstractmethod process_payment`). |
| `models/domain.py` | Objek bisnis dan relasinya: produk (encapsulation, class method), pelanggan, pesanan (composition, aggregation, static method), dan metode pembayaran (inheritance, overriding). |
| `models/services.py` | Proses bisnis: CRUD produk, pendaftaran pelanggan, pemilihan & pemrosesan pembayaran, pembuatan pesanan, dan checkout dengan `try-except-else-finally`. |
| `exceptions/custom_exceptions.py` | Kelas kesalahan khusus yang mewarisi `Exception`. |
| `storage/persistence.py` | Membaca/menulis JSON memakai `pathlib.Path` + `json`, menangani file hilang/rusak, serialization & deserialization. |
| `main.py` | Inisialisasi Flask, route, membaca form, memanggil service, menampilkan template. Tidak berisi logika bisnis. |
| `tests/test_nusacommerce.py` | Menguji seluruh fitur dan konsep PBO. |

## 4. Hubungan Antarfile

```mermaid
flowchart TD
    Browser["Browser (HTML/CSS/JS)"] -->|form POST / GET| Main["main.py (Flask routes)"]
    Main -->|memanggil| Services["models/services.py"]
    Services -->|memakai objek| Domain["models/domain.py"]
    Domain -->|mewarisi| Base["models/base.py"]
    Services -->|load/save| Storage["storage/persistence.py"]
    Storage -->|to_dict / from_dict| Domain
    Storage -->|pathlib + json| JSON["data/app_data.json"]
    Domain -->|raise| Exc["exceptions/custom_exceptions.py"]
    Services -->|raise / except| Exc
    Main -->|render| Templates["templates/*.html"]
```

Alur satu request:
1. Browser mengirim form ke route di `main.py`.
2. `get_services()` membaca `app_data.json` → objek (`JsonStorage.load_data`).
3. Route memanggil metode service (misalnya `OrderService.checkout`).
4. Service bekerja dengan objek domain; jika ada kesalahan, custom exception dilempar.
5. Jika berhasil, service menyimpan kembali ke JSON (`JsonStorage.save_data`).
6. Route menampilkan hasil atau pesan kesalahan ke template.
