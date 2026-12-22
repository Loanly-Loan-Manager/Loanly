# Backend guide for the team

LOANLY is a **Flask** app (monolithic: Flask renders the pages with **Jinja** templates) with a **SQLite** database.

## Run it on your computer

```bash
python -m venv .venv
```

Activate it — Windows (Git Bash): `source .venv/Scripts/activate` · Mac/Linux: `source .venv/bin/activate`

```bash
pip install -r requirements.txt
flask --app loanly run --debug
```

Open http://127.0.0.1:5000. The database (`instance/loanly.sqlite`) is created automatically with demo data the first time.

| Account | Email | Password |
|---|---|---|
| Client (Alex Johnson) | alex.johnson@example.com | loanly123 |
| Admin (Morgan Lee) | morgan.lee@example.com | loanly123 |

Useful commands:

```bash
flask --app loanly init-db     # delete everything and load the demo data again
pytest                         # run the tests
```

## Who works where

Each block has its **own Python file** and **own templates folder**, so we don't get merge conflicts.

| Block | Python file | Templates | Status |
|---|---|---|---|
| 1. Base | `__init__.py`, `db.py`, `schema.sql`, `seed.py`, `decorators.py`, `filters.py`, `finance.py` | `base.html`, `layouts/` | ✅ Done |
| 2. Auth | `loanly/auth.py` | `templates/auth/` | Login + logout done, **register TODO** |
| 3. Client pages | `loanly/client.py` | `templates/client/` | ✅ Done: dashboard, loans, income/expenses, profile and account deletion |
| 4. Loan applications | `loanly/applications.py` | `templates/applications/` | ✅ Done: validated apply, review, submit and status flow |
| 5. Admin | `loanly/admin.py` | `templates/admin/` | Admin decisions and account deletion review queue implemented |
| 6. Tests | `tests/` | – | Client, account-deletion and application workflow tests added; run `pytest` before PR |
| 7. Deploy + README | `requirements.txt`, `README.md` | – | TODO |

Routes still marked TODO are unfinished. Client pages load records from SQLite and scope them to the logged-in user. The loan application flow validates submissions, stores pending applications, and displays current decisions to the applicant.

Need to change a shared file (`base.html`, `layouts/app.html`, `schema.sql`, `__init__.py`)? Ask in the group first.

## Git workflow

```bash
git checkout main && git pull
git checkout -b feature/<your-block>      # e.g. feature/admin
# ...work, commit...
git push -u origin feature/<your-block>
```

Then open a PR to `main` and ask someone to review it. Run `pytest` before opening the PR.

## What the base gives you

### Database (`loanly/db.py`, `loanly/schema.sql`)

```python
from .db import get_db

db = get_db()
rows = db.execute("SELECT * FROM loans WHERE user_id = ?", (g.user["id"],)).fetchall()
db.execute("INSERT INTO transactions (user_id, type, description, category, amount, date) VALUES (?, ?, ?, ?, ?, ?)", (...))
db.commit()   # after INSERT / UPDATE / DELETE
```

Always use `?` placeholders, never f-strings, in SQL (prevents SQL injection). Rows work like dicts: `row["amount"]`.

| Table | Main columns |
|---|---|
| `users` | id, role (`client`/`admin`), first_name, last_name, email, password_hash, employment_status, employer, monthly_income, payment_status (`up_to_date`/`late`), customer_since, is_deleted |
| `loans` | id, user_id, lender, amount, rate, term_months, balance, status (`Active`/`Approved`/`Paid off`/`Rejected`), application_id |
| `applications` | id (shown as `LN-1042`), user_id, amount, term_months, purpose, rate, employment_status, employer, monthly_income, existing_debt, monthly_expenses, status (`Pending`/`Approved`/`Rejected`), note, submitted_at, decided_at, decided_by |
| `transactions` | id, user_id, type (`income`/`expense`), description, category, amount, date (`YYYY-MM-DD`) |
| `account_deletion_requests` | id, user_id, status (`Pending`/`Approved`/`Rejected`), created_at, reviewed_at, reviewed_by, admin_note |

### Account deletion

Clients open a confirmation dialog and enter the exact phrase `Yes i want to delete my account`. Accounts with an `Active` or `Approved` loan, or a `Pending` application, are sent to the admin deletion queue. Approval anonymizes personal and employment details, disables login, and retains financial history; rejection keeps the account and displays the admin's note on the profile. Accounts without those blockers are deleted immediately along with their linked records. Existing databases receive the new deletion schema on startup without being reset.

### Logged-in user and permissions (`loanly/decorators.py`)

- `g.user` is the logged-in user (or `None`). In templates: `{% raw %}{{ g.user.first_name }}{% endraw %}`.
- `@client_required` → only clients (admins get sent to `/admin/`).
- `@admin_required` → only admins (clients get sent to `/dashboard`).

### Loan math and form choices (`loanly/finance.py`)

```python
from .finance import quote, ANNUAL_RATE, TERMS, PURPOSES, EMPLOYMENT_STATUSES, EXPENSE_CATEGORIES, MIN_LOAN, MAX_LOAN

quote(5000, 12)   # {"monthly": 444.24, "total": 5330.93, "interest": 330.93, "rate": 12.0}
```

### Template filters (`loanly/filters.py`)

{% raw %}
```jinja
{{ loan.amount | money }}              {# $12,000 #}
{{ app.amount | money(2) }}            {# $5,000.00 #}
{{ app.submitted_at | date }}          {# Dec 20, 2026 #}
{{ tx.date | date('short') }}          {# Dec 20 #}
{{ app.decided_at | datetime }}        {# Dec 20, 2026 at 3:32 PM #}
<span class="badge status-badge {{ loan.status | status_class }}">{{ loan.status }}</span>
```
{% endraw %}

### Messages to the user

```python
flash("Decision saved.", "success")   # shown at the top of the next page (success, danger, warning, info)
```

### Old logic for reference

The client-side version of the logic (before Flask) is in `frontend/js/store.js` and `frontend/js/pages.js` in the git history (PR #24):

```bash
git show 0d39631:frontend/js/store.js
```
