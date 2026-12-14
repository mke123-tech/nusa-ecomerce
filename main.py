"""NusaCommerce - Aplikasi Web E-Commerce Sederhana.

main.py bertugas sebagai PENGHUBUNG antara tampilan website (frontend)
dan logika bisnis (backend):
- Inisialisasi Flask.
- Routing halaman Customer (termasuk proses pembelian 8 langkah) & Admin.
- Membaca input form lalu memanggil service.
- Menampilkan hasil ke template HTML.

Seluruh logika bisnis tetap berada di folder models/.
"""

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.wrappers import Response

from exceptions.custom_exceptions import (
    DataStorageError,
    InsufficientStockError,
    InvalidProductError,
    PaymentFailedError,
)
from models.domain import CreditCardPayment, EWalletPayment, Order
from models.services import CustomerService, OrderService, PaymentService, ProductService
from storage.persistence import DEFAULT_DATA_FILE, JsonStorage

app = Flask(__name__)
app.config["SECRET_KEY"] = "nusacommerce-local-secret-key"  # hanya untuk server lokal
app.config["DATA_FILE"] = DEFAULT_DATA_FILE

ADMIN_PASSWORD = "admin123"  # kata sandi akses admin lokal

# Nama ramah untuk metode pembayaran (tanpa istilah teknis).
PAYMENT_LABELS: dict[str, str] = {
    "credit_card": "Kartu Kredit (Simulasi)",
    "ewallet": "Dompet Digital / E-Wallet (Simulasi)",
}

# Tahapan proses pembelian untuk indikator langkah di tampilan Customer.
PURCHASE_STEPS: list[tuple[int, str]] = [
    (1, "Pilih Produk"),
    (2, "Tentukan Jumlah"),
    (3, "Periksa Keranjang"),
    (4, "Data Pelanggan"),
    (5, "Rincian Pembayaran"),
    (6, "Metode Pembayaran"),
    (7, "Konfirmasi"),
    (8, "Hasil Transaksi"),
]

# Kesalahan bisnis yang ditampilkan ke pengguna sebagai pesan ramah.
BUSINESS_ERRORS = (
    InvalidProductError,
    InsufficientStockError,
    PaymentFailedError,
    DataStorageError,
    ValueError,
)


# =====================================================================
# FUNGSI BANTU
# =====================================================================
def get_services() -> tuple[ProductService, CustomerService, OrderService]:
    """Membaca data terbaru dari JSON lalu membuat objek service.

    Data dimuat ulang pada setiap request sehingga tidak ada variabel
    global yang menyimpan transaksi, dan isi website selalu sama dengan
    isi file app_data.json.
    """
    storage = JsonStorage(app.config["DATA_FILE"])
    app_data = storage.load_data()
    return (
        ProductService(app_data, storage),
        CustomerService(app_data, storage),
        OrderService(app_data, storage, PaymentService()),
    )


def parse_float(text: str, field_name: str) -> float:
    """Mengubah teks form menjadi angka desimal."""
    try:
        return float(text)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} harus diisi dengan angka yang benar.") from None


def parse_int(text: str, field_name: str) -> int:
    """Mengubah teks form menjadi bilangan bulat."""
    try:
        return int(text)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} harus diisi dengan bilangan bulat.") from None


def get_session_cart() -> dict[str, int]:
    """Mengambil isi keranjang dari session: {product_id: jumlah}."""
    raw_cart = session.get("cart", {})
    if not isinstance(raw_cart, dict):
        return {}
    return {str(pid): int(qty) for pid, qty in raw_cart.items() if int(qty) > 0}


def save_session_cart(cart: dict[str, int]) -> None:
    """Menyimpan isi keranjang ke session."""
    session["cart"] = {pid: qty for pid, qty in cart.items() if qty > 0}
    session.modified = True


