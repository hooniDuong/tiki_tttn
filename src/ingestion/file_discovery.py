"""File Discovery module.

Discovers weekly Tiki data files from Google Drive or local storage
using the required naming pattern `^Data_Tiki_Tuan([0-9]+)$`.
Handles duplicate file detection and week number extraction.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from config.settings import settings
from src.ingestion.drive_connector import GoogleDriveConnector
from src.utils.logger import get_logger

logger = get_logger("file_discovery")

# Regex pattern for Google Sheets / local file names
DRIVE_FILE_PATTERN = re.compile(r"^Data_Tiki_Tuan([0-9]+)$")
LOCAL_FILE_PATTERN = re.compile(r"^Data_Tiki_Tuan([0-9]+)\.(xlsx|xls|csv)$", re.IGNORECASE)


@dataclass
class DiscoveredFile:
    """Represents a discovered Tiki weekly dataset."""

    week_number: int
    file_id: str
    file_name: str
    source_type: str  # 'google_drive' or 'local_excel'
    file_path: Optional[str] = None
    modified_time: Optional[str] = None
    size: Optional[int] = None
    is_duplicate: bool = False
    status_note: str = "valid"


class FileDiscovery:
    """Discovers and validates weekly observation files."""

    def __init__(self, drive_connector: Optional[GoogleDriveConnector] = None) -> None:
        self.drive_connector = drive_connector or GoogleDriveConnector()

    def discover_files(
        self,
        use_drive_if_available: bool = True,
        local_search_paths: Optional[List[Path]] = None,
    ) -> List[DiscoveredFile]:
        """Discovers weekly data files from Google Drive (if configured) and local directories.

        Returns a list of DiscoveredFile sorted by week_number ascending.
        """
        all_discovered: List[DiscoveredFile] = []

        # 1. Check Google Drive if authenticated and requested
        if use_drive_if_available and self.drive_connector.authenticate():
            drive_files = self.drive_connector.list_files_in_folder()
            drive_discovered = self._process_drive_files(drive_files)
            all_discovered.extend(drive_discovered)

        # 2. Check Local Storage (data/raw, project root, etc.)
        search_dirs = local_search_paths or [
            settings.raw_data_dir,
            settings.base_dir,
        ]
        local_discovered = self._process_local_files(search_dirs)
        all_discovered.extend(local_discovered)

        # 3. Deduplicate across sources / check duplicate weeks
        validated_files = self._validate_and_resolve_duplicates(all_discovered)
        validated_files.sort(key=lambda f: f.week_number)
        return validated_files

    def _process_drive_files(
        self, files: List[Dict[str, Any]]
    ) -> List[DiscoveredFile]:
        discovered = []
        for f in files:
            name = f.get("name", "").strip()
            match = DRIVE_FILE_PATTERN.match(name)
            if match:
                week_num = int(match.group(1))
                discovered.append(
                    DiscoveredFile(
                        week_number=week_num,
                        file_id=f.get("id", ""),
                        file_name=name,
                        source_type="google_drive",
                        modified_time=f.get("modifiedTime"),
                        size=int(f.get("size", 0)) if f.get("size") else None,
                    )
                )
            else:
                logger.debug("Skipping non-matching Drive file: %s", name)
        return discovered

    def _process_local_files(self, directories: List[Path]) -> List[DiscoveredFile]:
        discovered = []
        seen_paths: Set[str] = set()

        for d in directories:
            if not d.exists() or not d.is_dir():
                continue

            for file_path in d.iterdir():
                if file_path.is_file():
                    match = LOCAL_FILE_PATTERN.match(file_path.name)
                    if match:
                        canonical_path = str(file_path.resolve())
                        if canonical_path in seen_paths:
                            continue
                        seen_paths.add(canonical_path)

                        week_num = int(match.group(1))
                        stat = file_path.stat()
                        discovered.append(
                            DiscoveredFile(
                                week_number=week_num,
                                file_id=f"local_{file_path.stem}",
                                file_name=file_path.name,
                                source_type="local_excel",
                                file_path=canonical_path,
                                modified_time=str(stat.st_mtime),
                                size=stat.st_size,
                            )
                        )
        return discovered

    def _validate_and_resolve_duplicates(
        self, files: List[DiscoveredFile]
    ) -> List[DiscoveredFile]:
        """Detects duplicate files for the same week and flags them."""
        week_map: Dict[int, List[DiscoveredFile]] = {}
        for f in files:
            week_map.setdefault(f.week_number, []).append(f)

        resolved: List[DiscoveredFile] = []
        for week_num, group in week_map.items():
            if len(group) == 1:
                resolved.append(group[0])
            else:
                # Multiple files for the same week detected!
                logger.warning(
                    "DUPLICATE DETECTED: Found %d files for week %d: %s",
                    len(group),
                    week_num,
                    [g.file_name for g in group],
                )
                # Prioritize google_drive if available, or if both local, pick newest modified
                # Mark duplicates with flag
                drive_candidates = [g for g in group if g.source_type == "google_drive"]
                if drive_candidates:
                    chosen = drive_candidates[0]
                else:
                    # Pick the one in data/raw over root if both exist, or largest
                    raw_candidates = [g for g in group if g.file_path and "data\\raw" in g.file_path.lower() or "data/raw" in (g.file_path or "").lower()]
                    chosen = raw_candidates[0] if raw_candidates else group[0]

                for g in group:
                    if g is chosen:
                        g.status_note = f"Primary file chosen among {len(group)} duplicates"
                        resolved.append(g)
                    else:
                        g.is_duplicate = True
                        g.status_note = f"Ignored duplicate of {chosen.file_name}"
                        logger.info("Marking %s as duplicate.", g.file_name)

        return resolved
