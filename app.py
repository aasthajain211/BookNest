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

# -------------------- BookNest appearance & language layer --------------------
TRANSLATIONS = {
    "Role": "भूमिका", "Admin": "एडमिन", "Sales Staff": "बिक्री कर्मचारी", "Librarian": "पुस्तकालयाध्यक्ष",
    "Library & Bookshop Management": "पुस्तकालय एवं पुस्तक-विक्रय प्रबंधन",
    "Library & Bookshop Management System": "पुस्तकालय एवं पुस्तक-विक्रय प्रबंधन प्रणाली",
    "Sign in": "लॉग इन करें", "Username": "उपयोगकर्ता नाम", "Password": "पासवर्ड",
    "Incorrect username or password.": "उपयोगकर्ता नाम या पासवर्ड गलत है।",
    "Navigation": "नेविगेशन", "Home": "होम", "Dashboard": "डैशबोर्ड", "Books & Inventory": "पुस्तकें एवं स्टॉक",
    "Customers": "ग्राहक", "Sales & Billing": "बिक्री एवं बिलिंग", "Book Rentals": "पुस्तक किराया",
    "Staff Management": "कर्मचारी प्रबंधन", "Log out": "लॉग आउट", "Appearance": "दिखावट",
    "Language": "भाषा", "Theme": "थीम", "Display mode": "डिस्प्ले मोड",
    "Light": "लाइट", "Dark": "डार्क", "Sage & Cream": "सेज एवं क्रीम",
    "Burgundy & Blush": "बरगंडी एवं ब्लश", "Teal & Ivory": "टील एवं आइवरी",
    "Chocolate & Beige": "चॉकलेट एवं बेज", "Book titles": "पुस्तक शीर्षक",
    "Sale stock units": "बिक्री हेतु स्टॉक", "Active rentals": "सक्रिय किराये",
    "Recorded sales": "कुल दर्ज बिक्री", "Recent sales": "हाल की बिक्री",
    "Low stock (5 or fewer)": "कम स्टॉक (5 या उससे कम)", "Book catalogue": "पुस्तक सूची",
    "Add a book": "नई पुस्तक जोड़ें", "ISBN (optional)": "ISBN (वैकल्पिक)",
    "Title *": "शीर्षक *", "Author": "लेखक", "Category": "श्रेणी",
    "Selling price (₹)": "विक्रय मूल्य (₹)", "Purchase price (₹)": "क्रय मूल्य (₹)",
    "Sale stock": "बिक्री स्टॉक", "Save book": "पुस्तक सेव करें", "Title is required.": "पुस्तक का शीर्षक आवश्यक है।",
    "Book added.": "पुस्तक जोड़ दी गई।", "That ISBN already exists.": "यह ISBN पहले से मौजूद है।",
    "Register rental copies": "किराये की प्रतियां दर्ज करें", "Book": "पुस्तक",
    "Unique copy barcode": "प्रति का यूनिक बारकोड", "Add rental copy": "किराये की प्रति जोड़ें",
    "Rental copy registered.": "किराये की प्रति दर्ज हो गई।", "Barcode already exists.": "यह बारकोड पहले से मौजूद है।",
    "Customer name *": "ग्राहक का नाम *", "Phone": "फोन", "Email": "ईमेल",
    "Add customer": "ग्राहक जोड़ें", "Customer added.": "ग्राहक जोड़ दिया गया।",
    "Customer name is required.": "ग्राहक का नाम आवश्यक है।", "New sale": "नई बिक्री",
    "Add sale stock before recording a sale.": "बिक्री दर्ज करने से पहले स्टॉक जोड़ें।",
    "Customer (optional)": "ग्राहक (वैकल्पिक)", "Walk-in customer": "सीधे आने वाला ग्राहक",
    "Quantity": "मात्रा", "Discount (₹)": "छूट (₹)", "Complete sale": "बिक्री पूरी करें",
    "Insufficient stock. Refresh and try again.": "स्टॉक पर्याप्त नहीं है। रीफ्रेश करके पुनः प्रयास करें।",
    "Issue a book": "पुस्तक जारी करें", "Customer": "ग्राहक", "Book copy": "पुस्तक की प्रति",
    "Due date": "वापसी की अंतिम तिथि", "Late fee per day (₹)": "प्रतिदिन विलंब शुल्क (₹)",
    "Deposit (₹)": "जमा राशि (₹)", "Issue book": "पुस्तक जारी करें", "Rental issued.": "पुस्तक किराये पर जारी हुई।",
    "Active and overdue rentals": "सक्रिय एवं विलंबित किराये", "Select rental to return": "वापसी हेतु किराया चुनें",
    "Record return": "वापसी दर्ज करें", "Return recorded.": "वापसी दर्ज हो गई।", "No active rentals.": "कोई सक्रिय किराया नहीं है।",
    "No rental copies are currently available. Register copies under Books & Inventory.": "अभी कोई प्रति उपलब्ध नहीं है। पुस्तकें एवं स्टॉक में प्रतियां दर्ज करें।",
    "Add a customer first.": "पहले ग्राहक जोड़ें।", "Staff accounts": "कर्मचारी खाते",
    "Only administrators can manage staff accounts.": "केवल एडमिन कर्मचारी खातों का प्रबंधन कर सकते हैं।",
    "New username": "नया उपयोगकर्ता नाम", "Temporary password": "अस्थायी पासवर्ड",
    "Create staff account": "कर्मचारी खाता बनाएं", "Use a password with at least 10 characters.": "कम से कम 10 अक्षरों का पासवर्ड रखें।",
    "Staff account created.": "कर्मचारी खाता बन गया।", "Username already exists.": "यह उपयोगकर्ता नाम पहले से मौजूद है।",
    "BookNest starter · Keep regular backups. Change the initial admin password before real use.": "BookNest · नियमित बैकअप रखें। वास्तविक उपयोग से पहले शुरुआती एडमिन पासवर्ड बदलें।",
    "Created by Aastha Jain": "निर्माता: Aastha Jain",
}

