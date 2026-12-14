"""NusaCommerce - E-Commerce Inventory & Order Processing System (CLI).

main.py bertugas sebagai antarmuka baris perintah (CLI) yang menghubungkan
input pengguna dengan kelas service pada folder models/. Seluruh logika
bisnis, validasi, dan penyimpanan JSON tetap berada pada modul masing-masing.
"""

from exceptions.custom_exceptions import (
    DataStorageError,
    ECommerceError,
    InsufficientStockError,
    InvalidProductError,
    PaymentFailedError,
)
from models.domain import Order, Product
from models.services import CustomerService, OrderService, PaymentService, ProductService
from storage.persistence import DEFAULT_DATA_FILE, JsonStorage


def format_rupiah(amount: float) -> str:
    """Memformat angka menjadi format Rupiah sederhana."""
    return "Rp " + f"{amount:,.0f}".replace(",", ".")


def input_int(prompt: str) -> int:
    """Membaca input bilangan bulat dari pengguna."""
    raw = input(prompt).strip()
    try:
        return int(raw)
    except ValueError as error:
        raise ValueError("Input harus berupa bilangan bulat.") from error


def input_float(prompt: str) -> float:
    """Membaca input angka desimal dari pengguna."""
    raw = input(prompt).strip()
    try:
        return float(raw)
    except ValueError as error:
        raise ValueError("Input harus berupa angka.") from error


def load_services() -> tuple[ProductService, CustomerService, OrderService]:
    """Memuat data dari JSON dan menyiapkan service."""
    storage = JsonStorage(DEFAULT_DATA_FILE)
    app_data = storage.load_data()
    return (
        ProductService(app_data, storage),
        CustomerService(app_data, storage),
        OrderService(app_data, storage, PaymentService()),
    )


def show_products(product_service: ProductService) -> None:
    """Menampilkan daftar seluruh produk."""
    print("\n--- Daftar Produk ---")
    products = product_service.get_all_products()
    if not products:
        print("Belum ada produk.")
        return
    for product in products:
        print(
            f"[{product.product_id}] {product.name} ({product.category}) | "
            f"Harga: {format_rupiah(product.price)} | Stok: {product.stock}"
        )


def handle_add_product(product_service: ProductService) -> None:
    """Menambah produk baru (normal atau diskon via @classmethod)."""
    print("\n--- Tambah Produk ---")
    name = input("Nama produk: ").strip()
    category = input("Kategori (kosong = Umum): ").strip()
    price = input_float("Harga (Rp): ")
    stock = input_int("Stok awal: ")
    discount = input_float("Diskon % (isi 0 jika tidak ada): ")
    description = input("Deskripsi singkat: ").strip()

    product = product_service.add_product(
        name=name,
        category=category,
        price=price,
        stock=stock,
        description=description,
        discount_percent=discount,
    )
    print(
        f"Berhasil menambahkan [{product.product_id}] {product.name} "
        f"dengan harga {format_rupiah(product.price)} dan stok {product.stock}."
    )


def handle_update_product(product_service: ProductService) -> None:
    """Mengubah harga atau stok produk."""
    show_products(product_service)
    product_id = input("\nMasukkan ID produk: ").strip().upper()
    print("Pilih aksi: (1) Ubah harga, (2) Tambah stok, (3) Kurangi stok, (4) Hapus produk")
    action = input("Pilihan: ").strip()

    if action == "1":
        new_price = input_float("Harga baru (Rp): ")
        product = product_service.update_price(product_id, new_price)
        print(f"Harga '{product.name}' diubah menjadi {format_rupiah(product.price)}.")
    elif action == "2":
        qty = input_int("Jumlah stok ditambah: ")
        product = product_service.add_stock(product_id, qty)
        print(f"Stok '{product.name}' sekarang {product.stock}.")
    elif action == "3":
        qty = input_int("Jumlah stok dikurangi: ")
        product = product_service.reduce_stock(product_id, qty)
        print(f"Stok '{product.name}' sekarang {product.stock}.")
    elif action == "4":
        product_service.delete_product(product_id)
        print(f"Produk {product_id} berhasil dihapus.")
    else:
        print("Pilihan tidak dikenali.")


def show_customers(customer_service: CustomerService) -> None:
    """Menampilkan daftar pelanggan."""
    print("\n--- Daftar Pelanggan ---")
    customers = customer_service.get_all_customers()
    if not customers:
        print("Belum ada pelanggan.")
        return
    for customer in customers:
        print(f"[{customer.customer_id}] {customer.name} | {customer.email} | {customer.phone}")


def handle_customers(customer_service: CustomerService) -> None:
    """Melihat atau mendaftarkan pelanggan baru."""
    show_customers(customer_service)
    if input("\nDaftar pelanggan baru? (y/n): ").strip().lower() != "y":
        return
    name = input("Nama lengkap: ").strip()
    email = input("Email: ").strip()
    phone = input("No. HP (opsional): ").strip()
    customer = customer_service.register_customer(name, email, phone)
    print(f"Pelanggan [{customer.customer_id}] {customer.name} berhasil didaftarkan.")


