"""Demo data: the personas from the UX maps and a few borrowers.

Dates are relative to today so the dashboards always show "this month" data.
All demo accounts use the password DEMO_PASSWORD.
"""
from datetime import date, datetime, timedelta

from werkzeug.security import generate_password_hash

DEMO_PASSWORD = "loanly123"
ANNUAL_RATE = 12.0

# (key, role, first, last, email, employment, employer, monthly_income, payment_status, days_as_customer)
USERS = [
    ("alex", "client", "Alex", "Johnson", "alex.johnson@example.com", "Employed full time", "Northwind Traders", 4800, "up_to_date", 640),
    ("taylor", "client", "Taylor", "Kim", "taylor.kim@example.com", "Employed full time", "Contoso", 5500, "up_to_date", 27),
    ("riley", "client", "Riley", "Diaz", "riley.diaz@example.com", "Employed full time", "Fabrikam", 4100, "up_to_date", 29),
    ("jamie", "client", "Jamie", "Chen", "jamie.chen@example.com", "Employed full time", "Adventure Works", 6800, "up_to_date", 700),
    ("chris", "client", "Chris", "Patel", "chris.patel@example.com", "Employed full time", "Litware", 2900, "late", 560),
    ("sam", "client", "Sam", "Rivera", "sam.rivera@example.com", "Self-employed", "", 2100, "up_to_date", 860),
    ("jordan", "client", "Jordan", "Park", "jordan.park@example.com", "Employed full time", "Wide World Importers", 6200, "up_to_date", 840),
    ("casey", "client", "Casey", "Brooks", "casey.brooks@example.com", "Employed part time", "Coho Winery", 3000, "up_to_date", 680),
    ("morgan", "admin", "Morgan", "Lee", "morgan.lee@example.com", "", "", 0, "up_to_date", 1080),
]

# (user, lender, amount, rate, term_months, balance, status)
LOANS = [
    ("alex", "Northwind Bank", 12000, 8.5, 36, 7840, "Active"),
    ("alex", "Contoso Credit Union", 4500, 11.0, 24, 2310, "Active"),
    ("alex", "Woodgrove Bank", 7500, 9.2, 24, 7500, "Approved"),
    ("alex", "Fabrikam Auto Finance", 9000, 6.9, 48, 0, "Paid off"),
    ("alex", "Tailspin Lending", 3000, 15.5, 12, 0, "Rejected"),
    ("jamie", "Adventure Works Bank", 8000, 7.4, 36, 8000, "Active"),
    ("jamie", "Wide World Finance", 6300, 9.1, 24, 6300, "Active"),
    ("chris", "Litware Lending", 3200, 13.0, 18, 3200, "Active"),
    ("sam", "City Mutual", 4200, 10.5, 24, 4200, "Active"),
    ("sam", "Harbor Finance", 2700, 12.4, 18, 2700, "Active"),
    ("sam", "Pioneer Bank", 2000, 11.2, 12, 2000, "Active"),
    ("jordan", "Alpine Credit", 4300, 9.8, 24, 4300, "Active"),
    ("casey", "Coho Bank", 22000, 14.2, 48, 22000, "Active"),
]

# (id, user, amount, term, purpose, existing_debt, monthly_expenses, status, note, days_ago, decided_days_ago)
APPLICATIONS = [
    (1037, "riley", 6000, 24, "Car", 2750, 0, "Approved", "Approved. Funds are on the way.", 6, 6),
    (1038, "casey", 20000, 48, "Medical", 22000, 0, "Rejected",
     "Your current debt is too high compared to your income for this amount.", 5, 5),
    (1039, "taylor", 8000, 24, "Education", 1200, 0, "Approved", "Approved. Funds are on the way.", 4, 4),
    (1040, "sam", 2500, 6, "Car", 8900, 0, "Pending", "", 3, None),
    (1041, "jordan", 15000, 36, "Home improvement", 4300, 0, "Pending", "", 2, None),
    (1042, "alex", 5000, 12, "Debt consolidation", 10150, 3170, "Pending", "", 1, None),
]

# (type, description, category, amount, day_of_month)
ALEX_TRANSACTIONS = [
    ("income", "Salary", "Salary", 4000, 1),
    ("income", "Freelance project", "Freelance", 800, 2),
    ("expense", "Rent", "Housing", 1200, 1),
    ("expense", "Northwind Bank payment", "Loan payments", 380, 3),
    ("expense", "Contoso Credit Union payment", "Loan payments", 200, 4),
    ("expense", "Groceries", "Food", 260, 5),
    ("expense", "Dining out", "Food", 260, 6),
    ("expense", "Gas", "Transport", 90, 7),
    ("expense", "Transit pass", "Transport", 220, 8),
    ("expense", "Utilities", "Other", 560, 9),
]


def load_demo_data(db, today=None):
    today = today or date.today()
    now = datetime.now().replace(microsecond=0)
    password_hash = generate_password_hash(DEMO_PASSWORD)
    ids = {}

    for key, role, first, last, email, employment, employer, income, payment, days in USERS:
        cur = db.execute(
            "INSERT INTO users (role, first_name, last_name, email, password_hash, employment_status,"
            " employer, monthly_income, payment_status, customer_since) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
            (role, first, last, email, password_hash, employment, employer, income, payment,
             (today - timedelta(days=days)).isoformat()),
        )
        ids[key] = cur.fetchone()["id"]

    for app_id, user, amount, term, purpose, debt, expenses, status, note, days_ago, decided in APPLICATIONS:
        person = next(u for u in USERS if u[0] == user)
        db.execute(
            "INSERT INTO applications (id, user_id, amount, term_months, purpose, rate, employment_status,"
            " employer, monthly_income, existing_debt, monthly_expenses, status, note, submitted_at, decided_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (app_id, ids[user], amount, term, purpose, ANNUAL_RATE, person[5], person[6], person[7], debt,
             expenses, status, note, (now - timedelta(days=days_ago)).isoformat(),
             (now - timedelta(days=decided, hours=-2)).isoformat() if decided is not None else None),
        )

    for user, lender, amount, rate, term, balance, status in LOANS:
        db.execute(
            "INSERT INTO loans (user_id, lender, amount, rate, term_months, balance, status)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (ids[user], lender, amount, rate, term, balance, status),
        )
    # Approved LOANLY applications already became loans.
    for app_id, user, amount, term in ((1037, "riley", 6000, 24), (1039, "taylor", 8000, 24)):
        db.execute(
            "INSERT INTO loans (user_id, lender, amount, rate, term_months, balance, status, application_id)"
            " VALUES (?, 'LOANLY', ?, ?, ?, ?, 'Active', ?)",
            (ids[user], amount, ANNUAL_RATE, term, amount, app_id),
        )

    for kind, description, category, amount, day in ALEX_TRANSACTIONS:
        when = today.replace(day=min(day, today.day))
        db.execute(
            "INSERT INTO transactions (user_id, type, description, category, amount, date)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (ids["alex"], kind, description, category, amount, when.isoformat()),
        )

    if getattr(db, "is_postgres", False):
        db.execute(
            "SELECT setval(pg_get_serial_sequence('applications', 'id'),"
            " COALESCE((SELECT MAX(id) FROM applications), 1))"
        )
