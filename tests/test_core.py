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


if __name__ == "__main__":
    unittest.main()
