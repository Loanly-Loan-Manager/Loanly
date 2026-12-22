# LOANLY

LOANLY is a loan-management web app built with Flask, Jinja templates, and SQLite. Clients can manage their finances and apply for loans; administrators can review applications and manage borrowers.

## Features

### Clients

- View a dashboard with personal loan, income, and expense information.
- Track loans and application statuses.
- Record income and expenses.
- Review a repayment estimate before submitting a loan application.
- Check application status, including administrator decisions and notes.
- View profile details and request account deletion.
- Confirm immediate account deletion by entering `Yes i want to delete my account`. Accounts with active or approved loans, or pending applications, go to the administrator for review. Approved requests anonymize personal details and disable login while retaining financial history.

### Administrators

- Review loan applications and approve or reject them with a note.
- View borrower information and lending activity.
- Review account-deletion requests.

## Improvements over the earlier frontend

- Replaced demo-only client pages with user-specific records stored in SQLite.
- Added server-side validation and database persistence for loan applications, with ownership checks on status pages.
- Added safer account deletion: confirmation is required, pending financial activity needs administrator review, and approved requests retain anonymized financial history.

## Screenshots

### Landing page

![LOANLY landing page](docs/screenshots/landing.png)

### Client pages

| Dashboard | Apply for a loan |
|---|---|
| ![Client dashboard](docs/screenshots/dashboard.png) | ![Loan application form](docs/screenshots/apply.png) |

| Application status | My loans |
|---|---|
| ![Application status](docs/screenshots/application-status.png) | ![Client loans](docs/screenshots/loans.png) |

### Admin pages

| Application queue | Application review |
|---|---|
| ![Admin application queue](docs/screenshots/admin-overview.png) | ![Admin application review](docs/screenshots/admin-review.png) |

More screenshots are in [`docs/screenshots`](docs/screenshots).

## Technology

- Python 3.10+
- Flask with server-rendered Jinja templates
- SQLite
- HTML, CSS, JavaScript, Bootstrap 5, and Bootstrap Icons
- pytest

## Run locally

From the project directory, create and activate a virtual environment.

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Git Bash, macOS, or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Then install dependencies and start Flask:

```bash
python -m pip install -r requirements.txt
flask --app loanly run --debug
```

Open <http://127.0.0.1:5000>. On first run, LOANLY creates its SQLite database at `instance/loanly.sqlite` and loads demo data.

| Role | Email | Password |
|---|---|---|
| Client | `alex.johnson@example.com` | `loanly123` |
| Admin | `morgan.lee@example.com` | `loanly123` |

These are local demo credentials only; do not use them in a production deployment.

## Tests and database

Run the test suite from the project directory:

```bash
pytest
```

To recreate the database and reload demo data:

```bash
flask --app loanly init-db
```

**This command deletes the existing database contents.**

## Deployment

This repository does not currently contain a production deployment configuration for the Flask application. The earlier Vercel frontend is not a deployment of this Flask/SQLite backend. Deploy the Flask app to a Python-capable host and configure a strong `SECRET_KEY` and persistent storage for `DATABASE_PATH`; SQLite data can be lost on hosts with ephemeral filesystems.

## Project structure

```text
loanly/
  admin.py          Admin overview, application decisions, borrowers
  applications.py   Loan application form, review, submission, and status
  auth.py           Login, registration, and password reset
  client.py         Client dashboard, loans, finances, and profile
  db.py             SQLite connection and database commands
  finance.py        Loan calculations and form choices
  schema.sql        Database schema
  templates/        Jinja pages and layouts
  static/           CSS, JavaScript, and static assets
tests/              pytest test suite
docs/               Backend guide, screenshots, and UX research
```

For database conventions and team workflow, see [the backend guide](docs/BACKEND.md). The UX research is in [the UX maps](docs/ux/Loan_Manager_UX_Maps.pdf).
