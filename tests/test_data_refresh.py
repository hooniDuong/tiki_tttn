"""Tests for Data Refresh, Idempotency, Edge Cases, and ML thresholds (Tests 15-20)."""

from pathlib import Path
import duckdb
import pandas as pd
from src.ingestion.drive_connector import GoogleDriveConnector
from src.ml.clustering import ProductClusterer
from src.processing.pipeline import DataPipeline
from src.services.analytics_service import AnalyticsService
from src.storage.duckdb_store import DuckDBStore


def test_15_and_16_incremental_and_idempotent_runs(tmp_path: Path):
    """Tests 15 & 16: Adding new periods and running idempotently without duplicating rows."""
    db_file = tmp_path / "test_idempotent.duckdb"
    store = DuckDBStore(db_path=db_file)

    sample_df = pd.DataFrame({
        "product_key": ["p1", "p2"],
        "seller_key": ["s1", "s2"],
        "week_number": [1, 1],
        "product_name": ["SP 1", "SP 2"],
        "product_url": ["https://tiki.vn/p1.html", "https://tiki.vn/p2.html"],
        "current_price": [100000.0, 200000.0],
        "sold_count": [10.0, 20.0],
        "shop_name": ["Shop 1", "Shop 2"],
        "data_quality_status": ["VALID", "VALID"],
    })

    # Run 1: Insert Week 1
    store.save_clean_snapshots(sample_df, week_number=1)
    df_w1 = store.get_clean_snapshots(week_number=1)
    assert len(df_w1) == 2

    # Re-run same Week 1: Must NOT duplicate rows!
    store.save_clean_snapshots(sample_df, week_number=1)
    df_w1_rerun = store.get_clean_snapshots(week_number=1)
    assert len(df_w1_rerun) == 2  # Idempotent!

    # Add Week 2 incrementally
    sample_w2 = sample_df.copy()
    sample_w2["week_number"] = 2
    sample_w2["sold_count"] = [15.0, 25.0]
    store.save_clean_snapshots(sample_w2, week_number=2)

    total_df = store.get_clean_snapshots()
    assert len(total_df) == 4  # 2 for W1 + 2 for W2


def test_17_google_api_graceful_offline_handling():
    """Test 17: Gracefully falls back to offline mode when Google credentials are not configured."""
    connector = GoogleDriveConnector(credentials_path="non_existent_credentials.json")
    auth_success = connector.authenticate()
    assert auth_success is False
    assert connector.is_authenticated is False
    assert connector.auth_status["error"] is not None
    # Listing files without authentication returns empty list, does not crash
    files = connector.list_files_in_folder("dummy_folder_id")
    assert files == []


def test_18_empty_database_kpis(tmp_path: Path):
    """Test 18: Dashboard KPI methods return clean zero/empty structures when DB is empty."""
    db_file = tmp_path / "empty.duckdb"
    store = DuckDBStore(db_path=db_file)
    service = AnalyticsService(store=store)

    kpis = service.market.get_market_overview_kpis()
    assert kpis["total_periods"] == 0
    assert kpis["unique_product_count"] == 0
    assert kpis["total_sales_delta"] == 0


def test_19_single_period_metrics_handling(tmp_path: Path):
    """Test 19: Handles single observation period gracefully (sales delta is 0, no crashes)."""
    db_file = tmp_path / "single_period.duckdb"
    store = DuckDBStore(db_path=db_file)

    sample_df = pd.DataFrame({
        "product_key": ["p1"],
        "seller_key": ["s1"],
        "week_number": [1],
        "product_name": ["SP 1"],
        "product_url": ["https://tiki.vn/p1.html"],
        "current_price": [100000.0],
        "sold_count": [10.0],
        "shop_name": ["Shop 1"],
        "data_quality_status": ["VALID"],
    })
    store.save_clean_snapshots(sample_df, week_number=1)

    service = AnalyticsService(store=store)
    kpis = service.market.get_market_overview_kpis(week_number=1)
    assert kpis["total_periods"] == 1
    assert kpis["unique_product_count"] == 1
    # No second period yet, so total_sales_delta is 0
    assert kpis["total_sales_delta"] == 0


def test_20_ml_sample_size_requirement():
    """Test 20: Machine Learning models enforce minimum sample thresholds."""
    clusterer = ProductClusterer(min_samples=50)

    # DataFrame with only 5 samples (less than 50)
    small_df = pd.DataFrame({
        "current_price": [100, 200, 300, 400, 500],
        "discount_percent": [10, 20, 15, 5, 0],
        "rating_score": [4.5, 4.8, 4.0, 5.0, 4.2],
        "review_count": [10, 50, 5, 20, 100],
        "daily_sales_rate": [1.0, 2.5, 0.5, 4.0, 1.2],
    })

    result = clusterer.fit_optimal_clusters(small_df)
    # Must refuse to fit and return None with warning rather than hallucinating
    assert result is None