def parse_cart_form(form: dict) -> dict[str, int]:
    """Membaca input jumlah (qty_<ID>) dari form jika dikirim langsung."""
    cart: dict[str, int] = {}
    for key, value in form.items():
        if key.startswith("qty_") and value.strip():
            quantity = parse_int(value, "Jumlah pembelian")
            if quantity < 0:
                raise ValueError("Jumlah pembelian tidak boleh negatif.")
            if quantity > 0:
                cart[key.removeprefix("qty_")] = quantity
    return cart


def require_admin() -> Response | None:
    """Mengarahkan ke halaman masuk Admin jika pengguna bukan Admin."""
    if session.get("role") != "admin":
        flash("Silakan masuk sebagai Admin terlebih dahulu.", "error")
        return redirect(url_for("admin_login_page"))
    return None


def filter_products(
    product_list: list, query: str = "", category: str = ""
) -> list:
    """Menyaring produk berdasarkan kata kunci pencarian dan kategori."""
    result = product_list
    keyword = query.strip().lower()
    if keyword:
        result = [
            p for p in result
            if keyword in p.name.lower()
            or keyword in p.category.lower()
            or keyword in p.description.lower()
        ]
    if category.strip():
        result = [p for p in result if p.category == category.strip()]
    return result


@app.template_filter("rupiah")
def format_rupiah(value: float) -> str:
    """Filter template: 1500000 -> 'Rp 1.500.000'."""
    return "Rp " + f"{value:,.0f}".replace(",", ".")


@app.context_processor
def inject_globals() -> dict:
    """Menyediakan data navigasi, keranjang, dan tahapan ke semua template."""
    cart = get_session_cart()
    return {
        "current_role": session.get("role"),
        "current_name": session.get("customer_name", ""),
        "current_customer_id": session.get("customer_id"),
        "cart_count": sum(cart.values()),
        "purchase_steps": PURCHASE_STEPS,
        "active_endpoint": request.endpoint or "",
    }


@app.errorhandler(DataStorageError)
def handle_storage_error(_error: DataStorageError) -> tuple[str, int]:
    """Menampilkan pesan ramah jika penyimpanan data bermasalah."""
    return (
        render_template(
            "base.html",
            storage_error="Maaf, data sedang tidak dapat dimuat. Silakan coba beberapa saat lagi.",
        ),
        500,
    )


@app.errorhandler(500)
def handle_internal_error(_error: Exception) -> tuple[str, int]:
    """Mencegah pesan error teknis Python tampil ke pengguna."""
    return (
        render_template(
            "base.html",
            storage_error="Terjadi gangguan sementara pada sistem. Silakan kembali ke Beranda.",
        ),
        500,
    )


# =====================================================================
# HALAMAN UTAMA (CUSTOMER) & AKSES
# =====================================================================
@app.route("/")
def index() -> str:
    """Beranda NusaCommerce: identitas toko, pencarian, dan daftar produk."""
    product_service, _, _ = get_services()
    query = request.args.get("q", "")
    all_products = product_service.get_all_products()
    shown_products = filter_products(all_products, query=query)
    return render_template(
        "index.html",
        products=shown_products,
        query=query,
        total_products=len(all_products),
    )


@app.route("/admin/login")
def admin_login_page() -> str | Response:
    """Halaman masuk khusus Admin."""
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))
    return render_template("admin_login.html")


@app.route("/login/admin", methods=["POST"])
def login_admin() -> Response:
    """Masuk sebagai Admin menggunakan kata sandi sederhana."""
    if request.form.get("password") == ADMIN_PASSWORD:
        session.clear()
        session["role"] = "admin"
        flash("Berhasil masuk ke halaman Admin.", "success")
        return redirect(url_for("admin_dashboard"))
    flash("Kata sandi Admin tidak sesuai. Silakan coba lagi.", "error")
    return redirect(url_for("admin_login_page"))


@app.route("/login/customer", methods=["POST"])
def login_customer() -> Response:
    """Memilih akun pelanggan untuk melihat pesanan atau berbelanja."""
    _, customer_service, _ = get_services()
    next_url = request.form.get("next") or url_for("orders")
    try:
        customer = customer_service.get_customer(request.form.get("customer_id", ""))
    except ValueError:
        flash("Akun pelanggan tidak ditemukan. Silakan pilih kembali.", "error")
        return redirect(url_for("orders"))

    session["role"] = "customer"
    session["customer_id"] = customer.customer_id
    session["customer_name"] = customer.name
    flash(f"Selamat datang, {customer.name}.", "success")
    return redirect(next_url)