def tr(value):
    if not isinstance(value, str):
        return value
    if st.session_state.get('booknest_language', 'English') == 'हिंदी':
        return TRANSLATIONS.get(value, value)
    return value

# Translate labels consistently without changing database values or internal page keys.
def _wrap_label(fn):
    def wrapped(label, *args, **kwargs):
        return fn(tr(label), *args, **kwargs)
    return wrapped
for _name in ('title','header','subheader','caption','text_input','number_input','date_input',
              'button','form_submit_button','error','success','warning','info','expander','metric','selectbox','text_area'):
    if hasattr(st, _name):
        setattr(st, _name, _wrap_label(getattr(st, _name)))

_original_dataframe = st.dataframe
_COLUMN_LABELS = {
    "id":"ID", "isbn":"ISBN", "title":"Title", "author":"Author", "category":"Category",
    "sale_price":"Selling price", "purchase_price":"Purchase price", "sale_stock":"Sale stock",
    "rental_total":"Rental copies", "customer":"Customer", "total":"Total", "created_at":"Date",
    "staff":"Staff", "name":"Name", "phone":"Phone", "email":"Email", "role":"Role",
    "barcode":"Barcode", "issued_on":"Issued on", "due_on":"Due date", "daily_fee":"Daily fee",
    "deposit":"Deposit", "status":"Status",
}
def _localized_dataframe(data, *args, **kwargs):
    if isinstance(data, pd.DataFrame) and st.session_state.get("booknest_language") == "हिंदी":
        hindi = {"ID":"आईडी", "ISBN":"ISBN", "Title":"शीर्षक", "Author":"लेखक", "Category":"श्रेणी",
                 "Selling price":"विक्रय मूल्य", "Purchase price":"क्रय मूल्य", "Sale stock":"स्टॉक",
                 "Rental copies":"किराया प्रतियां", "Customer":"ग्राहक", "Total":"कुल", "Date":"तिथि",
                 "Staff":"कर्मचारी", "Name":"नाम", "Phone":"फोन", "Email":"ईमेल", "Role":"भूमिका",
                 "Barcode":"बारकोड", "Issued on":"जारी तिथि", "Due date":"अंतिम तिथि",
                 "Daily fee":"दैनिक शुल्क", "Deposit":"जमा राशि", "Status":"स्थिति"}
        data = data.rename(columns={c: hindi.get(_COLUMN_LABELS.get(c, c), _COLUMN_LABELS.get(c, c)) for c in data.columns})
    elif isinstance(data, pd.DataFrame):
        data = data.rename(columns={c: _COLUMN_LABELS.get(c, c) for c in data.columns})
    return _original_dataframe(data, *args, **kwargs)
st.dataframe = _localized_dataframe

THEMES = {
    'Sage & Cream': ('#64796A','#E9EFE7','#F7F8F4','#26352C','#DCE7DC','#FFFFFF'),
    'Burgundy & Blush': ('#7A3045','#F3E4E7','#FBF7F7','#45232D','#EED5DC','#FFFFFF'),
    'Teal & Ivory': ('#267C78','#DCEDEA','#F7FAF8','#203C3A','#D4E9E5','#FFFFFF'),
    'Chocolate & Beige': ('#76533C','#EFE3D4','#FAF7F2','#3D2B20','#E9D8C4','#FFFFFF'),
}

