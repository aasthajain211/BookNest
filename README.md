# BookNest — Library & Bookshop Management System

A beginner-friendly web-app starter for a shop that both sells and lends books.

## Included in this starter
- Admin login and staff account creation
- Roles: Admin, Sales Staff, Librarian (basic role gating)
- Book catalogue and separate sale stock / rental copies
- Customer records
- Sales recording and automatic sale-stock reduction
- Rental issue and return workflow
- Basic dashboard and low-stock view
- SQLite database created automatically

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Create a virtual environment:
   - Windows: `py -m venv .venv`
   - macOS/Linux: `python3 -m venv .venv`
4. Activate it:
   - Windows PowerShell: `.venv\\Scripts\\Activate.ps1`
   - macOS/Linux: `source .venv/bin/activate`
5. Install dependencies: `pip install -r requirements.txt`
6. Start the app: `streamlit run app.py`
7. Open the local URL shown in the terminal.

## First login
- Username: `admin`
- Temporary password: `ChangeMe123!`

Change this password before entering real business data. The starter currently does not include a password-change screen.

## Important limitations
This is an MVP learning prototype, not production-ready business software.
- It uses SQLite, suitable for local learning and single-instance testing, not a shared multi-user deployment.
- For multiple employees using the live system concurrently, migrate to PostgreSQL and deploy on a secure server.
- Role restrictions are basic and need a complete permission matrix and server-side authorization review.
- Payment processing, tax/GST calculations, invoice PDF generation, fine settlement, returns/refunds, audit reporting, automated backups, and deployment hardening are not implemented yet.
- Do not use with real customer data or real payments until security, concurrency, backups and legal/tax requirements are reviewed.

## Suggested next milestones
1. Add PostgreSQL + SQLAlchemy.
2. Add secure password reset/change and session controls.
3. Add transaction-safe checkout, rental fine calculation and payment records.
4. Add invoice/receipt PDF export.
5. Add tests, audit logs, backups and deployment.