@app.route("/customers/register", methods=["POST"])
def register_customer() -> Response:
    """Mendaftarkan pelanggan baru lalu menggunakannya sebagai akun aktif."""
    _, customer_service, _ = get_services()
    next_url = request.form.get("next") or url_for("index")
    try:
        customer = customer_service.register_customer(
            request.form.get("name", ""),
            request.form.get("email", ""),
            request.form.get("phone", ""),
        )
    except BUSINESS_ERRORS as error:
        flash(str(error), "error")
        return redirect(next_url)

    session["role"] = "customer"
    session["customer_id"] = customer.customer_id
    session["customer_name"] = customer.name
    flash(f"Data pelanggan berhasil disimpan atas nama {customer.name}.", "success")
    return redirect(next_url)


@app.route("/logout")
def logout() -> Response:
    """Keluar dari mode Admin atau akun Pelanggan."""
    was_admin = session.get("role") == "admin"
    session.clear()
    flash("Anda telah keluar dari akun.", "success")
    return redirect(url_for("index") if not was_admin else url_for("index"))


# =====================================================================
# DASHBOARD ADMIN
# =====================================================================
@app.route("/admin")
def admin_dashboard() -> str | Response:
    """Dashboard Admin: ringkasan produk, pelanggan, pesanan, dan transaksi."""
    blocked = require_admin()
    if blocked:
        return blocked

    product_service, customer_service, order_service = get_services()
    all_products = product_service.get_all_products()
    all_customers = customer_service.get_all_customers()
    all_orders = order_service.get_all_orders()

    paid_count = sum(1 for o in all_orders if o.status == Order.STATUS_PAID)
    failed_count = sum(1 for o in all_orders if o.status != Order.STATUS_PAID)
    low_stock_count = sum(1 for p in all_products if p.stock < 5)

    return render_template(
        "admin_dashboard.html",
        product_count=len(all_products),
        customer_count=len(all_customers),
        order_count=len(all_orders),
        revenue=order_service.get_total_revenue(),
        paid_count=paid_count,
        failed_count=failed_count,
        low_stock_count=low_stock_count,
        recent_orders=all_orders[:5],
        paid_status=Order.STATUS_PAID,
    )


# =====================================================================
# PRODUK (CUSTOMER & ADMIN)
# =====================================================================
@app.route("/products")
def products() -> str:
    """Admin: Kelola Produk. Customer: Semua Produk (Langkah 1)."""
    product_service, _, _ = get_services()
    all_products = product_service.get_all_products()

    if session.get("role") == "admin":
        edit_product = None
        edit_id = request.args.get("edit")
        if edit_id:
            try:
                edit_product = product_service.get_product(edit_id)
            except InvalidProductError:
                flash("Produk yang dipilih tidak ditemukan.", "error")
        return render_template(
            "products.html",
            products=all_products,
            edit_product=edit_product,
        )

    query = request.args.get("q", "")
    category = request.args.get("category", "")
    categories = sorted({p.category for p in all_products})
    shown_products = filter_products(all_products, query=query, category=category)
    return render_template(
        "products.html",
        products=shown_products,
        query=query,
        selected_category=category,
        categories=categories,
        current_step=1,
    )


@app.route("/products/<product_id>")
def product_detail(product_id: str) -> str | Response:
    """Langkah 2: Lihat detail produk dan tentukan jumlah pembelian."""
    product_service, _, _ = get_services()
    try:
        product = product_service.get_product(product_id)
    except InvalidProductError:
        flash("Produk tidak ditemukan.", "error")
        return redirect(url_for("products"))

    in_cart = get_session_cart().get(product_id, 0)
    return render_template(
        "product_detail.html",
        product=product,
        in_cart=in_cart,
        current_step=2,
    )