def apply_booknest_style():
    theme = st.session_state.get('booknest_theme', 'Sage & Cream')
    primary, soft, canvas, ink, border, card = THEMES.get(theme, THEMES['Sage & Cream'])
    dark = st.session_state.get('booknest_mode', 'Light') == 'Dark'
    bg = '#171B19' if dark else canvas
    panel = '#222925' if dark else card
    fg = '#F2F3EF' if dark else ink
    muted = '#B7C0B8' if dark else '#68756C'
    st.markdown(f'''<style>
    :root {{ color-scheme: {'dark' if dark else 'light'}; }}
    .stApp {{ background: {bg}; color: {fg}; }}
    [data-testid="stSidebar"] {{ background: {soft}; border-right: 1px solid {border}; }}
    [data-testid="stSidebar"] * {{ color: {ink} !important; }}
    .block-container {{ padding-top: 2rem; padding-bottom: 2rem; max-width: 1450px; }}
    h1,h2,h3 {{ color: {fg}; letter-spacing: -0.025em; }}
    [data-testid="stMetric"] {{ background: {panel}; border: 1px solid {border}; padding: 18px 20px; border-radius: 16px; box-shadow: 0 5px 18px rgba(0,0,0,.04); }}
    [data-testid="stMetricLabel"] {{ color: {muted}; }}
    [data-testid="stMetricValue"] {{ color: {primary}; font-weight: 750; }}
    .stButton > button, .stFormSubmitButton > button {{ background: {primary}; color: white; border: 1px solid {primary}; border-radius: 11px; min-height: 2.7rem; font-weight: 650; transition: all .18s ease; }}
    .stButton > button:hover, .stFormSubmitButton > button:hover {{ filter: brightness(1.08); transform: translateY(-1px); color: white; border-color: {primary}; }}
    input, textarea, [data-baseweb="select"] > div {{ border-radius: 10px !important; }}
    [data-testid="stDataFrame"] {{ border: 1px solid {border}; border-radius: 12px; overflow: hidden; }}
    [data-testid="stExpander"] {{ background: {panel}; border: 1px solid {border}; border-radius: 12px; }}
    hr {{ border-color: {border}; }}
    .booknest-footer {{ text-align:center; color:{muted}; padding: 22px 0 8px; font-size: .88rem; letter-spacing:.03em; }}
    @media(max-width: 700px) {{ .block-container {{ padding: 1rem .8rem 1.5rem; }} [data-testid="stMetric"] {{ padding: 12px; }} }}
    </style>''', unsafe_allow_html=True)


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
        book_columns = {row[1] for row in c.execute("PRAGMA table_info(books)").fetchall()}
        if "is_archived" not in book_columns:
            c.execute("ALTER TABLE books ADD COLUMN is_archived INTEGER NOT NULL DEFAULT 0")
        customer_columns = {row[1] for row in c.execute("PRAGMA table_info(customers)").fetchall()}
        if "is_archived" not in customer_columns:
            c.execute("ALTER TABLE customers ADD COLUMN is_archived INTEGER NOT NULL DEFAULT 0")
        if not c.execute("SELECT id FROM users LIMIT 1").fetchone():
            c.execute("INSERT INTO users(username,password_hash,role) VALUES(?,?,?)",
                      ("admin", hash_password("ChangeMe123!"), "Admin"))
        if not c.execute("SELECT id FROM books LIMIT 1").fetchone():
            c.execute("INSERT INTO books(isbn,title,author,category,sale_price,purchase_price,sale_stock,rental_total) VALUES(?,?,?,?,?,?,?,?)",
                      ("9780000000001","The Sample Book","A. Writer","Fiction",299,180,12,2))
            book_id = c.execute("SELECT id FROM books WHERE isbn='9780000000001'").fetchone()["id"]
            c.executemany("INSERT INTO rental_copies(book_id,barcode) VALUES(?,?)",
                          [(book_id, "BN-R-001"), (book_id, "BN-R-002")])

def reconcile_rental_inventory():
    """Rebuild rental-copy availability from rental history without deleting records."""
    today = date.today().isoformat()
    with db() as conn:
        conn.execute("""UPDATE rentals SET status=CASE
            WHEN returned_on IS NOT NULL THEN 'Returned'
            WHEN due_on < ? THEN 'Overdue'
            ELSE 'Active' END""", (today,))
        copies = conn.execute("SELECT id,status FROM rental_copies").fetchall()
        for copy in copies:
            active_count = conn.execute(
                "SELECT COUNT(*) FROM rentals WHERE copy_id=? AND returned_on IS NULL",
                (copy['id'],)
            ).fetchone()[0]
            # Multiple active rows for one physical copy need manual review; never guess.
            if active_count >= 1:
                conn.execute("UPDATE rental_copies SET status='Rented' WHERE id=?", (copy['id'],))
            elif active_count == 0 and copy['status'] == 'Rented':
                conn.execute("UPDATE rental_copies SET status='Available' WHERE id=?", (copy['id'],))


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
reconcile_rental_inventory()

if "user" not in st.session_state:
    st.session_state.user = None

if "booknest_language" not in st.session_state: st.session_state.booknest_language = "English"
if "booknest_theme" not in st.session_state: st.session_state.booknest_theme = "Sage & Cream"
if "booknest_mode" not in st.session_state: st.session_state.booknest_mode = "Light"
apply_booknest_style()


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
with st.sidebar.expander(tr("Appearance"), expanded=False):
    st.selectbox(tr("Language"), ["English", "हिंदी"], key="booknest_language", format_func=lambda x: x)
    st.selectbox(tr("Theme"), list(THEMES.keys()), key="booknest_theme", format_func=tr)
    st.selectbox(tr("Display mode"), ["Light", "Dark"], key="booknest_mode", format_func=tr)
apply_booknest_style()
pages = ["Home","Dashboard","Books & Inventory","Customers","Sales & Billing","Book Rentals","Staff Management"]
if "main_navigation" not in st.session_state:
    st.session_state.main_navigation = "Home"
def go_to_page(target):
    st.session_state.main_navigation = target
page = st.sidebar.radio(tr("Navigation"), pages, key="main_navigation", format_func=tr)
if st.sidebar.button(tr("Log out")):
    st.session_state.user = None
    st.rerun()

st.title("📚 BookNest")
st.caption("Library & Bookshop Management System")