def handle_checkout(
    product_service: ProductService,
    customer_service: CustomerService,
    order_service: OrderService,
) -> None:
    """Alur normal: pilih pelanggan, pilih produk, pilih pembayaran, checkout."""
    show_customers(customer_service)
    customer_id = input("\nMasukkan ID pelanggan (misal C001): ").strip().upper()

    show_products(product_service)
    cart: dict[str, int] = {}
    while True:
        product_id = input("\nID produk (kosongkan untuk selesai pilih): ").strip().upper()
        if not product_id:
            break
        quantity = input_int("Jumlah beli: ")
        cart[product_id] = cart.get(product_id, 0) + quantity

    preview = order_service.create_order(customer_id, cart)
    print("\n--- Rincian Pesanan ---")
    for item in preview.get_items():
        print(
            f"- {item.product.name} x {item.quantity} "
            f"@ {format_rupiah(item.unit_price)} = {format_rupiah(item.get_subtotal())}"
        )
    print(f"Subtotal : {format_rupiah(preview.calculate_subtotal())}")
    print(f"Pajak 11%: {format_rupiah(preview.get_tax())}")
    print(f"Total    : {format_rupiah(preview.calculate_total())}")

    print("\nMetode pembayaran: (1) Credit Card (limit 20 jt), (2) E-Wallet (saldo 10 jt)")
    method_choice = input("Pilihan (1/2): ").strip()
    method_map = {"1": "credit_card", "2": "ewallet"}
    method_code = method_map.get(method_choice, "")

    order = order_service.checkout(customer_id, cart, method_code)
    print(
        f"\nTransaksi BERHASIL! ID: {order.order_id} | "
        f"Metode: {order.payment_method} | Ref: {order.payment_reference}"
    )


def show_orders(order_service: OrderService) -> None:
    """Menampilkan riwayat pesanan dari JSON."""
    print("\n--- Riwayat Pesanan ---")
    orders = order_service.get_all_orders()
    if not orders:
        print("Belum ada pesanan.")
        return
    for order in orders:
        print(
            f"[{order.order_id}] {order.created_at} | {order.customer.name} | "
            f"Total: {format_rupiah(order.calculate_total())} | "
            f"Metode: {order.payment_method or '-'} | Status: {order.status}"
        )


def run_error_simulation(
    product_service: ProductService,
    order_service: OrderService,
) -> None:
    """Demonstrasi validasi encapsulation, @classmethod, @staticmethod, dan custom exception."""
    print("\n--- Simulasi Error & Konsep PBO ---")

    # 1. Validasi harga negatif (Encapsulation Setter -> InvalidProductError)
    try:
        Product("PTEST", "Produk Uji", "Umum", -5000, 5)
    except InvalidProductError as error:
        print(f"1. [OK] Harga negatif ditolak (InvalidProductError): {error}")

    # 2. Validasi stok negatif (Encapsulation Setter -> InvalidProductError)
    try:
        Product("PTEST", "Produk Uji", "Umum", 5000, -2)
    except InvalidProductError as error:
        print(f"2. [OK] Stok negatif ditolak (InvalidProductError): {error}")

    # 3. Class method create_discounted_product & Static method calculate_tax
    promo = Product.create_discounted_product("PPROMO", "Headset Promo", "Audio", 400_000, 25, 3)
    tax = Order.calculate_tax(promo.price, Order.TAX_RATE)
    print(
        f"3. [OK] Produk diskon 25% dari Rp 400.000 -> {format_rupiah(promo.price)} "
        f"| Pajak 11%: {format_rupiah(tax)}"
    )

    # 4. Stok tidak mencukupi (InsufficientStockError) tanpa mengubah stok
    products = product_service.get_all_products()
    if products:
        sample = products[0]
        stock_before = sample.stock
        try:
            order_service.checkout("C001", {sample.product_id: stock_before + 99}, "credit_card")
        except InsufficientStockError as error:
            status = order_service.last_checkout_status
            print(
                f"4. [OK] Stok kurang ditolak (InsufficientStockError): {error} "
                f"| Stok tetap: {sample.stock} | Status checkout: {status}"
            )

    # 5. Pembayaran ditolak (PaymentFailedError) saat total > saldo E-Wallet (10 juta)
    available = [p for p in products if p.stock > 0]
    target = max(available, key=lambda p: p.price * p.stock, default=None)
    if target and target.price * target.stock > 10_000_000:
        qty = min(target.stock, int(10_000_000 // target.price) + 1)
        try:
            order_service.checkout("C001", {target.product_id: qty}, "ewallet")
        except PaymentFailedError as error:
            status = order_service.last_checkout_status
            print(
                f"5. [OK] Pembayaran ditolak (PaymentFailedError): {error} "
                f"| Stok tetap: {target.stock} | Status checkout: {status}"
            )


def print_menu() -> None:
    """Menampilkan menu utama CLI."""
    print("\n=== NusaCommerce (Inventory & Order Processing) ===")
    print("1. Lihat Daftar Produk")
    print("2. Tambah Produk (Normal / Diskon)")
    print("3. Ubah Harga / Stok / Hapus Produk")
    print("4. Lihat & Tambah Pelanggan")
    print("5. Buat Pesanan & Proses Pembayaran")
    print("6. Lihat Riwayat Pesanan")
    print("7. Simulasi Error & Konsep PBO")
    print("0. Keluar")


def main() -> None:
    """Titik masuk utama program CLI."""
    try:
        product_service, customer_service, order_service = load_services()
    except DataStorageError as error:
        print(f"Gagal memuat data aplikasi: {error}")
        return

    while True:
        print_menu()
        choice = input("Pilih menu (0-7): ").strip()
        try:
            if choice == "1":
                show_products(product_service)
            elif choice == "2":
                handle_add_product(product_service)
            elif choice == "3":
                handle_update_product(product_service)
            elif choice == "4":
                handle_customers(customer_service)
            elif choice == "5":
                handle_checkout(product_service, customer_service, order_service)
            elif choice == "6":
                show_orders(order_service)
            elif choice == "7":
                run_error_simulation(product_service, order_service)
            elif choice == "0":
                print("Terima kasih telah menggunakan NusaCommerce.")
                break
            else:
                print("Menu tidak valid. Silakan pilih angka 0 sampai 7.")
        except (ECommerceError, ValueError) as error:
            print(f"[GAGAL] {error}")


if __name__ == "__main__":
    main()
