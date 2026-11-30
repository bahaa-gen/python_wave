import fields

class TestModel:
    name = fields.Char(required=True)
    age = fields.Integer(required=True)
    height = fields.Integer(required=True)
    weight = fields.Integer(required=True)

person = TestModel()
person.name = "Alex"
person.age = 90
person.height = 168
person.weight = 89

print(f"His name is {person.name} his age is {person.age} years old, and his height is {person.height} centimeters")

try:
    person.age = -90
except Exception as e:
    print(e)