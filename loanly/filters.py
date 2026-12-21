"""Jinja filters shared by every template.

Usage in a template:
    {{ loan.amount | money }}            -> $12,000
    {{ app.amount | money(2) }}          -> $5,000.00
    {{ app.submitted_at | date }}        -> Dec 20, 2026
    {{ app.submitted_at | date('short') }} -> Dec 20
    {{ app.submitted_at | datetime }}    -> Dec 20, 2026 at 3:32 PM
    {{ loan.status | status_class }}     -> text-bg-success
"""
from datetime import date, datetime

STATUS_CLASSES = {
    "Active": "text-bg-primary",
    "Approved": "text-bg-success",
    "Pending": "text-bg-warning",
    "Rejected": "text-bg-danger",
    "Paid off": "text-bg-secondary",
    "Up to date": "text-bg-success",
    "Payment late": "text-bg-danger",
    "Pending application": "text-bg-warning",
}


def money(value, digits=None):
    """Format a number as US dollars. Whole numbers drop the cents unless digits is given."""
    n = float(value or 0)
    if digits is None:
        digits = 0 if abs(n - round(n)) < 0.005 else 2
    sign = "-" if n < 0 else ""
    return f"{sign}${abs(n):,.{digits}f}"


def _parse(value):
    if isinstance(value, (date, datetime)):
        return value
    text = str(value)
    return date.fromisoformat(text) if len(text) == 10 else datetime.fromisoformat(text)


def format_date(value, style="long"):
    """style: "long" -> Dec 20, 2026 | "short" -> Dec 20 | "month" -> December 2026."""
    if not value:
        return "—"
    d = _parse(value)
    if style == "short":
        return f"{d:%b} {d.day}"
    if style == "month":
        return f"{d:%B %Y}"
    return f"{d:%b} {d.day}, {d.year}"


def format_datetime(value):
    if not value:
        return "—"
    moment = _parse(value)
    hour = moment.hour % 12 or 12
    return f"{format_date(moment)} at {hour}:{moment:%M %p}"


def status_class(status):
    return STATUS_CLASSES.get(status, "text-bg-secondary")


def init_app(app):
    app.add_template_filter(money, "money")
    app.add_template_filter(format_date, "date")
    app.add_template_filter(format_datetime, "datetime")
    app.add_template_filter(status_class, "status_class")
