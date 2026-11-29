"""Quality Service module.

Aggregates data quality metrics, missingness statistics,
and system health for the Data Quality & Monitoring module.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import pandas as pd

from src.storage.duckdb_store import DuckDBStore
from src.utils.logger import get_logger

logger = get_logger("quality_service")


class QualityService:
    """Provides monitoring and quality telemetry."""

    def __init__(self, store: Optional[DuckDBStore] = None) -> None:
        self.store = store or DuckDBStore()

    def get_quality_summary_table(self) -> pd.DataFrame:
        """Retrieves deduplicated history of quality audits across all observation weeks."""
        df = self.store.get_quality_reports()
        if df.empty:
            return df
        return df.sort_values(by="generated_at").groupby("week_number", as_index=False).last().sort_values("week_number")

    def get_missing_values_matrix(self) -> pd.DataFrame:
        """Constructs a clean matrix of column missing rates by week."""
        df_reports = self.store.get_quality_reports()
        if df_reports.empty:
            return pd.DataFrame()

        latest_reports = df_reports.sort_values(by="generated_at").groupby("week_number", as_index=False).last()

        display_fields = [
            "product_name", "product_url", "brand", "category",
            "current_price", "original_price", "discount_percent",
            "sold_count", "rating_score", "review_count",
            "shop_name", "shop_rating", "shop_followers", "is_official_shop"
        ]

        rows = []
        for _, row in latest_reports.iterrows():
            week = row["week_number"]
            missing_json = row.get("missing_rates_json")
            if missing_json:
                try:
                    rates = json.loads(missing_json)
                    filtered_rates = {k: rates.get(k, 0.0) for k in display_fields if k in rates}
                    filtered_rates["Tuần"] = f"Tuần {week}"
                    rows.append(filtered_rates)
                except Exception:
                    pass

        if not rows:
            return pd.DataFrame()

        matrix_df = pd.DataFrame(rows).set_index("Tuần")
        return matrix_df

    def get_system_audit_stats(self) -> Dict[str, Any]:
        """Calculates system-level audit totals."""
        conn = self.store.get_connection(read_only=True)
        try:
            total_snaps = conn.execute("SELECT COUNT(*) FROM clean_product_snapshots").fetchone()[0]
            valid_snaps = conn.execute("SELECT COUNT(*) FROM clean_product_snapshots WHERE data_quality_status = 'VALID'").fetchone()[0]
            warning_snaps = conn.execute("SELECT COUNT(*) FROM clean_product_snapshots WHERE data_quality_status = 'WARNING'").fetchone()[0]
            invalid_snaps = conn.execute("SELECT COUNT(*) FROM clean_product_snapshots WHERE data_quality_status = 'INVALID'").fetchone()[0]
            total_runs = conn.execute("SELECT COUNT(DISTINCT week_number) FROM crawl_runs").fetchone()[0]
            anomaly_rows = conn.execute("SELECT COUNT(*) FROM product_period_metrics WHERE has_anomaly = TRUE").fetchone()[0]
            matched_rows = conn.execute("SELECT COUNT(*) FROM product_period_metrics").fetchone()[0]

            completeness = round(float(valid_snaps / total_snaps * 100.0), 2) if total_snaps > 0 else 0.0

            return {
                "total_records_ingested": int(total_snaps),
                "valid_records": int(valid_snaps),
                "warning_records": int(warning_snaps),
                "invalid_records": int(invalid_snaps),
                "total_crawl_runs": int(total_runs),
                "anomaly_records": int(anomaly_rows),
                "matched_pairs_total": int(matched_rows),
                "global_completeness_pct": completeness,
            }
        finally:
            conn.close()
