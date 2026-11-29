"""Google Sheets Connector module.

Reads worksheet metadata and data values using the Google Sheets API.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from config.settings import settings
from src.ingestion.drive_connector import GoogleDriveConnector
from src.utils.logger import get_logger

logger = get_logger("sheets_connector")


class GoogleSheetsConnector:
    """Manages reading data from Google Sheets."""

    def __init__(self, drive_connector: Optional[GoogleDriveConnector] = None) -> None:
        self.drive_connector = drive_connector or GoogleDriveConnector()
        self._service: Any = None

    @property
    def is_authenticated(self) -> bool:
        return self.drive_connector.is_authenticated

    def _ensure_service(self) -> bool:
        """Initializes sheets service from drive connector credentials."""
        if self._service is not None:
            return True

        if not self.drive_connector.is_authenticated:
            if not self.drive_connector.authenticate():
                return False

        try:
            from googleapiclient.discovery import build

            # Re-use credentials from drive connector
            creds = getattr(self.drive_connector._service, "_http", None)
            # Or build using the same credentials object
            if hasattr(self.drive_connector, "_service") and self.drive_connector._service:
                # Build sheets service with the same credentials
                service_creds = getattr(self.drive_connector, "_credentials", None)
                # Alternatively pass through build
                self._service = build(
                    "sheets",
                    "v4",
                    credentials=getattr(self.drive_connector._service, "_credentials", None),
                    cache_discovery=False,
                )
                return True
        except Exception as e:
            logger.warning("Could not initialize Google Sheets service: %s", e)
        return False

    def get_sheet_names(self, spreadsheet_id: str) -> List[str]:
        """Retrieves list of worksheet names from a Google Spreadsheet."""
        if not self._ensure_service():
            logger.warning("Google Sheets API service unavailable.")
            return []

        try:
            sheet_metadata = (
                self._service.spreadsheets()
                .get(spreadsheetId=spreadsheet_id, fields="sheets.properties.title")
                .execute()
            )
            sheets = sheet_metadata.get("sheets", [])
            titles = [s["properties"]["title"] for s in sheets]
            return titles
        except Exception as e:
            logger.error("Failed to fetch sheet titles for %s: %s", spreadsheet_id, e)
            return []

    def read_worksheet_as_df(
        self, spreadsheet_id: str, sheet_title: str
    ) -> Optional[pd.DataFrame]:
        """Reads a specific worksheet into a pandas DataFrame."""
        if not self._ensure_service():
            return None

        try:
            range_name = f"'{sheet_title}'!A1:Z50000"
            result = (
                self._service.spreadsheets()
                .values()
                .get(spreadsheetId=spreadsheet_id, range=range_name)
                .execute()
            )
            values = result.get("values", [])
            if not values or len(values) < 2:
                logger.warning("Sheet %s is empty or has no data rows.", sheet_title)
                return None

            headers = values[0]
            data = values[1:]
            # Normalize row length
            max_cols = len(headers)
            normalized_data = [
                row + [None] * (max_cols - len(row)) if len(row) < max_cols else row[:max_cols]
                for row in data
            ]
            df = pd.DataFrame(normalized_data, columns=headers)
            return df
        except Exception as e:
            logger.error("Error reading worksheet '%s': %s", sheet_title, e)
            return None
