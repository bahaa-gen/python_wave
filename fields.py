class Field:
    def __init__(self, default=None, required=False):
        self.default = default
        self.required = required

    def __set_name__(self, owner, name):
        self.name = name
        self.owner = owner

    def __get__(self, instance, owner):
        if instance is None:
            return self
        # We use instance.__dict__.get to avoid infinit recursion
        return instance.__dict__.get(self.name, self.default)

    def __set__(self, instance, value):
        self.validate(value)
        instance.__dict__[self.name] = value

    def validate(self, value):
        pass


# To validate only text input at this time
class Char(Field):
    def validate(self, value):
        if value is not None and not isinstance(value, str):
            raise TypeError(f"{self.name} must be a text, got {type(value)}")



# To validate only integer positive number input at this time
class Integer(Field):
    def validate(self, value):
        if value is not None:
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{self.name} must be a integer, got {type(value)}")
        if value is not None and value < 0:
            raise ValueError(f"{self.name} must be non-negative integer, got {(value)}")


# To validate only float number input at this time
class Float(Field):
    def validate(self, value):
        if value is not None and not isinstance(value, (float, int)):
            raise TypeError(f"{self.name} must be a float, got {type(value)}")
        if value is not None and value < 0.0:
            raise ValueError(f"{self.name} must be non-negative float, got {value}")


# To validate only boolean value input at this time
class Boolean(Field):
    def validate(self, value):
        if value is not None and not isinstance(value, bool):
            raise TypeError(f"{self.name} must be a boolean, got {type(value)}")
