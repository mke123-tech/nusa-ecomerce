"""Kumpulan Custom Exception bertingkat untuk NusaCommerce.

CUSTOM EXCEPTION
ECommerceError merupakan kelas induk (mewarisi Exception). Seluruh
kesalahan bisnis dan penyimpanan mewarisi ECommerceError sehingga bisa
ditangani secara spesifik maupun secara umum pada blok try-except.
"""


class ECommerceError(Exception):
    """Kelas dasar untuk seluruh kesalahan khusus di NusaCommerce."""


class InvalidProductError(ECommerceError):
    """Dilempar ketika data produk tidak valid (misal harga/stok negatif)."""


class InsufficientStockError(ECommerceError):
    """Dilempar ketika jumlah pembelian melebihi stok produk yang tersedia."""

    def __init__(self, product_name: str, requested: int, available: int) -> None:
        self.product_name = product_name
        self.requested = requested
        self.available = available
        message = (
            f"Stok '{product_name}' tidak mencukupi. "
            f"Diminta {requested}, tersedia {available}."
        )
        super().__init__(message)


class PaymentFailedError(ECommerceError):
    """Dilempar ketika pembayaran simulasi ditolak oleh PaymentGateway."""


class DataStorageError(ECommerceError):
    """Dilempar ketika proses membaca atau menyimpan file JSON gagal."""
