"""Extracts full multi-level category tree (Level 1 -> Level 5 -> Product) and enterprise metrics into DuckDB & Parquet."""

import sys
from pathlib import Path
from typing import Dict, Tuple

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import settings
from src.ingestion.file_discovery import FileDiscovery
from src.ingestion.worksheet_parser import WorksheetParser
from src.processing.data_cleaner import clean_text, extract_full_category_hierarchy, resolve_canonical_category
from src.processing.metrics_calculator import MetricsCalculator
from src.storage.duckdb_store import DuckDBStore
from src.storage.parquet_store import ParquetStore


def main() -> None:
    parser = WorksheetParser()
    discovery = FileDiscovery()
    db = DuckDBStore()
    parquet = ParquetStore()
    metrics_calc = MetricsCalculator()

    # 1. Scan raw Excel workbooks to extract full 'Danh mục' breadcrumbs per URL
    url_tree: Dict[str, Tuple] = {}
    files = [f for f in discovery.discover_files(use_drive_if_available=False) if not f.is_duplicate and f.file_path]
    print(f"Scanning {len(files)} Excel workbooks to extract full multi-level category trees...")

    for fmeta in files:
        wb = openpyxl.load_workbook(fmeta.file_path, read_only=True, data_only=True)
        try:
            valid_sheets, _ = parser.parse_all_sheets(wb.sheetnames, file_week_number=fmeta.week_number)
            for s in valid_sheets:
                ws = wb[s.raw_sheet_name]
                rows_iter = ws.iter_rows(values_only=True)
                header = next(rows_iter, None)
                if not header:
                    continue
                hdr_norm = [str(h or "").strip().lower() for h in header]
                idx_name = next((i for i, h in enumerate(hdr_norm) if h in ("tên sản phẩm", "product_name", "name")), 0)
                idx_url = next((i for i, h in enumerate(hdr_norm) if h in ("link", "product_url", "url")), 4)
                idx_cat = next((i for i, h in enumerate(hdr_norm) if h in ("danh mục", "ngành hàng", "category")), -1)
                if idx_cat < 0:
                    continue

                for r in rows_iter:
                    if len(r) <= max(idx_url, idx_cat):
                        continue
                    raw_url = clean_text(r[idx_url])
                    raw_cat = r[idx_cat]
                    if not raw_url or not raw_cat:
                        continue
                    if raw_url in url_tree and url_tree[raw_url][1] is not None:
                        continue
                    pname = r[idx_name] if len(r) > idx_name else None
                    m_cat, l2, l3, l4, l5, c_path = extract_full_category_hierarchy(
                        raw_cat, product_name=pname, fallback_main_cat=s.category_name
                    )
                    url_tree[raw_url] = (m_cat, l2, l3, l4, l5, c_path)
        finally:
            wb.close()
        print(f"  Processed {fmeta.file_name} -> cumulative unique URLs mapped: {len(url_tree)}")

    df_map = pd.DataFrame(
        [
            {
                "product_url": u,
                "m_cat": v[0],
                "l2": v[1],
                "l3": v[2],
                "l4": v[3],
                "l5": v[4],
                "c_path": v[5],
            }
            for u, v in url_tree.items()
        ]
    )

    conn = db.get_connection(read_only=False)
    try:
        for col in ["sub_category", "cat_level_3", "cat_level_4", "cat_level_5", "category_path"]:
            conn.execute(f"ALTER TABLE clean_product_snapshots ADD COLUMN IF NOT EXISTS {col} VARCHAR")
            conn.execute(f"ALTER TABLE product_period_metrics ADD COLUMN IF NOT EXISTS {col} VARCHAR")
        conn.execute("ALTER TABLE product_period_metrics ADD COLUMN IF NOT EXISTS is_sold_approx_curr BOOLEAN")
        conn.execute("ALTER TABLE product_period_metrics ADD COLUMN IF NOT EXISTS adjusted_sales_delta DOUBLE")
        conn.execute("ALTER TABLE product_period_metrics ADD COLUMN IF NOT EXISTS hist_avg_price DOUBLE")

        if not df_map.empty:
            conn.register("df_url_tree", df_map)
            conn.execute(
                """
                UPDATE clean_product_snapshots s
                SET category = COALESCE(t.m_cat, s.category),
                    sub_category = t.l2,
                    cat_level_3 = t.l3,
                    cat_level_4 = t.l4,
                    cat_level_5 = t.l5,
                    category_path = COALESCE(t.c_path, s.category)
                FROM df_url_tree t
                WHERE s.product_url = t.product_url
                """
            )

        # Ensure any remaining null category_path defaults to canonical category
        conn.execute("UPDATE clean_product_snapshots SET category_path = category WHERE category_path IS NULL")

        # Propagate hierarchy + approx flag + historical avg price into product_period_metrics
        print("Propagating multi-level hierarchy & enterprise adjustments into product_period_metrics...")
        conn.execute(
            """
            UPDATE product_period_metrics ppm
            SET category = s.category,
                sub_category = s.sub_category,
                cat_level_3 = s.cat_level_3,
                cat_level_4 = s.cat_level_4,
                cat_level_5 = s.cat_level_5,
                category_path = s.category_path,
                is_sold_approx_curr = COALESCE(s.is_sold_count_approx, FALSE)
            FROM clean_product_snapshots s
            WHERE ppm.product_key = s.product_key AND ppm.curr_week = s.week_number
            """
        )

        # Compute historical average price from strictly earlier weeks for Fake Discount Detection (#4)
        conn.execute(
            """
            WITH hist AS (
                SELECT
                    ppm.product_key,
                    ppm.curr_week,
                    AVG(s.current_price) as avg_prev_price
                FROM product_period_metrics ppm
                JOIN clean_product_snapshots s
                  ON ppm.product_key = s.product_key
                 AND s.week_number < ppm.curr_week
                 AND s.current_price > 0
                GROUP BY ppm.product_key, ppm.curr_week
            )
            UPDATE product_period_metrics ppm
            SET hist_avg_price = h.avg_prev_price
            FROM hist h
            WHERE ppm.product_key = h.product_key AND ppm.curr_week = h.curr_week
            """
        )

        # Compute empirical category sales-per-review ratio & adjusted_sales_delta (#1)
        conn.execute(
            """
            WITH cat_ratios AS (
                SELECT
                    category,
                    COALESCE(
                        MEDIAN(CASE WHEN sales_delta > 0 AND review_delta > 0 AND NOT COALESCE(is_sold_approx_curr, FALSE)
                                    THEN sales_delta * 1.0 / review_delta ELSE NULL END),
                        12.0
                    ) as spr_ratio
                FROM product_period_metrics
                GROUP BY category
            )
            UPDATE product_period_metrics ppm
            SET adjusted_sales_delta = CASE
                WHEN COALESCE(ppm.is_sold_approx_curr, FALSE)
                     AND ppm.sales_delta = 0
                     AND COALESCE(ppm.review_delta, 0) > 0
                THEN ROUND(ppm.review_delta * LEAST(GREATEST(cr.spr_ratio, 5.0), 25.0))
                ELSE ppm.sales_delta
            END
            FROM cat_ratios cr
            WHERE ppm.category = cr.category
            """
        )

        stats = conn.execute(
            """
            SELECT
                COUNT(DISTINCT category) as l1,
                COUNT(DISTINCT sub_category) as l2,
                COUNT(DISTINCT cat_level_3) as l3,
                COUNT(DISTINCT cat_level_4) as l4,
                COUNT(DISTINCT cat_level_5) as l5,
                COUNT(DISTINCT category_path) as paths
            FROM clean_product_snapshots
            """
        ).fetchone()
        print(f"Hierarchy counts -> L1: {stats[0]}, L2: {stats[1]}, L3: {stats[2]}, L4: {stats[3]}, L5+: {stats[4]}, Total distinct paths: {stats[5]}")

        # Refresh Parquet snapshots
        snap_weeks = [
            int(r[0])
            for r in conn.execute("SELECT DISTINCT week_number FROM clean_product_snapshots ORDER BY week_number").fetchall()
        ]
        for w in snap_weeks:
            df_w = conn.execute("SELECT * FROM clean_product_snapshots WHERE week_number = ?", [w]).df()
            parquet.save_snapshot(df_w, week_number=w)

        print("Done enriching multi-level taxonomy & enterprise metrics!")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
