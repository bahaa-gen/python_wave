from datetime import datetime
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

    def show_log(self):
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
