# LOANLY

LOANLY is a loan-management web app built with Flask, Jinja templates, SQLite, and PostgreSQL. Clients can manage their finances and apply for loans; administrators can review applications and manage borrowers.

**Live demo:** <https://loanly-pearl.vercel.app/>

## Features

### Clients

- View a dashboard with personal loan, income, and expense information.
- Track loans and application statuses.
- Record income and expenses.
- Review a repayment estimate before submitting a loan application.
- Check application status, including administrator decisions and notes.
- View profile details and request account deletion.
- Confirm immediate account deletion by entering `Yes i want to delete my account`.
- Accounts with active or approved loans, or pending applications, go to the administrator for review.
- Approved account-deletion requests anonymize personal details and disable login while retaining financial history.

### Administrators

- Review loan applications and approve or reject them with a note.
- View borrower information and lending activity.
- Review account-deletion requests.

## Improvements over the earlier frontend

- **Static/demo-only client pages:** replaced fixed values with user-specific records stored in SQLite or PostgreSQL.
- **Loan requests that were only frontend screens:** added server-side validation, database persistence, and ownership checks on application status pages.
- **No safe account-deletion flow:** added confirmation, administrator review for accounts with pending financial activity, and anonymization that retains financial history.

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

### Mobile

<p>
  <img src="docs/screenshots/mobile-landing.png" alt="Landing page on mobile" width="260" />
  <img src="docs/screenshots/mobile-dashboard.png" alt="Client dashboard on mobile" width="260" />
</p>

More screenshots are available in [`docs/screenshots`](docs/screenshots).

## User journey

1. **Awareness:** Visit the homepage to learn what LOANLY offers.
2. **Consideration:** Review the application steps and required information.
3. **Registration:** Create an account or log in.
4. **Loan estimate:** Enter an amount and repayment term to see an estimated payment.
5. **Application:** Complete the form, review the details, and submit the request.
6. **Admin review:** Track the application while an administrator reviews it.
7. **Decision:** See whether it was approved or rejected, along with any administrator note.

## UX research

The interface is informed by the project's user journey map, personas, and emotional journey map.

**Full document:** [Loan_Manager_UX_Maps.pdf](docs/ux/Loan_Manager_UX_Maps.pdf)

| User journey map | Emotional journey map |
|---|---|
| ![User journey map](docs/ux/1-user-journey-map.png) | ![Emotional journey map](docs/ux/4-emotional-journey-map.png) |

| Applicant persona | Administrator persona |
|---|---|
| ![Applicant persona: Alex Johnson](docs/ux/2-persona-applicant.png) | ![Administrator persona: Morgan Lee](docs/ux/3-persona-admin.png) |

> **Main insight:** Waiting for an administrator's decision is the hardest point for applicants. LOANLY shows the pending status and explains what happens next without promising a decision time.

## Technology

- Python 3.10+
- Flask with server-rendered Jinja templates
- SQLite for local development
- PostgreSQL with Neon for deployed use
- HTML, CSS, JavaScript, Bootstrap 5, and Bootstrap Icons
- pytest

## Try the deployed app

Open **<https://loanly-pearl.vercel.app/>** and choose either interface:

| Role | Email | Password |
|---|---|---|
| Client | `alex.johnson@example.com` | `loanly123` |
| Admin | `morgan.lee@example.com` | `loanly123` |

Use the client account to explore the dashboard, finances, loan applications, and account profile. Use the admin account to review applications, inspect borrower activity, and handle deletion requests.

These are demo accounts only. They are for evaluation and should not be used in a production deployment.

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

Install dependencies and start Flask:

```bash
python -m pip install -r requirements.txt
flask --app loanly run --debug
```

Open <http://127.0.0.1:5000>. On first run, LOANLY creates its SQLite database at `instance/loanly.sqlite` and loads demo data.

| Role | Email | Password |
|---|---|---|
| Client | `alex.johnson@example.com` | `loanly123` |
| Admin | `morgan.lee@example.com` | `loanly123` |

## How to use LOANLY

### Clients

1. Open the local app or the [deployed app](https://loanly-pearl.vercel.app/).
2. Register or log in with a client account.
3. Review loans and finances, record income or expenses, and submit a loan application if needed.
4. Open Application status to follow the administrator's decision.

### Administrators

1. Log in with an authorized admin account.
2. Review loan applications and borrower information in the admin portal.
3. Approve or reject applications with a note, and review account-deletion requests.

## Tests and database

The assignment requires at least five pytest unit tests. This is mandatory for Python Pathway students and optional, but encouraged, for everyone else. The current suite has 56 tests covering finance, authentication, access control, client pages, account deletion, loan applications, and database behavior.

Run the test suite from the project directory:

```bash
pytest
```

To recreate the local database and reload demo data:

```bash
flask --app loanly init-db
```

**This command deletes the existing database contents.**

## Deployment

The Flask app runs on Vercel through the root `app.py` entrypoint and uses managed PostgreSQL for shared, persistent data.

1. Import the repository into Vercel and use its Python/Flask framework detection.
2. Add a PostgreSQL database to the Vercel project through the Neon Marketplace integration. Ensure it supplies `DATABASE_URL` for the deployment environments you use.
3. Set a strong `SECRET_KEY` environment variable for Production and Preview deployments.
4. Deploy the project. Vercel installs dependencies from `requirements.txt`; the app creates the schema on the first deployment and loads demo data.

The local development default remains SQLite at `instance/loanly.sqlite`. Set `DATABASE_URL` when running locally to use PostgreSQL instead. The Vercel deployment requires `DATABASE_URL` and fails at startup if it is missing; it does not fall back to ephemeral SQLite.

The old Vercel `/tmp` SQLite data is not copied into Neon. A new Neon database starts with the demo accounts; recreate any accounts or data you need to keep.

## Project structure

```text
loanly/
  admin.py          Admin overview, application decisions, borrowers
  applications.py   Loan application form, review, submission, and status
  auth.py           Login, registration, and password reset
  client.py         Client dashboard, loans, finances, and profile
  db.py             Database connections and database commands
  finance.py        Loan calculations and form choices
  schema.sql        Database schema
  templates/        Jinja pages and layouts
  static/           CSS, JavaScript, and static assets
tests/              pytest test suite
docs/               Backend guide, screenshots, and UX research
app.py              Vercel entrypoint
```

For database conventions and team workflow, see [the backend guide](docs/BACKEND.md). The UX research is in [the UX maps](docs/ux/Loan_Manager_UX_Maps.pdf).
