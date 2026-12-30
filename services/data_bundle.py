"""Private data bundle packaging and cloud cold-start bootstrapper.

Allows PitchStats to deploy cleanly on ephemeral cloud hosts (such as Streamlit
Community Cloud) while keeping ``data/processed/`` and ``data/media/`` excluded
from the public Git repository and avoiding unnecessary API-Football calls.

Secrets / environment variables (resolved via ``config.settings.get_secret``):
- ``DATA_BUNDLE_URL``: HTTPS URL to the private ZIP bundle.
- ``DATA_BUNDLE_SHA256`` (optional, recommended): expected SHA-256 hex digest.
- ``DATA_BUNDLE_AUTH_TOKEN`` (optional): token for private storage downloads.
- ``DATA_BUNDLE_AUTH_HEADER`` (optional, default ``Authorization``).
- ``DATA_BUNDLE_TOKEN_SCHEME`` (optional, default ``Bearer``; blank for raw value).
- ``DATA_BUNDLE_ACCEPT_HEADER`` (optional, e.g. ``application/octet-stream`` for
  GitHub private release asset API endpoints).
- ``DATA_BUNDLE_TIMEOUT_SECONDS`` (optional, default ``45``).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import shutil
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

import requests
import streamlit as st

from config.settings import DATA_DIR, PROCESSED_DATA_DIR, get_secret, load_api_settings
from data_processing.storage import DATASET_NAMES, get_snapshot_dir
from services.media_cache import MEDIA_DIR, PLAYER_MEDIA_DIR, TEAM_MEDIA_DIR

BUNDLES_DIR = DATA_DIR / "bundles"
MAX_BUNDLE_BYTES = 50 * 1024 * 1024        # 50 MB compressed download guard
MAX_EXTRACTED_BYTES = 120 * 1024 * 1024    # 120 MB zip-bomb extraction guard
ALLOWED_TOP_DIRS = ("processed", "media")
USER_AGENT = "PitchStats-Bundle/0.3"


@dataclass(frozen=True)
class BundleBuildResult:
    """Summary returned after building a deployment bundle archive."""

    bundle_path: Path
    file_count: int
    processed_count: int
    media_count: int
    size_bytes: int
    sha256: str


@dataclass(frozen=True)
class BundleBootstrapResult:
    """Outcome of checking or downloading the private deployment bundle."""

    ok: bool
    status: str  # "already_present", "not_configured", "downloaded", "failed"
    message: str = ""
    extracted_files: int = 0


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _get_timeout_seconds() -> int:
    raw = get_secret("DATA_BUNDLE_TIMEOUT_SECONDS", "")
    if not raw:
        return 45
    try:
        value = int(raw)
        return max(5, min(value, 180))
    except ValueError:
        return 45


def _snapshot_complete(league_id: int | None = None, season: int | None = None) -> bool:
    """Return True when all required processed CSVs already exist locally."""
    snap_dir = get_snapshot_dir(league_id, season)
    return all((snap_dir / f"{name}.csv").is_file() for name in DATASET_NAMES)


def _sanitized_metadata_bytes(meta_path: Path, league_id: int, season: int) -> bytes:
    """Strip any machine-specific local filesystem paths from metadata.json."""
    payload = json.loads(meta_path.read_text(encoding="utf-8"))
    if isinstance(payload, dict) and "snapshot_dir" in payload:
        payload["snapshot_dir"] = f"data/processed/league_{league_id}_season_{season}"
    return json.dumps(payload, indent=2, default=str).encode("utf-8")


def build_data_bundle(
    output_path: Path | None = None,
    league_id: int | None = None,
    season: int | None = None,
    include_media: bool = True,
) -> BundleBuildResult:
    """Package processed CSVs, sanitized metadata, and optional cached PNG media into a ZIP."""
    cfg = load_api_settings()
    resolved_league = league_id if league_id is not None else cfg.default_league_id
    resolved_season = season if season is not None else cfg.default_season

    snap_dir = get_snapshot_dir(resolved_league, resolved_season)
    missing = [name for name in DATASET_NAMES if not (snap_dir / f"{name}.csv").is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing required snapshot CSV(s) in {snap_dir}: {', '.join(missing)}"
        )

    target = output_path or (
        BUNDLES_DIR / f"pitchstats_bundle_league_{resolved_league}_season_{resolved_season}.zip"
    )
    target.parent.mkdir(parents=True, exist_ok=True)

    rel_snap = f"processed/league_{resolved_league}_season_{resolved_season}"
    processed_count = 0
    media_count = 0

    with zipfile.ZipFile(target, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for name in DATASET_NAMES:
            csv_path = snap_dir / f"{name}.csv"
            zf.write(csv_path, arcname=f"{rel_snap}/{name}.csv")
            processed_count += 1

        meta_path = snap_dir / "metadata.json"
        if meta_path.is_file():
            sanitized = _sanitized_metadata_bytes(meta_path, resolved_league, resolved_season)
            zf.writestr(f"{rel_snap}/metadata.json", sanitized)
            processed_count += 1

        if include_media:
            for subdir, prefix in (
                (TEAM_MEDIA_DIR, "media/teams"),
                (PLAYER_MEDIA_DIR, "media/players"),
            ):
                if not subdir.is_dir():
                    continue
                for img_path in sorted(subdir.glob("*.png")):
                    if img_path.is_file() and img_path.stat().st_size > 0:
                        zf.write(img_path, arcname=f"{prefix}/{img_path.name}")
                        media_count += 1

    return BundleBuildResult(
        bundle_path=target,
        file_count=processed_count + media_count,
        processed_count=processed_count,
        media_count=media_count,
        size_bytes=target.stat().st_size,
        sha256=_sha256_file(target),
    )


def _validate_archive_member(raw_name: str) -> PurePosixPath | None:
    """Validate one ZIP member path against traversal and disallowed roots.

    Returns ``None`` for benign directory entries, or raises ``ValueError`` for
    unsafe paths.
    """
    normalized = raw_name.replace("\\", "/")
    if normalized.endswith("/"):
        return None
    if normalized.startswith("/") or ":" in normalized:
        raise ValueError("Archive contains an absolute or drive-prefixed path.")
    pure = PurePosixPath(normalized)
    if not pure.parts or ".." in pure.parts or "." in pure.parts:
        raise ValueError("Archive contains an unsafe relative path.")
    if pure.parts[0] not in ALLOWED_TOP_DIRS:
        raise ValueError(f"Archive contains unexpected top-level directory: {pure.parts[0]!r}")
    return pure


def verify_and_extract_bundle(
    zip_path: Path,
    league_id: int | None = None,
    season: int | None = None,
    expected_sha256: str = "",
) -> int:
    """Verify integrity, safely extract to a staging folder, and install into ``data/``.

    Returns the total number of extracted files installed.
    """
    cfg = load_api_settings()
    resolved_league = league_id if league_id is not None else cfg.default_league_id
    resolved_season = season if season is not None else cfg.default_season

    if expected_sha256.strip():
        actual_sha = _sha256_file(zip_path).lower()
        target_sha = expected_sha256.strip().lower()
        if not hmac.compare_digest(actual_sha, target_sha):
            raise ValueError("Bundle SHA-256 checksum verification failed.")

    expected_snap = PurePosixPath("processed") / f"league_{resolved_league}_season_{resolved_season}"

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pitchstats_stage_", dir=str(DATA_DIR)) as tmp_dir:
        stage_root = Path(tmp_dir)
        validated_members: list[tuple[zipfile.ZipInfo, PurePosixPath]] = []
        total_uncompressed = 0

        with zipfile.ZipFile(zip_path, mode="r") as zf:
            corrupt = zf.testzip()
            if corrupt is not None:
                raise ValueError("Bundle archive failed ZIP CRC integrity check.")

            for info in zf.infolist():
                pure = _validate_archive_member(info.filename)
                if pure is None:
                    continue
                total_uncompressed += info.file_size
                if total_uncompressed > MAX_EXTRACTED_BYTES:
                    raise ValueError("Bundle exceeds maximum allowed extracted size.")
                validated_members.append((info, pure))

            # Confirm all required snapshot CSVs exist before writing anything.
            present_names = {p.as_posix() for _, p in validated_members}
            missing = [
                name
                for name in DATASET_NAMES
                if (expected_snap / f"{name}.csv").as_posix() not in present_names
            ]
            if missing:
                raise ValueError(
                    f"Bundle is missing required CSV file(s): {', '.join(missing)}"
                )

            for info, pure in validated_members:
                dest = stage_root.joinpath(*pure.parts)
                dest.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, dest.open("wb") as dst:
                    shutil.copyfileobj(src, dst)

        # Promote staged files into live data/processed and data/media folders.
        installed = 0
        for _, pure in validated_members:
            staged_file = stage_root.joinpath(*pure.parts)
            if pure.parts[0] == "processed":
                live_file = PROCESSED_DATA_DIR.joinpath(*pure.parts[1:])
            else:
                live_file = MEDIA_DIR.joinpath(*pure.parts[1:])
            live_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(staged_file, live_file)
            installed += 1

    return installed


def _build_download_headers() -> dict[str, str]:
    headers: dict[str, str] = {"User-Agent": USER_AGENT}
    token = get_secret("DATA_BUNDLE_AUTH_TOKEN", "")
    if token:
        header_name = get_secret("DATA_BUNDLE_AUTH_HEADER", "Authorization") or "Authorization"
        scheme = get_secret("DATA_BUNDLE_TOKEN_SCHEME", "Bearer")
        headers[header_name] = f"{scheme} {token}".strip() if scheme else token
    accept_header = get_secret("DATA_BUNDLE_ACCEPT_HEADER", "")
    if accept_header:
        headers["Accept"] = accept_header
    return headers


def _download_bundle_to_temp(url: str, target_zip: Path, timeout_seconds: int) -> None:
    parsed = urlparse(url)
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise ValueError("DATA_BUNDLE_URL must be a valid https:// URL.")

    headers = _build_download_headers()
    downloaded = 0
    with requests.get(
        url,
        headers=headers,
        timeout=timeout_seconds,
        stream=True,
        allow_redirects=True,
    ) as resp:
        if resp.status_code != 200:
            raise RuntimeError(f"Bundle download returned HTTP {resp.status_code}.")
        with target_zip.open("wb") as fh:
            for chunk in resp.iter_content(chunk_size=65536):
                if not chunk:
                    continue
                downloaded += len(chunk)
                if downloaded > MAX_BUNDLE_BYTES:
                    raise ValueError("Bundle download exceeded maximum allowed size.")
                fh.write(chunk)

    if downloaded == 0:
        raise ValueError("Downloaded bundle file is empty.")


@st.cache_resource(show_spinner=False)
def _bootstrap_once(league_id: int, season: int) -> BundleBootstrapResult:
    """Download and extract the configured private bundle once per server process."""
    if _snapshot_complete(league_id, season):
        return BundleBootstrapResult(ok=True, status="already_present")

    bundle_url = get_secret("DATA_BUNDLE_URL", "")
    if not bundle_url:
        return BundleBootstrapResult(ok=True, status="not_configured")

    expected_sha = get_secret("DATA_BUNDLE_SHA256", "")
    timeout_s = _get_timeout_seconds()

    try:
        with tempfile.TemporaryDirectory(prefix="pitchstats_dl_") as tmp_dl:
            zip_path = Path(tmp_dl) / "bundle.zip"
            _download_bundle_to_temp(bundle_url, zip_path, timeout_s)
            count = verify_and_extract_bundle(
                zip_path=zip_path,
                league_id=league_id,
                season=season,
                expected_sha256=expected_sha,
            )
        # Clear any cached empty-frame reads from prior attempts in this process.
        st.cache_data.clear()
        return BundleBootstrapResult(
            ok=True,
            status="downloaded",
            message="Private data bundle loaded successfully.",
            extracted_files=count,
        )
    except (requests.RequestException, RuntimeError, ValueError, zipfile.BadZipFile, OSError) as exc:
        # Never leak secret URLs, auth headers, or tokens in user-facing errors.
        if isinstance(exc, requests.RequestException):
            safe_msg = "Could not download the private data bundle due to a network or timeout error."
        elif isinstance(exc, zipfile.BadZipFile):
            safe_msg = "Downloaded private data bundle is not a valid ZIP archive."
        else:
            safe_msg = str(exc)
        return BundleBootstrapResult(ok=False, status="failed", message=safe_msg)


def ensure_data_bundle_ready() -> BundleBootstrapResult:
    """Ensure local snapshot datasets are ready; download once from private storage if configured."""
    cfg = load_api_settings()
    if _snapshot_complete(cfg.default_league_id, cfg.default_season):
        return BundleBootstrapResult(ok=True, status="already_present")
    return _bootstrap_once(cfg.default_league_id, cfg.default_season)
