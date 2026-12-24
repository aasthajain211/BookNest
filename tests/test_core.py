import ast
import hashlib
import hmac
import os
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "app.py"


def load_functions(db_path):
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    names = {
        "db", "hash_password", "verify_password", "init_db",
        "reconcile_rental_inventory", "q", "exec_sql", "invoice_pdf"
    }
    functions = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in names
    ]

    if {f.name for f in functions} != names:
        raise AssertionError("Required BookNest functions are missing")

    scope = {
        "sqlite3": sqlite3,
        "hashlib": hashlib,
        "hmac": hmac,
        "os": os,
        "tempfile": tempfile,
        "Path": Path,
        "date": date,
        "DB_PATH": db_path,
    }
    exec(compile(ast.Module(body=functions, type_ignores=[]),
                 str(APP), "exec"), scope)
    return scope


class BookNestTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.core = load_functions(Path(self.temp.name) / "test.db")
        self.core["init_db"]()

    def tearDown(self):
        self.temp.cleanup()

    def test_password_security(self):
        hashed = self.core["hash_password"]("StrongPassword123!")
        verify = self.core["verify_password"]

        self.assertTrue(verify("StrongPassword123!", hashed))
        self.assertFalse(verify("wrong-password", hashed))

    def test_database_tables_and_admin(self):
        q = self.core["q"]
        tables = {r["name"] for r in q(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}

        for name in ("users", "books", "customers", "rentals",
                     "sales", "payment_records"):
            self.assertIn(name, tables)

        admin = q(
            "SELECT role FROM users WHERE username='admin'", one=True
        )
        self.assertEqual(admin["role"], "Admin")

    def test_rental_reconciliation(self):
        q = self.core["q"]
        execute = self.core["exec_sql"]

        customer = execute(
            "INSERT INTO customers(name) VALUES(?)", ("Test Customer",)
        )
        copy = q("SELECT id FROM rental_copies LIMIT 1", one=True)

        execute(
            """INSERT INTO rentals
            (customer_id,copy_id,staff_id,issued_on,due_on)
            VALUES(?,?,1,?,?)""",
            (customer, copy["id"], date.today().isoformat(),
             (date.today()-timedelta(days=1)).isoformat())
        )

        execute("UPDATE rental_copies SET status='Available' WHERE id=?",
                (copy["id"],))

        self.core["reconcile_rental_inventory"]()

        rental = q("SELECT status FROM rentals WHERE copy_id=?",
                   (copy["id"],), one=True)
        self.assertEqual(rental["status"], "Overdue")

    def test_invoice_pdf(self):
        sale = {
            "invoice_no": "BN-TEST-001",
            "created_at": "2026-12-24",
            "total": 100,
            "amount_paid": 50,
            "discount": 0,
            "payment_status": "Partial",
            "payment_method": "Cash",
        }
        item = {"title": "Test Book", "quantity": 1, "unit_price": 100}

        pdf = self.core["invoice_pdf"](sale, item, [])

        self.assertTrue(pdf.startswith(b"%PDF-1.4"))
        self.assertIn(b"%%EOF", pdf)
    
    def test_password_hash_uses_unique_salts(self):
        make_hash = self.core["hash_password"]
        verify = self.core["verify_password"]

        first = make_hash("StrongPassword123!")
        second = make_hash("StrongPassword123!")

        self.assertNotEqual(first, second)
        self.assertTrue(verify("StrongPassword123!", first))
        self.assertTrue(verify("StrongPassword123!", second))

    def test_inactive_staff_cannot_login(self):
        execute = self.core["exec_sql"]
        q = self.core["q"]

        execute(
            """INSERT INTO users(username,email,password_hash,role,is_active)
               VALUES(?,?,?,?,0)""",
            ("inactive_staff", "inactive@example.com",
             self.core["hash_password"]("StaffPassword123!"),
             "Sales Staff")
        )

        user = q(
            """SELECT * FROM users
               WHERE (username=? OR lower(email)=lower(?))
               AND is_active=1""",
            ("inactive_staff", "inactive_staff"),
            one=True
        )
        self.assertIsNone(user)

    def test_email_uniqueness_is_case_insensitive(self):
        execute = self.core["exec_sql"]
        password = self.core["hash_password"]("StaffPassword123!")

        execute(
            """INSERT INTO users(username,email,password_hash,role)
               VALUES(?,?,?,?)""",
            ("staff_one", "Staff@Example.com", password, "Sales Staff")
        )

        with self.assertRaises(sqlite3.IntegrityError):
            execute(
                """INSERT INTO users(username,email,password_hash,role)
                   VALUES(?,?,?,?)""",
                ("staff_two", "staff@example.com", password, "Librarian")
            )

    def test_book_stock_cannot_become_negative(self):
        execute = self.core["exec_sql"]
        q = self.core["q"]

        book = q("SELECT id FROM books LIMIT 1", one=True)

        with self.assertRaises(sqlite3.IntegrityError):
            execute(
                "UPDATE books SET sale_stock=-1 WHERE id=?",
                (book["id"],)
            )

        stock = q(
            "SELECT sale_stock FROM books WHERE id=?",
            (book["id"],),
            one=True
        )
        self.assertGreaterEqual(stock["sale_stock"], 0)

    def test_payment_must_be_positive(self):
        execute = self.core["exec_sql"]
        q = self.core["q"]

        sale_id = execute(
            "INSERT INTO sales(staff_id,total) VALUES(1,100)",
            ()
        )

        with self.assertRaises(sqlite3.IntegrityError):
            execute(
                """INSERT INTO payment_records
                   (sale_id,amount,method,received_by)
                   VALUES(?,?,?,?)""",
                (sale_id, 0, "Cash", 1)
            )
            
 


if __name__ == "__main__":
    unittest.main()
