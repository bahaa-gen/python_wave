import json
import fields
from datetime import datetime
from functools import wraps


# Base class for all records. Auto-assign an ID on creation
class BaseRecord:
    _next_id = 1

    def __init__(self, *args, **kwargs):
        self.record_id = BaseRecord._next_id
        BaseRecord._next_id += 1
        for key, value in kwargs.items():
            setattr(self, key, value)
        super().__init__()

    def write(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)
        return True


# Tracks changes to a record. Adds an audit_log list to any class using it
class AuditMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.audit_log = []
        self.audit_log.append(f"Record {self.record_id} is created")

    def write(self, **kwargs):
        result = super().write(**kwargs)
        self.audit_log.append(f"Updated {kwargs} on {datetime.now().isoformat()}")
        return result

    def show_logs(self):
        for record in self.audit_log:
            print(record)


# Decorator raises ValueError if any numeric arg is <= 0
def validate_positive(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        for value in tuple(kwargs.values()) + args:
            if isinstance(value, (int, float)) and not isinstance(value, bool) and value <= 0:
                raise ValueError("Value must be positive")
        return func(*args, **kwargs)

    return wrapper


# Save a list of order to a JSON file
def export_orders(orders, filename="orders.json"):
    data = [order.to_dict() for order in orders]
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


class Customer(BaseRecord):
    _store = {}
    name = fields.Char(required=True)
    tier = fields.Char(required=True, default="Retail")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        Customer._store[self.record_id] = self


class Product(BaseRecord):
    _store = {}
    name = fields.Char(required=True)
    price = fields.Float(required=True)
    stock_quantity = fields.Integer(required=True, default=0)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        Product._store[self.record_id] = self

    def reduce_stock_quantity(self, quantity):
        if quantity > self.stock_quantity:
            raise ValueError("Stock quantity must be less than or equal to stock quantity")
        self.stock_quantity -= quantity


class Order(AuditMixin, BaseRecord):
    _store = {}
    customer_id = fields.Integer(required=True)
    product_id = fields.Integer(required=True)
    quantity = fields.Integer(required=True)
    state = fields.Char(required=True, default="draft")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        Order._store[self.record_id] = self

    @property
    def net_total(self):
        pro: Product | None = Product._store.get(self.product_id)
        if pro is None:
            raise ValueError(f"Product {self.product_id} not found")
        return self.quantity * pro.price

    def confirm(self):
        if self.state != "draft":
            raise ValueError("Order state must be 'draft'")
        pro: Product | None = Product._store.get(self.product_id)
        if pro is None:
            raise ValueError(f"Product {self.product_id} not found")
        pro.reduce_stock_quantity(self.quantity)
        self.write(state="confirmed")
