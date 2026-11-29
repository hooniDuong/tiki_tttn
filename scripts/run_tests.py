"""Script to execute automated pytest suite."""

import sys
from pathlib import Path

import pytest

if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    sys.exit(pytest.main(["-v", str(root_dir / "tests")]))
