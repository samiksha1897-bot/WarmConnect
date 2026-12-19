"""Storage factory for WarmConnect."""

from __future__ import annotations

from config import AppConfig, get_config
from storage.base import StorageBackend, StorageError, StorageStatus
from storage.dynamodb_storage import DynamoDBStorage
from storage.json_storage import JSONStorage

__all__ = [
    "StorageBackend",
    "StorageError",
    "StorageStatus",
    "JSONStorage",
    "DynamoDBStorage",
    "get_storage_backend",
]


def get_storage_backend(
    config: AppConfig | None = None,
    *,
    allow_fallback: bool = True,
) -> StorageBackend:
    """Create the configured storage backend.

    Default is `json`. When `STORAGE_BACKEND=dynamodb` is selected:
    - Connects to Amazon DynamoDB and verifies both tables exist.
    - Never pretends AWS is connected if an error occurs.
    - If `allow_fallback=True` (default for the UI), falls back gracefully to
      local JSON storage and attaches the exact error reason to `get_status()`.
    """
    cfg = config or get_config()

    if cfg.storage_backend == "dynamodb":
        try:
            return DynamoDBStorage(
                region_name=cfg.aws_region,
                requests_table_name=cfg.dynamodb_requests_table,
                donations_table_name=cfg.dynamodb_donations_table,
                endpoint_url=cfg.dynamodb_endpoint_url,
            )
        except StorageError as exc:
            if not allow_fallback:
                raise
            return JSONStorage(
                data_dir=cfg.data_dir,
                requested_backend="dynamodb",
                is_fallback=True,
                fallback_reason=str(exc),
            )

    return JSONStorage(data_dir=cfg.data_dir, requested_backend="json")
