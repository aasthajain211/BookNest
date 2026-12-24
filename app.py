import os
import sqlite3
import hashlib
import hmac
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "booknest.db"

st.set_page_config(page_title="BookNest | Library & Bookshop", page_icon="📚", layout="wide")

def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password, salt=None):
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return salt.hex() + ":" + digest.hex()

def verify_password(password, stored):
    try:
        salt_hex, digest_hex = stored.split(":")
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 200_000)
        return hmac.compare_digest(actual.hex(), digest_hex)
    except Exception:
        return False

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('Admin','Sales Staff','Librarian'))
        );
        CREATE TABLE IF NOT EXISTS customers(
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT, email TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS books(
            id INTEGER PRIMARY KEY, isbn TEXT UNIQUE, title TEXT NOT NULL, author TEXT,
            category TEXT, sale_price REAL NOT NULL DEFAULT 0, purchase_price REAL NOT NULL DEFAULT 0,
            sale_stock INTEGER NOT NULL DEFAULT 0 CHECK(sale_stock >= 0),
            rental_total INTEGER NOT NULL DEFAULT 0 CHECK(rental_total >= 0)
        );
        CREATE TABLE IF NOT EXISTS rental_copies(
            id INTEGER PRIMARY KEY, book_id INTEGER NOT NULL REFERENCES books(id),
            barcode TEXT UNIQUE, status TEXT NOT NULL DEFAULT 'Available'
            CHECK(status IN ('Available','Rented','Damaged','Lost'))
        );
        CREATE TABLE IF NOT EXISTS sales(
            id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
            staff_id INTEGER NOT NULL REFERENCES users(id), total REAL NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS sale_items(
            id INTEGER PRIMARY KEY, sale_id INTEGER NOT NULL REFERENCES sales(id),
            book_id INTEGER NOT NULL REFERENCES books(id), quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS rentals(
            id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
            copy_id INTEGER NOT NULL REFERENCES rental_copies(id), staff_id INTEGER NOT NULL REFERENCES users(id),
            issued_on TEXT NOT NULL, due_on TEXT NOT NULL, returned_on TEXT,
            daily_fee REAL NOT NULL DEFAULT 0, deposit REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active','Returned','Overdue'))
        );
        CREATE TABLE IF NOT EXISTS stock_movements(
            id INTEGER PRIMARY KEY, book_id INTEGER NOT NULL REFERENCES books(id),
            movement_type TEXT NOT NULL, quantity INTEGER NOT NULL, note TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)
        if not c.execute("SELECT id FROM users LIMIT 1").fetchone():
            c.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
                      ("admin", hash_password("ChangeMe123!"), "Admin"))
        if not c.execute("SELECT id FROM books LIMIT 1").fetchone():
            c.execute("INSERT INTO books(isbn,title,author,category,sale_price,purchase_price,sale_stock,rental_total) VALUES(?,?,?,?,?,?,?,?)",
                      ("9780000000001","The Sample Book","A. Writer","Fiction",299,180,12,2))
            book_id = c.execute("SELECT id FROM books WHERE isbn='9780000000001'").fetchone()["id"]
            c.executemany("INSERT INTO rental_copies(book_id,barcode) VALUES(?,?)",
                          [(book_id, "BN-R-001"), (book_id, "BN-R-002")])

def q(sql, params=(), one=False):
    with db() as c:
        cur = c.execute(sql, params)
        rows = [dict(row) for row in cur.fetchall()]
        return (rows[0] if rows else None) if one else rows


def exec_sql(sql, params=()):
    with db() as c:
        cur = c.execute(sql, params)
        return cur.lastrowid

init_db()

if "user" not in st.session_state:
    st.session_state.user = None

def login_screen():
    st.title("📚 BookNest")
    st.caption("Library & Bookshop Management")
    st.subheader("Sign in")
    with st.form("login"):
        username = st.text_input("Username", value="admin")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Sign in", use_container_width=True)
    if submit:
        user = q("SELECT * FROM users WHERE username=?", (username.strip(),), one=True)
        if user and verify_password(password, user["password_hash"]):
            st.session_state.user = dict(user)
            st.rerun()
        st.error("Incorrect username or password.")

if not st.session_state.user:
    login_screen()
    st.stop()

user = st.session_state.user
role = user["role"]
st.sidebar.title("📚 BookNest")
st.sidebar.caption(f"{user['username']} · {role}")
page = st.sidebar.radio("Navigation", ["Dashboard","Books & Inventory","Customers","Sales & Billing","Book Rentals","Staff Management"])
if st.sidebar.button("Log out"):
    st.session_state.user = None
    st.rerun()

st.title("📚 BookNest")
st.caption("Library & Bookshop Management System")

if page == "Dashboard":
    books = q("SELECT COUNT(*) n FROM books", one=True)["n"]
    sale_units = q("SELECT COALESCE(SUM(sale_stock),0) n FROM books", one=True)["n"]
    active = q("SELECT COUNT(*) n FROM rentals WHERE status IN ('Active','Overdue')", one=True)["n"]
    revenue = q("SELECT COALESCE(SUM(total),0) n FROM sales", one=True)["n"]
    a,b,c,d = st.columns(4)
    a.metric("Book titles", books)
    b.metric("Sale stock units", sale_units)
    c.metric("Active rentals", active)
    d.metric("Recorded sales", f"₹{revenue:,.2f}")
    st.subheader("Recent sales")
    rows = q("""SELECT s.id, c.name customer, s.total, s.created_at, u.username staff
                FROM sales s LEFT JOIN customers c ON c.id=s.customer_id
                JOIN users u ON u.id=s.staff_id ORDER BY s.id DESC LIMIT 10""")
    st.dataframe(pd.DataFrame([dict(r) for r in rows]), use_container_width=True, hide_index=True)
    st.subheader("Low stock (5 or fewer)")
    low = q("SELECT title, author, sale_stock FROM books WHERE sale_stock<=5 ORDER BY sale_stock")
    st.dataframe(pd.DataFrame([dict(r) for r in low]), use_container_width=True, hide_index=True)

elif page == "Books & Inventory":
    st.subheader("Book catalogue")
    rows = q("SELECT * FROM books ORDER BY title")
    st.dataframe(pd.DataFrame([dict(r) for r in rows]), use_container_width=True, hide_index=True)
    if role == "Admin":
        with st.expander("Add a book"):
            with st.form("add_book"):
                isbn = st.text_input("ISBN (optional)")
                title = st.text_input("Title *")
                author = st.text_input("Author")
                category = st.text_input("Category")
                x,y,z = st.columns(3)
                sale_price = x.number_input("Selling price (₹)", min_value=0.0, step=10.0)
                purchase_price = y.number_input("Purchase price (₹)", min_value=0.0, step=10.0)
                stock = z.number_input("Sale stock", min_value=0, step=1)
                if st.form_submit_button("Save book"):
                    if not title.strip():
                        st.error("Title is required.")
                    else:
                        try:
                            bid = exec_sql("INSERT INTO books(isbn,title,author,category,sale_price,purchase_price,sale_stock) VALUES(?,?,?,?,?,?,?)",
                                (isbn.strip() or None,title.strip(),author.strip(),category.strip(),sale_price,purchase_price,int(stock)))
                            if stock:
                                exec_sql("INSERT INTO stock_movements(book_id,movement_type,quantity,note) VALUES(?,?,?,?)",
                                         (bid,"Opening stock",int(stock),"Initial stock"))
                            st.success("Book added.")
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error("That ISBN already exists.")

    st.subheader("Register rental copies")
    books = q("SELECT id,title FROM books ORDER BY title")
    if books:
        with st.form("add_copy"):
            selected = st.selectbox("Book", books, format_func=lambda b:b["title"])
            barcode = st.text_input("Unique copy barcode")
            if st.form_submit_button("Add rental copy"):
                try:
                    exec_sql("INSERT INTO rental_copies(book_id,barcode) VALUES(?,?)",(selected["id"],barcode.strip() or None))
                    st.success("Rental copy registered.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("Barcode already exists.")

elif page == "Customers":
    st.subheader("Customers")
    with st.form("customer"):
        name = st.text_input("Customer name *")
        phone = st.text_input("Phone")
        email = st.text_input("Email")
        if st.form_submit_button("Add customer"):
            if name.strip():
                exec_sql("INSERT INTO customers(name,phone,email) VALUES(?,?,?)",(name.strip(),phone.strip(),email.strip()))
                st.success("Customer added.")
                st.rerun()
            else:
                st.error("Customer name is required.")
    rows = q("SELECT * FROM customers ORDER BY id DESC")
    st.dataframe(pd.DataFrame([dict(r) for r in rows]), use_container_width=True, hide_index=True)

elif page == "Sales & Billing":
    st.subheader("New sale")
    customers = q("SELECT id,name FROM customers ORDER BY name")
    books = q("SELECT id,title,sale_price,sale_stock FROM books WHERE sale_stock>0 ORDER BY title")
    if not books:
        st.info("Add sale stock before recording a sale.")
    else:
        with st.form("sale"):
            customer = st.selectbox("Customer (optional)", [None]+customers,
                format_func=lambda c:"Walk-in customer" if c is None else c["name"])
            book = st.selectbox("Book", books, format_func=lambda b:f'{b["title"]} · ₹{b["sale_price"]:.2f} · stock {b["sale_stock"]}')
            qty = st.number_input("Quantity", min_value=1, max_value=int(book["sale_stock"]), value=1, step=1)
            discount = st.number_input("Discount (₹)", min_value=0.0, value=0.0, step=10.0)
            total = max(0, book["sale_price"]*qty-discount)
            st.write(f"**Total: ₹{total:,.2f}**")
            if st.form_submit_button("Complete sale"):
                with db() as conn:
                    current = conn.execute("SELECT sale_stock FROM books WHERE id=?",(book["id"],)).fetchone()
                    if not current or current["sale_stock"] < qty:
                        st.error("Insufficient stock. Refresh and try again.")
                    else:
                        cur = conn.execute("INSERT INTO sales(customer_id,staff_id,total) VALUES(?,?,?)",
                            (customer["id"] if customer else None,user["id"],total))
                        sale_id = cur.lastrowid
                        conn.execute("INSERT INTO sale_items(sale_id,book_id,quantity,unit_price) VALUES(?,?,?,?)",
                            (sale_id,book["id"],int(qty),book["sale_price"]))
                        conn.execute("UPDATE books SET sale_stock=sale_stock-? WHERE id=?",(int(qty),book["id"]))
                        conn.execute("INSERT INTO stock_movements(book_id,movement_type,quantity,note) VALUES(?,?,?,?)",
                            (book["id"],"Sale",-int(qty),f"Sale #{sale_id}"))
                st.success(f"Sale #{sale_id} recorded. Total ₹{total:,.2f}")
    st.subheader("Sales history")
    rows = q("SELECT s.id,c.name customer,s.total,s.created_at,u.username staff FROM sales s LEFT JOIN customers c ON c.id=s.customer_id JOIN users u ON u.id=s.staff_id ORDER BY s.id DESC")
    st.dataframe(pd.DataFrame([dict(r) for r in rows]), use_container_width=True, hide_index=True)

elif page == "Book Rentals":
    st.subheader("Issue a book")
    customers = q("SELECT id,name FROM customers ORDER BY name")
    copies = q("""SELECT rc.id,rc.barcode,b.title FROM rental_copies rc JOIN books b ON b.id=rc.book_id
                  WHERE rc.status='Available' ORDER BY b.title""")
    if not customers:
        st.info("Add a customer first.")
    elif not copies:
        st.info("No rental copies are currently available. Register copies under Books & Inventory.")
    else:
        with st.form("rental"):
            customer = st.selectbox("Customer", customers, format_func=lambda c:c["name"])
            copy = st.selectbox("Book copy", copies, format_func=lambda c:f'{c["title"]} · {c["barcode"] or "No barcode"}')
            due = st.date_input("Due date", value=date.today()+timedelta(days=14), min_value=date.today())
            daily_fee = st.number_input("Late fee per day (₹)", min_value=0.0, value=5.0)
            deposit = st.number_input("Deposit (₹)", min_value=0.0, value=0.0)
            if st.form_submit_button("Issue book"):
                with db() as conn:
                    conn.execute("INSERT INTO rentals(customer_id,copy_id,staff_id,issued_on,due_on,daily_fee,deposit) VALUES(?,?,?,?,?,?,?)",
                        (customer["id"],copy["id"],user["id"],date.today().isoformat(),due.isoformat(),daily_fee,deposit))
                    conn.execute("UPDATE rental_copies SET status='Rented' WHERE id=?",(copy["id"],))
                st.success("Rental issued.")
                st.rerun()
    st.subheader("Active and overdue rentals")
    rows = q("""SELECT r.id,c.name customer,b.title,rc.barcode,r.issued_on,r.due_on,r.daily_fee,r.deposit,r.status
                FROM rentals r JOIN customers c ON c.id=r.customer_id
                JOIN rental_copies rc ON rc.id=r.copy_id JOIN books b ON b.id=rc.book_id
                WHERE r.returned_on IS NULL ORDER BY r.due_on""")
    if rows:
        st.dataframe(pd.DataFrame([dict(r) for r in rows]), use_container_width=True, hide_index=True)
        ids = [r["id"] for r in rows]
        chosen = st.selectbox("Select rental to return", ids)
        if st.button("Record return"):
            with db() as conn:
                rental = conn.execute("SELECT copy_id FROM rentals WHERE id=? AND returned_on IS NULL",(chosen,)).fetchone()
                if rental:
                    conn.execute("UPDATE rentals SET returned_on=?,status='Returned' WHERE id=?",(date.today().isoformat(),chosen))
                    conn.execute("UPDATE rental_copies SET status='Available' WHERE id=?",(rental["copy_id"],))
            st.success("Return recorded.")
            st.rerun()
    else:
        st.info("No active rentals.")

elif page == "Staff Management":
    st.subheader("Staff accounts")
    if role != "Admin":
        st.warning("Only administrators can manage staff accounts.")
    else:
        with st.form("staff"):
            username = st.text_input("New username")
            password = st.text_input("Temporary password", type="password")
            new_role = st.selectbox("Role", ["Admin","Sales Staff","Librarian"])
            if st.form_submit_button("Create staff account"):
                if len(password) < 10:
                    st.error("Use a password with at least 10 characters.")
                else:
                    try:
                        exec_sql("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
                                 (username.strip(),hash_password(password),new_role))
                        st.success("Staff account created.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Username already exists.")
        rows = q("SELECT id,username,role FROM users ORDER BY id")
        st.dataframe(pd.DataFrame([dict(r) for r in rows]), use_container_width=True, hide_index=True)

st.divider()
st.caption("BookNest starter · Keep regular backups. Change the initial admin password before real use.")
