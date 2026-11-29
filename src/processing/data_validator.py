"""Data Validator module.

Validates cleaned data records against schema rules, data ranges,
duplicate records, and generates comprehensive Data Quality reports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from src.utils.logger import get_logger

logger = get_logger("data_validator")


@dataclass
class QualityReport:
    """Summary of data quality evaluation for a crawl run / dataset."""

    crawl_run_id: str
    week_number: int
    source_file: str
    total_records: int
    valid_records: int
    warning_records: int
    invalid_records: int
    duplicate_records: int
    completeness_rate: float
    missing_rates: Dict[str, float] = field(default_factory=dict)
    anomalies_detected: int = 0
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())


class DataValidator:
    """Validates dataframe records and tags data quality statuses."""

    def validate_dataframe(
        self,
        df: pd.DataFrame,
        crawl_run_id: str,
        week_number: int,
        source_file: str = "unknown",
    ) -> Tuple[pd.DataFrame, QualityReport]:
        """Validates all records in the DataFrame and calculates the QualityReport.

        Statuses assigned to `data_quality_status`:
        - VALID: Meets all requirements, essential fields present and valid.
        - WARNING: Has minor issues (e.g., missing optional fields like brand, approx sold count).
        - INVALID: Missing critical fields (product_name, product_url, current_price <= 0).
        """
        validated = df.copy()
        total_records = len(validated)

        if total_records == 0:
            report = QualityReport(
                crawl_run_id=crawl_run_id,
                week_number=week_number,
                source_file=source_file,
                total_records=0,
                valid_records=0,
                warning_records=0,
                invalid_records=0,
                duplicate_records=0,
                completeness_rate=0.0,
            )
            return validated, report

        # Identify duplicates based on product_url or product_name + shop_name
        if "product_url" in validated.columns and validated["product_url"].notna().any():
            duplicate_mask = validated.duplicated(subset=["product_url"], keep="first")
        else:
            duplicate_mask = validated.duplicated(subset=["product_name", "shop_name"], keep="first")

        duplicate_count = int(duplicate_mask.sum())

        # Determine invalid conditions
        invalid_conditions = (
            validated["product_name"].isna()
            | (validated["product_name"] == "")
            | validated["current_price"].isna()
            | (validated["current_price"] <= 0)
            | (validated["product_url"].isna() if "product_url" in validated.columns else True)
        )

        # Determine warning conditions (valid enough to analyze, but has flags)
        orig_price_missing = validated["original_price"].isna() if "original_price" in validated.columns else pd.Series(False, index=validated.index)
        brand_missing = validated["brand"].isna() if "brand" in validated.columns else pd.Series(False, index=validated.index)
        rating_missing = validated["rating_score"].isna() if "rating_score" in validated.columns else pd.Series(False, index=validated.index)
        is_approx = validated["is_sold_count_approx"] if "is_sold_count_approx" in validated.columns else pd.Series(False, index=validated.index)

        warning_conditions = (
            orig_price_missing
            | brand_missing
            | rating_missing
            | is_approx
            | duplicate_mask
        ) & (~invalid_conditions)

        # Assign status
        validated["data_quality_status"] = "VALID"
        validated.loc[warning_conditions, "data_quality_status"] = "WARNING"
        validated.loc[invalid_conditions, "data_quality_status"] = "INVALID"

        valid_count = int((validated["data_quality_status"] == "VALID").sum())
        warning_count = int((validated["data_quality_status"] == "WARNING").sum())
        invalid_count = int((validated["data_quality_status"] == "INVALID").sum())

        # Compute column-level missing rates
        missing_rates = {}
        for col in validated.columns:
            missing_count = validated[col].isna().sum()
            missing_rates[col] = round(float(missing_count / total_records) * 100.0, 2)

        completeness_rate = round(
            float((total_records - invalid_count) / total_records) * 100.0, 2
        )

        report = QualityReport(
            crawl_run_id=crawl_run_id,
            week_number=week_number,
            source_file=source_file,
            total_records=total_records,
            valid_records=valid_count,
            warning_records=warning_count,
            invalid_records=invalid_count,
            duplicate_records=duplicate_count,
            completeness_rate=completeness_rate,
            missing_rates=missing_rates,
        )

        logger.info(
            "Validation finished for Week %d: Total=%d, Valid=%d, Warning=%d, Invalid=%d, Duplicates=%d",
            week_number,
            total_records,
            valid_count,
            warning_count,
            invalid_count,
            duplicate_count,
        )

        return validated, report
