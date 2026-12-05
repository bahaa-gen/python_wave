"""Domain models: BaseRecord, AuditMixin, Customer, Product, Order.

Rule: this module knows nothing about files. storage.py imports models,
never the other way round (avoids circular imports).
"""
from datetime import datetime
from functools import wraps

import fields


class BaseRecord:
    """Base class for every record: ID handling, validation, dict conversion."""

    # One counter shared by all models, so IDs are unique across the program.
    _next_id = 1

    def __init__(self, *args, **kwargs):
        """Validate the given values and assign the record its ID.

        record_id is only passed when loading a record from a file.
        """
        # Take record_id out first so the setattr loop below does not treat
        # it as a Field. It is only passed when loading from a file.
        record_id = kwargs.pop("record_id", None)

        # Each setattr goes through the Field descriptor -> type validation.
        for key, value in kwargs.items():
            setattr(self, key, value)

        # Required check. getattr applies the default, so a field with a
        # default (e.g. tier="Retail") passes even if it was not provided.
        for name, field in self._get_fields().items():
            if field.required and getattr(self, name) is None:
                raise ValueError(f"{name} is required")

        # The ID is assigned AFTER validation, so a failed record does not
        # burn an ID.
        if record_id is None:
            record_id = BaseRecord._next_id
        self.record_id = record_id

        # Keep the counter ahead of every ID in use. This is what prevents
        # collisions after loading records with old IDs from a file.
        BaseRecord._next_id = max(BaseRecord._next_id, record_id + 1)
        super().__init__()

    @classmethod
    def _get_fields(cls):
        """Return {name: Field} for this class and all its parents."""
        result = {}
        # __mro__ = the class plus all ancestors, so inherited fields count.
        for klass in cls.__mro__:
            for name, attr in vars(klass).items():
                if isinstance(attr, fields.Field):
                    result[name] = attr
        return result

    def to_dict(self):
        """Convert the record to a plain, JSON-ready dict."""
        data = {"record_id": self.record_id}  # not a Field, so added manually
        for name in self._get_fields():
            data[name] = getattr(self, name)
        return data

    @classmethod
    def from_dict(cls, data):
        """Build a record from a dict (the reverse of to_dict())."""
        data = dict(data)  # copy, never modify the caller's dict
        allowed = set(cls._get_fields()) | {"record_id"}
        # Drop unknown keys (e.g. a computed net_total saved by an old version).
        clean = {k: v for k, v in data.items() if k in allowed}
        return cls(**clean)  # __init__ validates and keeps the original ID

    def write(self, **kwargs):
        """Update fields (Odoo-style).

        Validation runs through the field descriptors.
        """
        for key, value in kwargs.items():
            setattr(self, key, value)
        return True

    @classmethod
    def search(cls, condition=None):
        """Return the records matching condition(record) (Odoo-style).

        Return all records if condition is None.
        """
        if condition is None:
            return list(cls._store.values())
        filtered = []
        for record in cls._store.values():
            if condition(record):
                filtered.append(record)
        return filtered

    def unlink(self):
        """Delete the record (Odoo-style).

        Remove this record from its model's _store.
        """
        self._store.pop(self.record_id, None)
        return True


class AuditMixin:
    """Add an in-memory audit_log (not saved to JSON) of creation and every write()."""

    def __init__(self, *args, **kwargs):
        """Create the record, then start its audit_log."""
        super().__init__(*args, **kwargs)
        self.audit_log = []
        self.audit_log.append(f"Record {self.record_id} is created")

    def write(self, **kwargs):
        """Update fields, then log the change in audit_log."""
        result = super().write(**kwargs)  # next write() in the MRO
        self.audit_log.append(f"Updated {kwargs} on {datetime.now().isoformat()}")
        return result

    def show_logs(self):
        """Print every audit_log entry."""
        for record in self.audit_log:
            print(record)


def validate_positive(func):
    """Raise ValueError if any numeric argument of the decorated function is <= 0."""

    @wraps(func)  # keep the original function's name and docstring
    def wrapper(*args, **kwargs):
        for value in tuple(kwargs.values()) + args:
            if isinstance(value, (int, float)) and not isinstance(value, bool) and value <= 0:
                raise ValueError("Value must be positive")
        return func(*args, **kwargs)

    return wrapper


class Customer(BaseRecord):
    """A customer, with a pricing tier (default "Retail")."""
    # _store is the in-memory table: {record_id: record}
    _store = {}
    name = fields.Char(required=True)
    tier = fields.Char(default="Retail")

    def __init__(self, *args, **kwargs):
        """Create the customer and register it in Customer._store."""
        super().__init__(*args, **kwargs)
        Customer._store[self.record_id] = self

    def unlink(self):
        """Delete the customer (Odoo-style).

        Raise ValueError if an order uses this customer.
        """
        if Order.search(lambda order: self.record_id == order.customer_id):
            raise ValueError(f"Cannot delete customer {self.record_id}: it has an existing order")
        return super().unlink()


class Product(BaseRecord):
    """A sellable product with a price and a stock quantity."""
    _store = {}
    name = fields.Char(required=True)
    price = fields.Float(required=True)
    stock_quantity = fields.Integer(default=0)

    def __init__(self, *args, **kwargs):
        """Create the product and register it in Product._store."""
        super().__init__(*args, **kwargs)
        Product._store[self.record_id] = self

    def reduce_stock_quantity(self, quantity):
        """Reduce stock; raise ValueError if there is not enough."""
        if quantity > self.stock_quantity:
            raise ValueError(
                f"Insufficient stock: requested {quantity}, available {self.stock_quantity}"
            )
        self.stock_quantity -= quantity

    def unlink(self):
        """Delete the product (Odoo-style).

        Raise ValueError if an order uses this product.
        """
        if Order.search(lambda order: self.record_id == order.product_id):
            raise ValueError(f"Cannot delete product {self.record_id}: it is used by an existing order")
        return super().unlink()


class Order(AuditMixin, BaseRecord):
    """A sales order for one product; its state goes draft -> confirmed."""
    _store = {}
    # Orders keep IDs, not objects. This keeps to_dict/JSON simple.
    customer_id = fields.Integer(required=True)
    product_id = fields.Integer(required=True)
    quantity = fields.Integer(required=True)
    state = fields.Char(default="draft")

    def __init__(self, *args, **kwargs):
        """Create the order and register it in Order._store."""
        super().__init__(*args, **kwargs)
        Order._store[self.record_id] = self

    @property
    def net_total(self):
        """Return quantity x product price (computed, not a Field, so not saved to JSON)."""
        pro = Product._store.get(self.product_id)
        if pro is None:
            raise ValueError(f"Product {self.product_id} not found")
        return self.quantity * pro.price

    def confirm(self):
        """Move the order from draft to confirmed and reduce the product stock.

        Raise ValueError if the order is not a draft, the product is missing,
        or the stock is insufficient.
        """
        if self.state != "draft":
            raise ValueError("Order state must be 'draft'")
        pro = Product._store.get(self.product_id)
        if pro is None:
            raise ValueError(f"Product {self.product_id} not found")
        pro.reduce_stock_quantity(self.quantity)
        self.write(state="confirmed")

    def unlink(self):
        """Delete the order (Odoo-style).

        Raise ValueError if a journal entry uses this order.
        """
        from accounting import JournalEntry
        if JournalEntry.search(lambda entry: self.record_id == entry.order_id):
            raise ValueError(f"Cannot delete order {self.record_id}: it has an existing journal entry")
        return super().unlink()