if page == "Home":
    st.markdown("## Find your next book")
    st.caption("Search the catalogue by title, author or ISBN.")
    home_search = st.text_input("Search books by title, author or ISBN", key="home_book_search", placeholder="Type a title, author or ISBN...")
    if home_search.strip():
        found = q("""SELECT b.id,b.title,b.author,b.isbn,b.sale_price,b.sale_stock,
                    (SELECT COUNT(*) FROM rental_copies rc WHERE rc.book_id=b.id AND rc.status='Available') rental_available,
                    (SELECT COUNT(*) FROM rental_copies rc WHERE rc.book_id=b.id) rental_total
                    FROM books b WHERE b.is_archived=0 AND
                    (b.title LIKE ? OR COALESCE(b.author,'') LIKE ? OR COALESCE(b.isbn,'') LIKE ?)
                    ORDER BY b.title LIMIT 50""", (f"%{home_search.strip()}%",)*3)
        st.subheader(f"Search results ({len(found)})")
        if found:
            st.dataframe(pd.DataFrame([dict(r) for r in found]).rename(columns={
                "id":"ID", "title":"Title", "author":"Author", "isbn":"ISBN",
                "sale_price":"Selling price", "sale_stock":"Sale stock",
                "rental_available":"Rental copies available", "rental_total":"Total rental copies"}),
                use_container_width=True, hide_index=True)
        else:
            st.info("No matching books found. Try another title, author or ISBN.")
    st.subheader("Quick actions")
    qa1,qa2,qa3,qa4 = st.columns(4)
    qa1.button("＋ Add customer", use_container_width=True, on_click=go_to_page, args=("Customers",))
    qa2.button("＋ New sale", use_container_width=True, on_click=go_to_page, args=("Sales & Billing",))
    qa3.button("↗ Issue / Return", use_container_width=True, on_click=go_to_page, args=("Book Rentals",))
    qa4.button("＋ Add book", use_container_width=True, on_click=go_to_page, args=("Books & Inventory",))
    st.divider()
    recent = q("""SELECT id,title,author,isbn,sale_price,sale_stock FROM books
                 WHERE is_archived=0 ORDER BY id DESC LIMIT 6""")
    popular = q("""SELECT b.id,b.title,b.author,b.sale_price,b.sale_stock,COALESCE(SUM(si.quantity),0) sold
                  FROM books b LEFT JOIN sale_items si ON si.book_id=b.id
                  WHERE b.is_archived=0 GROUP BY b.id ORDER BY sold DESC,b.title LIMIT 6""")
    available = q("""SELECT b.id,b.title,b.author,b.sale_price,b.sale_stock,
                    (SELECT COUNT(*) FROM rental_copies rc WHERE rc.book_id=b.id AND rc.status='Available') rental_available
                    FROM books b WHERE b.is_archived=0 AND (b.sale_stock>0 OR EXISTS
                    (SELECT 1 FROM rental_copies rc WHERE rc.book_id=b.id AND rc.status='Available'))
                    ORDER BY b.title LIMIT 6""")
    low = q("SELECT title,author,sale_stock FROM books WHERE is_archived=0 AND sale_stock<=5 ORDER BY sale_stock,title LIMIT 8")
    h1,h2 = st.columns(2)
    with h1:
        st.subheader("Recently added")
        st.dataframe(pd.DataFrame([dict(r) for r in recent]), use_container_width=True, hide_index=True)
    with h2:
        st.subheader("Popular books")
        st.dataframe(pd.DataFrame([dict(r) for r in popular]), use_container_width=True, hide_index=True)
    st.subheader("Available books")
    st.dataframe(pd.DataFrame([dict(r) for r in available]), use_container_width=True, hide_index=True)
    st.subheader("Low stock alerts")
    if low:
        st.dataframe(pd.DataFrame([dict(r) for r in low]), use_container_width=True, hide_index=True)
    else:
        st.success("No low-stock alerts. All sale-stock levels are above 5 units.")

elif page == "Dashboard":
    books = q("SELECT COUNT(*) n FROM books WHERE is_archived=0", one=True)["n"]
    sale_units = q("SELECT COALESCE(SUM(sale_stock),0) n FROM books WHERE is_archived=0", one=True)["n"]
    active = q("SELECT COUNT(*) n FROM rentals WHERE returned_on IS NULL", one=True)["n"]
    rental_available = q("SELECT COUNT(*) n FROM rental_copies rc JOIN books b ON b.id=rc.book_id WHERE rc.status='Available' AND b.is_archived=0", one=True)["n"]
    rental_total = q("SELECT COUNT(*) n FROM rental_copies rc JOIN books b ON b.id=rc.book_id WHERE b.is_archived=0", one=True)["n"]
    revenue = q("SELECT COALESCE(SUM(total),0) n FROM sales", one=True)["n"]
    a,b,c,d = st.columns(4)
    a.metric("Book titles", books)
    b.metric("Sale stock units", sale_units)
    c.metric("Rental copies available", f"{rental_available} / {rental_total}")
    d.metric("Active rentals", active)
    st.caption(f"Recorded sales revenue: ₹{revenue:,.2f}. Sale stock and rental copies are tracked separately.")
    st.subheader("Recent sales")
    rows = q("""SELECT s.id, c.name customer, s.total, s.created_at, u.username staff
                FROM sales s LEFT JOIN customers c ON c.id=s.customer_id
                JOIN users u ON u.id=s.staff_id ORDER BY s.id DESC LIMIT 10""")
    st.dataframe(pd.DataFrame([dict(r) for r in rows]).rename(columns={"id":"ID", "customer":"ग्राहक" if st.session_state.booknest_language == "हिंदी" else "Customer", "total":"कुल" if st.session_state.booknest_language == "हिंदी" else "Total", "created_at":"तिथि" if st.session_state.booknest_language == "हिंदी" else "Date", "staff":"कर्मचारी" if st.session_state.booknest_language == "हिंदी" else "Staff", "title":"पुस्तक" if st.session_state.booknest_language == "हिंदी" else "Title", "author":"लेखक" if st.session_state.booknest_language == "हिंदी" else "Author", "sale_stock":"स्टॉक" if st.session_state.booknest_language == "हिंदी" else "Sale stock", "name":"नाम" if st.session_state.booknest_language == "हिंदी" else "Name", "phone":"फोन" if st.session_state.booknest_language == "हिंदी" else "Phone", "email":"ईमेल" if st.session_state.booknest_language == "हिंदी" else "Email", "role":"भूमिका" if st.session_state.booknest_language == "हिंदी" else "Role"}), use_container_width=True, hide_index=True)
    st.subheader("Low stock (5 or fewer)")
    low = q("SELECT title, author, sale_stock FROM books WHERE sale_stock<=5 ORDER BY sale_stock")
    st.dataframe(pd.DataFrame([dict(r) for r in low]), use_container_width=True, hide_index=True)

