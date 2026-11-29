"""Tests for Worksheet Parser (Tests 3, 4)."""

from src.ingestion.worksheet_parser import WorksheetParser


def test_3_worksheet_name_and_vietnamese_category_extraction():
    """Test 3: Parses worksheet names with Vietnamese diacritics, extracts category by stripping trailing _TuanN."""
    parser = WorksheetParser()

    # Normal sheets
    parsed1 = parser.parse_sheet_name("Nhà Cửa - Đời Sống_Tuan1", file_week_number=1)
    assert parsed1.is_valid is True
    assert parsed1.category_name == "Nhà Cửa - Đời Sống"
    assert parsed1.week_number == 1

    # Category name containing underscores
    parsed_under = parser.parse_sheet_name("Thời_Trang_Nữ_Tuan2", file_week_number=2)
    assert parsed_under.is_valid is True
    assert parsed_under.category_name == "Thời_Trang_Nữ"
    assert parsed_under.week_number == 2

    # Week mismatch check
    mismatch = parser.parse_sheet_name("Điện Tử_Tuan2", file_week_number=1)
    assert mismatch.is_valid is False
    assert "mismatch" in mismatch.status_message.lower()


def test_4_missing_or_irregular_sheets_handled_gracefully():
    """Test 4: Handles missing categories and irregular sheet names without crashing."""
    parser = WorksheetParser()
    sheet_names = [
        "Nhà Sách Tiki_Tuan1",
        "Đồ Chơi - Mẹ & Bé_Tuan1",
        "Irregular_Sheet_No_Week",
    ]

    valid, invalid = parser.parse_all_sheets(sheet_names, file_week_number=1)
    assert len(valid) == 2
    assert len(invalid) == 1
    assert invalid[0].raw_sheet_name == "Irregular_Sheet_No_Week"
    assert invalid[0].is_valid is False
