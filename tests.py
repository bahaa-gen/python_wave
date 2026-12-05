"""Short test suite for the Mini-ERP. Run next to main.py:
    python -m unittest tests_short -v
Each test runs in a temp folder, so your real *.json files are safe.
"""
import contextlib
import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch

import main
from accounting import JournalEntry, confirm_order
from models import BaseRecord, Customer, Order, Product, validate_positive
from storage import load_all, save_all


def reset_memory():
    for cls in (Customer, Product, Order, JournalEntry):
        cls._store.clear()
    BaseRecord._next_id = 1


def run(func, answers=()):
    """Run func() with input() answered from a list; return what it printed."""
    buffer = io.StringIO()
    with patch("builtins.input", side_effect=list(answers)):
        with contextlib.redirect_stdout(buffer):
            func()
    return buffer.getvalue()


def read_json(name):
    with open(name, encoding="utf-8") as f:
        return json.load(f)


class Base(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        os.chdir(self._tmp.name)
        reset_memory()

    def tearDown(self):
        os.chdir(self._cwd)
        self._tmp.cleanup()
        reset_memory()

    def make_order(self, stock=5, quantity=2, price=10.0):
        customer = Customer(name="Ali", tier="Retail")
        product = Product(name="Pen", price=price, stock_quantity=stock)
        return Order(customer_id=customer.record_id,
                     product_id=product.record_id, quantity=quantity)


# ---- Stage 1: models --------------------------------------------------------
class Stage1Models(Base):
    def test_bad_values_are_rejected(self):
        cases = [
            (TypeError, dict(name="Pen", price="10", stock_quantity=1)),
            (TypeError, dict(name="Pen", price=1, stock_quantity=2.5)),
            (ValueError, dict(name="Pen", price=-5, stock_quantity=1)),
            (ValueError, dict(name="Pen", price=1, stock_quantity=-1)),
            (ValueError, dict(price=1, stock_quantity=1)),  # name required
        ]
        for error, kwargs in cases:
            with self.subTest(kwargs=kwargs), self.assertRaises(error):
                Product(**kwargs)

    def test_dict_roundtrip_keeps_id(self):
        product = Product(record_id=50, name="Pen", price=1, stock_quantity=1)
        copy = Product.from_dict(product.to_dict())
        self.assertEqual(copy.to_dict(), product.to_dict())
        self.assertEqual(Customer(name="Ali").record_id, 51)

    def test_audit_log(self):
        order = self.make_order()
        order.write(quantity=3)
        self.assertEqual(len(order.audit_log), 2)
        self.assertNotIn("audit_log", order.to_dict())

    def test_validate_positive(self):
        @validate_positive
        def add(a, b):
            return a + b

        self.assertEqual(add(2, 3), 5)
        for args in ((0, 3), (2, -3)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                add(*args)

    def test_net_total_is_computed_not_saved(self):
        order = self.make_order(quantity=3, price=12.5)
        self.assertAlmostEqual(order.net_total, 37.5)
        self.assertNotIn("net_total", order.to_dict())


# ---- Stage 2: search and unlink ---------------------------------------------
class Stage2SearchUnlink(Base):
    def test_search(self):
        Product(name="Pen", price=5, stock_quantity=1)
        Product(name="Book", price=50, stock_quantity=1)
        self.assertEqual(len(Product.search()), 2)
        self.assertEqual([p.name for p in Product.search(lambda p: p.price > 10)],
                         ["Book"])

    def test_unlink_is_blocked_when_referenced(self):
        order = self.make_order()
        customer = Customer._store[order.customer_id]
        product = Product._store[order.product_id]
        for record in (customer, product):
            with self.subTest(record=type(record).__name__):
                with self.assertRaises(ValueError):
                    record.unlink()
        confirm_order(order)
        with self.assertRaises(ValueError):  # order has a journal entry
            order.unlink()


# ---- Stage 3: stock and journal entry ---------------------------------------
class Stage3StockAndJournal(Base):
    def test_confirm_reduces_stock(self):
        order = self.make_order(stock=5, quantity=2)
        order.confirm()
        self.assertEqual(order.state, "confirmed")
        self.assertEqual(Product._store[order.product_id].stock_quantity, 3)

    def test_short_stock_changes_nothing(self):
        order = self.make_order(stock=1, quantity=5)
        with self.assertRaises(ValueError):
            confirm_order(order)
        self.assertEqual(order.state, "draft")
        self.assertEqual(Product._store[order.product_id].stock_quantity, 1)
        self.assertEqual(JournalEntry.search(), [])

    def test_journal_entry(self):
        order = self.make_order(quantity=2)  # 2 x 10 = 20
        entry = confirm_order(order)
        self.assertEqual(entry.debit_account, "Accounts Receivable")
        self.assertEqual(entry.credit_account, "Sales Revenue")
        self.assertAlmostEqual(entry.amount, 20.0)
        self.assertEqual(entry.order_id, order.record_id)

    def test_confirm_twice_is_rejected(self):
        order = self.make_order()
        confirm_order(order)
        with self.assertRaises(ValueError):
            confirm_order(order)
        self.assertEqual(len(JournalEntry.search()), 1)


# ---- Stage 4: storage -------------------------------------------------------
class Stage4Storage(Base):
    def test_roundtrip_after_confirm(self):
        confirm_order(self.make_order(stock=5, quantity=2))
        save_all()
        reset_memory()  # program closed and reopened
        load_all()
        self.assertEqual(list(Order._store.values())[0].state, "confirmed")
        self.assertEqual(list(Product._store.values())[0].stock_quantity, 3)
        self.assertAlmostEqual(list(JournalEntry._store.values())[0].amount, 20)

    def test_missing_and_corrupted_files_do_not_crash(self):
        load_all()  # no files at all
        with open("products.json", "w", encoding="utf-8") as f:
            f.write("{not json")
        with contextlib.redirect_stdout(io.StringIO()):
            load_all()
        self.assertEqual(Product.search(), [])

    def test_order_with_missing_customer_is_dropped(self):
        for name, data in {
            "customers.json": [{"record_id": 1, "name": "Ali", "tier": "Retail"}],
            "products.json": [{"record_id": 2, "name": "Pen", "price": 10.0,
                               "stock_quantity": 5}],
            "orders.json": [
                {"record_id": 3, "customer_id": 1, "product_id": 2,
                 "quantity": 1, "state": "draft"},
                {"record_id": 4, "customer_id": 99, "product_id": 2,
                 "quantity": 1, "state": "draft"}],
        }.items():
            with open(name, "w", encoding="utf-8") as f:
                json.dump(data, f)
        with contextlib.redirect_stdout(io.StringIO()):
            load_all()
        self.assertIn(3, Order._store)
        self.assertNotIn(4, Order._store)


# ---- Stage 5: CLI functions -------------------------------------------------
class Stage5Cli(Base):
    def test_add_product_bad_inputs(self):
        bad = [["", "10", "5"], ["Pen", "abc", "5"], ["Pen", "-5", "5"],
               ["Pen", "10", "-1"], ["Pen", "10", "2.5"], ["Pen", "", "5"]]
        for answers in bad:
            with self.subTest(answers=answers):
                run(main.add_product, answers)
                self.assertEqual(Product.search(), [])
        self.assertIn("success", run(main.add_product, ["Pen", "10", "5"]).lower())

    def test_create_customer(self):
        run(main.create_customer, ["", "Retail"])
        self.assertEqual(Customer.search(), [])
        run(main.create_customer, ["Ali", "Retail"])  # exactly 2 questions
        self.assertEqual(len(Customer.search()), 1)

    def test_create_order(self):
        self.assertTrue(run(main.create_order, []).strip())  # nothing to pick
        Customer(name="Ali", tier="Retail")
        Product(name="Pen", price=10.0, stock_quantity=5)
        run(main.create_order, ["abc"])           # stops after bad customer
        run(main.create_order, ["999"])           # unknown customer
        run(main.create_order, ["1", "999"])      # unknown product
        run(main.create_order, ["1", "2", "-1"])  # negative quantity
        self.assertEqual(Order.search(), [])
        run(main.create_order, ["1", "2", "2"])
        self.assertEqual(list(Order._store.values())[0].state, "draft")

    def test_confirm_order_menu(self):
        self.assertIn("No draft", run(main.confirm_order_menu))
        order = self.make_order(stock=1, quantity=5)
        for answer in ("abc", "", "2.5"):
            out = run(main.confirm_order_menu, [answer])
            self.assertIn("Invalid", out)
            self.assertNotIn("No such order", out)
        self.assertIn("No such order", run(main.confirm_order_menu, ["999"]))
        self.assertIn("Cancel", run(main.confirm_order_menu, ["0"]))
        out = run(main.confirm_order_menu, [str(order.record_id)])
        self.assertIn("insufficient", out.lower())

    def test_show_journal_entries(self):
        self.assertIn("No journal entries", run(main.show_journal_entries))
        confirm_order(self.make_order(quantity=2))
        lines = run(main.show_journal_entries).splitlines()
        header = next(l for l in lines if "Debit" in l)
        row = next(l for l in lines if "Accounts Receivable" in l)
        self.assertIn("20.00", row)
        self.assertEqual(len(header.rstrip()), len(row.rstrip()))  # aligned

    def test_export_json(self):
        out = run(main.export_json)
        for name in ("customers.json", "products.json", "orders.json",
                     "journals.json"):
            self.assertTrue(os.path.exists(name))
            self.assertIn(name, out)


# ---- Stage 6: whole program (acceptance checklist) ---------------------------
class Stage6Acceptance(Base):
    FULL_FLOW = ["1", "Ali", "Retail",
                 "2", "Pen", "10", "5",
                 "3", "1", "2", "2",
                 "4", "3",
                 "5", "6", "0"]

    def test_survives_bad_input(self):
        out = run(main.main, ["1", "", "Retail", "2", "Pen", "abc", "5",
                              "2", "Pen", "-5", "5", "3", "4",
                              "9", "", "abc", "0"])
        self.assertNotIn("Traceback", out)
        self.assertEqual(Product.search(), [])

    def test_full_flow_json_and_persistence(self):
        run(main.main, self.FULL_FLOW)
        self.assertEqual(read_json("orders.json")[0]["state"], "confirmed")
        journal = read_json("journals.json")[0]
        self.assertAlmostEqual(journal["amount"], 20.0)
        reset_memory()
        out = run(main.main, ["5", "0"])  # reopen the program
        self.assertIn("Accounts Receivable", out)


if __name__ == "__main__":
    unittest.main()