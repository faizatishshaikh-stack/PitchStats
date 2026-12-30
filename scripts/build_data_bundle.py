"""CLI helper to build the private deployment data bundle for Streamlit Cloud.

Usage:
    python scripts/build_data_bundle.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.data_bundle import build_data_bundle  # noqa: E402


def main() -> None:
    result = build_data_bundle(include_media=True)
    size_mb = result.size_bytes / (1024 * 1024)
    print(f"Bundle created : {result.bundle_path}")
    print(f"Processed files: {result.processed_count}")
    print(f"Media PNG files: {result.media_count}")
    print(f"Total files    : {result.file_count}")
    print(f"Archive size   : {result.size_bytes:,} bytes ({size_mb:.2f} MB)")
    print(f"SHA-256        : {result.sha256}")


if __name__ == "__main__":
    main()