elif page == "Books & Inventory":
    st.subheader("Book catalogue")
    book_search = st.text_input("Search books by title, author or ISBN")
    rows = q("""SELECT * FROM books WHERE is_archived=0
               AND (title LIKE ? OR COALESCE(author,'') LIKE ? OR COALESCE(isbn,'') LIKE ?)
               ORDER BY title""", (f"%{book_search.strip()}%",)*3)
    st.dataframe(pd.DataFrame([dict(r) for r in rows]).rename(columns={"id":"ID", "customer":"ग्राहक" if st.session_state.booknest_language == "हिंदी" else "Customer", "total":"कुल" if st.session_state.booknest_language == "हिंदी" else "Total", "created_at":"तिथि" if st.session_state.booknest_language == "हिंदी" else "Date", "staff":"कर्मचारी" if st.session_state.booknest_language == "हिंदी" else "Staff", "title":"पुस्तक" if st.session_state.booknest_language == "हिंदी" else "Title", "author":"लेखक" if st.session_state.booknest_language == "हिंदी" else "Author", "sale_stock":"स्टॉक" if st.session_state.booknest_language == "हिंदी" else "Sale stock", "name":"नाम" if st.session_state.booknest_language == "हिंदी" else "Name", "phone":"फोन" if st.session_state.booknest_language == "हिंदी" else "Phone", "email":"ईमेल" if st.session_state.booknest_language == "हिंदी" else "Email", "role":"भूमिका" if st.session_state.booknest_language == "हिंदी" else "Role"}), use_container_width=True, hide_index=True)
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
        active_books = q("SELECT id,title,isbn,author,category,sale_price,purchase_price,sale_stock FROM books WHERE is_archived=0 ORDER BY title")
        if active_books:
            with st.expander("Edit or remove a book from the active catalogue"):
                selected_edit = st.selectbox("Select book", active_books,
                    format_func=lambda b: f'{b["title"]} · ID {b["id"]}', key="edit_book_select")
                with st.form("edit_book_form"):
                    edit_isbn = st.text_input("ISBN (optional)", value=selected_edit["isbn"] or "")
                    edit_title = st.text_input("Title *", value=selected_edit["title"])
                    edit_author = st.text_input("Author", value=selected_edit["author"] or "")
                    edit_category = st.text_input("Category", value=selected_edit["category"] or "")
                    e1,e2,e3 = st.columns(3)
                    edit_price = e1.number_input("Selling price (₹)", min_value=0.0, value=float(selected_edit["sale_price"]), step=10.0)
                    edit_cost = e2.number_input("Purchase price (₹)", min_value=0.0, value=float(selected_edit["purchase_price"]), step=10.0)
                    edit_stock = e3.number_input("Sale stock", min_value=0, value=int(selected_edit["sale_stock"]), step=1)
                    if st.form_submit_button("Save book changes"):
                        if not edit_title.strip():
                            st.error("Title is required.")
                        else:
                            try:
                                with db() as conn:
                                    old_stock = conn.execute("SELECT sale_stock FROM books WHERE id=?", (selected_edit["id"],)).fetchone()[0]
                                    conn.execute("""UPDATE books SET isbn=?,title=?,author=?,category=?,sale_price=?,purchase_price=?,sale_stock=?
                                        WHERE id=?""", (edit_isbn.strip() or None,edit_title.strip(),edit_author.strip(),edit_category.strip(),
                                        edit_price,edit_cost,int(edit_stock),selected_edit["id"]))
                                    delta = int(edit_stock)-int(old_stock)
                                    if delta:
                                        conn.execute("INSERT INTO stock_movements(book_id,movement_type,quantity,note) VALUES(?,?,?,?)",
                                            (selected_edit["id"],"Stock adjustment",delta,"Edited from Books & Inventory"))
                                st.success("Book updated.")
                                st.rerun()
                            except sqlite3.IntegrityError:
                                st.error("That ISBN already belongs to another book.")
                st.warning("Removing a book from the active catalogue keeps old rental and sales history safe.")
                if st.button("Archive selected book", key="archive_book_btn"):
                    with db() as conn:
                        conn.execute("UPDATE books SET is_archived=1 WHERE id=?", (selected_edit["id"],))
                    st.success("Book archived. Past transactions are preserved.")
                    st.rerun()

    st.subheader("Register rental copies")
    books = q("SELECT id,title FROM books WHERE is_archived=0 ORDER BY title")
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
            if not name.strip():
                st.error("Customer name is required.")
            else:
                clean_phone = "".join(ch for ch in phone if ch.isdigit())
                clean_email = email.strip().casefold()
                duplicate = q("""SELECT id FROM customers
                    WHERE id <> -1 AND ((? <> '' AND replace(replace(replace(phone,' ',''),'-',''),'+','') = ?)
                       OR (? <> '' AND lower(trim(email)) = ?)) LIMIT 1""",
                    (clean_phone, clean_phone, clean_email, clean_email), one=True)
                if duplicate:
                    st.error("A customer with this phone number or email already exists.")
                else:
                    exec_sql("INSERT INTO customers(name,phone,email) VALUES(?,?,?)",
                             (name.strip(), phone.strip(), email.strip()))
                    st.success("Customer added.")
                    st.rerun()

    st.markdown("### Edit customer")
    customers_for_edit = q("SELECT id,name,phone,email FROM customers WHERE is_archived=0 ORDER BY name, id")
    if customers_for_edit:
        selected_edit = st.selectbox(
            "Choose customer to edit", customers_for_edit,
            format_func=lambda c: f'#{c["id"]} · {c["name"]} · {c.get("phone") or "No phone"}',
            key="customer_edit_select")
        with st.form("edit_customer_form"):
            edit_name = st.text_input("Customer name *", value=selected_edit["name"], key=f'edit_name_{selected_edit["id"]}')
            edit_phone = st.text_input("Phone", value=selected_edit.get("phone") or "", key=f'edit_phone_{selected_edit["id"]}')
            edit_email = st.text_input("Email", value=selected_edit.get("email") or "", key=f'edit_email_{selected_edit["id"]}')
            if st.form_submit_button("Save customer changes"):
                if not edit_name.strip():
                    st.error("Customer name is required.")
                else:
                    clean_phone = "".join(ch for ch in edit_phone if ch.isdigit())
                    clean_email = edit_email.strip().casefold()
                    duplicate = q("""SELECT id FROM customers WHERE id <> ? AND
                        ((? <> '' AND replace(replace(replace(phone,' ',''),'-',''),'+','') = ?)
                         OR (? <> '' AND lower(trim(email)) = ?)) LIMIT 1""",
                        (selected_edit["id"], clean_phone, clean_phone, clean_email, clean_email), one=True)
                    if duplicate:
                        st.error("A customer with this phone number or email already exists.")
                    else:
                        exec_sql("UPDATE customers SET name=?,phone=?,email=? WHERE id=?",
                                 (edit_name.strip(), edit_phone.strip(), edit_email.strip(), selected_edit["id"]))
                        st.success("Customer details updated.")
                        st.rerun()

        st.markdown("### Delete customer")
        selected_delete = st.selectbox(
            "Choose customer to delete", customers_for_edit,
            format_func=lambda c: f'#{c["id"]} · {c["name"]}', key="customer_delete_select")
        st.caption("Customers linked to a sale or rental are protected so transaction history is not damaged.")
        if st.button("Delete selected customer", type="secondary", key="delete_customer_button"):
            linked_sale = q("SELECT id FROM sales WHERE customer_id=? LIMIT 1", (selected_delete["id"],), one=True)
            linked_rental = q("SELECT id FROM rentals WHERE customer_id=? LIMIT 1", (selected_delete["id"],), one=True)
            if linked_sale or linked_rental:
                st.warning("This customer has transaction history. Archive them instead; past bills and rentals will remain intact.")
                if st.button("Archive this customer", key=f'archive_customer_{selected_delete["id"]}'):
                    exec_sql("UPDATE customers SET is_archived=1 WHERE id=?", (selected_delete["id"],))
                    st.success("Customer archived. They will no longer appear in new sales or rentals.")
                    st.rerun()
            else:
                exec_sql("DELETE FROM customers WHERE id=?", (selected_delete["id"],))
                st.success("Customer deleted.")
                st.rerun()
    else:
        st.info("No customers registered yet.")

    duplicate_contacts = q("""SELECT replace(replace(replace(phone,' ',''),'-',''),'+','') normalized_phone, COUNT(*) n FROM customers
        WHERE phone IS NOT NULL AND trim(phone)<>'' GROUP BY normalized_phone HAVING COUNT(*)>1""")
    if duplicate_contacts:
        st.warning("Some older customer records share a phone number. They are preserved; review and correct them using Edit customer.")
    rows = q("SELECT id,name,phone,email,created_at FROM customers WHERE is_archived=0 ORDER BY id DESC")
    st.dataframe(pd.DataFrame([dict(r) for r in rows]).rename(columns={"id":"ID", "customer":"ग्राहक" if st.session_state.booknest_language == "हिंदी" else "Customer", "total":"कुल" if st.session_state.booknest_language == "हिंदी" else "Total", "created_at":"तिथि" if st.session_state.booknest_language == "हिंदी" else "Date", "staff":"कर्मचारी" if st.session_state.booknest_language == "हिंदी" else "Staff", "title":"पुस्तक" if st.session_state.booknest_language == "हिंदी" else "Title", "author":"लेखक" if st.session_state.booknest_language == "हिंदी" else "Author", "sale_stock":"स्टॉक" if st.session_state.booknest_language == "हिंदी" else "Sale stock", "name":"नाम" if st.session_state.booknest_language == "हिंदी" else "Name", "phone":"फोन" if st.session_state.booknest_language == "हिंदी" else "Phone", "email":"ईमेल" if st.session_state.booknest_language == "हिंदी" else "Email", "role":"भूमिका" if st.session_state.booknest_language == "हिंदी" else "Role"}), use_container_width=True, hide_index=True)

    archived_customers = q("SELECT id,name FROM customers WHERE is_archived=1 ORDER BY name")
    if archived_customers:
        with st.expander("Archived customers"):
            archived_choice = st.selectbox("Choose customer to reactivate", archived_customers, format_func=lambda c:f'#{c["id"]} · {c["name"]}', key="reactivate_customer_select")
            if st.button("Reactivate customer", key="reactivate_customer_button"):
                exec_sql("UPDATE customers SET is_archived=0 WHERE id=?", (archived_choice["id"],))
                st.success("Customer reactivated.")
                st.rerun()

