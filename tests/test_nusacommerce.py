"""Pengujian otomatis NusaCommerce menggunakan unittest.

Jalankan dari folder proyek:
    python -m unittest discover -s tests -v
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from exceptions.custom_exceptions import (
    DataStorageError,
    InsufficientStockError,
    InvalidProductError,
    PaymentFailedError,
)
from models.base import PaymentGateway
from models.domain import (
    CreditCardPayment,
    EWalletPayment,
    Order,
    OrderItem,
    Product,
)
from models.services import CustomerService, OrderService, PaymentService, ProductService
from storage.persistence import JsonStorage


class BaseTestCase(unittest.TestCase):
    """Menyiapkan file JSON sementara agar data asli tidak tersentuh."""

    def setUp(self) -> None:
        self.temp_dir = Path(tempfile.mkdtemp())
        self.data_file = self.temp_dir / "app_data.json"
        self.storage = JsonStorage(self.data_file)
        self.app_data = self.storage.load_data()
        self.product_service = ProductService(self.app_data, self.storage)
        self.customer_service = CustomerService(self.app_data, self.storage)
        self.order_service = OrderService(self.app_data, self.storage, PaymentService())

        self.laptop = self.product_service.add_product("Laptop", "Elektronik", 12_500_000, 5)
        self.mouse = self.product_service.add_product("Mouse", "Aksesoris", 150_000, 10)
        self.customer = self.customer_service.register_customer("Budi", "budi@example.com")

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def reload_from_json(self):
        """Mensimulasikan aplikasi dijalankan ulang: membaca ulang file JSON."""
        return JsonStorage(self.data_file).load_data()


# ---------------------------------------------------------------------
# 1-7: Produk, validasi, diskon, pajak
# ---------------------------------------------------------------------
class TestProduct(BaseTestCase):
    def test_01_add_product(self) -> None:
        product = self.product_service.add_product("Keyboard", "Aksesoris", 450_000, 7)
        self.assertEqual(product.product_id, "P003")
        self.assertIn("P003", self.reload_from_json().products)

    def test_02_update_product(self) -> None:
        self.product_service.update_product(
            "P002", "Mouse Gaming", "Aksesoris", "RGB", 200_000, 12
        )
        reloaded = self.reload_from_json().products["P002"]
        self.assertEqual(reloaded.name, "Mouse Gaming")
        self.assertEqual(reloaded.price, 200_000)
        self.assertEqual(reloaded.stock, 12)

    def test_03_delete_product(self) -> None:
        self.product_service.delete_product("P002")
        self.assertNotIn("P002", self.reload_from_json().products)
        with self.assertRaises(InvalidProductError):
            self.product_service.delete_product("P999")

    def test_04_negative_price_rejected(self) -> None:
        with self.assertRaises(InvalidProductError):
            Product("PX", "Salah", "Umum", -1000, 5)
        with self.assertRaises(InvalidProductError):
            self.product_service.update_price("P001", -5)
        # Harga di file JSON tidak berubah.
        self.assertEqual(self.reload_from_json().products["P001"].price, 12_500_000)

    def test_05_negative_stock_rejected(self) -> None:
        with self.assertRaises(InvalidProductError):
            Product("PX", "Salah", "Umum", 1000, -1)
        with self.assertRaises(InvalidProductError):
            self.laptop.stock = -3
        self.assertEqual(self.laptop.stock, 5)

    def test_06_create_discounted_product(self) -> None:
        discounted = Product.create_discounted_product("P010", "Headset", "Audio", 400_000, 25, 3)
        self.assertIsInstance(discounted, Product)
        self.assertEqual(discounted.price, 300_000)
        with self.assertRaises(InvalidProductError):
            Product.create_discounted_product("P011", "X", "Umum", 100, 150, 1)
        # Lewat service: harga asli tidak tersimpan, yang tersimpan harga diskon.
        product = self.product_service.add_product(
            "Speaker", "Audio", 200_000, 4, discount_percent=10
        )
        self.assertEqual(product.price, 180_000)

    def test_07_calculate_tax(self) -> None:
        self.assertEqual(Order.calculate_tax(1_000_000, 0.11), 110_000)
        self.assertEqual(Order.calculate_tax(0, 0.11), 0)
        with self.assertRaises(ValueError):
            Order.calculate_tax(-1, 0.11)
        with self.assertRaises(ValueError):
            Order.calculate_tax(1000, 2)


# ---------------------------------------------------------------------
# 8-12: Pesanan dan pembayaran
# ---------------------------------------------------------------------
class TestOrderAndPayment(BaseTestCase):
    def test_08_create_order(self) -> None:
        order = self.order_service.create_order("C001", {"P002": 2})
        self.assertEqual(order.calculate_subtotal(), 300_000)
        self.assertEqual(order.get_tax(), 33_000)
        self.assertEqual(order.calculate_total(), 333_000)
        self.assertEqual(self.mouse.stock, 10)  # stok belum berkurang sebelum bayar

    def test_09_credit_card_payment_success(self) -> None:
        order = self.order_service.checkout("C001", {"P001": 1}, "credit_card")
        self.assertEqual(order.status, Order.STATUS_PAID)
        self.assertEqual(order.payment_method, "Credit Card")
        self.assertTrue(order.payment_reference.startswith("CC-"))
        self.assertEqual(self.reload_from_json().products["P001"].stock, 4)

    def test_10_ewallet_payment_success(self) -> None:
        order = self.order_service.checkout("C001", {"P002": 3}, "ewallet")
        self.assertEqual(order.status, Order.STATUS_PAID)
        self.assertTrue(order.payment_reference.startswith("EW-"))
        self.assertEqual(self.reload_from_json().products["P002"].stock, 7)

    def test_11_order_exceeds_stock(self) -> None:
        with self.assertRaises(InsufficientStockError):
            self.order_service.checkout("C001", {"P002": 99}, "credit_card")
        self.assertEqual(self.reload_from_json().products["P002"].stock, 10)
        self.assertEqual(self.reload_from_json().orders, [])

    def test_12_payment_failed_keeps_stock(self) -> None:
        # Total laptop 13.875.000 > saldo e-wallet simulasi 10.000.000.
        with self.assertRaises(PaymentFailedError):
            self.order_service.checkout("C001", {"P001": 1}, "ewallet")
        reloaded = self.reload_from_json()
        self.assertEqual(reloaded.products["P001"].stock, 5)
        self.assertEqual(reloaded.orders[0].status, Order.STATUS_FAILED)


# ---------------------------------------------------------------------
# 13-14: JSON
# ---------------------------------------------------------------------
class TestPersistence(BaseTestCase):
    def test_13_save_json(self) -> None:
        self.order_service.checkout("C001", {"P002": 1}, "credit_card")
        raw = json.loads(self.data_file.read_text(encoding="utf-8"))
        self.assertEqual(len(raw["products"]), 2)
        self.assertEqual(raw["customers"][0]["email"], "budi@example.com")
        self.assertEqual(raw["orders"][0]["customer_id"], "C001")
        self.assertEqual(raw["orders"][0]["items"][0]["product_id"], "P002")

    def test_14_load_json_after_restart(self) -> None:
        self.order_service.checkout("C001", {"P001": 1, "P002": 2}, "credit_card")
        reloaded = self.reload_from_json()
        order = reloaded.orders[0]
        # Relasi dibangun kembali berdasarkan ID menjadi objek yang sama.
        self.assertIs(order.customer, reloaded.customers["C001"])
        self.assertIs(order.get_items()[0].product, reloaded.products["P001"])
        self.assertEqual(order.calculate_total(), round((12_500_000 + 300_000) * 1.11, 2))

    def test_missing_file_is_created(self) -> None:
        new_file = self.temp_dir / "baru" / "data.json"
        data = JsonStorage(new_file).load_data()
        self.assertTrue(new_file.exists())
        self.assertEqual(data.products, {})

    def test_invalid_json_is_recovered(self) -> None:
        broken = self.temp_dir / "rusak.json"
        broken.write_text("{ ini bukan json", encoding="utf-8")
        data = JsonStorage(broken).load_data()
        self.assertEqual(data.orders, [])
        self.assertTrue((self.temp_dir / "rusak.corrupt.json").exists())


# ---------------------------------------------------------------------
# 15-20: Konsep PBO
# ---------------------------------------------------------------------
class TestOOPConcepts(BaseTestCase):
    def test_15_composition(self) -> None:
        order = Order("ORD-9999", self.customer)
        order.add_item(self.mouse, 2)
        items = order.get_items()
        self.assertIsInstance(items[0], OrderItem)       # objek, bukan dictionary
        items.clear()                                     # salinan list, bukan list asli
        self.assertEqual(len(order.get_items()), 1)
        order.add_item(self.mouse, 1)                     # item yang sama digabung
        self.assertEqual(order.get_items()[0].quantity, 3)

    def test_16_aggregation(self) -> None:
        order = Order("ORD-9999", self.customer)
        order.add_item(self.mouse, 1)
        self.assertIs(order.customer, self.customer)                 # referensi yang sama
        self.assertIs(order.get_items()[0].product, self.mouse)
        del order                                                    # Order dihapus...
        self.assertEqual(self.customer.name, "Budi")                 # ...Customer tetap ada
        self.assertEqual(self.mouse.name, "Mouse")                   # ...Product tetap ada

    def test_17_inheritance(self) -> None:
        self.assertTrue(issubclass(CreditCardPayment, PaymentGateway))
        self.assertTrue(issubclass(EWalletPayment, PaymentGateway))
        self.assertEqual(CreditCardPayment().method_name, "Credit Card")   # dari super().__init__
        with self.assertRaises(TypeError):
            PaymentGateway("Abstrak", 0)                                   # kelas abstrak

    def test_18_method_overriding(self) -> None:
        amount = 15_000_000
        self.assertTrue(CreditCardPayment().process_payment(amount))   # limit 20 juta
        self.assertFalse(EWalletPayment().process_payment(amount))     # saldo 10 juta
        wallet = EWalletPayment(balance=100_000)
        self.assertTrue(wallet.process_payment(40_000))
        self.assertEqual(wallet.balance, 60_000)
        self.assertIsNot(CreditCardPayment.process_payment, PaymentGateway.process_payment)

    def test_19_encapsulation(self) -> None:
        self.assertFalse(hasattr(self.laptop, "__stock"))
        self.assertFalse(hasattr(self.laptop, "__price"))
        with self.assertRaises(InsufficientStockError):
            self.laptop.decrease_stock(6)
        self.laptop.increase_stock(2)
        self.assertEqual(self.laptop.stock, 7)
        with self.assertRaises(ValueError):
            self.laptop.increase_stock(-1)

    def test_20_exception_handling(self) -> None:
        # Custom exception mewarisi Exception.
        for error_class in (InsufficientStockError, InvalidProductError, PaymentFailedError):
            self.assertTrue(issubclass(error_class, Exception))
        # Metode pembayaran tidak dikenal ditangani tanpa mengubah stok.
        with self.assertRaises(ValueError):
            self.order_service.checkout("C001", {"P002": 1}, "bitcoin")
        self.assertEqual(self.mouse.stock, 10)

    def test_storage_failure_rolls_back(self) -> None:
        """Jika penyimpanan gagal, transaksi tidak dinyatakan berhasil."""

        class BrokenStorage(JsonStorage):
            def save_data(self, app_data) -> None:
                raise DataStorageError("Disk penuh (simulasi).")

        service = OrderService(self.app_data, BrokenStorage(self.data_file), PaymentService())
        with self.assertRaises(DataStorageError):
            service.checkout("C001", {"P002": 2}, "credit_card")
        self.assertEqual(self.mouse.stock, 10)
        self.assertEqual(self.app_data.orders, [])


# ---------------------------------------------------------------------
# Integrasi website (Flask test client)
# ---------------------------------------------------------------------
class TestWebsite(BaseTestCase):
    def setUp(self) -> None:
        super().setUp()
        import main
        main.app.config.update(TESTING=True, DATA_FILE=self.data_file)
        self.client = main.app.test_client()

    def test_admin_and_customer_flow(self) -> None:
        # Admin login, buka dashboard, dan menambah produk.
        self.client.post("/login/admin", data={"password": "admin123"})
        self.client.post("/products/add", data={"name": "Webcam", "category": "Aksesoris",
                                                "price": "500000", "stock": "4"})
        self.assertIn("P003", self.reload_from_json().products)
        for url in ("/admin", "/products", "/products?edit=P001", "/customers", "/orders"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        # Validasi backend: harga negatif ditolak walaupun dikirim dari form.
        self.client.post("/products/P001/price", data={"price": "-100"})
        self.assertEqual(self.reload_from_json().products["P001"].price, 12_500_000)

        # Keluar dari Admin -> mode Customer tidak boleh mengakses halaman Admin.
        self.client.get("/logout")
        self.assertEqual(self.client.get("/admin").status_code, 302)
        self.assertEqual(self.client.get("/customers").status_code, 302)

        # Langkah 1 & 2: Beranda, pencarian, Semua Produk, Detail Produk.
        self.assertEqual(self.client.get("/?q=Mouse").status_code, 200)
        self.assertEqual(self.client.get("/products").status_code, 200)
        self.assertEqual(self.client.get("/products/P002").status_code, 200)

        # Langkah 3: Tambah ke keranjang & periksa keranjang.
        self.client.post("/cart/add", data={"product_id": "P002", "quantity": "2"})
        cart_page = self.client.get("/cart")
        self.assertEqual(cart_page.status_code, 200)
        self.assertIn("Rp 300.000", cart_page.get_data(as_text=True))

        # Langkah 4: Pilih data pelanggan.
        self.assertEqual(self.client.get("/checkout/customer").status_code, 200)
        res_cust = self.client.post(
            "/checkout/customer", data={"mode": "existing", "customer_id": "C001"}
        )
        self.assertEqual(res_cust.status_code, 302)

        # Langkah 5: Periksa rincian pembayaran (subtotal + pajak 11% = Rp 333.000).
        review_page = self.client.get("/checkout/review")
        self.assertEqual(review_page.status_code, 200)
        self.assertIn("Rp 333.000", review_page.get_data(as_text=True))

        # Langkah 6: Pilih metode pembayaran (E-Wallet).
        self.assertEqual(self.client.get("/checkout/payment").status_code, 200)
        res_pay_method = self.client.post(
            "/checkout/payment", data={"payment_method": "ewallet"}
        )
        self.assertEqual(res_pay_method.status_code, 302)

        # Langkah 7: Konfirmasi pembayaran & proses bayar.
        self.assertEqual(self.client.get("/checkout/confirm").status_code, 200)
        result = self.client.post("/checkout/pay", data={"payment_method": "ewallet"})
        self.assertEqual(result.status_code, 302)
        self.assertEqual(self.reload_from_json().products["P002"].stock, 8)

        # Langkah 8: Hasil transaksi & Pesanan Saya.
        for url in ("/", "/products", "/orders", "/orders/ORD-0001", "/admin/login"):
            self.assertEqual(self.client.get(url).status_code, 200, url)


if __name__ == "__main__":
    unittest.main(verbosity=2)
