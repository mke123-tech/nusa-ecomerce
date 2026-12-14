"""Persistensi data NusaCommerce menggunakan file JSON.

Alur penyimpanan:
    Objek Python --(to_dict / serialization)--> dict --(json)--> app_data.json
Alur pembacaan:
    app_data.json --(json)--> dict --(from_dict / deserialization)--> Objek Python

Objek Python TIDAK disimpan langsung ke JSON. Relasi antarobjek disimpan
dalam bentuk ID (misalnya customer_id dan product_id), lalu dibangun
kembali saat data dibaca.
"""

import json
from pathlib import Path

from exceptions.custom_exceptions import DataStorageError, InvalidProductError
from models.domain import Customer, Order, Product

# Lokasi default file data: <folder proyek>/data/app_data.json
DEFAULT_DATA_FILE: Path = Path(__file__).resolve().parent.parent / "data" / "app_data.json"


class AppData:
    """Wadah sederhana untuk seluruh objek yang sedang dimuat dari JSON."""

    def __init__(
        self,
        products: dict[str, Product] | None = None,
        customers: dict[str, Customer] | None = None,
        orders: list[Order] | None = None,
    ) -> None:
        self.products: dict[str, Product] = products if products is not None else {}
        self.customers: dict[str, Customer] = customers if customers is not None else {}
        self.orders: list[Order] = orders if orders is not None else []


class JsonStorage:
    """Membaca dan menulis data aplikasi ke sebuah file JSON."""

    def __init__(self, file_path: Path = DEFAULT_DATA_FILE) -> None:
        self.file_path = Path(file_path)

    @staticmethod
    def empty_structure() -> dict:
        """Struktur awal file JSON ketika belum ada data."""
        return {"products": [], "customers": [], "orders": []}

    # ---------------- Baca & tulis file ----------------
    def read_json(self) -> dict:
        """Membaca file JSON dan mengembalikan dictionary.

        - Jika file belum ada, file baru dibuat dengan struktur kosong.
        - Jika isi JSON rusak, file lama dicadangkan (.corrupt.json)
          lalu dibuat file baru yang kosong.
        """
        if not self.file_path.exists():
            self.write_json(self.empty_structure())
            return self.empty_structure()

        try:
            data = json.loads(self.file_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return self._recover_from_invalid_json()
        except OSError as error:
            raise DataStorageError(f"Gagal membaca file data: {error}") from error

        if not isinstance(data, dict):
            return self._recover_from_invalid_json()
        return data

    def write_json(self, data: dict) -> None:
        """Menulis dictionary ke file JSON secara aman.

        Data ditulis dulu ke file sementara (.tmp), lalu file sementara
        menggantikan file asli. Jika penulisan gagal di tengah jalan,
        file app_data.json yang lama tidak ikut rusak.
        """
        temp_path = self.file_path.with_suffix(".tmp")
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            temp_path.write_text(
                json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            temp_path.replace(self.file_path)
        except (OSError, TypeError) as error:
            raise DataStorageError(f"Gagal menyimpan file data: {error}") from error

    def _recover_from_invalid_json(self) -> dict:
        """Mencadangkan file JSON yang rusak lalu membuat file kosong baru."""
        backup_path = self.file_path.with_suffix(".corrupt.json")
        try:
            self.file_path.replace(backup_path)
        except OSError as error:
            message = f"File JSON rusak dan tidak dapat dicadangkan: {error}"
            raise DataStorageError(message) from error
        self.write_json(self.empty_structure())
        return self.empty_structure()

    # ---------------- Serialization & Deserialization ----------------
    @staticmethod
    def serialize(app_data: AppData) -> dict:
        """SERIALIZATION: mengubah seluruh objek menjadi dictionary."""
        return {
            "products": [product.to_dict() for product in app_data.products.values()],
            "customers": [customer.to_dict() for customer in app_data.customers.values()],
            "orders": [order.to_dict() for order in app_data.orders],
        }

    @staticmethod
    def deserialize(raw_data: dict) -> AppData:
        """DESERIALIZATION: mengubah dictionary menjadi objek.

        Urutan penting: Product dan Customer dibuat lebih dulu, kemudian
        Order dibangun dengan mencari Customer/Product berdasarkan ID.
        """
        try:
            products = {
                item["product_id"]: Product.from_dict(item)
                for item in raw_data.get("products", [])
            }
            customers = {
                item["customer_id"]: Customer.from_dict(item)
                for item in raw_data.get("customers", [])
            }
            orders = [
                Order.from_dict(item, customers, products)
                for item in raw_data.get("orders", [])
            ]
        except (KeyError, TypeError, ValueError, InvalidProductError) as error:
            raise DataStorageError(f"Struktur data JSON tidak valid: {error}") from error
        return AppData(products, customers, orders)

    # ---------------- Fungsi utama yang dipakai service ----------------
    def load_data(self) -> AppData:
        """Membaca file JSON lalu mengubahnya menjadi objek."""
        return self.deserialize(self.read_json())

    def save_data(self, app_data: AppData) -> None:
        """Mengubah objek menjadi dictionary lalu menyimpannya ke JSON."""
        self.write_json(self.serialize(app_data))
