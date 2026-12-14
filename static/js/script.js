/* =========================================================
   NusaCommerce - Interaksi sederhana di sisi browser.
   Catatan: JavaScript hanya membantu kenyamanan tampilan.
   Semua validasi dan perhitungan resmi tetap dilakukan Python.
   ========================================================= */

document.addEventListener("DOMContentLoaded", function () {
    // 1. Tombol menu pada layar kecil (smartphone/tablet).
    const toggleButton = document.querySelector("[data-nav-toggle]");
    const navMenu = document.querySelector("[data-nav-menu]");
    if (toggleButton && navMenu) {
        toggleButton.addEventListener("click", function () {
            navMenu.classList.toggle("open");
        });
    }

    // 2. Dialog konfirmasi sebelum menghapus produk atau mengonfirmasi pembayaran.
    document.querySelectorAll("form[data-confirm]").forEach(function (form) {
        form.addEventListener("submit", function (event) {
            if (!window.confirm(form.dataset.confirm)) {
                event.preventDefault();
            }
        });
    });

    // 3. Tombol tutup pesan notifikasi & auto-tutup pesan sukses setelah 6 detik.
    document.querySelectorAll("[data-alert]").forEach(function (alertBox) {
        const closeBtn = alertBox.querySelector("[data-alert-close]");
        if (closeBtn) {
            closeBtn.addEventListener("click", function () {
                alertBox.remove();
            });
        }
        if (alertBox.classList.contains("alert-success")) {
            setTimeout(function () {
                if (alertBox.parentNode) {
                    alertBox.remove();
                }
            }, 6000);
        }
    });

    // 4. Tombol +/- jumlah dan perkiraan harga pada halaman detail produk (Langkah 2).
    const qtyField = document.querySelector("[data-qty-field]");
    const minusBtn = document.querySelector("[data-qty-minus]");
    const plusBtn = document.querySelector("[data-qty-plus]");
    const detailSubtotal = document.querySelector("[data-detail-subtotal]");

    if (qtyField) {
        const minQty = parseInt(qtyField.min, 10) || 1;
        const maxQty = parseInt(qtyField.max, 10) || 999;
        const unitPrice = parseFloat(qtyField.dataset.unitPrice) || 0;

        function updateDetailSubtotal() {
            let value = parseInt(qtyField.value, 10);
            if (isNaN(value) || value < minQty) value = minQty;
            if (value > maxQty) value = maxQty;
            qtyField.value = value;
            if (detailSubtotal) {
                detailSubtotal.textContent = "Rp " + Math.round(value * unitPrice).toLocaleString("id-ID");
            }
        }

        if (minusBtn) {
            minusBtn.addEventListener("click", function () {
                qtyField.value = Math.max(minQty, (parseInt(qtyField.value, 10) || minQty) - 1);
                updateDetailSubtotal();
            });
        }
        if (plusBtn) {
            plusBtn.addEventListener("click", function () {
                qtyField.value = Math.min(maxQty, (parseInt(qtyField.value, 10) || minQty) + 1);
                updateDetailSubtotal();
            });
        }
        qtyField.addEventListener("input", updateDetailSubtotal);
        updateDetailSubtotal();
    }
});