elif page == "Sales & Billing":
    st.subheader("New sale")
    customers = q("SELECT id,name FROM customers WHERE is_archived=0 ORDER BY name")
    books = q("SELECT id,title,sale_price,sale_stock FROM books WHERE sale_stock>0 AND is_archived=0 ORDER BY title")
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
                try:
                    sale_id = None
                    with db() as conn:
                        conn.execute("BEGIN IMMEDIATE")
                        changed = conn.execute(
                            "UPDATE books SET sale_stock=sale_stock-? WHERE id=? AND sale_stock>=?",
                            (int(qty),book["id"],int(qty))
                        )
                        if changed.rowcount != 1:
                            conn.rollback()
                            st.error("Insufficient sale stock. Refresh and try again.")
                        else:
                            cur = conn.execute("INSERT INTO sales(customer_id,staff_id,total) VALUES(?,?,?)",
                                (customer["id"] if customer else None,user["id"],total))
                            sale_id = cur.lastrowid
                            conn.execute("INSERT INTO sale_items(sale_id,book_id,quantity,unit_price) VALUES(?,?,?,?)",
                                (sale_id,book["id"],int(qty),book["sale_price"]))
                            conn.execute("INSERT INTO stock_movements(book_id,movement_type,quantity,note) VALUES(?,?,?,?)",
                                (book["id"],"Sale",-int(qty),f"Sale #{sale_id}"))
                            conn.commit()
                    if sale_id is not None:
                        st.success(f"Sale #{sale_id} recorded. Total ₹{total:,.2f}")
                        st.rerun()
                except sqlite3.Error as exc:
                    st.error(f"Sale could not be saved: {exc}")
    st.subheader("Sales history")
    rows = q("SELECT s.id,c.name customer,s.total,s.created_at,u.username staff FROM sales s LEFT JOIN customers c ON c.id=s.customer_id JOIN users u ON u.id=s.staff_id ORDER BY s.id DESC")
    st.dataframe(pd.DataFrame([dict(r) for r in rows]).rename(columns={"id":"ID", "customer":"ग्राहक" if st.session_state.booknest_language == "हिंदी" else "Customer", "total":"कुल" if st.session_state.booknest_language == "हिंदी" else "Total", "created_at":"तिथि" if st.session_state.booknest_language == "हिंदी" else "Date", "staff":"कर्मचारी" if st.session_state.booknest_language == "हिंदी" else "Staff", "title":"पुस्तक" if st.session_state.booknest_language == "हिंदी" else "Title", "author":"लेखक" if st.session_state.booknest_language == "हिंदी" else "Author", "sale_stock":"स्टॉक" if st.session_state.booknest_language == "हिंदी" else "Sale stock", "name":"नाम" if st.session_state.booknest_language == "हिंदी" else "Name", "phone":"फोन" if st.session_state.booknest_language == "हिंदी" else "Phone", "email":"ईमेल" if st.session_state.booknest_language == "हिंदी" else "Email", "role":"भूमिका" if st.session_state.booknest_language == "हिंदी" else "Role"}), use_container_width=True, hide_index=True)

