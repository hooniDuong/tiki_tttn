"""Script to run standalone data validation and quality check."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.services.quality_service import QualityService


def main() -> None:
    service = QualityService()
    df = service.get_quality_summary_table()
    stats = service.get_system_audit_stats()

    print("=" * 60)
    print("TIKI SYSTEM DATA QUALITY AUDIT")
    print("=" * 60)
    for k, v in stats.items():
        print(f"  {k}: {v}")

    print("\nQuality Summary Table:")
    print(df.to_string(index=False) if not df.empty else "No quality reports recorded yet.")
    print("=" * 60)


if __name__ == "__main__":
    main()
