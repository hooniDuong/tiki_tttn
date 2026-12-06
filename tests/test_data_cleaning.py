"""Tests for Data Cleaning and Quality Validation (Tests 6, 7, 13, 14)."""

import pandas as pd
from src.processing.data_cleaner import (
    DataCleaner,
    clean_discount_percent,
    clean_is_official_shop,
    clean_numeric,
    detect_approximate_sold_flag,
)
from src.processing.data_validator import DataValidator
from src.utils.date_utils import parse_timestamp


def test_6_currency_and_discount_normalization():
    """Test 6: Normalizes currency (VND) with dots/commas and discount percentage."""
    # VND currency strings
    assert clean_numeric("125.000 ₫") == 125000.0
    assert clean_numeric("1.500.000 đ") == 1500000.0
    assert clean_numeric("81,250 VND") == 81250.0
    assert clean_numeric("50000") == 50000.0

    # Discount percentages
    assert clean_discount_percent("35%") == 35.0
    assert clean_discount_percent("0.25") == 25.0
    assert clean_discount_percent(40) == 40.0

    # Official shop boolean
    assert clean_is_official_shop("Có") is True
    assert clean_is_official_shop("Tiki Trading") is True
    assert clean_is_official_shop("Không") is False


def test_7_timestamp_normalization():
    """Test 7: Normalizes collection timestamps from various formats."""
    dt1 = parse_timestamp("2026-10-10 22:56:05")
    assert dt1 is not None
    assert dt1.year == 2026 and dt1.month == 10 and dt1.day == 10

    dt2 = parse_timestamp("2026-10-10T23:00:00")
    assert dt2 is not None

    dt_invalid = parse_timestamp("invalid_date_string")
    assert dt_invalid is None


def test_13_missing_data_not_falsely_zeroed():
    """Test 13: Missing ratings and prices are kept as null, not converted to 0."""
    cleaner = DataCleaner()
    df_missing = pd.DataFrame({
        "product_name": ["Sản phẩm test"],
        "product_url": ["https://tiki.vn/p1.html"],
        "current_price": [100000.0],
        "original_price": [None],      # Should remain None, NOT 0 ₫!
        "rating_score": [None],        # Should remain None, NOT 0.0 stars!
        "review_count": [None],
        "sold_count": [100.0],
        "shop_name": ["Shop A"],
        "collected_at": ["2026-10-10 10:00:00"],
    })

    cleaned = cleaner.clean_dataframe(df_missing)
    assert cleaned["original_price"].iloc[0] is None
    assert cleaned["rating_score"].iloc[0] is None


def test_14_duplicate_detection_in_snapshot():
    """Test 14: Flags duplicate records within a snapshot."""
    validator = DataValidator()
    df_dup = pd.DataFrame({
        "product_name": ["SP 1", "SP 1"],
        "product_url": ["https://tiki.vn/p1.html", "https://tiki.vn/p1.html"],  # duplicate URL
        "current_price": [100000.0, 100000.0],
        "sold_count": [50.0, 50.0],
        "shop_name": ["Shop A", "Shop A"],
        "collected_at": ["2026-10-10 10:00:00", "2026-10-10 10:00:00"],
    })

    validated, report = validator.validate_dataframe(
        df_dup, crawl_run_id="run_test", week_number=1
    )
    assert report.duplicate_records == 1


def test_21_category_breadcrumb_hierarchy_normalization():
    """Test 21: Strips '>' subcategories & product titles into clean main category + Level-2 sub_category."""
    cleaner = DataCleaner()
    df_cat = pd.DataFrame({
        "product_name": ["Sách Cây Cam Ngọt Của Tôi", "Rau cải ngọt 500g"],
        "product_url": ["https://tiki.vn/p1.html", "https://tiki.vn/p2.html"],
        "category": [
            "Nhà Sách Tiki > Sách tiếng Việt > Sách văn học > Tiểu Thuyết > Sách Cây Cam Ngọt Của Tôi",
            "NGON > Rau củ quả > Rau ăn lá > Rau cải ngọt 500g",
        ],
        "current_price": [75000.0, 25000.0],
        "sold_count": [1200.0, 340.0],
        "shop_name": ["Tiki Trading", "Tiki NGON"],
        "collected_at": ["2026-10-10 10:00:00", "2026-10-10 10:00:00"],
    })
    cleaned = cleaner.clean_dataframe(df_cat)
    assert cleaned["category"].tolist() == ["Nhà Sách Tiki", "Thực Phẩm Tươi Sống Giao Nhanh"]
    assert cleaned["sub_category"].tolist() == ["Sách tiếng Việt", "Rau củ quả"]
    assert cleaned["cat_level_3"].tolist() == ["Sách văn học", "Rau ăn lá"]
    assert cleaned["cat_level_4"].iloc[0] == "Tiểu Thuyết"
    assert pd.isna(cleaned["cat_level_4"].iloc[1])
    assert cleaned["category_path"].iloc[0] == "Nhà Sách Tiki > Sách tiếng Việt > Sách văn học > Tiểu Thuyết"
