"""Tests for File Discovery module (Tests 1, 2, 5)."""

from pathlib import Path
from src.ingestion.file_discovery import (
    DRIVE_FILE_PATTERN,
    LOCAL_FILE_PATTERN,
    DiscoveredFile,
    FileDiscovery,
)


def test_1_valid_file_name_pattern():
    """Test 1: Identifies Data_Tiki_Tuan1, Data_Tiki_Tuan2, and Data_Tiki_TuanN."""
    assert DRIVE_FILE_PATTERN.match("Data_Tiki_Tuan1") is not None
    assert DRIVE_FILE_PATTERN.match("Data_Tiki_Tuan2") is not None
    assert DRIVE_FILE_PATTERN.match("Data_Tiki_Tuan26") is not None
    assert DRIVE_FILE_PATTERN.match("Data_Tiki_Tuan100") is not None

    match = DRIVE_FILE_PATTERN.match("Data_Tiki_Tuan5")
    assert int(match.group(1)) == 5

    assert LOCAL_FILE_PATTERN.match("Data_Tiki_Tuan1.xlsx") is not None
    assert LOCAL_FILE_PATTERN.match("Data_Tiki_Tuan2.csv") is not None


def test_2_invalid_file_names_rejected():
    """Test 2: Does not falsely accept invalid file names."""
    invalid_files = [
        "Data_Tiki_Thang1",
        "Data_Tiki_Tuan",
        "Tiki_Data_Tuan1",
        "Data_Tiki_Tuan_1",
        "Data_Tiki_Tuan1_backup",
        "random_document.docx",
        "Data_Tiki_TuanX",
    ]
    for fname in invalid_files:
        assert DRIVE_FILE_PATTERN.match(fname) is None
        assert LOCAL_FILE_PATTERN.match(f"{fname}.xlsx") is None


def test_5_duplicate_file_detection():
    """Test 5: Detects duplicate files with the same week number."""
    discovery = FileDiscovery()
    mock_files = [
        DiscoveredFile(
            week_number=1,
            file_id="drive_id_1",
            file_name="Data_Tiki_Tuan1",
            source_type="google_drive",
        ),
        DiscoveredFile(
            week_number=1,
            file_id="drive_id_2",
            file_name="Data_Tiki_Tuan1",
            source_type="google_drive",
        ),
        DiscoveredFile(
            week_number=2,
            file_id="drive_id_3",
            file_name="Data_Tiki_Tuan2",
            source_type="google_drive",
        ),
    ]

    resolved = discovery._validate_and_resolve_duplicates(mock_files)
    assert len(resolved) == 2  # Only 1 file per week in primary list
    # One file for week 1 marked duplicate
    duplicates = [f for f in mock_files if f.is_duplicate]
    assert len(duplicates) == 1
