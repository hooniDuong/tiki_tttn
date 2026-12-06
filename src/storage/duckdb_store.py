"""DuckDB Analytics Store module.

Implements the AnalyticsRepository interface using DuckDB as the high-performance
analytical database. Manages logical tables, schema migrations, read-only concurrency,
and idempotent writes.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

import duckdb
import pandas as pd

from config.settings import settings
from src.storage.repository import AnalyticsRepository
from src.utils.logger import get_logger

logger = get_logger("duckdb_store")

_REQUIRED_TABLES: Set[str] = {
    "crawl_runs",
    "clean_product_snapshots",
    "product_matches",
    "product_period_metrics",
    "category_metrics",
    "brand_metrics",
    "seller_metrics",
    "quality_reports",
    "analytics_results",
}


class DuckDBStore(AnalyticsRepository):
    """DuckDB analytical database storage manager with read-only concurrency support."""

    _initialized_paths: Set[str] = set()

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = Path(db_path) if db_path else settings.duckdb_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        resolved_key = str(self.db_path.resolve())
        if resolved_key not in DuckDBStore._initialized_paths:
            self._init_tables()
            DuckDBStore._initialized_paths.add(resolved_key)

    def get_connection(self, read_only: bool = False) -> duckdb.DuckDBPyConnection:
        """Opens a DuckDB connection.

        Uses read_only=True for analytical queries when the database file exists,
        preventing Windows OS file-lock contention across Streamlit reruns/tabs.
        Falls back cleanly to default mode if an in-process write connection exists.
        """
        if read_only and self.db_path.exists() and self.db_path.stat().st_size > 0:
            try:
                return duckdb.connect(str(self.db_path), read_only=True)
            except duckdb.ConnectionException:
                return duckdb.connect(str(self.db_path))
        return duckdb.connect(str(self.db_path))

    def _has_all_tables_readonly(self) -> bool:
        """Checks whether all required tables already exist without acquiring a write lock."""
        if not self.db_path.exists() or self.db_path.stat().st_size == 0:
            return False
        try:
            conn = duckdb.connect(str(self.db_path), read_only=True)
            try:
                rows = conn.execute(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
                ).fetchall()
                existing = {r[0] for r in rows}
                return _REQUIRED_TABLES.issubset(existing)
            finally:
                conn.close()
        except Exception:
            return False

    def _ensure_schema_migrations(self) -> None:
        """Adds newly introduced columns (e.g. sub_category) to existing DuckDB databases safely."""
        if not self.db_path.exists() or self.db_path.stat().st_size == 0:
            return
        try:
            conn = duckdb.connect(str(self.db_path), read_only=True)
            try:
                cols = {
                    (r[0], r[1])
                    for r in conn.execute(
                        "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'main'"
                    ).fetchall()
                }
            finally:
                conn.close()

            snap_extra = ["sub_category", "cat_level_3", "cat_level_4", "cat_level_5", "category_path"]
            ppm_extra = [
                "sub_category", "cat_level_3", "cat_level_4", "cat_level_5", "category_path",
                "is_sold_approx_curr", "adjusted_sales_delta", "hist_avg_price",
            ]
            missing_snap = [c for c in snap_extra if ("clean_product_snapshots", c) not in cols]
            missing_ppm = [c for c in ppm_extra if ("product_period_metrics", c) not in cols]
            if missing_snap or missing_ppm:
                wconn = self.get_connection(read_only=False)
                try:
                    for c in missing_snap:
                        wconn.execute(f"ALTER TABLE clean_product_snapshots ADD COLUMN IF NOT EXISTS {c} VARCHAR")
                    for c in missing_ppm:
                        dtype = (
                            "BOOLEAN" if c == "is_sold_approx_curr"
                            else ("DOUBLE" if c in ("adjusted_sales_delta", "hist_avg_price") else "VARCHAR")
                        )
                        wconn.execute(f"ALTER TABLE product_period_metrics ADD COLUMN IF NOT EXISTS {c} {dtype}")
                finally:
                    wconn.close()
        except Exception as exc:
            logger.debug("Schema migration check skipped: %s", exc)

    def _init_tables(self) -> None:
        """Initializes tables in DuckDB if they do not exist."""
        if self._has_all_tables_readonly():
            self._ensure_schema_migrations()
            return

        conn = self.get_connection(read_only=False)
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS crawl_runs (
                    crawl_run_id VARCHAR PRIMARY KEY,
                    week_number INTEGER,
                    source_type VARCHAR,
                    source_file_id VARCHAR,
                    source_file_name VARCHAR,
                    status VARCHAR,
                    sheet_count INTEGER,
                    total_records INTEGER,
                    valid_records INTEGER,
                    started_at VARCHAR,
                    completed_at VARCHAR
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS clean_product_snapshots (
                    product_key VARCHAR,
                    seller_key VARCHAR,
                    week_number INTEGER,
                    product_name VARCHAR,
                    product_url VARCHAR,
                    image_url VARCHAR,
                    brand VARCHAR,
                    category VARCHAR,
                    sub_category VARCHAR,
                    cat_level_3 VARCHAR,
                    cat_level_4 VARCHAR,
                    cat_level_5 VARCHAR,
                    category_path VARCHAR,
                    current_price DOUBLE,
                    original_price DOUBLE,
                    discount_percent DOUBLE,
                    sold_count DOUBLE,
                    is_sold_count_approx BOOLEAN,
                    rating_score DOUBLE,
                    review_count DOUBLE,
                    shop_name VARCHAR,
                    shop_rating DOUBLE,
                    shop_review_count DOUBLE,
                    shop_followers DOUBLE,
                    is_official_shop BOOLEAN,
                    shop_age_days DOUBLE,
                    collected_at TIMESTAMP,
                    data_quality_status VARCHAR,
                    crawl_run_id VARCHAR,
                    source_file_name VARCHAR,
                    source_sheet_name VARCHAR,
                    processed_at VARCHAR
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS product_matches (
                    product_key VARCHAR,
                    prev_week INTEGER,
                    curr_week INTEGER,
                    match_type VARCHAR,
                    match_confidence DOUBLE,
                    match_status VARCHAR,
                    matched_at VARCHAR
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS product_period_metrics (
                    product_key VARCHAR,
                    product_name VARCHAR,
                    category VARCHAR,
                    sub_category VARCHAR,
                    cat_level_3 VARCHAR,
                    cat_level_4 VARCHAR,
                    cat_level_5 VARCHAR,
                    category_path VARCHAR,
                    brand VARCHAR,
                    shop_name VARCHAR,
                    seller_key VARCHAR,
                    is_official_shop BOOLEAN,
                    prev_week INTEGER,
                    curr_week INTEGER,
                    observation_interval VARCHAR,
                    collected_at_prev TIMESTAMP,
                    collected_at_curr TIMESTAMP,
                    actual_days DOUBLE,
                    sold_count_prev DOUBLE,
                    sold_count_curr DOUBLE,
                    sales_delta DOUBLE,
                    daily_sales_rate DOUBLE,
                    price_prev DOUBLE,
                    price_curr DOUBLE,
                    original_price_curr DOUBLE,
                    discount_percent_curr DOUBLE,
                    price_change_vnd DOUBLE,
                    price_change_pct DOUBLE,
                    rating_score_curr DOUBLE,
                    review_count_curr DOUBLE,
                    review_delta DOUBLE,
                    image_url VARCHAR,
                    product_url VARCHAR,
                    is_negative_sales_anomaly BOOLEAN,
                    is_price_jump_anomaly BOOLEAN,
                    has_anomaly BOOLEAN,
                    is_sold_approx_curr BOOLEAN,
                    adjusted_sales_delta DOUBLE,
                    hist_avg_price DOUBLE
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS category_metrics (
                    week_number INTEGER,
                    category VARCHAR,
                    total_matched_products INTEGER,
                    valid_sales_products INTEGER,
                    total_sales_delta INTEGER,
                    avg_daily_sales_rate DOUBLE,
                    median_price DOUBLE,
                    avg_rating DOUBLE,
                    anomaly_count INTEGER
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS brand_metrics (
                    week_number INTEGER,
                    brand VARCHAR,
                    product_count INTEGER,
                    total_sales_delta INTEGER,
                    avg_daily_sales_rate DOUBLE
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS seller_metrics (
                    week_number INTEGER,
                    shop_name VARCHAR,
                    is_official_shop BOOLEAN,
                    shop_rating DOUBLE,
                    shop_followers DOUBLE,
                    shop_review_count DOUBLE,
                    shop_age_days DOUBLE,
                    matched_products_count INTEGER,
                    total_sales_delta INTEGER
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS quality_reports (
                    crawl_run_id VARCHAR,
                    week_number INTEGER,
                    source_file VARCHAR,
                    total_records INTEGER,
                    valid_records INTEGER,
                    warning_records INTEGER,
                    invalid_records INTEGER,
                    duplicate_records INTEGER,
                    completeness_rate DOUBLE,
                    missing_rates_json VARCHAR,
                    anomalies_detected INTEGER,
                    generated_at VARCHAR
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS analytics_results (
                    analysis_id VARCHAR PRIMARY KEY,
                    analysis_type VARCHAR,
                    week_number INTEGER,
                    parameters_json VARCHAR,
                    summary_json VARCHAR,
                    created_at VARCHAR
                )
            """)
        finally:
            conn.close()

    def save_crawl_run(self, meta: Dict[str, Any]) -> None:
        conn = self.get_connection(read_only=False)
        try:
            conn.execute("DELETE FROM crawl_runs WHERE crawl_run_id = ?", [meta["crawl_run_id"]])
            conn.execute(
                "INSERT INTO crawl_runs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    meta.get("crawl_run_id"),
                    meta.get("week_number"),
                    meta.get("source_type"),
                    meta.get("source_file_id"),
                    meta.get("source_file_name"),
                    meta.get("status"),
                    meta.get("sheet_count"),
                    meta.get("total_records"),
                    meta.get("valid_records"),
                    meta.get("started_at"),
                    meta.get("completed_at"),
                ],
            )
        finally:
            conn.close()

    def get_crawl_runs(self) -> pd.DataFrame:
        conn = self.get_connection(read_only=True)
        try:
            return conn.execute("SELECT * FROM crawl_runs ORDER BY week_number ASC").df()
        finally:
            conn.close()

    def save_clean_snapshots(self, df: pd.DataFrame, week_number: int) -> None:
        if df.empty:
            return
        conn = self.get_connection(read_only=False)
        try:
            conn.execute("DELETE FROM clean_product_snapshots WHERE week_number = ?", [week_number])
            conn.register("df_temp", df)
            cols = [
                "product_key", "seller_key", "week_number", "product_name", "product_url",
                "image_url", "brand", "category", "sub_category", "cat_level_3", "cat_level_4",
                "cat_level_5", "category_path", "current_price", "original_price",
                "discount_percent", "sold_count", "is_sold_count_approx", "rating_score",
                "review_count", "shop_name", "shop_rating", "shop_review_count",
                "shop_followers", "is_official_shop", "shop_age_days", "collected_at",
                "data_quality_status", "crawl_run_id", "source_file_name", "source_sheet_name",
                "processed_at",
            ]
            available_cols = [c for c in cols if c in df.columns]
            col_list_str = ", ".join(available_cols)
            conn.execute(f"INSERT INTO clean_product_snapshots ({col_list_str}) SELECT {col_list_str} FROM df_temp")
            logger.info("Saved %d clean snapshots for Week %d to DuckDB.", len(df), week_number)
        finally:
            conn.close()

    def get_clean_snapshots(
        self, week_number: Optional[int] = None, category: Optional[str] = None
    ) -> pd.DataFrame:
        conn = self.get_connection(read_only=True)
        try:
            query = "SELECT * FROM clean_product_snapshots WHERE 1=1"
            params: List[Any] = []
            if week_number is not None:
                query += " AND week_number = ?"
                params.append(week_number)
            if category is not None:
                query += " AND category = ?"
                params.append(category)
            query += " ORDER BY week_number ASC, sold_count DESC"
            return conn.execute(query, params).df()
        finally:
            conn.close()

    def save_product_period_metrics(
        self, df: pd.DataFrame, prev_week: int, curr_week: int
    ) -> None:
        if df.empty:
            return
        conn = self.get_connection(read_only=False)
        try:
            conn.execute(
                "DELETE FROM product_period_metrics WHERE prev_week = ? AND curr_week = ?",
                [prev_week, curr_week],
            )
            conn.register("df_metrics_temp", df)
            table_cols = [
                r[0]
                for r in conn.execute(
                    "SELECT column_name FROM information_schema.columns WHERE table_name = 'product_period_metrics' ORDER BY ordinal_position"
                ).fetchall()
            ]
            avail_m_cols = [c for c in table_cols if c in df.columns]
            m_cols_str = ", ".join(avail_m_cols)
            conn.execute(f"INSERT INTO product_period_metrics ({m_cols_str}) SELECT {m_cols_str} FROM df_metrics_temp")
            logger.info("Saved %d product metrics for W%d->W%d to DuckDB.", len(df), prev_week, curr_week)
        finally:
            conn.close()

    def get_product_period_metrics(
        self,
        curr_week: Optional[int] = None,
        category: Optional[str] = None,
        include_anomalies: bool = False,
    ) -> pd.DataFrame:
        conn = self.get_connection(read_only=True)
        try:
            query = "SELECT * FROM product_period_metrics WHERE 1=1"
            params: List[Any] = []
            if curr_week is not None:
                query += " AND curr_week = ?"
                params.append(curr_week)
            if category is not None:
                query += " AND category = ?"
                params.append(category)
            if not include_anomalies:
                query += " AND has_anomaly = FALSE"
            query += " ORDER BY sales_delta DESC"
            return conn.execute(query, params).df()
        finally:
            conn.close()

    def save_category_metrics(self, df: pd.DataFrame, week_number: int) -> None:
        if df.empty:
            return
        conn = self.get_connection(read_only=False)
        try:
            conn.execute("DELETE FROM category_metrics WHERE week_number = ?", [week_number])
            conn.register("df_cat_temp", df)
            conn.execute("INSERT INTO category_metrics SELECT * FROM df_cat_temp")
        finally:
            conn.close()

    def save_brand_metrics(self, df: pd.DataFrame, week_number: int) -> None:
        if df.empty:
            return
        conn = self.get_connection(read_only=False)
        try:
            conn.execute("DELETE FROM brand_metrics WHERE week_number = ?", [week_number])
            conn.register("df_brand_temp", df)
            conn.execute("INSERT INTO brand_metrics SELECT * FROM df_brand_temp")
        finally:
            conn.close()

    def get_brand_metrics(self, week_number: Optional[int] = None) -> pd.DataFrame:
        conn = self.get_connection(read_only=True)
        try:
            query = "SELECT * FROM brand_metrics"
            params: List[Any] = []
            if week_number is not None:
                query += " WHERE week_number = ?"
                params.append(week_number)
            query += " ORDER BY week_number ASC, total_sales_delta DESC"
            return conn.execute(query, params).df()
        finally:
            conn.close()

    def get_category_metrics(self, week_number: Optional[int] = None) -> pd.DataFrame:
        conn = self.get_connection(read_only=True)
        try:
            query = "SELECT * FROM category_metrics"
            params: List[Any] = []
            if week_number is not None:
                query += " WHERE week_number = ?"
                params.append(week_number)
            query += " ORDER BY week_number ASC, total_sales_delta DESC"
            return conn.execute(query, params).df()
        finally:
            conn.close()

    def save_seller_metrics(self, df: pd.DataFrame, week_number: int) -> None:
        if df.empty:
            return
        conn = self.get_connection(read_only=False)
        try:
            conn.execute("DELETE FROM seller_metrics WHERE week_number = ?", [week_number])
            conn.register("df_sel_temp", df)
            conn.execute("INSERT INTO seller_metrics SELECT * FROM df_sel_temp")
        finally:
            conn.close()

    def get_seller_metrics(self, week_number: Optional[int] = None) -> pd.DataFrame:
        conn = self.get_connection(read_only=True)
        try:
            query = "SELECT * FROM seller_metrics"
            params: List[Any] = []
            if week_number is not None:
                query += " WHERE week_number = ?"
                params.append(week_number)
            query += " ORDER BY week_number ASC, total_sales_delta DESC"
            return conn.execute(query, params).df()
        finally:
            conn.close()

    def save_quality_report(self, report_data: Dict[str, Any]) -> None:
        conn = self.get_connection(read_only=False)
        try:
            conn.execute(
                "DELETE FROM quality_reports WHERE crawl_run_id = ?",
                [report_data["crawl_run_id"]],
            )
            missing_json = json.dumps(report_data.get("missing_rates", {}))
            conn.execute(
                "INSERT INTO quality_reports VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    report_data["crawl_run_id"],
                    report_data["week_number"],
                    report_data["source_file"],
                    report_data["total_records"],
                    report_data["valid_records"],
                    report_data["warning_records"],
                    report_data["invalid_records"],
                    report_data["duplicate_records"],
                    report_data["completeness_rate"],
                    missing_json,
                    report_data.get("anomalies_detected", 0),
                    report_data["generated_at"],
                ],
            )
        finally:
            conn.close()

    def get_quality_reports(self) -> pd.DataFrame:
        conn = self.get_connection(read_only=True)
        try:
            return conn.execute("SELECT * FROM quality_reports ORDER BY week_number ASC").df()
        finally:
            conn.close()
