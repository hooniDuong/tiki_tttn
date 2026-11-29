"""Tests for Schema Mapping module."""

import pandas as pd
from src.ingestion.schema_mapper import SchemaMapper


def test_schema_mapping_standard_columns():
    """Tests mapping of Vietnamese raw headers to 18 canonical fields."""
    mapper = SchemaMapper()

    raw_data = {
        "Tên Sản Phẩm": ["Sách A"],
        "Giá bán": ["100.000"],
        "Giá gốc": ["150.000"],
        "Phần trăm giảm giá": ["33%"],
        "Link": ["https://tiki.vn/sach-a-p123.html"],
        "Hình Ảnh": ["https://example.com/img.jpg"],
        "Thương Hiệu": ["NXB Trẻ"],
        "Số lượt đã bán": ["500"],
        "Điểm đánh giá": ["4.9"],
        "Số lượt review": ["120"],
        "Tên shop": ["Tiki Trading"],
        "Điểm shop": ["4.8"],
        "Tổng đánh giá shop": ["10000"],
        "Số người theo dõi shop": ["20000"],
        "Shop chính hãng": ["Có"],
        "Số ngày shop tham gia": ["1500"],
        "Danh mục": ["Sách"],
        "Giờ cào": ["2026-10-10 12:00:00"],
    }
    df_raw = pd.DataFrame(raw_data)

    mapped_df, report = mapper.apply_mapping(df_raw)

    assert report.is_valid is True
    assert len(report.missing_required) == 0
    assert "product_name" in mapped_df.columns
    assert "current_price" in mapped_df.columns
    assert "sold_count" in mapped_df.columns
    assert "collected_at" in mapped_df.columns
    assert mapped_df["product_name"].iloc[0] == "Sách A"


def test_schema_mapping_missing_required_alert():
    """Tests alert when critical required fields are missing."""
    mapper = SchemaMapper()
    # Missing required 'current_price' and 'sold_count'
    df_incomplete = pd.DataFrame({
        "Tên Sản Phẩm": ["SP 1"],
        "Link": ["https://tiki.vn/p1.html"],
        "Tên shop": ["Shop 1"],
    })

    _, report = mapper.apply_mapping(df_incomplete)
    assert report.is_valid is False
    assert "current_price" in report.missing_required
    assert "sold_count" in report.missing_required
