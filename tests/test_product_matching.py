"""Tests for Product Matching across observation periods (Tests 8, 9)."""

import pandas as pd
from src.processing.product_matcher import (
    ProductMatcher,
    extract_tiki_product_keys,
)


def test_8_extract_tiki_product_keys_and_matching():
    """Test 8: Extracts stable product ID and spid from Tiki URLs and matches correctly."""
    url = "https://tiki.vn/sach-cay-cam-ngot-cua-toi-p74021317.html?spid=74021318"
    pid, spid = extract_tiki_product_keys(url)
    assert pid == "tiki_74021317"
    assert spid == "spid_74021318"

    matcher = ProductMatcher()

    df_w1 = pd.DataFrame({
        "product_name": ["Cây Cam Ngọt Của Tôi"],
        "product_url": [url],
        "current_price": [80000.0],
        "sold_count": [70000.0],
        "shop_name": ["Tiki Trading"],
        "collected_at": [pd.Timestamp("2026-10-10 10:00:00")],
        "data_quality_status": ["VALID"],
    })

    df_w2 = pd.DataFrame({
        "product_name": ["Cây Cam Ngọt Của Tôi (Bìa mềm)"],
        "product_url": [url],  # Same URL and IDs!
        "current_price": [82000.0],
        "sold_count": [70500.0],
        "shop_name": ["Tiki Trading"],
        "collected_at": [pd.Timestamp("2026-10-18 10:00:00")],
        "data_quality_status": ["VALID"],
    })

    matched_pairs, stats = matcher.match_consecutive_periods(df_w1, df_w2, prev_week=1, curr_week=2)
    assert len(matched_pairs) == 1
    assert stats["matched_pairs"] == 1
    assert matched_pairs["match_status"].iloc[0] == "matched"
    assert matched_pairs["match_type"].iloc[0] == "exact_id"


def test_9_do_not_match_different_products_with_same_name():
    """Test 9: Does NOT falsely match different products merely sharing the same name."""
    matcher = ProductMatcher()

    # Product A from Shop 1
    df_w1 = pd.DataFrame({
        "product_name": ["Áo thun nam basic"],
        "product_url": ["https://tiki.vn/ao-thun-a-p11111.html"],
        "current_price": [150000.0],
        "sold_count": [100.0],
        "shop_name": ["Shop Thời Trang 1"],
        "collected_at": [pd.Timestamp("2026-10-10 10:00:00")],
        "data_quality_status": ["VALID"],
    })

    # Completely different product with same name from Shop 2
    df_w2 = pd.DataFrame({
        "product_name": ["Áo thun nam basic"],
        "product_url": ["https://tiki.vn/ao-thun-b-p22222.html"],  # Different product ID!
        "current_price": [200000.0],
        "sold_count": [50.0],
        "shop_name": ["Shop Thời Trang 2"],
        "collected_at": [pd.Timestamp("2026-10-18 10:00:00")],
        "data_quality_status": ["VALID"],
    })

    matched_pairs, stats = matcher.match_consecutive_periods(df_w1, df_w2, prev_week=1, curr_week=2)
    # Since product_keys are different, inner merge should yield 0 matches
    assert len(matched_pairs) == 0
    assert stats["matched_pairs"] == 0
