# Class Diagram – NusaCommerce

## 1. Diagram Kelas

```mermaid
classDiagram
    class PaymentGateway {
        <<abstract>>
        #_method_name: str
        #_max_amount: float
        +reference_code: str
        +method_name: str
        +max_amount: float
        +validate_amount(amount: float) None
        +process_payment(amount: float)* bool
    }

    class CreditCardPayment {
        +DEFAULT_CARD_LIMIT: float = 20.000.000
        +process_payment(amount: float) bool
    }

    class EWalletPayment {
        +DEFAULT_BALANCE: float = 10.000.000
        -__balance: float
        +balance: float
        +process_payment(amount: float) bool
    }

    class Product {
        +product_id: str
        +name: str
        +category: str
        +description: str
        -__price: float
        -__stock: int
        +price: float (getter/setter)
        +stock: int (getter/setter)
        +has_enough_stock(quantity: int) bool
        +increase_stock(quantity: int) None
        +decrease_stock(quantity: int) None
        +create_discounted_product(...)$ Product
        +to_dict() dict
        +from_dict(data: dict)$ Product
    }

    class Customer {
        +customer_id: str
        +name: str
        +email: str
        +phone: str
        +to_dict() dict
        +from_dict(data: dict)$ Customer
    }

    class OrderItem {
        +product: Product
        +quantity: int
        +unit_price: float
        +add_quantity(quantity: int) None
        +get_subtotal() float
        +to_dict() dict
    }

    class Order {
        +TAX_RATE: float = 0.11
        +order_id: str
        +customer: Customer
        +created_at: str
        +status: str
        +payment_method: str
        +payment_reference: str
        -__items: list~OrderItem~
        +add_item(product: Product, quantity: int) None
        +get_items() list~OrderItem~
        +is_empty() bool
        +calculate_tax(amount: float, tax_rate: float)$ float
        +calculate_subtotal() float
        +get_tax() float
        +calculate_total() float
        +mark_as_paid(method: str, reference: str) None
        +mark_as_failed(method: str) None
        +to_dict() dict
        +from_dict(data, customers, products)$ Order
    }

    class ProductService {
        +app_data: AppData
        +storage: JsonStorage
        +get_all_products() list
        +get_product(product_id) Product
        +add_product(...) Product
        +update_product(...) Product
        +update_price(product_id, new_price) Product
        +add_stock(product_id, quantity) Product
        +reduce_stock(product_id, quantity) Product
        +delete_product(product_id) None
    }

    class CustomerService {
        +get_all_customers() list
        +get_customer(customer_id) Customer
        +register_customer(name, email, phone) Customer
    }

    class PaymentService {
        +PAYMENT_METHODS: dict
        +create_gateway(method_code)$ PaymentGateway
        +process(method_code, amount) PaymentGateway
    }

    class OrderService {
        +payment_service: PaymentService
        +get_all_orders() list
        +get_orders_by_customer(customer_id) list
        +get_order(order_id) Order
        +get_total_revenue() float
        +create_order(customer_id, cart) Order
        +checkout(customer_id, cart, payment_method) Order
        -_complete_order(order, gateway) None
    }

    class AppData {
        +products: dict~str, Product~
        +customers: dict~str, Customer~
        +orders: list~Order~
    }

    class JsonStorage {
        +file_path: Path
        +read_json() dict
        +write_json(data: dict) None
        +serialize(app_data)$ dict
        +deserialize(raw_data)$ AppData
        +load_data() AppData
        +save_data(app_data) None
    }

    PaymentGateway <|-- CreditCardPayment : Inheritance
    PaymentGateway <|-- EWalletPayment : Inheritance
    Order *-- "1..*" OrderItem : Composition
    Order o-- "1" Customer : Aggregation
    OrderItem o-- "1" Product : Aggregation
    OrderService --> PaymentService : menggunakan
    PaymentService ..> PaymentGateway : membuat
    ProductService --> AppData
    CustomerService --> AppData
    OrderService --> AppData
    ProductService --> JsonStorage
    CustomerService --> JsonStorage
    OrderService --> JsonStorage
    JsonStorage ..> AppData : membuat
```

Keterangan simbol: `-` private, `#` protected, `+` public, `*` metode abstrak, `$` class/static method.

## 2. Hubungan Antarobjek

| Hubungan | Kelas | Simbol | Arti |
|---|---|---|---|
| Inheritance | `CreditCardPayment`, `EWalletPayment` → `PaymentGateway` | `<|--` | Kelas turunan mewarisi kontrak pembayaran |
| Composition | `Order` ◆— `OrderItem` | `*--` | `OrderItem` dibuat dan dimiliki penuh oleh `Order` |
| Aggregation | `Order` ◇— `Customer` | `o--` | `Order` hanya menyimpan referensi `Customer` |
| Aggregation | `Order`/`OrderItem` ◇— `Product` | `o--` | `Order` (melalui `OrderItem`) menyimpan referensi `Product` |

## 3. Composition vs Aggregation

### Composition (Order ◆— OrderItem)
- `OrderItem` **dibuat di dalam** `Order.add_item()`; kode di luar tidak membuat `OrderItem` sendiri.
- Daftar item disimpan di atribut private `__items` dan hanya bisa dibaca lewat `get_items()` (salinan).
- Jika objek `Order` dihapus, `OrderItem` miliknya ikut hilang karena tidak ada yang mereferensikannya lagi.

### Aggregation (Order ◇— Customer, Order ◇— Product)
- `Customer` dan `Product` **dibuat terpisah** (oleh `CustomerService` / `ProductService`).
- Objek tersebut **diberikan lewat parameter**: `Order(order_id, customer)` dan `order.add_item(product, quantity)`.
- `Order` hanya menyimpan referensi. Jika `Order` dihapus, `Customer` dan `Product` tetap ada di katalog/daftar pelanggan.
- Di JSON, relasi disimpan sebagai ID (`customer_id`, `product_id`) lalu dihubungkan kembali saat dibaca.
