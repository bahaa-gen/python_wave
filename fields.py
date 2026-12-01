"""Odoo-style field descriptors.

A descriptor is a class attribute that controls how a value is read and
written on instances. Each Field validates a value *before* storing it, so an
invalid value can never end up inside a record.
"""


class Field:
    """Base descriptor. Subclasses override validate()."""

    def __init__(self, default=None, required=False):
        self.default = default      # returned when the record has no value yet
        self.required = required    # checked by BaseRecord.__init__

    def __set_name__(self, owner, name):
        # Python calls this once when the class body is created.
        # It tells the descriptor the attribute name it was assigned to.
        self.name = name
        self.owner = owner

    def __get__(self, instance, owner):
        # Accessed on the class (Product.name) -> return the Field itself,
        # which is what BaseRecord._get_fields relies on.
        if instance is None:
            return self
        # Read from instance.__dict__ directly to avoid infinite recursion
        # (getattr(instance, name) would call __get__ again).
        return instance.__dict__.get(self.name, self.default)

    def __set__(self, instance, value):
        self.validate(value)                  # raises TypeError/ValueError
        instance.__dict__[self.name] = value  # store only valid values

    def validate(self, value):
        """Hook for subclasses. The base class accepts anything."""
        pass


class Char(Field):
    """Text only."""

    def validate(self, value):
        if value is not None and not isinstance(value, str):
            raise TypeError(f"{self.name} must be a text, got {type(value)}")


class Integer(Field):
    """Non-negative whole numbers (zero is allowed, e.g. empty stock)."""

    def validate(self, value):
        if value is not None:
            # bool is a subclass of int in Python, so reject it explicitly.
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{self.name} must be an integer, got {type(value)}")
            if value < 0:
                raise ValueError(f"{self.name} must be a non-negative integer, got {value}")


class Float(Field):
    """Non-negative numbers (int or float)."""

    def validate(self, value):
        if value is not None:
            if isinstance(value, bool) or not isinstance(value, (float, int)):
                raise TypeError(f"{self.name} must be a float, got {type(value)}")
            if value < 0:
                raise ValueError(f"{self.name} must be non-negative, got {value}")


class Boolean(Field):
    """True / False only."""

    def validate(self, value):
        if value is not None and not isinstance(value, bool):
            raise TypeError(f"{self.name} must be a boolean, got {type(value)}")