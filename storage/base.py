"""Abstract storage interface for WarmConnect.

Both JSONStorage and DynamoDBStorage implement this contract so the rest
of the application (services and UI) stays independent of the database.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


class StorageError(RuntimeError):
    """Raised when a storage backend cannot read, write, or connect."""


@dataclass(frozen=True)
class StorageStatus:
    """Honest status descriptor displayed in the UI."""

    active_backend: str  # "json" or "dynamodb"
    requested_backend: str  # "json" or "dynamodb"
    label: str
    connected: bool
    is_fallback: bool = False
    details: str = ""
    region: str | None = None
    requests_table: str | None = None
    donations_table: str | None = None


class StorageBackend(ABC):
    """Contract that every WarmConnect storage backend must implement."""

    @abstractmethod
    def get_status(self) -> StorageStatus:
        """Return honest runtime status metadata for the active backend."""

    # --- Requests ---
    @abstractmethod
    def list_requests(self) -> list[dict[str, Any]]:
        """Return all winter essential requests."""

    @abstractmethod
    def get_request(self, request_id: str) -> dict[str, Any] | None:
        """Return a single request by ID, or None if not found."""

    @abstractmethod
    def save_request(self, request_record: dict[str, Any]) -> dict[str, Any]:
        """Insert or update a request record."""

    @abstractmethod
    def delete_request(self, request_id: str) -> bool:
        """Delete a request record by ID. Returns True if removed."""

    # --- Donations ---
    @abstractmethod
    def list_donations(self) -> list[dict[str, Any]]:
        """Return all winter essential donations."""

    @abstractmethod
    def get_donation(self, donation_id: str) -> dict[str, Any] | None:
        """Return a single donation by ID, or None if not found."""

    @abstractmethod
    def save_donation(self, donation_record: dict[str, Any]) -> dict[str, Any]:
        """Insert or update a donation record."""

    @abstractmethod
    def delete_donation(self, donation_id: str) -> bool:
        """Delete a donation record by ID. Returns True if removed."""

    # --- Matches ---
    @abstractmethod
    def list_matches(self) -> list[dict[str, Any]]:
        """Return all allocation/match records."""

    @abstractmethod
    def record_match(self, match_record: dict[str, Any]) -> dict[str, Any]:
        """Persist a match/allocation record."""

    # --- Bulk / Admin utilities ---
    @abstractmethod
    def replace_all(
        self,
        requests: list[dict[str, Any]],
        donations: list[dict[str, Any]],
        matches: list[dict[str, Any]],
    ) -> None:
        """Replace all stored records (used for loading/resetting demo data)."""
