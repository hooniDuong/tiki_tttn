"""Google Drive Connector module.

Provides authentication and discovery of Google Drive files with
support for Service Accounts and OAuth 2.0 fallback.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger("drive_connector")

SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/spreadsheets.readonly",
]


class GoogleDriveConnector:
    """Manages connection to Google Drive API."""

    def __init__(
        self,
        credentials_path: Optional[str] = None,
        folder_id: Optional[str] = None,
    ) -> None:
        self.credentials_path = credentials_path or settings.google_credentials_path
        self.folder_id = folder_id or settings.google_drive_folder_id
        self._service: Any = None
        self._auth_status: Dict[str, Any] = {
            "authenticated": False,
            "method": None,
            "error": None,
        }

    @property
    def is_authenticated(self) -> bool:
        return self._auth_status["authenticated"]

    @property
    def auth_status(self) -> Dict[str, Any]:
        return self._auth_status

    def authenticate(self) -> bool:
        """Attempts authentication using Service Account first, then OAuth token."""
        try:
            from google.oauth2 import service_account
            from googleapiclient.discovery import build
        except ImportError as e:
            msg = f"Google API client libraries missing: {e}"
            logger.error(msg)
            self._auth_status = {"authenticated": False, "method": None, "error": msg}
            return False

        # 1. Try Service Account
        if self.credentials_path:
            cred_path = Path(self.credentials_path)
            if not cred_path.is_absolute():
                cred_path = settings.base_dir / cred_path

            if cred_path.exists() and cred_path.is_file():
                try:
                    logger.info("Attempting Service Account authentication from %s", cred_path)
                    creds = service_account.Credentials.from_service_account_file(
                        str(cred_path), scopes=SCOPES
                    )
                    self._service = build("drive", "v3", credentials=creds, cache_discovery=False)
                    self._auth_status = {
                        "authenticated": True,
                        "method": "service_account",
                        "error": None,
                    }
                    logger.info("Successfully authenticated with Google Service Account.")
                    return True
                except Exception as e:
                    logger.warning("Failed to authenticate with Service Account: %s", e)
                    self._auth_status["error"] = str(e)

        # 2. Try OAuth token
        oauth_token_path = settings.google_oauth_token_path
        if oauth_token_path:
            token_path = Path(oauth_token_path)
            if not token_path.is_absolute():
                token_path = settings.base_dir / token_path

            if token_path.exists() and token_path.is_file():
                try:
                    from google.oauth2.credentials import Credentials

                    logger.info("Attempting OAuth token authentication from %s", token_path)
                    creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
                    self._service = build("drive", "v3", credentials=creds, cache_discovery=False)
                    self._auth_status = {
                        "authenticated": True,
                        "method": "oauth2",
                        "error": None,
                    }
                    logger.info("Successfully authenticated with OAuth2 token.")
                    return True
                except Exception as e:
                    logger.warning("Failed to authenticate with OAuth2 token: %s", e)
                    self._auth_status["error"] = str(e)

        msg = (
            "No valid Google credentials configured. Google Drive API is currently offline. "
            "Local file ingestion will be used instead."
        )
        logger.info(msg)
        self._auth_status = {"authenticated": False, "method": None, "error": msg}
        return False

    def list_files_in_folder(
        self, folder_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Lists Google Sheets files in the specified Drive folder."""
        target_folder = folder_id or self.folder_id
        if not self.is_authenticated:
            if not self.authenticate():
                logger.warning("Cannot list Google Drive files: not authenticated.")
                return []

        if not target_folder:
            logger.warning("Google Drive folder ID is not specified.")
            return []

        try:
            query = (
                f"'{target_folder}' in parents and "
                "mimeType = 'application/vnd.google-apps.spreadsheet' and "
                "trashed = false"
            )
            results = (
                self._service.files()
                .list(
                    q=query,
                    pageSize=100,
                    fields="nextPageToken, files(id, name, createdTime, modifiedTime, size)",
                )
                .execute()
            )
            files = results.get("files", [])
            logger.info("Found %d Google Sheets file(s) in folder %s", len(files), target_folder)
            return files
        except Exception as e:
            logger.error("Error querying Google Drive API: %s", e)
            self._auth_status["error"] = str(e)
            return []