@app.route("/products/add", methods=["POST"])
def add_product() -> Response:
    """Admin menambahkan produk baru."""
    blocked = require_admin()
    if blocked:
        return blocked

    product_service, _, _ = get_services()
    form = request.form
    try:
        product_service.add_product(
            name=form.get("name", ""),
            category=form.get("category", ""),
            price=parse_float(form.get("price"), "Harga Produk"),
            stock=parse_int(form.get("stock"), "Jumlah Stok"),
            description=form.get("description", ""),
            discount_percent=parse_float(form.get("discount") or "0", "Diskon"),
        )
    except BUSINESS_ERRORS as error:
        flash(str(error), "error")
    else:
        flash("Produk berhasil ditambahkan.", "success")
    return redirect(url_for("products"))


@app.route("/products/<product_id>/update", methods=["POST"])
def update_product(product_id: str) -> Response:
    """Admin mengubah informasi, harga, dan stok produk."""
    blocked = require_admin()
    if blocked:
        return blocked

    product_service, _, _ = get_services()
    form = request.form
    try:
        product_service.update_product(
            product_id,
            name=form.get("name", ""),
            category=form.get("category", ""),
            description=form.get("description", ""),
            price=parse_float(form.get("price"), "Harga Produk"),
            stock=parse_int(form.get("stock"), "Jumlah Stok"),
        )
    except BUSINESS_ERRORS as error:
        flash(str(error), "error")
        return redirect(url_for("products", edit=product_id))
    flash("Perubahan produk berhasil disimpan.", "success")
    return redirect(url_for("products"))


@app.route("/products/<product_id>/price", methods=["POST"])
def update_price(product_id: str) -> Response:
    """Admin mengubah harga produk secara cepat."""
    blocked = require_admin()
    if blocked:
        return blocked

    product_service, _, _ = get_services()
    try:
        product = product_service.update_price(
            product_id, parse_float(request.form.get("price"), "Harga Produk")
        )
    except BUSINESS_ERRORS as error:
        flash(str(error), "error")
    else:
        flash(f"Harga '{product.name}' berhasil diubah menjadi {format_rupiah(product.price)}.",
              "success")
    return redirect(url_for("products"))


@app.route("/products/<product_id>/stock", methods=["POST"])
def update_stock(product_id: str) -> Response:
    """Admin menambah atau mengurangi stok barang."""
    blocked = require_admin()
    if blocked:
        return blocked

    product_service, _, _ = get_services()
    try:
        quantity = parse_int(request.form.get("quantity"), "Jumlah Stok")
        if request.form.get("action") == "reduce":
            product = product_service.reduce_stock(product_id, quantity)
        else:
            product = product_service.add_stock(product_id, quantity)
    except InsufficientStockError:
        flash("Stok produk tidak mencukupi untuk dikurangi.", "error")
    except BUSINESS_ERRORS as error:
        flash(str(error), "error")
    else:
        flash(f"Stok '{product.name}' sekarang {product.stock} unit.", "success")
    return redirect(url_for("products"))


@app.route("/products/<product_id>/delete", methods=["POST"])
def delete_product(product_id: str) -> Response:
    """Admin menghapus produk."""
    blocked = require_admin()
    if blocked:
        return blocked

    product_service, _, _ = get_services()
    try:
        product_service.delete_product(product_id)
    except BUSINESS_ERRORS as error:
        flash(str(error), "error")
    else:
        flash("Produk berhasil dihapus.", "success")
    return redirect(url_for("products"))


# =====================================================================
# KERANJANG BELANJA (LANGKAH 3)
# =====================================================================
@app.route("/cart")
def cart() -> str:
    """Langkah 3: Periksa Keranjang belanja."""
    product_service, _, _ = get_services()
    session_cart = get_session_cart()

    cart_items = []
    subtotal = 0.0
    cleaned_cart: dict[str, int] = {}

    for product_id, quantity in session_cart.items():
        try:
            product = product_service.get_product(product_id)
        except InvalidProductError:
            continue
        item_subtotal = round(product.price * quantity, 2)
        subtotal += item_subtotal
        cleaned_cart[product_id] = quantity
        cart_items.append(
            {
                "product": product,
                "quantity": quantity,
                "subtotal": item_subtotal,
                "stock_ok": product.has_enough_stock(quantity),
            }
        )

    if cleaned_cart != session_cart:
        save_session_cart(cleaned_cart)

    return render_template(
        "cart.html",
        cart_items=cart_items,
        subtotal=round(subtotal, 2),
        current_step=3,
    )


