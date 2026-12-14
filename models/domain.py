"""Kelas domain NusaCommerce.

File ini berisi objek-objek utama sistem beserta hubungan antarobjeknya:
Product, Customer, OrderItem, Order, CreditCardPayment, dan EWalletPayment.
"""

from datetime import datetime

from exceptions.custom_exceptions import InsufficientStockError, InvalidProductError
from models.base import PaymentGateway


# =====================================================================
# PRODUCT
# =====================================================================
class Product:
    """Mewakili sebuah produk yang dijual di toko."""

    def __init__(
        self,
        product_id: str,
        name: str,
        category: str,
        price: float,
        stock: int,
        description: str = "",
    ) -> None:
        self.product_id = product_id
        self.name = name                # divalidasi oleh setter name
        self.category = category.strip() or "Umum"
        self.description = description.strip()

        # ENCAPSULATION
        # __price dan __stock bersifat private (double underscore) sehingga
        # tidak dapat diubah langsung dari luar kelas. Perubahan hanya boleh
        # melalui setter / metode yang sudah memiliki validasi.
        self.__price: float = 0.0
        self.__stock: int = 0
        self.price = price              # memanggil setter price
        self.stock = stock              # memanggil setter stock

    # ---------------- Getter & Setter ----------------
    @property
    def name(self) -> str:
        """Getter nama produk."""
        return self.__name

    @name.setter
    def name(self, value: str) -> None:
        """Setter nama produk: nama tidak boleh kosong."""
        if not isinstance(value, str) or not value.strip():
            raise InvalidProductError("Nama produk tidak boleh kosong.")
        self.__name = value.strip()

    @property
    def price(self) -> float:
        """Getter harga produk."""
        return self.__price

    @price.setter
    def price(self, value: float) -> None:
        """Setter harga produk: harga harus berupa angka dan tidak negatif."""
        if not isinstance(value, (int, float)) or value < 0:
            raise InvalidProductError("Harga produk tidak boleh negatif.")
        self.__price = float(value)

    @property
    def stock(self) -> int:
        """Getter stok produk."""
        return self.__stock

    @stock.setter
    def stock(self, value: int) -> None:
        """Setter stok produk: stok harus bilangan bulat dan tidak negatif."""
        if not isinstance(value, int) or value < 0:
            raise InvalidProductError("Stok produk tidak boleh negatif.")
        self.__stock = value

    # ---------------- Metode pengelolaan stok yang aman ----------------
    @staticmethod
    def _validate_quantity(quantity: int) -> None:
        """Jumlah barang harus bilangan bulat positif."""
        if not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("Jumlah harus bilangan bulat lebih dari 0.")

    def has_enough_stock(self, quantity: int) -> bool:
        """Mengecek apakah stok cukup untuk jumlah yang diminta."""
        return self.__stock >= quantity

    def increase_stock(self, quantity: int) -> None:
        """Menambah stok secara aman (misalnya saat barang masuk)."""
        self._validate_quantity(quantity)
        self.__stock += quantity

    def decrease_stock(self, quantity: int) -> None:
        """Mengurangi stok secara aman. Stok tidak akan pernah negatif."""
        self._validate_quantity(quantity)
        if not self.has_enough_stock(quantity):
            raise InsufficientStockError(self.name, quantity, self.__stock)
        self.__stock -= quantity

    # ---------------- CLASS METHOD ----------------
    @classmethod
    def create_discounted_product(
        cls,
        product_id: str,
        name: str,
        category: str,
        original_price: float,
        discount_percent: float,
        stock: int,
        description: str = "",
    ) -> "Product":
        """Membuat objek Product BARU dengan harga yang sudah didiskon.

        CLASS METHOD
        Menggunakan parameter `cls` (kelas Product itu sendiri) untuk
        membuat instance baru. Harga asli tidak diubah karena metode ini
        hanya menghitung harga baru lalu membuat objek baru.
        """
        if not isinstance(original_price, (int, float)) or original_price < 0:
            raise InvalidProductError("Harga asli tidak boleh negatif.")
        if not isinstance(discount_percent, (int, float)) or not 0 <= discount_percent <= 100:
            raise InvalidProductError("Diskon harus berada di antara 0 sampai 100 persen.")

        discounted_price = round(original_price * (100 - discount_percent) / 100, 2)
        return cls(product_id, name, category, discounted_price, stock, description)

    # ---------------- Serialization ----------------
    def to_dict(self) -> dict:
        """Mengubah objek Product menjadi dictionary agar bisa disimpan ke JSON."""
        return {
            "product_id": self.product_id,
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "price": self.price,
            "stock": self.stock,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Product":
        """Membuat kembali objek Product dari dictionary hasil membaca JSON."""
        return cls(
            product_id=data["product_id"],
            name=data["name"],
            category=data.get("category", "Umum"),
            price=data["price"],
            stock=data["stock"],
            description=data.get("description", ""),
        )


# =====================================================================
# CUSTOMER
# =====================================================================
class Customer:
    """Mewakili pelanggan toko."""

    def __init__(self, customer_id: str, name: str, email: str, phone: str = "") -> None:
        if not name.strip():
            raise ValueError("Nama pelanggan tidak boleh kosong.")
        if "@" not in email:
            raise ValueError("Format email pelanggan tidak valid.")
        self.customer_id = customer_id
        self.name = name.strip()
        self.email = email.strip().lower()
        self.phone = phone.strip()

    def to_dict(self) -> dict:
        """Mengubah objek Customer menjadi dictionary."""
        return {
            "customer_id": self.customer_id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Customer":
        """Membuat kembali objek Customer dari dictionary."""
        return cls(data["customer_id"], data["name"], data["email"], data.get("phone", ""))


# =====================================================================
# ORDER ITEM
# =====================================================================
class OrderItem:
    """Satu baris barang di dalam pesanan.

    Objek ini hanya dibuat oleh Order (lihat Order.add_item) dan tidak
    berdiri sendiri di luar Order.
    """

    def __init__(self, product: Product, quantity: int, unit_price: float) -> None:
        # AGGREGATION: OrderItem hanya menyimpan REFERENSI ke Product.
        self.product = product
        self.quantity = quantity
        # Harga dicatat saat pesanan dibuat, sehingga riwayat transaksi
        # tidak berubah walaupun admin mengubah harga produk di kemudian hari.
        self.unit_price = unit_price

    def add_quantity(self, quantity: int) -> None:
        """Menambah jumlah barang pada item yang sudah ada."""
        self.quantity += quantity

    def get_subtotal(self) -> float:
        """Subtotal = harga satuan x jumlah."""
        return round(self.unit_price * self.quantity, 2)

    def to_dict(self) -> dict:
        """Mengubah OrderItem menjadi dictionary (hanya menyimpan ID produk)."""
        return {
            "product_id": self.product.product_id,
            "product_name": self.product.name,
            "quantity": self.quantity,
            "unit_price": self.unit_price,
            "subtotal": self.get_subtotal(),
        }


# =====================================================================
# ORDER
# =====================================================================
class Order:
    """Mewakili sebuah pesanan milik seorang pelanggan."""

    TAX_RATE: float = 0.11  # Tarif pajak simulasi (PPN 11%)

    STATUS_PENDING = "PENDING"
    STATUS_PAID = "PAID"
    STATUS_FAILED = "FAILED"

    def __init__(self, order_id: str, customer: Customer, created_at: str = "") -> None:
        self.order_id = order_id
        # AGGREGATION
        # Order menerima referensi Customer dari luar. Customer dibuat
        # terpisah dan tetap ada walaupun objek Order dihapus.
        self.customer = customer
        self.created_at = created_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.status = Order.STATUS_PENDING
        self.payment_method = ""
        self.payment_reference = ""

        # COMPOSITION
        # Daftar OrderItem dimiliki sepenuhnya oleh Order. OrderItem dibuat
        # di dalam Order dan ikut hilang ketika Order dihapus.
        self.__items: list[OrderItem] = []

    # ---------------- Pengelolaan item (COMPOSITION) ----------------
    def add_item(self, product: Product, quantity: int) -> None:
        """Menambahkan produk ke pesanan setelah stok diperiksa.

        Objek OrderItem DIBUAT DI SINI (secara internal) oleh Order,
        bukan dibuat di luar lalu dimasukkan.
        """
        if not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("Jumlah pembelian harus lebih dari 0.")

        existing_item = self._find_item(product.product_id)
        total_quantity = quantity + (existing_item.quantity if existing_item else 0)

        # Pemeriksaan stok sebelum barang masuk ke pesanan.
        if not product.has_enough_stock(total_quantity):
            raise InsufficientStockError(product.name, total_quantity, product.stock)

        if existing_item:
            existing_item.add_quantity(quantity)
        else:
            # Harga diambil dari objek Product, BUKAN dari input pengguna.
            self.__items.append(OrderItem(product, quantity, product.price))

    def _find_item(self, product_id: str) -> OrderItem | None:
        """Mencari item berdasarkan ID produk."""
        for item in self.__items:
            if item.product.product_id == product_id:
                return item
        return None

    def get_items(self) -> list[OrderItem]:
        """Mengembalikan salinan daftar item agar list asli tetap terlindungi."""
        return list(self.__items)

    def is_empty(self) -> bool:
        """True jika pesanan belum memiliki item."""
        return len(self.__items) == 0

    # ---------------- Perhitungan ----------------
    @staticmethod
    def calculate_tax(amount: float, tax_rate: float) -> float:
        """Menghitung pajak transaksi.

        STATIC METHOD
        Tidak menggunakan self maupun cls karena hanya melakukan
        perhitungan matematis dari parameter yang diberikan.
        """
        if not isinstance(amount, (int, float)) or amount < 0:
            raise ValueError("Jumlah transaksi tidak boleh negatif.")
        if not isinstance(tax_rate, (int, float)) or not 0 <= tax_rate <= 1:
            raise ValueError("Tarif pajak harus di antara 0 dan 1.")
        return round(amount * tax_rate, 2)

    def calculate_subtotal(self) -> float:
        """Menjumlahkan subtotal seluruh item."""
        return round(sum(item.get_subtotal() for item in self.__items), 2)

    def get_tax(self) -> float:
        """Pajak pesanan berdasarkan TAX_RATE."""
        return Order.calculate_tax(self.calculate_subtotal(), Order.TAX_RATE)

    def calculate_total(self) -> float:
        """Total pembayaran = subtotal + pajak."""
        return round(self.calculate_subtotal() + self.get_tax(), 2)

    # ---------------- Status ----------------
    def mark_as_paid(self, payment_method: str, payment_reference: str) -> None:
        """Menandai pesanan sebagai berhasil dibayar."""
        self.status = Order.STATUS_PAID
        self.payment_method = payment_method
        self.payment_reference = payment_reference

    def mark_as_failed(self, payment_method: str) -> None:
        """Menandai pesanan sebagai gagal dibayar."""
        self.status = Order.STATUS_FAILED
        self.payment_method = payment_method
        self.payment_reference = ""

    # ---------------- Serialization ----------------
    def to_dict(self) -> dict:
        """Mengubah Order menjadi dictionary. Customer disimpan sebagai ID."""
        return {
            "order_id": self.order_id,
            "customer_id": self.customer.customer_id,
            "created_at": self.created_at,
            "status": self.status,
            "payment_method": self.payment_method,
            "payment_reference": self.payment_reference,
            "items": [item.to_dict() for item in self.__items],
            "subtotal": self.calculate_subtotal(),
            "tax": self.get_tax(),
            "total": self.calculate_total(),
        }

    @classmethod
    def from_dict(
        cls,
        data: dict,
        customers: dict[str, Customer],
        products: dict[str, Product],
    ) -> "Order":
        """Membangun kembali Order beserta relasinya berdasarkan ID tersimpan."""
        customer = customers.get(data["customer_id"])
        if customer is None:
            raise ValueError(f"Pelanggan {data['customer_id']} tidak ditemukan.")

        order = cls(data["order_id"], customer, data["created_at"])
        order.status = data.get("status", Order.STATUS_PENDING)
        order.payment_method = data.get("payment_method", "")
        order.payment_reference = data.get("payment_reference", "")

        for item_data in data["items"]:
            product = products.get(item_data["product_id"])
            if product is None:
                # Produk sudah dihapus admin: buat objek pengganti agar
                # riwayat transaksi lama tetap dapat ditampilkan.
                product = Product(
                    item_data["product_id"],
                    f"{item_data['product_name']} (dihapus)",
                    "Arsip",
                    item_data["unit_price"],
                    0,
                )
            # COMPOSITION: OrderItem tetap dibuat oleh Order sendiri.
            order.__items.append(
                OrderItem(product, item_data["quantity"], item_data["unit_price"])
            )
        return order


# =====================================================================
# PAYMENT (INHERITANCE + POLYMORPHISM)
# =====================================================================
def _generate_reference(prefix: str) -> str:
    """Membuat kode referensi transaksi simulasi, contoh: CC-20261213194501."""
    return f"{prefix}-{datetime.now().strftime('%Y%m%d%H%M%S%f')[:-3]}"


class CreditCardPayment(PaymentGateway):
    """Pembayaran simulasi menggunakan kartu kredit.

    INHERITANCE: CreditCardPayment mewarisi PaymentGateway.
    Tidak ada data kartu sungguhan yang diminta maupun disimpan.
    """

    DEFAULT_CARD_LIMIT: float = 20_000_000

    def __init__(self, card_limit: float = DEFAULT_CARD_LIMIT) -> None:
        # Memanggil konstruktor kelas induk.
        super().__init__("Credit Card", card_limit)

    def process_payment(self, amount: float) -> bool:
        """METHOD OVERRIDING: kartu kredit ditolak jika melebihi limit kartu."""
        self.validate_amount(amount)
        if amount > self.max_amount:
            return False
        self.reference_code = _generate_reference("CC")
        return True


class EWalletPayment(PaymentGateway):
    """Pembayaran simulasi menggunakan dompet digital (e-wallet).

    INHERITANCE: EWalletPayment mewarisi PaymentGateway.
    """

    DEFAULT_BALANCE: float = 10_000_000

    def __init__(self, balance: float = DEFAULT_BALANCE) -> None:
        super().__init__("E-Wallet", balance)
        # ENCAPSULATION: saldo simulasi hanya berubah lewat process_payment().
        self.__balance = balance

    @property
    def balance(self) -> float:
        """Getter saldo e-wallet simulasi."""
        return self.__balance

    def process_payment(self, amount: float) -> bool:
        """METHOD OVERRIDING: e-wallet ditolak jika saldo tidak cukup,
        dan saldo berkurang jika pembayaran berhasil."""
        self.validate_amount(amount)
        if amount > self.__balance:
            return False
        self.__balance -= amount
        self.reference_code = _generate_reference("EW")
        return True
