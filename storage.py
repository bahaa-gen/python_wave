"""JSON persistence. Knows about files; models know nothing about files."""
import json
import os

from models import Customer, Product, Order
from accounting import JournalEntry

CUSTOMERS_FILE = "customers.json"
PRODUCTS_FILE = "products.json"
ORDERS_FILE = "orders.json"
JOURNALS_FILE = "journals.json"

# The order matters: Orders point to Customers and Products,
# so those must be loaded first. Journal entries point to Orders,
# so they come last.
MODELS = [
    (Customer, CUSTOMERS_FILE),
    (Product, PRODUCTS_FILE),
    (Order, ORDERS_FILE),
    (JournalEntry, JOURNALS_FILE),
]


def save(records, filename):
    """Write any list of records to a JSON file (UTF-8, Arabic-safe)."""
    data = [record.to_dict() for record in records]
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load(cls, filename):
    """Read a JSON file and return a list of `cls` records.

    - Missing file     -> [] (normal on first run)
    - Corrupted JSON   -> message + []
    - One bad record   -> warning, skip it, keep loading the rest

    Records register themselves in cls._store inside __init__.
    """
    if not os.path.exists(filename):
        return []
    try:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Corrupted file {filename}: {e}")
        return []

    records = []
    for index, d in enumerate(data):
        try:
            records.append(cls.from_dict(d))
        except (TypeError, ValueError) as e:
            print(f"Skipped record {index}: {e}")
    return records


def _check_order_refs(orders):
    """Drop orders whose customer or product no longer exists.

    Builds a new list instead of removing from `orders` while looping over it.
    """
    valid = []
    for order in orders:
        if order.customer_id not in Customer._store:
            reason = f"customer {order.customer_id} not found"
        elif order.product_id not in Product._store:
            reason = f"product {order.product_id} not found"
        else:
            reason = None

        if reason is None:
            valid.append(order)
        else:
            print(f"Skipped order {order.record_id}: {reason}")
            # __init__ already registered it, so remove it from the store.
            Order._store.pop(order.record_id, None)
    return valid


def save_all():
    """Save every model (customers, products, orders, journals) to its file."""
    for cls, filename in MODELS:
        save(list(cls._store.values()), filename)


def load_all():
    """Load everything in dependency order, then check references.

    Orders are checked against customers and products,
    and journal entries are checked against orders.
    """
    for cls, filename in MODELS:
        records = load(cls, filename)
        if cls is Order:
            _check_order_refs(records)
        if cls is JournalEntry:
            _check_journal_refs(records)


def _check_journal_refs(journals):
    """Drop journal entries whose order no longer exists.

    Print a warning and remove each bad entry from JournalEntry._store
    instead of stopping the whole load.
    """
    for journal in journals:
        # unlink() only touches _store, so looping over the list is safe.
        if journal.order_id not in Order._store:
            print(f"Skipped journal {journal.record_id}. Order {journal.order_id} not found in Orders!")
            journal.unlink()