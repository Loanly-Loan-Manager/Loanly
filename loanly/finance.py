"""Loan math and the fixed choices used by the forms.

Keep business rules here (not in the routes) so they are easy to reuse and test.
"""
ANNUAL_RATE = 12.0  # % per year for LOANLY loans

MIN_LOAN = 500
MAX_LOAN = 50_000
TERMS = (6, 12, 24, 36, 48)  # months

PURPOSES = ("Debt consolidation", "Home improvement", "Car", "Education", "Medical", "Other")
EMPLOYMENT_STATUSES = ("Employed full time", "Employed part time", "Self-employed", "Student", "Unemployed")
INCOME_CATEGORIES = ("Salary", "Freelance", "Other income")
EXPENSE_CATEGORIES = ("Housing", "Loan payments", "Food", "Transport", "Other")

LOAN_STATUSES = ("Active", "Approved", "Pending", "Paid off", "Rejected")
APPLICATION_STATUSES = ("Pending", "Approved", "Rejected")


def quote(amount, months, annual_rate=ANNUAL_RATE):
    """Fixed monthly payment of an amortized loan.

    Returns a dict with monthly, total, interest (floats) and rate.
    A 0% rate splits the amount evenly across the months.
    """
    principal = float(amount or 0)
    term = int(months or 0)
    rate = float(annual_rate)
    if principal <= 0 or term <= 0:
        return {"monthly": 0.0, "total": 0.0, "interest": 0.0, "rate": rate}
    r = rate / 100 / 12
    monthly = principal / term if r == 0 else principal * r / (1 - (1 + r) ** -term)
    total = monthly * term
    return {"monthly": monthly, "total": total, "interest": max(total - principal, 0.0), "rate": rate}
