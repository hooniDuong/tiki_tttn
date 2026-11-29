"""Schema Mapper module.

Maps raw column headers from Google Sheets / Excel files to the 18 canonical
semantic fields plus technical audit fields. Handles aliases, Vietnamese/English
variations, and alerts on missing required fields.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import pandas as pd
import yaml

from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger("schema_mapper")

# 18 Standard Canonical Fields
CANONICAL_FIELDS = [
    "product_name",
    "product_url",
    "image_url",
    "brand",
    "category",
    "current_price",
    "original_price",
    "discount_percent",
    "sold_count",
    "rating_score",
    "review_count",
    "shop_name",
    "shop_rating",
    "shop_review_count",
    "shop_followers",
    "is_official_shop",
    "shop_age_days",
    "collected_at",
]

REQUIRED_FIELDS = [
    "product_name",
    "product_url",
    "current_price",
    "sold_count",
    "shop_name",
    "collected_at",
]

# Technical audit fields added during ingestion
TECHNICAL_FIELDS = [
    "source_file_id",
    "source_file_name",
    "source_sheet_name",
    "week_number",
    "crawl_run_id",
    "product_key",
    "seller_key",
    "data_quality_status",
    "processed_at",
]


def _normalize_header(text: str) -> str:
    """Normalizes header text by stripping, lowercase, and NFC Unicode."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFC", str(text).strip())
    return " ".join(normalized.split()).lower()


@dataclass
class MappingReport:
    """Detailed summary of the schema mapping execution."""

    mapped_columns: Dict[str, str] = field(default_factory=dict)  # raw_col -> canonical
    missing_required: List[str] = field(default_factory=list)
    missing_optional: List[str] = field(default_factory=list)
    unmapped_columns: List[str] = field(default_factory=list)
    is_valid: bool = True
    warnings: List[str] = field(default_factory=list)


class SchemaMapper:
    """Maps arbitrary incoming column headers to the canonical 18-field schema."""

    def __init__(self, config_path: Optional[Path] = None) -> None:
        self.config_path = config_path or (settings.config_dir / "column_mapping.yaml")
        self.alias_lookup: Dict[str, str] = {}  # normalized_alias -> canonical_field
        self.required_fields: Set[str] = set(REQUIRED_FIELDS)
        self._load_config()

    def _load_config(self) -> None:
        """Loads column aliases from YAML configuration."""
        if not self.config_path.exists():
            logger.warning("Mapping config not found at %s. Using built-in defaults.", self.config_path)
            return

        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}

            mappings = data.get("mappings", {})
            for canonical, meta in mappings.items():
                if meta.get("required", False):
                    self.required_fields.add(canonical)
                aliases = meta.get("aliases", [])
                for alias in aliases:
                    norm_alias = _normalize_header(alias)
                    self.alias_lookup[norm_alias] = canonical
                    # Also map bare canonical name
                    self.alias_lookup[_normalize_header(canonical)] = canonical
        except Exception as e:
            logger.error("Failed to load schema mapping YAML: %s", e)

    def analyze_columns(self, raw_columns: List[str]) -> MappingReport:
        """Analyzes a list of raw column headers and generates a MappingReport."""
        report = MappingReport()
        mapped_canonicals: Set[str] = set()

        for col in raw_columns:
            if col is None:
                continue
            clean_col = str(col).strip()
            if not clean_col or clean_col.lower() in ("unnamed", "none"):
                continue

            norm_col = _normalize_header(clean_col)
            canonical = self.alias_lookup.get(norm_col)

            if canonical:
                report.mapped_columns[clean_col] = canonical
                mapped_canonicals.add(canonical)
            else:
                report.unmapped_columns.append(clean_col)

        # Check required fields
        for req in self.required_fields:
            if req not in mapped_canonicals:
                report.missing_required.append(req)

        # Check optional canonical fields
        for can in CANONICAL_FIELDS:
            if can not in mapped_canonicals and can not in self.required_fields:
                report.missing_optional.append(can)

        if report.missing_required:
            report.is_valid = False
            report.warnings.append(
                f"Missing {len(report.missing_required)} required column(s): {', '.join(report.missing_required)}"
            )

        if report.unmapped_columns:
            report.warnings.append(
                f"Detected {len(report.unmapped_columns)} unmapped column(s): {', '.join(report.unmapped_columns[:5])}"
            )

        return report

    def apply_mapping(
        self,
        df: pd.DataFrame,
        meta_audit: Optional[Dict[str, Any]] = None,
    ) -> Tuple[pd.DataFrame, MappingReport]:
        """Maps DataFrame columns to canonical names and attaches technical audit fields.

        Returns (standardized_df, mapping_report).
        """
        raw_cols = [str(c) for c in df.columns if c is not None]
        report = self.analyze_columns(raw_cols)

        # Rename columns that were successfully mapped
        rename_dict = {
            raw_c: can_c
            for raw_c, can_c in report.mapped_columns.items()
            if raw_c in df.columns
        }
        mapped_df = df.rename(columns=rename_dict).copy()

        # Deduplicate column names if multiple raw columns mapped to the same canonical name
        mapped_df = mapped_df.loc[:, ~mapped_df.columns.duplicated(keep="first")]

        # Ensure all 18 canonical columns exist (fill missing with None)
        for can in CANONICAL_FIELDS:
            if can not in mapped_df.columns:
                mapped_df[can] = None

        # Add technical audit fields
        meta = meta_audit or {}
        mapped_df["source_file_id"] = meta.get("source_file_id", "unknown")
        mapped_df["source_file_name"] = meta.get("source_file_name", "unknown")
        mapped_df["source_sheet_name"] = meta.get("source_sheet_name", "unknown")
        mapped_df["week_number"] = meta.get("week_number", 0)
        mapped_df["crawl_run_id"] = meta.get("crawl_run_id", "unknown")
        mapped_df["product_key"] = None  # To be populated by ProductMatcher
        mapped_df["seller_key"] = None   # To be populated by ProductMatcher
        mapped_df["data_quality_status"] = "RAW"
        mapped_df["processed_at"] = pd.Timestamp.now().isoformat()

        # Select canonical + technical fields in standardized order
        cols_order = CANONICAL_FIELDS + TECHNICAL_FIELDS
        final_df = mapped_df[cols_order].copy()

        return final_df, report