@app.route("/cart/add", methods=["POST"])
def cart_add() -> Response:
    """Memasukkan produk ke keranjang setelah memeriksa stok."""
    product_service, _, _ = get_services()
    product_id = request.form.get("product_id", "")
    go_to = request.form.get("go_to", "")

    try:
        product = product_service.get_product(product_id)
        quantity = parse_int(request.form.get("quantity", "1"), "Jumlah")
        if quantity <= 0:
            raise ValueError("Jumlah pembelian harus minimal 1.")

        current_cart = get_session_cart()
        new_quantity = current_cart.get(product_id, 0) + quantity
        if not product.has_enough_stock(new_quantity):
            raise InsufficientStockError(product.name, new_quantity, product.stock)

        current_cart[product_id] = new_quantity
        save_session_cart(current_cart)
    except InsufficientStockError as error:
        flash(
            f"Stok produk tidak mencukupi. Sisa stok '{error.product_name}' "
            f"hanya {error.available} unit.",
            "error",
        )
        return redirect(url_for("product_detail", product_id=product_id))
    except BUSINESS_ERRORS as error:
        flash(str(error), "error")
        return redirect(url_for("products"))

    flash("Produk berhasil dimasukkan ke keranjang.", "success")
    if go_to == "cart":
        return redirect(url_for("cart"))
    return redirect(request.referrer or url_for("cart"))


@app.route("/cart/update/<product_id>", methods=["POST"])
def cart_update(product_id: str) -> Response:
    """Mengubah jumlah barang di keranjang."""
    product_service, _, _ = get_services()
    current_cart = get_session_cart()
    try:
        quantity = parse_int(request.form.get("quantity", "0"), "Jumlah")
        if quantity <= 0:
            current_cart.pop(product_id, None)
            save_session_cart(current_cart)
            flash("Produk dihapus dari keranjang.", "success")
            return redirect(url_for("cart"))

        product = product_service.get_product(product_id)
        if not product.has_enough_stock(quantity):
            raise InsufficientStockError(product.name, quantity, product.stock)

        current_cart[product_id] = quantity
        save_session_cart(current_cart)
        flash("Jumlah produk di keranjang berhasil diperbarui.", "success")
    except InsufficientStockError as error:
        flash(
            f"Stok produk tidak mencukupi. Sisa stok '{error.product_name}' "
            f"hanya {error.available} unit.",
            "error",
        )
    except BUSINESS_ERRORS as error:
        flash(str(error), "error")
    return redirect(url_for("cart"))


@app.route("/cart/remove/<product_id>", methods=["POST"])
def cart_remove(product_id: str) -> Response:
    """Menghapus satu produk dari keranjang."""
    current_cart = get_session_cart()
    if product_id in current_cart:
        current_cart.pop(product_id)
        save_session_cart(current_cart)
        flash("Produk dihapus dari keranjang.", "success")
    return redirect(url_for("cart"))


# =====================================================================
# PROSES PEMBELIAN BERTAHAP (LANGKAH 4 - 7)
# =====================================================================
def _require_non_empty_cart() -> tuple[dict[str, int], Response | None]:
    """Memastikan keranjang tidak kosong sebelum lanjut ke pembayaran."""
    current_cart = get_session_cart()
    if not current_cart:
        flash("Keranjang Anda masih kosong. Silakan pilih produk terlebih dahulu.", "error")
        return {}, redirect(url_for("cart"))
    return current_cart, None


