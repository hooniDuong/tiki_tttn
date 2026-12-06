"""Data Pipeline orchestrator module.

Coordinates ingestion, parsing, schema mapping, cleaning, validation,
product matching, metrics calculation, and analytical storage.
Supports incremental updates and idempotent re-runs.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from config.settings import settings
from src.ingestion.file_discovery import DiscoveredFile, FileDiscovery
from src.ingestion.offline_loader import OfflineLoader
from src.ingestion.schema_mapper import SchemaMapper
from src.ingestion.sheets_connector import GoogleSheetsConnector
from src.ingestion.worksheet_parser import WorksheetParser
from src.processing.data_cleaner import DataCleaner
from src.processing.data_validator import DataValidator
from src.processing.metrics_calculator import MetricsCalculator
from src.processing.product_matcher import ProductMatcher
from src.storage.duckdb_store import DuckDBStore
from src.storage.parquet_store import ParquetStore
from src.utils.logger import get_logger

logger = get_logger("data_pipeline")


class DataPipeline:
    """End-to-end data pipeline for weekly Tiki observation data."""

    def __init__(
        self,
        db_store: Optional[DuckDBStore] = None,
        parquet_store: Optional[ParquetStore] = None,
    ) -> None:
        self.db = db_store or DuckDBStore()
        self.parquet = parquet_store or ParquetStore()

        self.file_discovery = FileDiscovery()
        self.worksheet_parser = WorksheetParser()
        self.schema_mapper = SchemaMapper()
        self.cleaner = DataCleaner()
        self.validator = DataValidator()
        self.matcher = ProductMatcher()
        self.metrics_calc = MetricsCalculator()
        self.sheets_conn = GoogleSheetsConnector()

    def run_full_pipeline(
        self, force_reprocess: bool = False
    ) -> Dict[str, Any]:
        """Runs the pipeline across all discovered observation weeks."""
        start_time = datetime.now()
        logger.info("Starting Data Pipeline execution...")

        # Step 1: Discover all weekly files
        discovered_files = self.file_discovery.discover_files()
        if not discovered_files:
            msg = "No Tiki weekly files discovered (checked Google Drive and local directories)."
            logger.warning(msg)
            return {"status": "empty", "message": msg, "processed_weeks": []}

        # Filter out duplicates
        valid_files = [f for f in discovered_files if not f.is_duplicate]
        logger.info("Found %d valid weekly file(s) to process: %s", len(valid_files), [f.file_name for f in valid_files])

        # Step 2: Ingest, clean, validate snapshots per week
        processed_weeks: List[int] = []
        snapshots_by_week: Dict[int, pd.DataFrame] = {}

        for disc_file in valid_files:
            week_num = disc_file.week_number
            df_snapshot = self.process_single_week(disc_file, force_reprocess=force_reprocess)
            if df_snapshot is not None and not df_snapshot.empty:
                snapshots_by_week[week_num] = df_snapshot
                processed_weeks.append(week_num)

        # Step 3: Multi-period matching & Metrics calculation
        sorted_weeks = sorted(snapshots_by_week.keys())
        logger.info("Proceeding to multi-period matching for weeks: %s", sorted_weeks)

        for i in range(len(sorted_weeks) - 1):
            prev_w = sorted_weeks[i]
            curr_w = sorted_weeks[i + 1]

            prev_df = snapshots_by_week[prev_w]
            curr_df = snapshots_by_week[curr_w]

            self.compute_and_save_period_metrics(prev_df, curr_df, prev_w, curr_w)

        elapsed = (datetime.now() - start_time).total_seconds()
        logger.info("Pipeline execution completed in %.2f seconds.", elapsed)

        return {
            "status": "success",
            "processed_weeks": processed_weeks,
            "elapsed_seconds": round(elapsed, 2),
            "files_discovered": len(discovered_files),
        }

    def process_single_week(
        self, file_meta: DiscoveredFile, force_reprocess: bool = False
    ) -> Optional[pd.DataFrame]:
        """Processes an individual weekly file into clean product snapshots."""
        week_num = file_meta.week_number
        logger.info("Processing Week %d from %s (%s)...", week_num, file_meta.file_name, file_meta.source_type)

        crawl_run_id = f"run_w{week_num}_{uuid.uuid4().hex[:8]}"
        started_at = datetime.now().isoformat()

        # Step A: Fetch worksheet names
        sheet_names: List[str] = []
        if file_meta.source_type == "google_drive":
            sheet_names = self.sheets_conn.get_sheet_names(file_meta.file_id)
        elif file_meta.source_type == "local_excel" and file_meta.file_path:
            sheet_names = OfflineLoader.get_sheet_names(Path(file_meta.file_path))

        if not sheet_names:
            logger.warning("No worksheets found in %s", file_meta.file_name)
            return None

        # Step B: Parse and validate sheet names
        valid_sheets, invalid_sheets = self.worksheet_parser.parse_all_sheets(
            sheet_names, file_week_number=week_num
        )
        logger.info(
            "Week %d: %d valid category sheets, %d skipped/irregular sheets",
            week_num,
            len(valid_sheets),
            len(invalid_sheets),
        )

        all_category_dfs: List[pd.DataFrame] = []

        # Step C: Read data from each sheet (batch read if local Excel)
        local_sheets_data: Dict[str, pd.DataFrame] = {}
        if file_meta.source_type == "local_excel" and file_meta.file_path:
            local_sheets_data = OfflineLoader.read_sheets(
                Path(file_meta.file_path), [s.raw_sheet_name for s in valid_sheets]
            )

        for sheet in valid_sheets:
            df_raw = None
            if file_meta.source_type == "google_drive":
                df_raw = self.sheets_conn.read_worksheet_as_df(file_meta.file_id, sheet.raw_sheet_name)
            elif file_meta.source_type == "local_excel":
                df_raw = local_sheets_data.get(sheet.raw_sheet_name)

            if df_raw is not None and not df_raw.empty:
                # Schema mapping first (preserves raw breadcrumb column in mapped_df['category'])
                meta_audit = {
                    "source_file_id": file_meta.file_id,
                    "source_file_name": file_meta.file_name,
                    "source_sheet_name": sheet.raw_sheet_name,
                    "week_number": week_num,
                    "crawl_run_id": crawl_run_id,
                }
                mapped_df, _ = self.schema_mapper.apply_mapping(df_raw, meta_audit=meta_audit)
                # Attach canonical worksheet category so DataCleaner maps main category to 26 canonicals
                # while still extracting Level-2 sub_category from raw '>' breadcrumbs!
                mapped_df["_sheet_category"] = sheet.category_name
                all_category_dfs.append(mapped_df)

        if not all_category_dfs:
            logger.warning("No records extracted for Week %d.", week_num)
            return None

        # Step D: Concatenate all sheets for this week
        combined_df = pd.concat(all_category_dfs, ignore_index=True)

        # Step E: Clean Data
        cleaned_df = self.cleaner.clean_dataframe(combined_df)

        # Step F: Validate Data & Generate Quality Report
        validated_df, quality_report = self.validator.validate_dataframe(
            cleaned_df,
            crawl_run_id=crawl_run_id,
            week_number=week_num,
            source_file=file_meta.file_name,
        )

        # Step G: Assign stable product_key & seller_key
        final_df = self.matcher.assign_keys_to_snapshot(validated_df)

        # Step H: Save to DuckDB & Parquet
        self.db.save_clean_snapshots(final_df, week_number=week_num)
        self.parquet.save_snapshot(final_df, week_number=week_num)

        # Save quality report
        self.db.save_quality_report(
            {
                "crawl_run_id": quality_report.crawl_run_id,
                "week_number": quality_report.week_number,
                "source_file": quality_report.source_file,
                "total_records": quality_report.total_records,
                "valid_records": quality_report.valid_records,
                "warning_records": quality_report.warning_records,
                "invalid_records": quality_report.invalid_records,
                "duplicate_records": quality_report.duplicate_records,
                "completeness_rate": quality_report.completeness_rate,
                "missing_rates": quality_report.missing_rates,
                "anomalies_detected": quality_report.anomalies_detected,
                "generated_at": quality_report.generated_at,
            }
        )

        # Save crawl run metadata
        self.db.save_crawl_run(
            {
                "crawl_run_id": crawl_run_id,
                "week_number": week_num,
                "source_type": file_meta.source_type,
                "source_file_id": file_meta.file_id,
                "source_file_name": file_meta.file_name,
                "status": "COMPLETED",
                "sheet_count": len(valid_sheets),
                "total_records": quality_report.total_records,
                "valid_records": quality_report.valid_records,
                "started_at": started_at,
                "completed_at": datetime.now().isoformat(),
            }
        )

        return final_df

    def compute_and_save_period_metrics(
        self,
        prev_df: pd.DataFrame,
        curr_df: pd.DataFrame,
        prev_week: int,
        curr_week: int,
    ) -> None:
        """Matches products between consecutive weeks and stores all metrics."""
        matched_pairs, match_stats = self.matcher.match_consecutive_periods(
            prev_df=prev_df,
            curr_df=curr_df,
            prev_week=prev_week,
            curr_week=curr_week,
        )

        if matched_pairs.empty:
            logger.warning("No matched products found between W%d and W%d", prev_week, curr_week)
            return

        # 1. Product Period Metrics (Sales Delta, Daily Sales Rate, etc.)
        product_metrics = self.metrics_calc.compute_product_period_metrics(
            matched_pairs, prev_week=prev_week, curr_week=curr_week
        )
        self.db.save_product_period_metrics(product_metrics, prev_week=prev_week, curr_week=curr_week)

        # 2. Category Metrics
        cat_metrics = self.metrics_calc.aggregate_category_metrics(product_metrics, week_number=curr_week)
        self.db.save_category_metrics(cat_metrics, week_number=curr_week)

        # 3. Brand Metrics
        brand_metrics = self.metrics_calc.aggregate_brand_metrics(product_metrics, week_number=curr_week)
        self.db.save_brand_metrics(brand_metrics, week_number=curr_week)

        # 4. Seller Metrics (deduplicated)
        seller_metrics = self.metrics_calc.aggregate_seller_metrics(curr_df, product_metrics, week_number=curr_week)
        self.db.save_seller_metrics(seller_metrics, week_number=curr_week)
