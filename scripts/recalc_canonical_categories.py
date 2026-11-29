import sys
from pathlib import Path
import pandas as pd

from src.ingestion.worksheet_parser import WorksheetParser
from src.storage.duckdb_store import DuckDBStore
from src.processing.metrics_calculator import MetricsCalculator
from src.utils.logger import get_logger

logger = get_logger("recalc_categories")

def main():
    parser = WorksheetParser()
    db = DuckDBStore()
    metrics_calc = MetricsCalculator()
    conn = db.get_connection()
    
    print("Step 1: Mapping sheet names to canonical categories...")
    df_sheets = conn.execute("SELECT DISTINCT source_sheet_name, week_number FROM clean_product_snapshots").df()
    
    for _, row in df_sheets.iterrows():
        sheet = row["source_sheet_name"]
        week = int(row["week_number"])
        parsed = parser.parse_sheet_name(sheet, file_week_number=week)
        if parsed and parsed.category_name:
            canonical_cat = parsed.category_name
            conn.execute(
                "UPDATE clean_product_snapshots SET category = ? WHERE source_sheet_name = ? AND week_number = ?",
                [canonical_cat, sheet, week]
            )
            
    print("Step 1 complete. Clean snapshots category updated.")
    
    # Check distinct categories in clean_product_snapshots
    cats = conn.execute("SELECT DISTINCT category FROM clean_product_snapshots ORDER BY category").df()["category"].tolist()
    print(f"Distinct categories in clean_product_snapshots ({len(cats)}):")
    for c in cats:
        print(f"  - {c}")
        
    print("\nStep 2: Updating category in product_period_metrics...")
    conn.execute("""
        UPDATE product_period_metrics ppm
        SET category = s.category
        FROM clean_product_snapshots s
        WHERE ppm.product_key = s.product_key AND ppm.curr_week = s.week_number
    """)
    print("Step 2 complete. Product period metrics category updated.")
    
    print("\nStep 3: Recomputing category_metrics for all periods (W2, W3, W4, W5)...")
    conn.execute("DELETE FROM category_metrics")
    
    for week in [2, 3, 4, 5]:
        prev_w = week - 1
        df_period = conn.execute(
            "SELECT * FROM product_period_metrics WHERE prev_week = ? AND curr_week = ?",
            [prev_w, week]
        ).df()
        
        if not df_period.empty:
            cat_metrics = metrics_calc.aggregate_category_metrics(df_period, week_number=week)
            db.save_category_metrics(cat_metrics, week_number=week)
            print(f"  Saved {len(cat_metrics)} category metrics for Week {week}.")
            
    total_cat_rows = conn.execute("SELECT COUNT(*) FROM category_metrics").fetchone()[0]
    print(f"\nFinished! Total rows in category_metrics: {total_cat_rows}")
    conn.close()

if __name__ == "__main__":
    main()
