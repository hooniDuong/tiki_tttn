"""Offline Loader module.

Provides high-performance reading of local Excel (.xlsx) and CSV files
exported from Google Sheets, preserving identical behavior to Google Sheets API.
Optimized to read all worksheets in a single pass.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import openpyxl
import pandas as pd

from src.utils.logger import get_logger

logger = get_logger("offline_loader")


class OfflineLoader:
    """Reads Excel and CSV files offline."""

    @staticmethod
    def get_sheet_names(file_path: Path) -> List[str]:
        """Gets all sheet names from an Excel file without loading data into memory."""
        if not file_path.exists():
            logger.error("File does not exist: %s", file_path)
            return []

        if file_path.suffix.lower() in (".xlsx", ".xlsm", ".xltx", ".xltm"):
            try:
                wb = openpyxl.load_workbook(str(file_path), read_only=True, keep_links=False)
                names = list(wb.sheetnames)
                wb.close()
                return names
            except Exception as e:
                logger.error("Error reading sheet names from %s: %s", file_path, e)
                return []
        elif file_path.suffix.lower() == ".csv":
            return [file_path.stem]
        return []

    @staticmethod
    def read_sheet(file_path: Path, sheet_name: str) -> Optional[pd.DataFrame]:
        """Reads a specific worksheet into a pandas DataFrame."""
        sheets_dict = OfflineLoader.read_sheets(file_path, [sheet_name])
        return sheets_dict.get(sheet_name)

    @staticmethod
    def read_sheets(file_path: Path, target_sheet_names: List[str]) -> Dict[str, pd.DataFrame]:
        """Reads multiple worksheets in a SINGLE workbook opening pass for maximum speed."""
        if not file_path.exists():
            logger.error("File does not exist: %s", file_path)
            return {}

        results: Dict[str, pd.DataFrame] = {}
        target_set = set(target_sheet_names)

        if file_path.suffix.lower() in (".xlsx", ".xlsm"):
            try:
                logger.info("Opening workbook %s in read_only mode...", file_path.name)
                wb = openpyxl.load_workbook(str(file_path), read_only=True, data_only=True)

                for sheet_name in wb.sheetnames:
                    if sheet_name not in target_set:
                        continue

                    ws = wb[sheet_name]
                    rows_iter = ws.iter_rows(values_only=True)
                    headers = next(rows_iter, None)
                    if not headers:
                        continue

                    # Clean headers and find the last non-null header index
                    last_valid_col = -1
                    for idx, h in enumerate(headers):
                        if h is not None and str(h).strip():
                            last_valid_col = idx

                    if last_valid_col < 0:
                        continue

                    # Keep only headers up to last_valid_col
                    clean_headers = []
                    for idx in range(last_valid_col + 1):
                        h = headers[idx]
                        if h is not None and str(h).strip():
                            clean_headers.append(str(h).strip())
                        else:
                            clean_headers.append(f"unnamed_{idx}")

                    num_cols = len(clean_headers)
                    data = []
                    for row in rows_iter:
                        if any(cell is not None for cell in row[:num_cols]):
                            # Pad or slice row to exactly num_cols
                            row_slice = list(row[:num_cols])
                            if len(row_slice) < num_cols:
                                row_slice.extend([None] * (num_cols - len(row_slice)))
                            data.append(row_slice)

                    if data:
                        df = pd.DataFrame(data, columns=clean_headers)
                        results[sheet_name] = df

                wb.close()
                logger.info("Loaded %d sheets from %s", len(results), file_path.name)
                return results

            except Exception as e:
                logger.error("Failed to read sheets from %s: %s", file_path.name, e)
                return {}

        elif file_path.suffix.lower() == ".csv":
            try:
                df = pd.read_csv(file_path, encoding="utf-8-sig")
                results[file_path.stem] = df
                return results
            except Exception as e:
                logger.error("Failed to read CSV %s: %s", file_path.name, e)
                return {}

        return results
