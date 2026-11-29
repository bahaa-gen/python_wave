from datetime import datetime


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

    def logShow(self):
        for record in self.audit_log:
            print(record)