elif page == "Book Rentals":
    st.subheader("Issue a book")
    conflicts = q("""SELECT b.title, rc.id copy_id, COUNT(*) active_count
        FROM rentals r JOIN rental_copies rc ON rc.id=r.copy_id
        JOIN books b ON b.id=rc.book_id
        WHERE r.returned_on IS NULL GROUP BY rc.id HAVING COUNT(*)>1""")
    if conflicts:
        st.warning("Some rental copies have multiple active issue records. They have been blocked from re-issue; review the Rental history before changing those records.")
        st.dataframe(pd.DataFrame([dict(x) for x in conflicts]), use_container_width=True, hide_index=True)
    customers = q("SELECT id,name FROM customers WHERE is_archived=0 ORDER BY name")
    copies = q("""SELECT rc.id,rc.barcode,b.title FROM rental_copies rc JOIN books b ON b.id=rc.book_id
                  WHERE rc.status='Available' AND b.is_archived=0 ORDER BY b.title""")
    if not customers:
        st.info("Add a customer first.")
    elif not copies:
        st.info("No rental copies are currently available. Register copies under Books & Inventory.")
    else:
        with st.form("rental"):
            customer = st.selectbox("Customer", customers,
                format_func=lambda c: f'{c["name"]} · ID {c["id"]}')
            copy = st.selectbox("Book copy", copies, format_func=lambda c:f'{c["title"]} · {c["barcode"] or "No barcode"}')
            due = st.date_input("Due date", value=date.today()+timedelta(days=14), min_value=date.today())
            daily_fee = st.number_input("Late fee per day (₹)", min_value=0.0, value=5.0)
            deposit = st.number_input("Deposit (₹)", min_value=0.0, value=0.0)
            if st.form_submit_button("Issue book"):
                try:
                    with db() as conn:
                        conn.execute("BEGIN IMMEDIATE")
                        changed = conn.execute(
                            "UPDATE rental_copies SET status='Rented' WHERE id=? AND status='Available'",
                            (copy["id"],)
                        )
                        if changed.rowcount != 1:
                            conn.rollback()
                            st.error("This copy is no longer available. Refresh and choose another copy.")
                        else:
                            conn.execute("""INSERT INTO rentals
                                (customer_id,copy_id,staff_id,issued_on,due_on,daily_fee,deposit)
                                VALUES(?,?,?,?,?,?,?)""",
                                (customer["id"],copy["id"],user["id"],date.today().isoformat(),
                                 due.isoformat(),daily_fee,deposit))
                            conn.commit()
                            st.success("Rental issued.")
                            st.rerun()
                except sqlite3.Error as exc:
                    st.error(f"Could not issue this copy: {exc}")
    st.subheader("Active and overdue rentals")
    rows = q("""SELECT r.id,c.name customer,b.title,rc.barcode,r.issued_on,r.due_on,r.daily_fee,r.deposit,r.status
                FROM rentals r JOIN customers c ON c.id=r.customer_id
                JOIN rental_copies rc ON rc.id=r.copy_id JOIN books b ON b.id=rc.book_id
                WHERE r.returned_on IS NULL
                ORDER BY r.due_on, r.id""")
    if rows:
        st.dataframe(pd.DataFrame([dict(r) for r in rows]).rename(columns={"id":"ID", "customer":"ग्राहक" if st.session_state.booknest_language == "हिंदी" else "Customer", "total":"कुल" if st.session_state.booknest_language == "हिंदी" else "Total", "created_at":"तिथि" if st.session_state.booknest_language == "हिंदी" else "Date", "staff":"कर्मचारी" if st.session_state.booknest_language == "हिंदी" else "Staff", "title":"पुस्तक" if st.session_state.booknest_language == "हिंदी" else "Title", "author":"लेखक" if st.session_state.booknest_language == "हिंदी" else "Author", "sale_stock":"स्टॉक" if st.session_state.booknest_language == "हिंदी" else "Sale stock", "name":"नाम" if st.session_state.booknest_language == "हिंदी" else "Name", "phone":"फोन" if st.session_state.booknest_language == "हिंदी" else "Phone", "email":"ईमेल" if st.session_state.booknest_language == "हिंदी" else "Email", "role":"भूमिका" if st.session_state.booknest_language == "हिंदी" else "Role"}), use_container_width=True, hide_index=True)
        chosen = st.selectbox(
            "Select rental to return", rows,
            format_func=lambda r: f'#{r["id"]} · {r["customer"]} · {r["title"]} · Due {r["due_on"]}'
        )
        if st.button("Record return"):
            try:
                with db() as conn:
                    conn.execute("BEGIN IMMEDIATE")
                    rental = conn.execute(
                        "SELECT copy_id FROM rentals WHERE id=? AND returned_on IS NULL",
                        (chosen["id"],)
                    ).fetchone()
                    if not rental:
                        conn.rollback()
                        st.warning("This rental is already returned or changed. Refresh the page.")
                    else:
                        conn.execute("UPDATE rentals SET returned_on=?,status='Returned' WHERE id=?",
                                     (date.today().isoformat(),chosen["id"]))
                        still_active = conn.execute(
                            "SELECT COUNT(*) FROM rentals WHERE copy_id=? AND returned_on IS NULL",
                            (rental["copy_id"],)
                        ).fetchone()[0]
                        if still_active == 0:
                            conn.execute("UPDATE rental_copies SET status='Available' WHERE id=? AND status='Rented'",
                                         (rental["copy_id"],))
                        conn.commit()
                        st.success(f'Return recorded for {chosen["customer"]} — {chosen["title"]}.')
                        st.rerun()
            except sqlite3.Error as exc:
                st.error(f"Could not record return: {exc}")
    else:
        st.info("No active rentals.")
    st.subheader("Rental history")
    history = q("""SELECT r.id, c.name customer, b.title, r.issued_on, r.due_on,
                         r.returned_on, r.status
                  FROM rentals r JOIN customers c ON c.id=r.customer_id
                  JOIN rental_copies rc ON rc.id=r.copy_id
                  JOIN books b ON b.id=rc.book_id
                  ORDER BY r.id DESC LIMIT 100""")
    st.dataframe(pd.DataFrame([dict(r) for r in history]), use_container_width=True, hide_index=True)

