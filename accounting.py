from datetime import datetime

import fields
from models import BaseRecord

ACCOUNTS_RECEIVABLE = "Accounts Receivable"
SALES_REVENUE = "Sales Revenue"


class JournalEntry(BaseRecord):
    _store = {}
    debit_account = fields.Char(required=True)
    credit_account = fields.Char(required=True)
    amount = fields.Float(required=True)
    order_id = fields.Integer(required=True)
    date = fields.Char(required=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        JournalEntry._store[self.record_id] = self


def confirm_order(order):
    order.confirm()
    entry = JournalEntry(
        debit_account=ACCOUNTS_RECEIVABLE,
        credit_account=SALES_REVENUE,
        amount=order.net_total,
        order_id=order.record_id,
        date=datetime.now().isoformat()
    )
    return entry
