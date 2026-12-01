import json


# Save a list of order to a JSON file
def export_orders(orders, filename="orders.json"):
    data = [order.to_dict() for order in orders]
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
