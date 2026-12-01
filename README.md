# CLI Mini-ERP (Odoo-like Demo)

A small pure-Python project that mimics Odoo's ORM style, with no external
libraries. Built as a learning project to understand how `write()`, mixins,
field descriptors, constraints and computed fields work together.

## Features

- **Odoo-style fields** (`fields.py`): `Char`, `Integer`, `Float`, `Boolean`
  descriptors that validate every assignment (type and sign checks).
- **Models** (`models.py`): `Customer`, `Product`, `Order`
  - `BaseRecord`: auto IDs, `required` validation, `write()`, `to_dict()`, `from_dict()`
  - `AuditMixin`: `audit_log` of creation and every update
  - `validate_positive`: decorator rejecting zero/negative numbers
  - `Order.confirm()`: `draft -> confirmed` and reduces product stock
    (raises `ValueError` if stock is insufficient)
  - `Order.net_total`: computed property (quantity x product price)
- **JSON persistence** (`storage.py`)
  - `save` / `load` for any model
  - `save_all` / `load_all` using one file per model, loaded in dependency order
  - Safe loading: missing file, corrupted JSON, bad records and broken
    references (unknown customer/product) are reported and skipped, not fatal
  - Original `record_id` values are preserved, and the ID counter advances
    past the highest loaded ID

## Project structure

| File | Purpose |
|---|---|
| `fields.py` | Field descriptors with validation |
| `models.py` | Customer, Product, Order, mixin, decorator |
| `storage.py` | JSON save/load and reference checks |
| `accounting.py` | Journal entries (planned) |
| `main.py` | Text menu (planned) |

## Design notes

- Orders store `customer_id` / `product_id` (not objects), so they serialize
  cleanly to JSON and are re-linked through each model's `_store`.
- `models.py` never imports `storage.py` (one-way dependency).
- Fields are discovered through `__mro__`, so inherited fields work too.

## Quick example

```python
from models import Customer, Product, Order
from storage import save_all, load_all

c = Customer(name="Ali")
p = Product(name="Pen", price=10, stock_quantity=5)
o = Order(customer_id=c.record_id, product_id=p.record_id, quantity=2)
o.confirm()
print(o.net_total)   # 20
save_all()           # customers.json, products.json, orders.json

# in a new run:
load_all()
```

## Roadmap

- [x] Split into modules
- [x] `Customer` / `Product` with validation
- [x] Stock check on order confirmation
- [x] JSON read/write with ID preservation and reference checks
- [ ] `search()` and `unlink()` with reference protection
- [ ] Accounting journal entries (Debit: Accounts Receivable, Credit: Sales Revenue)
- [ ] CLI menu in `main.py`
- [ ] Export `journals.json`

## Running

```
python main.py
```