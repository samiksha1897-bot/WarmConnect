"""Central configuration for WarmConnect – A Winter Help Network.

All settings are read from environment variables (with optional `.env` loading).
Default storage backend is local JSON so the app runs cleanly without AWS.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    # python-dotenv is optional; environment variables still work without it.
    pass

APP_NAME = "WarmConnect"
APP_TAGLINE = "A Winter Help Network"
APP_SUBTITLE = "Connecting winter essential requests with community donors."

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

WINTER_ITEMS = [
    "Blankets",
    "Jackets",
    "Sweaters",
    "Woollen Socks",
    "Shawls",
    "Thermals",
    "Woollen Caps",
    "Gloves",
    "Scarves",
    "Sleeping Bags",
]

SAMPLE_LOCALITIES = [
    "Connaught Place",
    "Lajpat Nagar",
    "Karol Bagh",
    "Rohini",
    "Dwarka",
    "Indiranagar",
    "Koramangala",
    "Jayanagar",
]

REQUEST_STATUSES = [
    "Pending",
    "Partially Matched",
    "Matched",
    "Fulfilled",
]

DONATION_STATUSES = [
    "Available",
    "Partially Allocated",
    "Fully Allocated",
]

VALID_STORAGE_BACKENDS = ("json", "dynamodb")


@dataclass(frozen=True)
class AppConfig:
    """Immutable runtime configuration snapshot."""

    storage_backend: str
    data_dir: Path
    aws_region: str
    dynamodb_requests_table: str
    dynamodb_donations_table: str
    dynamodb_endpoint_url: str | None


def get_config() -> AppConfig:
    """Build runtime configuration from environment variables."""
    raw_backend = os.getenv("STORAGE_BACKEND", "json").strip().lower()
    if raw_backend not in VALID_STORAGE_BACKENDS:
        raw_backend = "json"

    endpoint = os.getenv("DYNAMODB_ENDPOINT_URL", "").strip() or None
    custom_data_dir = os.getenv("WARMCONNECT_DATA_DIR", "").strip()
    data_dir = Path(custom_data_dir) if custom_data_dir else DATA_DIR

    return AppConfig(
        storage_backend=raw_backend,
        data_dir=data_dir,
        aws_region=os.getenv("AWS_REGION", "ap-south-1").strip() or "ap-south-1",
        dynamodb_requests_table=os.getenv(
            "DYNAMODB_REQUESTS_TABLE", "WarmConnectRequests"
        ).strip()
        or "WarmConnectRequests",
        dynamodb_donations_table=os.getenv(
            "DYNAMODB_DONATIONS_TABLE", "WarmConnectDonations"
        ).strip()
        or "WarmConnectDonations",
        dynamodb_endpoint_url=endpoint,
    )
