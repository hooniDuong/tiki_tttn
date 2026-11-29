"""Worksheet Parser module.

Parses worksheet names using pattern `^(.+)_Tuan([0-9]+)$`, extracts category names,
validates that the week matches the file week, and handles truncated/irregular sheets.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import yaml

from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger("worksheet_parser")

# Standard pattern: CategoryName_Tuan[WeekNumber]
SHEET_PATTERN = re.compile(r"^(.+)_Tuan([0-9]+)$")


@dataclass
class ParsedWorksheet:
    """Represents a validated or flagged worksheet."""

    raw_sheet_name: str
    category_name: str
    week_number: Optional[int]
    file_week_number: int
    is_valid: bool
    status_message: str


class WorksheetParser:
    """Parses and validates worksheet names inside a weekly file."""

    def __init__(self, categories_config_path: Optional[Path] = None) -> None:
        self.config_path = categories_config_path or (settings.config_dir / "categories.yaml")
        self.known_categories: Dict[str, str] = {}  # alias -> canonical_name
        self._load_category_config()

    def _load_category_config(self) -> None:
        """Loads canonical category mappings and aliases if present."""
        if not self.config_path.exists():
            return

        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}

            for cat in data.get("categories", []):
                canonical = cat.get("name")
                if canonical:
                    self.known_categories[canonical.strip()] = canonical.strip()
                    for alias in cat.get("aliases", []):
                        self.known_categories[alias.strip()] = canonical.strip()
        except Exception as e:
            logger.warning("Could not load categories config: %s", e)

    def parse_sheet_name(self, sheet_name: str, file_week_number: int) -> ParsedWorksheet:
        """Parses a single worksheet name.

        Rules:
        - Pattern: ^(.+)_Tuan([0-9]+)$
        - Category name extracted by stripping trailing `_Tuan[0-9]+`
        - Category name CAN contain underscores
        - Week in sheet name must match file_week_number
        - Tolerant fallback for known truncated sheets (e.g., 31 char Excel limit)
        """
        raw_name = sheet_name.strip()
        match = SHEET_PATTERN.match(raw_name)

        if match:
            # Extracted by stripping trailing _TuanN
            category_candidate = match.group(1).strip()
            week_in_sheet = int(match.group(2))

            if week_in_sheet != file_week_number:
                msg = (
                    f"Week mismatch: sheet indicates week {week_in_sheet}, "
                    f"but file is week {file_week_number}."
                )
                logger.warning("Worksheet '%s': %s", raw_name, msg)
                return ParsedWorksheet(
                    raw_sheet_name=raw_name,
                    category_name=category_candidate,
                    week_number=week_in_sheet,
                    file_week_number=file_week_number,
                    is_valid=False,
                    status_message=msg,
                )

            # Check if alias resolves to canonical name
            canonical_category = self.known_categories.get(category_candidate, category_candidate)
            return ParsedWorksheet(
                raw_sheet_name=raw_name,
                category_name=canonical_category,
                week_number=week_in_sheet,
                file_week_number=file_week_number,
                is_valid=True,
                status_message="Valid",
            )

        # Handle irregular or truncated sheet names (e.g., 31-char limit)
        # Check if known alias matches raw_name or raw_name without trailing underscore/suffix
        cleaned_raw = raw_name.rstrip("_").strip()
        for alias, canonical in self.known_categories.items():
            if cleaned_raw == alias or cleaned_raw.startswith(alias[:25]):
                logger.info(
                    "Worksheet '%s' recognized via alias as canonical category '%s'.",
                    raw_name,
                    canonical,
                )
                return ParsedWorksheet(
                    raw_sheet_name=raw_name,
                    category_name=canonical,
                    week_number=file_week_number,
                    file_week_number=file_week_number,
                    is_valid=True,
                    status_message="Accepted via alias/truncation resolution",
                )

        # Unrecognized pattern
        msg = f"Worksheet name does not match expected pattern `^(.+)_Tuan([0-9]+)$`."
        logger.warning("Worksheet '%s': %s", raw_name, msg)
        return ParsedWorksheet(
            raw_sheet_name=raw_name,
            category_name=raw_name,
            week_number=None,
            file_week_number=file_week_number,
            is_valid=False,
            status_message=msg,
        )

    def parse_all_sheets(
        self, sheet_names: List[str], file_week_number: int
    ) -> Tuple[List[ParsedWorksheet], List[ParsedWorksheet]]:
        """Parses all sheets in a file.

        Returns (valid_sheets, invalid_sheets).
        """
        valid_sheets: List[ParsedWorksheet] = []
        invalid_sheets: List[ParsedWorksheet] = []

        for name in sheet_names:
            parsed = self.parse_sheet_name(name, file_week_number)
            if parsed.is_valid:
                valid_sheets.append(parsed)
            else:
                invalid_sheets.append(parsed)

        return valid_sheets, invalid_sheets
