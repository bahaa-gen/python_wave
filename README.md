# Order Analyzer (Odoo-like Demo)

A small pure-Python project that mimics Odoo's ORM style — no external libraries.
Built as an educational demo to understand how `write()`, mixins, constraints,
and computed fields work together.

## ✨ Features

- `BaseRecord`: base class with auto-increment `record_id` and `write()` method
- `AuditMixin`: tracks every change and keeps an `audit_log` list
- `Order`: model with customer, tier, amount, discount, and state
- `@validate_positive`: decorator that rejects zero/negative numeric values
- `net_total`: computed property (amount − discount)
- `to_dict()` + `export_orders()`: export orders to `orders.json`
- Simple state machine: `draft` → `confirmed`

## 🚀 Run

```bash
python order.py