@app.route("/checkout/customer", methods=["GET", "POST"])
def checkout_customer() -> str | Response:
    """Langkah 4: Pilih atau isi Data Pelanggan."""
    _, empty_redirect = _require_non_empty_cart()
    if empty_redirect:
        return empty_redirect

    _, customer_service, _ = get_services()

    if request.method == "POST":
        mode = request.form.get("mode", "existing")
        try:
            if mode == "new":
                customer = customer_service.register_customer(
                    request.form.get("name", ""),
                    request.form.get("email", ""),
                    request.form.get("phone", ""),
                )
            else:
                customer = customer_service.get_customer(request.form.get("customer_id", ""))
        except BUSINESS_ERRORS as error:
            flash(str(error), "error")
            return redirect(url_for("checkout_customer"))

        session["role"] = "customer"
        session["customer_id"] = customer.customer_id
        session["customer_name"] = customer.name
        return redirect(url_for("checkout_review"))

    return render_template(
        "checkout.html",
        step_mode="customer",
        current_step=4,
        customers=customer_service.get_all_customers(),
    )


@app.route("/checkout/review")
def checkout_review() -> str | Response:
    """Langkah 5: Periksa Rincian Pembayaran (dihitung ulang di backend)."""
    current_cart, empty_redirect = _require_non_empty_cart()
    if empty_redirect:
        return empty_redirect

    customer_id = session.get("customer_id")
    if not customer_id:
        flash("Silakan pilih atau isi data pelanggan terlebih dahulu.", "error")
        return redirect(url_for("checkout_customer"))

    _, _, order_service = get_services()
    try:
        preview_order = order_service.create_order(customer_id, current_cart)
    except InsufficientStockError as error:
        flash(
            f"Stok produk tidak mencukupi. Sisa stok '{error.product_name}' "
            f"hanya {error.available} unit.",
            "error",
        )
        return redirect(url_for("cart"))
    except BUSINESS_ERRORS as error:
        flash(str(error), "error")
        return redirect(url_for("cart"))

    return render_template(
        "checkout.html",
        step_mode="review",
        current_step=5,
        order=preview_order,
        tax_percent=int(Order.TAX_RATE * 100),
    )


@app.route("/checkout/payment", methods=["GET", "POST"])
def checkout_payment() -> str | Response:
    """Langkah 6: Pilih Metode Pembayaran."""
    current_cart, empty_redirect = _require_non_empty_cart()
    if empty_redirect:
        return empty_redirect

    customer_id = session.get("customer_id")
    if not customer_id:
        return redirect(url_for("checkout_customer"))

    if request.method == "POST":
        method = request.form.get("payment_method", "")
        if method not in PAYMENT_LABELS:
            flash("Silakan pilih salah satu metode pembayaran.", "error")
            return redirect(url_for("checkout_payment"))
        session["payment_method"] = method
        return redirect(url_for("checkout_confirm"))

    _, _, order_service = get_services()
    try:
        preview_order = order_service.create_order(customer_id, current_cart)
    except BUSINESS_ERRORS as error:
        flash(str(error), "error")
        return redirect(url_for("cart"))

    return render_template(
        "checkout.html",
        step_mode="payment",
        current_step=6,
        order=preview_order,
        selected_method=session.get("payment_method", "credit_card"),
        payment_labels=PAYMENT_LABELS,
        card_limit=CreditCardPayment.DEFAULT_CARD_LIMIT,
        ewallet_balance=EWalletPayment.DEFAULT_BALANCE,
    )


@app.route("/checkout/confirm")
def checkout_confirm() -> str | Response:
    """Langkah 7: Konfirmasi Pembayaran sebelum transaksi diproses."""
    current_cart, empty_redirect = _require_non_empty_cart()
    if empty_redirect:
        return empty_redirect

    customer_id = session.get("customer_id")
    payment_method = session.get("payment_method")
    if not customer_id:
        return redirect(url_for("checkout_customer"))
    if payment_method not in PAYMENT_LABELS:
        return redirect(url_for("checkout_payment"))

    _, _, order_service = get_services()
    try:
        preview_order = order_service.create_order(customer_id, current_cart)
    except BUSINESS_ERRORS as error:
        flash(str(error), "error")
        return redirect(url_for("cart"))

    return render_template(
        "checkout.html",
        step_mode="confirm",
        current_step=7,
        order=preview_order,
        tax_percent=int(Order.TAX_RATE * 100),
        payment_method=payment_method,
        payment_label=PAYMENT_LABELS[payment_method],
    )


