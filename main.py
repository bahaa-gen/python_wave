"""CLI menu: the user-facing layer. Logic lives in models, accounting and storage."""
from models import Customer, Order, Product
from accounting import confirm_order
from storage import save_all, load_all


def show_menu():
    """Print the menu options."""
    print("""
    Please select an option:
    1. Press '1' to create a new customer
    2. Press '2' to add a new order
    3. Press '3' to add a product
    4. Press '4' to confirm order
    0. Press '0' to quit
    """)


def create_customer():
    """Ask for a name and tier, then create a Customer."""
    Customer(
        name=input("Enter Customer name: "),
        tier=input("Enter tier: ")
    )


def add_product():
    """Ask for name, price and stock, then create a Product."""
    Product(
        name=input("Enter product name: "),
        price=float(input("Enter product price: ")),
        stock_quantity=int(input("Enter product quantity: "))
    )


def create_order():
    """Ask for customer, product and quantity, then create a draft Order."""
    Order(
        customer_id=int(input("Enter customer id: ")),
        product_id=int(input("Enter product id: ")),
        quantity=int(input("Enter quantity: "))
    )


def confirm_order_menu():
    """List draft orders, confirm the chosen one, and print its journal entry."""
    searched = Order.search(lambda draft_order: draft_order.state == "draft")
    if not searched:
        print("No draft orders\n")
        return None
    print("Draft orders are:\n")
    for order in searched:
        print(f" Order: {order.record_id} ordered by {order.customer_id}, the quantity is {order.quantity} of {order.product_id}")
    user_in = int(input("Input the number of the order you would like to confirm (0 to cancel):"))
    if user_in == 0:
        print("Cancelling...")
        return None
    order = Order._store.get(user_in)
    if order is None:
        print("No such order")
        return None
    try:
        entry = confirm_order(order)  # raises ValueError if stock is short
        print(f"Confirmed order successfully.\n Journal entry: {entry.record_id}\n Amount: {entry.amount}\n Date: {entry.date}")
        return entry
    except ValueError as e:
        print(e)
        return None