"""Tests for Metrics Calculation (Tests 10, 11, 12)."""

from datetime import datetime
import pandas as pd
from src.processing.metrics_calculator import MetricsCalculator
from src.utils.date_utils import calculate_actual_days_between


def test_10_sales_delta_calculation():
    """Test 10: Calculates Sales Delta = Sold Count Current - Sold Count Previous."""
    calc = MetricsCalculator()

    matched_pairs = pd.DataFrame({
        "product_key": ["p_101"],
        "product_name_curr": ["Sản phẩm 101"],
        "product_name_prev": ["Sản phẩm 101"],
        "sold_count_prev": [1000.0],
        "sold_count_curr": [1250.0],
        "current_price_prev": [200000.0],
        "current_price_curr": [190000.0],
        "original_price_curr": [250000.0],
        "discount_percent_curr": [24.0],
        "rating_score_curr": [4.8],
        "review_count_curr": [110.0],
        "review_count_prev": [100.0],
        "collected_at_prev": [datetime(2026, 10, 10, 10, 0, 0)],
        "collected_at_curr": [datetime(2026, 10, 18, 10, 0, 0)],
        "match_status": ["matched"],
    })

    metrics = calc.compute_product_period_metrics(matched_pairs, prev_week=1, curr_week=2)
    assert len(metrics) == 1
    assert metrics["sales_delta"].iloc[0] == 250.0
    assert bool(metrics["is_negative_sales_anomaly"].iloc[0]) is False


def test_11_negative_sales_delta_anomaly():
    """Test 11: Negative sales delta is flagged as anomaly and NOT forced to 0."""
    calc = MetricsCalculator()

    matched_pairs = pd.DataFrame({
        "product_key": ["p_anomaly"],
        "product_name_curr": ["Sản phẩm bất thường"],
        "sold_count_prev": [500.0],
        "sold_count_curr": [450.0],  # Decreased by 50!
        "current_price_prev": [100000.0],
        "current_price_curr": [100000.0],
        "collected_at_prev": [datetime(2026, 10, 10, 10, 0, 0)],
        "collected_at_curr": [datetime(2026, 10, 18, 10, 0, 0)],
        "match_status": ["matched"],
    })

    metrics = calc.compute_product_period_metrics(matched_pairs, prev_week=1, curr_week=2)
    assert metrics["sales_delta"].iloc[0] == -50.0  # NOT forced to 0!
    assert bool(metrics["is_negative_sales_anomaly"].iloc[0]) is True
    assert bool(metrics["has_anomaly"].iloc[0]) is True


def test_12_daily_sales_rate_actual_time():
    """Test 12: Daily Sales Rate uses actual elapsed days, not hardcoded 7 days."""
    # Scenario: Crawl intervals were 10 days apart (e.g. 2026-10-10 to 2026-10-20)
    t_start = datetime(2026, 10, 10, 10, 0, 0)
    t_end = datetime(2026, 10, 20, 10, 0, 0)
    actual_days = calculate_actual_days_between(t_start, t_end)
    assert actual_days == 10.0

    calc = MetricsCalculator()
    matched_pairs = pd.DataFrame({
        "product_key": ["p_daily"],
        "sold_count_prev": [1000.0],
        "sold_count_curr": [1500.0],  # Delta = 500
        "current_price_prev": [100000.0],
        "current_price_curr": [100000.0],
        "collected_at_prev": [t_start],
        "collected_at_curr": [t_end],
        "match_status": ["matched"],
    })

    metrics = calc.compute_product_period_metrics(matched_pairs, prev_week=1, curr_week=2)
    # 500 delta / 10 days = 50.0 / day (if hardcoded 7, it would be 71.4)
    assert metrics["daily_sales_rate"].iloc[0] == 50.0
