"""Kumpulan Custom Exception untuk NusaCommerce.

CUSTOM EXCEPTION
Setiap kesalahan bisnis dibuat sebagai kelas sendiri (mewarisi Exception)
agar penyebab kegagalan mudah dikenali dan ditangani secara terpisah
pada blok try-except.
"""


class InsufficientStockError(Exception):
    """Dilempar ketika jumlah pembelian melebihi stok produk."""

    def __init__(self, product_name: str, requested: int, available: int) -> None:
        self.product_name = product_name
        self.requested = requested
        self.available = available
        message = (
            f"Stok '{product_name}' tidak mencukupi. "
            f"Diminta {requested}, tersedia {available}."
        )
        super().__init__(message)


class InvalidProductError(Exception):
    """Dilempar ketika data produk tidak valid atau produk tidak ditemukan."""


class PaymentFailedError(Exception):
    """Dilempar ketika pembayaran simulasi ditolak oleh PaymentGateway."""


class DataStorageError(Exception):
    """Dilempar ketika proses membaca/menyimpan file JSON gagal."""
