"""CLI menu: the user-facing layer. Logic lives in models, accounting and storage."""
from models import Customer, Order, Product
from accounting import confirm_order, JournalEntry
from storage import save_all, load_all, CUSTOMERS_FILE, PRODUCTS_FILE, ORDERS_FILE, JOURNALS_FILE


def show_menu():
    """Print the menu options."""
    print("""
    Please select an option:
    1. Press '1' to create a new customer
    2. Press '2' to add a product
    3. Press '3' to add an order
    4. Press '4' to confirm order
    5. Press '5' to show journal entry
    6. Press '6' to export to json
    0. Press '0' to quit
    """)


def create_customer():
    """Ask for a name and tier, then create a Customer."""
    name = input("Enter Customer name: ")
    tier = input("Enter Customer tier: ")
    if name.strip() == "":
        print("Name cannot be empty")
        return None
    Customer(
        name=name,
        tier=tier
    )
    print("Customer created successfully")


def add_product():
    """Ask for name, price and stock, then create a Product."""
    name = input("Enter Product name: ")
    price = input("Enter Product price: ")
    stock = input("Enter Product stock: ")

    if name.strip() == "":
        print("Name cannot be empty")
        return None
    try:
        valid_price = float(price)
        valid_stock = int(stock)
        Product(
            name=name,
            price=valid_price,
            stock_quantity=valid_stock
        )
        print("Product added successfully")
    except (ValueError, TypeError) as e:
        print(f"Invalid Input: {e}")


def create_order():
    """Ask for customer, product and quantity, then create a draft Order."""
    exists_customers = Customer.search()
    exists_products = Product.search()
    if not exists_customers:
        print("No customers yet, create one first")
        return None
    elif not exists_products:
        print("No products yet, create one first")
        return None
    else:
        for customer in exists_customers:
            print(f"Customer ID: {customer.record_id}, Customer Name: {customer.name}, Customer Tier: {customer.tier}")
        for product in exists_products:
            print(
                f"Product ID: {product.record_id}, Product Name: {product.name}, Product Quantity: {product.stock_quantity}")
    customer_id = input("Enter Customer ID: ")
    try:
        valid_customer_id = int(customer_id)
        if not Customer._store.get(valid_customer_id):
            print("Customer ID does not exist")
            return None
    except (ValueError, TypeError) as e:
        print(f"Invalid Input: {e}")
        return None
    product_id = input("Enter Product ID: ")
    try:
        valid_product_id = int(product_id)
        if not Product._store.get(valid_product_id):
            print("Product ID does not exist")
            return None
    except (ValueError, TypeError) as e:
        print(f"Invalid Input: {e}")
        return None
    quantity = input("Enter Quantity: ")
    try:
        valid_quantity = int(quantity)
        order = Order(
            customer_id=valid_customer_id,
            product_id=valid_product_id,
            quantity=valid_quantity
        )
        print(f"Created draft order successfully. Order ID: {order.record_id}")
    except (ValueError, TypeError) as e:
        print(f"Invalid Input: {e}")


def confirm_order_menu():
    """List draft orders, confirm the chosen one, and print its journal entry."""
    searched = Order.search(lambda draft_order: draft_order.state == "draft")
    if not searched:
        print("No draft orders\n")
        return None
    print("Draft orders are:\n")
    for order in searched:
        print(
            f" Order: {order.record_id} ordered by {order.customer_id}, the quantity is {order.quantity} of {order.product_id}")
    user_in = input("Input the number of the order you would like to confirm (0 to cancel):")
    valid_input = None
    try:
        valid_input = int(user_in)
    except (ValueError, TypeError) as e:
        print(f"Invalid Input: {e}")
        return None
    if valid_input == 0:
        print("Cancelling...")
        return None
    order = Order._store.get(valid_input)
    if order is None:
        print("No such order")
        return None
    try:
        entry = confirm_order(order)  # raises ValueError if stock is short
        print(
            f"Confirmed order successfully.\n Journal entry: {entry.record_id}\n Amount: {entry.amount}\n Date: {entry.date}")
        return entry
    except ValueError as e:
        print(e)
        return None


def show_journal_entries():
    """Print every journal entry as a table."""
    journals = JournalEntry.search()
    if not journals:
        print("No journal entries\n")
        return None
    print(f"{'ID':<8} | {'Order':<8} | {'Debit':<22} | {'Credit':<22} | {'Amount':>10}")
    print("-" * 82)
    for entry in journals:
        print(
            f"{entry.record_id:<8} | {entry.order_id:<8} | {entry.debit_account:<22} | {entry.credit_account:<22} | {entry.amount:>10.2f}")


def export_json():
    """Save all data to the JSON files and print their names."""
    save_all()
    print("Exported json successfully")
    files = [CUSTOMERS_FILE, PRODUCTS_FILE, ORDERS_FILE, JOURNALS_FILE]
    for file in files:
        print(file)


def main():
    """Load the data, then run the menu loop until the user quits (data is saved on exit)."""
    load_all()
    while True:
        show_menu()
        choice = input("Enter your choice: ")
        if choice == "1":
            create_customer()
        elif choice == "2":
            add_product()
        elif choice == "3":
            create_order()
        elif choice == "4":
            confirm_order_menu()
        elif choice == "5":
            show_journal_entries()
        elif choice == "6":
            export_json()
        elif choice == "0":
            save_all()
            break
        else:
            print("Invalid choice")


if __name__ == "__main__":
    main()