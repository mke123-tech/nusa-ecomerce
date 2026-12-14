# Penjelasan Konsep PBO – NusaCommerce

Dokumen ini menjelaskan setiap konsep PBO: pengertian sederhana, lokasi, contoh kelas/metode, dan cara kerjanya.

---

## 1. Abstraction

**Pengertian:** Menyembunyikan detail dan hanya menampilkan "apa yang harus dilakukan" melalui kontrak.

**Lokasi:** `models/base.py` → kelas `PaymentGateway`.

```python
from abc import ABC, abstractmethod

class PaymentGateway(ABC):
    @abstractmethod
    def process_payment(self, amount: float) -> bool:
        raise NotImplementedError
```

**Cara kerja:** `PaymentGateway` mewarisi `ABC` dan punya metode `@abstractmethod`. Akibatnya `PaymentGateway(...)` tidak bisa dibuat langsung (memunculkan `TypeError`). Setiap metode pembayaran wajib mengisi `process_payment()`. `OrderService` cukup tahu bahwa semua metode pembayaran punya `process_payment()`.

---

## 2. Inheritance

**Pengertian:** Kelas anak mewarisi atribut dan metode kelas induk.

**Lokasi:** `models/domain.py` → `CreditCardPayment(PaymentGateway)` dan `EWalletPayment(PaymentGateway)`.

```python
class CreditCardPayment(PaymentGateway):
    def __init__(self, card_limit: float = DEFAULT_CARD_LIMIT) -> None:
        super().__init__("Credit Card", card_limit)
```

**Cara kerja:** `super().__init__()` memanggil konstruktor induk sehingga `method_name`, `max_amount`, `reference_code`, dan metode `validate_amount()` otomatis dimiliki kelas anak tanpa ditulis ulang.

---

## 3. Polymorphism (Method Overriding)

**Pengertian:** Satu nama metode, perilaku berbeda tergantung objeknya.

**Lokasi:** `process_payment()` di `CreditCardPayment` dan `EWalletPayment`; dipanggil di `PaymentService.process()` (`models/services.py`).

| Kelas | Perilaku `process_payment()` |
|---|---|
| `CreditCardPayment` | Ditolak jika total > limit kartu Rp 20.000.000; jika berhasil membuat kode `CC-...` |
| `EWalletPayment` | Ditolak jika total > saldo Rp 10.000.000; jika berhasil saldo berkurang dan membuat kode `EW-...` |

```python
gateway = self.create_gateway(method_code)   # CreditCardPayment atau EWalletPayment
is_success = gateway.process_payment(amount) # baris yang sama, perilaku berbeda
```

---

## 4. Encapsulation

**Pengertian:** Melindungi data di dalam objek agar hanya bisa diubah dengan cara yang aman.

**Lokasi:** `models/domain.py` → kelas `Product` (atribut `__price`, `__stock`).

```python
self.__price: float = 0.0
self.__stock: int = 0

@property
def price(self) -> float:          # Getter
    return self.__price

@price.setter
def price(self, value: float) -> None:   # Setter tervalidasi
    if not isinstance(value, (int, float)) or value < 0:
        raise InvalidProductError("Harga produk tidak boleh negatif.")
    self.__price = float(value)
```

**Cara kerja:**
- Double underscore membuat Python mengganti nama atribut (*name mangling*) menjadi `_Product__price`, sehingga `product.__price` dari luar tidak dapat diakses.
- Getter (`product.price`) untuk membaca; setter (`product.price = 5000`) selalu memvalidasi.
- Stok diubah lewat metode aman `increase_stock()` dan `decrease_stock()`. `decrease_stock()` melempar `InsufficientStockError` jika stok kurang sehingga stok tidak pernah negatif.
- Contoh lain: `Order.__items` (daftar item) dan `EWalletPayment.__balance` (saldo simulasi).

---

## 5. Composition

**Pengertian:** Relasi "memiliki" yang kuat; objek bagian dibuat dan dikelola oleh objek utama.

**Lokasi:** `models/domain.py` → `Order` dan `OrderItem`.

```python
def add_item(self, product: Product, quantity: int) -> None:
    ...
    self.__items.append(OrderItem(product, quantity, product.price))
```

**Cara kerja:** `OrderItem` hanya dibuat di dalam `Order.add_item()` (dan saat `Order.from_dict()` memulihkan data). `Order` menghitung `calculate_subtotal()` dan `calculate_total()` dari item miliknya. Ketika `Order` dihapus, `OrderItem` ikut hilang.

---

## 6. Aggregation

**Pengertian:** Relasi "memiliki" yang lemah; objek lain dibuat terpisah dan hanya direferensikan.

**Lokasi:** `Order.__init__(order_id, customer)` dan `Order.add_item(product, quantity)`; dipakai di `OrderService.create_order()`.

```python
customer = self.app_data.customers.get(customer_id)   # sudah ada sebelumnya
order = Order(order_id, customer)                     # diberikan lewat parameter
order.add_item(product, quantity)                     # Product juga sudah ada
```

