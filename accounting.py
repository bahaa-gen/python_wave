"""Accounting: journal entries created when an order is confirmed.

Rule: this module imports models, never the other way round
(avoids circular imports).
"""
from datetime import datetime

import fields
from models import BaseRecord

# Defined once so a typo cannot create a second, different account.
ACCOUNTS_RECEIVABLE = "Accounts Receivable"
SALES_REVENUE = "Sales Revenue"


class JournalEntry(BaseRecord):
    """One accounting entry (debit/credit) linked to an order."""
    _store = {}
    debit_account = fields.Char(required=True)
    credit_account = fields.Char(required=True)
    amount = fields.Float(required=True)
    order_id = fields.Integer(required=True)
    date = fields.Char(required=True)  # ISO text, passed by confirm_order

    def __init__(self, *args, **kwargs):
        """Create the entry and register it in JournalEntry._store."""
        super().__init__(*args, **kwargs)
        JournalEntry._store[self.record_id] = self


def confirm_order(order):
    """Confirm the order, then create and return its JournalEntry.

    Raise ValueError (from order.confirm()) if the order cannot be confirmed.
    """
    order.confirm()  # first: if stock is short it raises, so no entry is created
    entry = JournalEntry(
        debit_account=ACCOUNTS_RECEIVABLE,
        credit_account=SALES_REVENUE,
        amount=order.net_total,
        order_id=order.record_id,
        date=datetime.now().isoformat()
    )
    return entry