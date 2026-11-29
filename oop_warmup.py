import json
from datetime import datetime
from encodings import utf_8
from functools import wraps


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


def validate_positive(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        for value in tuple(kwargs.values()) + args:
            if isinstance(value, (int, float)) and not isinstance(value, bool) and value <= 0:
                raise ValueError("Value must be positive")
        return func(*args, **kwargs)

    return wrapper


class Order(AuditMixin, BaseRecord):
    def __init__(self, customer, tier, amount, discount=0, state="draft"):
        super().__init__(customer=customer, tier=tier, amount=amount, discount=discount, state=state)

    @property
    def net_total(self):
        return self.amount - self.discount

    @validate_positive
    def add_amount(self, extra):
        self.write(amount=self.amount + extra)

    @validate_positive
    def apply_discount(self, value):
        if value > self.amount:
            raise ValueError("Value must be less than or equal to amount")
        self.write(discount=value)

    def confirm(self):
        self.write(state="confirmed")

    def to_dict(self):
        return {
            "record_id": self.record_id,
            "customer": self.customer,
            "amount": self.amount,
            "discount": self.discount,
            "tier": self.tier,
            "state": self.state,
            "net_total": self.net_total,
        }


def export_orders(orders, filename="orders.json"):
    data = [order.to_dict() for order in orders]
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":

    if __name__ == "__main__":
        order1 = Order(customer="Ahmed", tier="wholesale", amount=500)
        order2 = Order(customer="Sara", tier="retail", amount=300)
        order3 = Order(customer="Nile Co.", tier="company", amount=1200)

        order1.add_amount(100)
        order1.apply_discount(50)
        order1.confirm()
        order3.confirm()

        print(f"Order 1 Net Total: {order1.net_total}")
        order1.show_logs()

        try:
            order1.apply_discount(-20)
        except ValueError as e:
            print(f"Caught Error: {e}")

        export_orders([order1, order2, order3])
        print("orders.json exported successfully!")