@app.route("/checkout/pay", methods=["POST"])
def pay() -> Response:
    """Memproses pembayaran simulasi melalui OrderService dan PaymentGateway.

    Harga, stok, dan total dihitung ulang sepenuhnya di backend.
    """
    _, _, order_service = get_services()
    customer_id = session.get("customer_id", "")
    if not customer_id:
        flash("Silakan pilih atau isi data pelanggan terlebih dahulu.", "error")
        return redirect(url_for("checkout_customer"))

    try:
        cart_data = parse_cart_form(request.form) or get_session_cart()
        payment_method = request.form.get("payment_method") or session.get("payment_method", "")
        order = order_service.checkout(customer_id, cart_data, payment_method)
    except PaymentFailedError:
        flash(
            "Pembayaran gagal. Total melebihi batas simulasi metode yang dipilih. "
            "Silakan coba kembali dengan metode pembayaran lain.",
            "error",
        )
        return redirect(url_for("checkout_payment"))
    except InsufficientStockError as error:
        flash(
            f"Stok produk tidak mencukupi. Sisa stok '{error.product_name}' "
            f"hanya {error.available} unit.",
            "error",
        )
        return redirect(url_for("cart"))
    except BUSINESS_ERRORS as error:
        flash(str(error), "error")
        return redirect(url_for("cart"))
    else:
        session.pop("cart", None)
        session.pop("payment_method", None)
        flash("Pembayaran berhasil.", "success")
        return redirect(url_for("order_detail", order_id=order.order_id))


# =====================================================================
# PELANGGAN & PESANAN
# =====================================================================
@app.route("/customers")
def customers() -> str | Response:
    """Admin melihat Data Pelanggan."""
    blocked = require_admin()
    if blocked:
        return blocked

    _, customer_service, order_service = get_services()
    customer_list = customer_service.get_all_customers()
    order_counts = {
        c.customer_id: len(order_service.get_orders_by_customer(c.customer_id))
        for c in customer_list
    }
    return render_template("customers.html", customers=customer_list, order_counts=order_counts)


@app.route("/orders")
def orders() -> str:
    """Admin: Pesanan Masuk. Customer: Pesanan Saya."""
    _, customer_service, order_service = get_services()
    role = session.get("role")

    if role == "admin":
        order_list = order_service.get_all_orders()
        return render_template(
            "orders.html",
            orders=order_list,
            paid_status=Order.STATUS_PAID,
            customers=[],
        )

    customer_id = session.get("customer_id")
    order_list = order_service.get_orders_by_customer(customer_id) if customer_id else []
    return render_template(
        "orders.html",
        orders=order_list,
        paid_status=Order.STATUS_PAID,
        customers=customer_service.get_all_customers(),
    )


@app.route("/orders/<order_id>")
def order_detail(order_id: str) -> str | Response:
    """Langkah 8: Menampilkan Hasil Transaksi / struk pesanan."""
    _, _, order_service = get_services()
    role = session.get("role")

    try:
        order = order_service.get_order(order_id)
    except ValueError:
        flash("Pesanan tidak ditemukan.", "error")
        return redirect(url_for("orders"))

    # Customer hanya boleh melihat pesanan miliknya sendiri.
    if role != "admin" and order.customer.customer_id != session.get("customer_id"):
        flash("Silakan pilih akun pelanggan Anda untuk melihat pesanan ini.", "error")
        return redirect(url_for("orders"))

    return render_template(
        "receipt.html",
        order=order,
        paid_status=Order.STATUS_PAID,
        current_step=8 if role != "admin" else None,
    )


if __name__ == "__main__":
    app.run(debug=True)
