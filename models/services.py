"""Kelas service NusaCommerce.

Service mengatur PROSES BISNIS dan koordinasi antarobjek domain,
misalnya menambah produk, membuat pesanan, dan memproses pembayaran.
Route Flask (main.py) cukup memanggil metode-metode di file ini.
"""

import logging

from exceptions.custom_exceptions import (
    DataStorageError,
    InsufficientStockError,
    InvalidProductError,
    PaymentFailedError,
)
from models.base import PaymentGateway
from models.domain import CreditCardPayment, Customer, EWalletPayment, Order, Product
from storage.persistence import AppData, JsonStorage

logger = logging.getLogger(__name__)


def generate_id(prefix: str, existing_ids: list[str], width: int = 3) -> str:
    """Membuat ID berurutan, contoh: P001, P002, C001, ORD-0001."""
    numbers = [
        int(item_id[len(prefix):])
        for item_id in existing_ids
        if item_id.startswith(prefix) and item_id[len(prefix):].isdigit()
    ]
    next_number = max(numbers, default=0) + 1
    return f"{prefix}{next_number:0{width}d}"


# =====================================================================
# PRODUCT SERVICE
# =====================================================================
class ProductService:
    """Mengelola data produk: tambah, ubah, ubah harga, stok, dan hapus."""

    def __init__(self, app_data: AppData, storage: JsonStorage) -> None:
        self.app_data = app_data
        self.storage = storage

    def get_all_products(self) -> list[Product]:
        """Mengembalikan seluruh produk."""
        return list(self.app_data.products.values())

    def get_product(self, product_id: str) -> Product:
        """Mencari produk berdasarkan ID."""
        product = self.app_data.products.get(product_id)
        if product is None:
            raise InvalidProductError(f"Produk dengan ID {product_id} tidak ditemukan.")
        return product

    def add_product(
        self,
        name: str,
        category: str,
        price: float,
        stock: int,
        description: str = "",
        discount_percent: float = 0,
    ) -> Product:
        """Menambahkan produk baru. Jika ada diskon, pakai create_discounted_product()."""
        product_id = generate_id("P", list(self.app_data.products.keys()))
        if discount_percent > 0:
            product = Product.create_discounted_product(
                product_id, name, category, price, discount_percent, stock, description
            )
        else:
            product = Product(product_id, name, category, price, stock, description)

        self.app_data.products[product_id] = product
        self._save()
        return product

    def update_product(
        self,
        product_id: str,
        name: str,
        category: str,
        description: str,
        price: float,
        stock: int,
    ) -> Product:
        """Mengubah informasi, harga, dan stok produk melalui setter tervalidasi.

        Jika salah satu setter menolak data, exception dilempar sebelum
        _save() dipanggil sehingga file JSON tidak berubah.
        """
        product = self.get_product(product_id)
        product.name = name
        product.category = category.strip() or "Umum"
        product.description = description.strip()
        product.price = price
        product.stock = stock
        self._save()
        return product

    def update_price(self, product_id: str, new_price: float) -> Product:
        """Mengubah harga produk saja."""
        product = self.get_product(product_id)
        product.price = new_price  # melewati setter price (validasi tidak negatif)
        self._save()
        return product

    def add_stock(self, product_id: str, quantity: int) -> Product:
        """Menambah stok produk (barang masuk)."""
        product = self.get_product(product_id)
        product.increase_stock(quantity)
        self._save()
        return product

    def reduce_stock(self, product_id: str, quantity: int) -> Product:
        """Mengurangi stok produk secara manual (misalnya barang rusak)."""
        product = self.get_product(product_id)
        product.decrease_stock(quantity)
        self._save()
        return product

    def delete_product(self, product_id: str) -> None:
        """Menghapus produk dari katalog."""
        self.get_product(product_id)  # memastikan produk ada
        del self.app_data.products[product_id]
        self._save()

    def _save(self) -> None:
        self.storage.save_data(self.app_data)


# =====================================================================
# CUSTOMER SERVICE
# =====================================================================
class CustomerService:
    """Mengelola data pelanggan."""

    def __init__(self, app_data: AppData, storage: JsonStorage) -> None:
        self.app_data = app_data
        self.storage = storage

    def get_all_customers(self) -> list[Customer]:
        """Mengembalikan seluruh pelanggan."""
        return list(self.app_data.customers.values())

    def get_customer(self, customer_id: str) -> Customer:
        """Mencari pelanggan berdasarkan ID."""
        customer = self.app_data.customers.get(customer_id)
        if customer is None:
            raise ValueError(f"Pelanggan dengan ID {customer_id} tidak ditemukan.")
        return customer

    def register_customer(self, name: str, email: str, phone: str = "") -> Customer:
        """Mendaftarkan pelanggan baru. Email tidak boleh sama."""
        for customer in self.app_data.customers.values():
            if customer.email == email.strip().lower():
                raise ValueError("Email sudah terdaftar. Silakan pilih akun yang ada.")

        customer_id = generate_id("C", list(self.app_data.customers.keys()))
        customer = Customer(customer_id, name, email, phone)
        self.app_data.customers[customer_id] = customer
        self.storage.save_data(self.app_data)
        return customer