**Cara kerja:** `Customer` dan `Product` dibuat oleh service masing-masing dan tersimpan di katalog/daftar pelanggan. `Order` hanya menyimpan referensinya. Jika pesanan dihapus, pelanggan dan produk tetap ada.

---

## 7. Class Method

**Pengertian:** Metode milik kelas (parameter `cls`), sering dipakai sebagai "pabrik" pembuat objek.

**Lokasi:** `Product.create_discounted_product()` di `models/domain.py`. Juga `Product.from_dict()`, `Customer.from_dict()`, `Order.from_dict()`.

```python
@classmethod
def create_discounted_product(cls, product_id, name, category,
                              original_price, discount_percent, stock, description=""):
    ...
    discounted_price = round(original_price * (100 - discount_percent) / 100, 2)
    return cls(product_id, name, category, discounted_price, stock, description)
```

**Cara kerja:** Memvalidasi harga (≥ 0) dan diskon (0–100%), menghitung harga diskon, lalu `cls(...)` membuat objek `Product` baru. Tidak ada objek lama yang diubah. Di website: isi kolom **Diskon (%)** saat menambah produk.

---

## 8. Static Method

**Pengertian:** Metode yang tidak memakai `self` maupun `cls`; hanya fungsi bantu yang diletakkan di dalam kelas.

**Lokasi:** `Order.calculate_tax()` di `models/domain.py`.

```python
@staticmethod
def calculate_tax(amount: float, tax_rate: float) -> float:
    if not isinstance(amount, (int, float)) or amount < 0:
        raise ValueError("Jumlah transaksi tidak boleh negatif.")
    if not isinstance(tax_rate, (int, float)) or not 0 <= tax_rate <= 1:
        raise ValueError("Tarif pajak harus di antara 0 dan 1.")
    return round(amount * tax_rate, 2)
```

**Cara kerja:** Tarif pajak simulasi tetap `Order.TAX_RATE = 0.11` (PPN 11%). Contoh: subtotal Rp 1.000.000 → pajak Rp 110.000 → total Rp 1.110.000.

---

## 9. Custom Exception & Exception Handling

**Pengertian:** Kelas kesalahan buatan sendiri agar penyebab kegagalan jelas.

**Lokasi:** `exceptions/custom_exceptions.py`.

| Exception | Dipakai di | Kapan |
|---|---|---|
| `InsufficientStockError` | `Product.decrease_stock()`, `Order.add_item()` | Jumlah beli > stok |
| `InvalidProductError` | Setter `Product`, `create_discounted_product()`, `ProductService.get_product()`, `OrderService.create_order()` | Data produk tidak valid / tidak ditemukan |
| `PaymentFailedError` | `PaymentService.process()` | Pembayaran ditolak |
| `DataStorageError` (tambahan) | `JsonStorage` | File JSON gagal dibaca/ditulis |

**try-except-else-finally** di `OrderService.checkout()` (`models/services.py`):

```python
try:
    order = self.create_order(customer_id, cart)                # cek stok, buat Order & OrderItem
    gateway = self.payment_service.process(payment_method, order.calculate_total())
except PaymentFailedError:
    order.mark_as_failed(...)        # stok TIDAK dikurangi, dicatat sebagai GAGAL
    ...
    raise
except (InsufficientStockError, InvalidProductError, ValueError) as error:
    logger.warning(...)              # pesanan tidak dibuat
    raise
else:
    self._complete_order(order, gateway)   # baru kurangi stok + simpan JSON
    return order
finally:
    logger.info(...)                 # selalu dijalankan: mencatat akhir proses checkout
```

Di `_complete_order()`, jika penyimpanan JSON gagal, stok dikembalikan (*rollback*) dan pesanan dibatalkan sehingga transaksi tidak dinyatakan berhasil.

---

## 10. Persistensi JSON

**Pengertian:** Menyimpan data ke file agar tetap ada setelah aplikasi ditutup.

**Lokasi:** `storage/persistence.py` → kelas `JsonStorage` dan `AppData`; file `data/app_data.json`.

**Cara kerja:**
1. **Serialization** – `to_dict()` di setiap kelas domain mengubah objek menjadi dictionary; `JsonStorage.serialize()` menggabungkannya; `write_json()` menulis dengan `json.dumps`.
2. **Deserialization** – `read_json()` membaca dengan `json.loads`; `deserialize()` memanggil `Product.from_dict()`, `Customer.from_dict()`, lalu `Order.from_dict()` yang **menghubungkan kembali** `customer_id`/`product_id` ke objek aslinya.
3. **File belum ada** → dibuat otomatis dengan struktur kosong.
4. **JSON rusak** → file lama dicadangkan menjadi `app_data.corrupt.json`, lalu dibuat file baru.
5. **Penulisan aman** → ditulis ke file `.tmp` lalu `Path.replace()` menggantikan file asli, sehingga file tidak rusak jika penulisan gagal.
6. Path memakai `pathlib.Path`: `Path(__file__).resolve().parent.parent / "data" / "app_data.json"`.

---

## 11. Type Hints

Semua fungsi dan metode memakai type hints, misalnya:

```python
def checkout(self, customer_id: str, cart: dict[str, int], payment_method: str) -> Order:
```
