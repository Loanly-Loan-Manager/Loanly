import pytest

from loanly.finance import quote


def test_quote_matches_amortization_formula():
    result = quote(10_000, 12, 12)
    assert result["monthly"] == pytest.approx(888.49, abs=0.01)
    assert result["interest"] == pytest.approx(661.85, abs=0.01)
    assert result["total"] == pytest.approx(result["monthly"] * 12)


def test_quote_with_zero_rate_splits_amount_evenly():
    assert quote(1_200, 12, 0)["monthly"] == pytest.approx(100)


def test_quote_with_empty_values_returns_zero():
    assert quote(0, 12)["monthly"] == 0
    assert quote(5_000, 0)["total"] == 0