elif page == "Staff Management":
    st.subheader("Staff accounts")
    if role != "Admin":
        st.warning("Only administrators can manage staff accounts.")
    else:
        with st.form("staff"):
            username = st.text_input("New username")
            password = st.text_input("Temporary password", type="password")
            new_role = st.selectbox("Role", ["Admin","Sales Staff","Librarian"], format_func=tr)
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
        st.dataframe(pd.DataFrame([dict(r) for r in rows]).rename(columns={"id":"ID", "customer":"ग्राहक" if st.session_state.booknest_language == "हिंदी" else "Customer", "total":"कुल" if st.session_state.booknest_language == "हिंदी" else "Total", "created_at":"तिथि" if st.session_state.booknest_language == "हिंदी" else "Date", "staff":"कर्मचारी" if st.session_state.booknest_language == "हिंदी" else "Staff", "title":"पुस्तक" if st.session_state.booknest_language == "हिंदी" else "Title", "author":"लेखक" if st.session_state.booknest_language == "हिंदी" else "Author", "sale_stock":"स्टॉक" if st.session_state.booknest_language == "हिंदी" else "Sale stock", "name":"नाम" if st.session_state.booknest_language == "हिंदी" else "Name", "phone":"फोन" if st.session_state.booknest_language == "हिंदी" else "Phone", "email":"ईमेल" if st.session_state.booknest_language == "हिंदी" else "Email", "role":"भूमिका" if st.session_state.booknest_language == "हिंदी" else "Role"}), use_container_width=True, hide_index=True)

st.divider()
st.markdown("<div class='booknest-footer'>BookNest — Every Book Finds Its Home.<br><strong>Created by Aastha Jain</strong></div>", unsafe_allow_html=True)
st.caption(tr("BookNest starter · Keep regular backups. Change the initial admin password before real use."))