# =====================================================================
# PAYMENT SERVICE
# =====================================================================
class PaymentService:
    """Memilih metode pembayaran dan menjalankan pembayaran simulasi."""

    PAYMENT_METHODS: dict[str, str] = {
        "credit_card": "Credit Card",
        "ewallet": "E-Wallet",
    }

    @staticmethod
    def create_gateway(method_code: str) -> PaymentGateway:
        """Membuat objek pembayaran sesuai pilihan pelanggan."""
        if method_code == "credit_card":
            return CreditCardPayment()
        if method_code == "ewallet":
            return EWalletPayment()
        raise ValueError("Metode pembayaran tidak dikenal.")

    def process(self, method_code: str, amount: float) -> PaymentGateway:
        """Memproses pembayaran dan melempar PaymentFailedError jika ditolak."""
        gateway = self.create_gateway(method_code)

        # POLYMORPHISM
        # Baris yang sama memanggil process_payment() milik CreditCardPayment
        # atau EWalletPayment, tergantung objek yang dibuat di atas.
        is_success = gateway.process_payment(amount)

        if not is_success:
            raise PaymentFailedError(
                f"Pembayaran melalui {gateway.method_name} ditolak: total "
                f"Rp {amount:,.0f} melebihi batas simulasi Rp {gateway.max_amount:,.0f}."
            )
        return gateway


# =====================================================================
# ORDER SERVICE
# =====================================================================
class OrderService:
    """Mengatur pembuatan pesanan dan proses checkout."""

    def __init__(
        self,
        app_data: AppData,
        storage: JsonStorage,
        payment_service: PaymentService,
    ) -> None:
        self.app_data = app_data
        self.storage = storage
        self.payment_service = payment_service

    # ---------------- Mengambil data pesanan ----------------
    def get_all_orders(self) -> list[Order]:
        """Seluruh pesanan, yang terbaru di atas."""
        return list(reversed(self.app_data.orders))

    def get_orders_by_customer(self, customer_id: str) -> list[Order]:
        """Riwayat pesanan milik satu pelanggan."""
        return [o for o in self.get_all_orders() if o.customer.customer_id == customer_id]

    def get_order(self, order_id: str) -> Order:
        """Mencari pesanan berdasarkan ID."""
        for order in self.app_data.orders:
            if order.order_id == order_id:
                return order
        raise ValueError(f"Pesanan {order_id} tidak ditemukan.")

    def get_total_revenue(self) -> float:
        """Total pendapatan dari pesanan yang berhasil dibayar."""
        paid_orders = [o for o in self.app_data.orders if o.status == Order.STATUS_PAID]
        return sum(order.calculate_total() for order in paid_orders)

    # ---------------- Membuat pesanan ----------------
    def create_order(self, customer_id: str, cart: dict[str, int]) -> Order:
        """Membuat objek Order (belum disimpan) dari keranjang belanja.

        cart berisi pasangan {product_id: jumlah}. Harga TIDAK diambil dari
        input, melainkan dari objek Product. Stok diperiksa di Order.add_item().
        """
        customer = self.app_data.customers.get(customer_id)
        if customer is None:
            raise ValueError("Pelanggan tidak ditemukan. Silakan masuk kembali.")

        order_id = generate_id("ORD-", [o.order_id for o in self.app_data.orders], width=4)
        # AGGREGATION: Customer yang sudah ada diberikan ke Order lewat parameter.
        order = Order(order_id, customer)

        for product_id, quantity in cart.items():
            product = self.app_data.products.get(product_id)
            if product is None:
                raise InvalidProductError(f"Produk dengan ID {product_id} tidak ditemukan.")
            # AGGREGATION: Product yang sudah ada diberikan ke Order lewat parameter.
            order.add_item(product, quantity)

        if order.is_empty():
            raise InvalidProductError("Pilih minimal satu produk dengan jumlah lebih dari 0.")
        return order

    # ---------------- Checkout (EXCEPTION HANDLING) ----------------
    def checkout(self, customer_id: str, cart: dict[str, int], payment_method: str) -> Order:
        """Menjalankan seluruh transaksi: cek stok, bayar, kurangi stok, simpan.

        Menggunakan struktur lengkap try-except-else-finally:
        - try     : membuat pesanan dan memproses pembayaran.
        - except  : menangani kegagalan (stok TIDAK dikurangi).
        - else    : dijalankan hanya jika pembayaran berhasil.
        - finally : selalu dijalankan untuk mencatat akhir proses checkout.
        """
        order: Order | None = None
        try:
            order = self.create_order(customer_id, cart)
            gateway = self.payment_service.process(payment_method, order.calculate_total())
        except PaymentFailedError:
            # Pembayaran ditolak: stok belum disentuh sama sekali.
            # Pesanan dicatat sebagai GAGAL sebagai riwayat transaksi.
            order.mark_as_failed(PaymentService.PAYMENT_METHODS[payment_method])
            self.app_data.orders.append(order)
            self.storage.save_data(self.app_data)
            raise
        except (InsufficientStockError, InvalidProductError, ValueError) as error:
            # Stok kurang / data tidak valid: pesanan tidak dibuat.
            logger.warning("Checkout dibatalkan: %s", error)
            raise
        else:
            # Pembayaran berhasil: barulah stok dikurangi dan data disimpan.
            self._complete_order(order, gateway)
            return order
        finally:
            status = order.status if order is not None else "TIDAK DIBUAT"
            logger.info("Proses checkout selesai dengan status: %s", status)

    def _complete_order(self, order: Order, gateway: PaymentGateway) -> None:
        """Menyelesaikan pesanan yang sudah dibayar.

        Jika penyimpanan JSON gagal, semua perubahan dikembalikan (rollback)
        sehingga transaksi TIDAK dinyatakan berhasil.
        """
        for item in order.get_items():
            item.product.decrease_stock(item.quantity)
        order.mark_as_paid(gateway.method_name, gateway.reference_code)
        self.app_data.orders.append(order)

        try:
            self.storage.save_data(self.app_data)
        except DataStorageError:
            # Rollback: kembalikan stok dan batalkan pesanan.
            for item in order.get_items():
                item.product.increase_stock(item.quantity)
            self.app_data.orders.remove(order)
            order.mark_as_failed(gateway.method_name)
            raise
