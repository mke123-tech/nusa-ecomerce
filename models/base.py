"""Kelas dasar (abstrak) untuk NusaCommerce.

ABSTRACTION
PaymentGateway merupakan kontrak pembayaran. Kelas ini hanya menentukan
"apa" yang harus bisa dilakukan oleh sebuah metode pembayaran, yaitu
process_payment(), tanpa menentukan "bagaimana" caranya.
"""

from abc import ABC, abstractmethod


class PaymentGateway(ABC):
    """Kontrak abstrak untuk semua metode pembayaran simulasi.

    Kelas ini tidak dapat dibuat objeknya secara langsung karena
    memiliki metode abstrak. Kelas turunan WAJIB mengimplementasikan
    process_payment().
    """

    def __init__(self, method_name: str, max_amount: float) -> None:
        # Data umum yang dimiliki semua metode pembayaran.
        self._method_name = method_name
        self._max_amount = max_amount
        # Kode referensi diisi oleh kelas turunan ketika pembayaran berhasil.
        self.reference_code = ""

    @property
    def method_name(self) -> str:
        """Nama metode pembayaran, misalnya 'Credit Card'."""
        return self._method_name

    @property
    def max_amount(self) -> float:
        """Batas nominal maksimal (limit/saldo simulasi)."""
        return self._max_amount

    def validate_amount(self, amount: float) -> None:
        """Memastikan nominal pembayaran lebih besar dari nol.

        Metode biasa (tidak abstrak) ini diwariskan ke semua kelas
        turunan sehingga validasi tidak perlu ditulis berulang.
        """
        if amount <= 0:
            raise ValueError("Nominal pembayaran harus lebih besar dari 0.")

    @abstractmethod
    def process_payment(self, amount: float) -> bool:
        """Memproses pembayaran. Mengembalikan True jika berhasil."""
        raise NotImplementedError
