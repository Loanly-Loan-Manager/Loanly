# LOANLY

LOANLY is a simple, all-in-one web app that takes the math out of managing your money. Clients can see how much they owe, which lenders or companies they owe, and where their income goes without losing time to manual calculations—while admins get a centralized portal to review, approve, or reject loan requests and monitor lending activity.

---

## Screenshots

### Landing page
![Landing page](docs/screenshots/landing.png)

### Client
| Dashboard | Apply for a loan |
|---|---|
| ![Client dashboard](docs/screenshots/dashboard.png) | ![Loan application form](docs/screenshots/apply.png) |
| **Application status** | **My loans** |
| ![Application status](docs/screenshots/application-status.png) | ![My loans](docs/screenshots/loans.png) |

### Admin
| Application queue | Review an application |
|---|---|
| ![Admin overview and application queue](docs/screenshots/admin-overview.png) | ![Admin application review](docs/screenshots/admin-review.png) |

### Mobile
<p>
  <img src="docs/screenshots/mobile-landing.png" alt="Landing page on mobile" width="260" />
  <img src="docs/screenshots/mobile-dashboard.png" alt="Client dashboard on mobile" width="260" />
</p>

More screenshots in [`docs/screenshots`](docs/screenshots).

---

## Features

### For Clients
* **Financial Overview:** View total active debt, monthly income, monthly expenses, and remaining balance at a glance.
* **Loan & Lender Tracking:** Keep track of active and requested loans, including lender names, amounts, interest rates, and live status updates (`Pending`, `Approved`, `Rejected`).
* **Income & Expense Log:** Record income and spending categories so cash flow is calculated automatically without spreadsheets.
* **Loan Calculator & Application:** Estimate repayments clearly before applying, submit loan requests with confirmation feedback, and track review progress.

### For Admins
* **Application Queue:** View submitted loan requests alongside applicant details, income, and existing debt.
* **One-Click Decisions:** Approve or reject applications with clear saved-status feedback that automatically updates the client's view.
* **Portfolio Overview:** Monitor total loan requests, approved volume, and active borrower records.

---

## User Journey

1. **Awareness:** Visit the homepage to learn what LOANLY offers and click **Get Started**.
2. **Consideration:** Review the application steps and required details in plain language.
3. **Registration:** Create an account or log in through a clean, validated form.
4. **Loan Calculation:** Enter loan amounts and repayment terms to view a clear repayment estimate.
5. **Application:** Complete and submit the loan request with instant submission confirmation.
6. **Admin Review:** Track the application's `Pending` status while an administrator reviews the details.
7. **Decision:** View the final `Approved` or `Rejected` decision along with clear next steps.

---

## UX Research

The interface is based on the UX maps for the project: user journey map, personas and emotional journey map.

📄 **Full document:** [Loan_Manager_UX_Maps.pdf](docs/ux/Loan_Manager_UX_Maps.pdf)
| User journey map | Emotional journey map |
|---|---|
| ![User journey map](docs/ux/1-user-journey-map.png) | ![Emotional journey map](docs/ux/4-emotional-journey-map.png) |
| **Persona: applicant (Alex Johnson)** | **Persona: administrator (Morgan Lee)** |
| ![Applicant persona](docs/ux/2-persona-applicant.png) | ![Administrator persona](docs/ux/3-persona-admin.png) |

> **Main insight:** the hardest moment for the applicant is waiting while the admin reviews the request. The app shows a visible `Pending` status and explains what happens next, without promising a decision time.

---

## How to Use It

### Clients
1. Open the application link <https://loanly-frontend-xi.vercel.app>.
2. Sign up for a new account or log in to an existing one.
3. Enter your income, expenses, and loan details—LOANLY handles all calculations and tracks your application statuses automatically.

### Admins
1. Log in using an authorized admin account.
2. Open the admin portal to inspect incoming loan applications and borrower profiles.
3. Click **Approve** or **Reject** to record a decision and update the client's status immediately.

---

## Tech Stack

* **Backend:** Python, [Flask](https://flask.palletsprojects.com/) (monolithic app with Jinja templates)
* **Database:** SQLite
* **Frontend:** HTML, CSS, JavaScript, [Bootstrap 5](https://getbootstrap.com/) and [Bootstrap Icons](https://icons.getbootstrap.com/) (via CDN)
* **Tests:** pytest

---

## Running Locally

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt
flask --app loanly run --debug
```

Open http://127.0.0.1:5000. The SQLite database is created on the first run with demo data:

| Account | Email | Password |
|---|---|---|
| Client | alex.johnson@example.com | loanly123 |
| Admin | morgan.lee@example.com | loanly123 |

Reset the data with `flask --app loanly init-db` and run the tests with `pytest`.

More details for developers: [docs/BACKEND.md](docs/BACKEND.md).

---

## Project Structure

```
loanly/
├── __init__.py          # App factory: config, database, blueprints
├── schema.sql           # SQLite tables
├── db.py                # Database connection + `flask init-db`
├── seed.py              # Demo data (personas Alex Johnson and Morgan Lee)
├── decorators.py        # Logged-in user, @client_required, @admin_required
├── finance.py           # Loan quote and form choices
├── filters.py           # Jinja filters: money, dates, status colors
├── main.py              # Landing page
├── auth.py              # Log in, log out, register
├── client.py            # Dashboard, my loans, income & expenses
├── applications.py      # Apply, review, application status
├── admin.py             # Admin overview, application review, borrowers
├── templates/           # Jinja templates (layouts/, auth/, client/, applications/, admin/)
└── static/              # CSS, JavaScript and images
tests/                   # pytest tests
docs/                    # Backend guide, screenshots and UX maps
```
