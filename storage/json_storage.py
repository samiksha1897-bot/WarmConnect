"""Local JSON file storage backend (default for WarmConnect).

Stores requests, donations, and match history in human-readable JSON files
inside the `data/` directory. Uses atomic temp-file writes so files do not
get corrupted on interruption.
"""

from __future__ import annotations

import copy
import json
import threading
from pathlib import Path
from typing import Any

from storage.base import StorageBackend, StorageError, StorageStatus


class JSONStorage(StorageBackend):
    """Thread-safe local JSON storage backend."""

    def __init__(
        self,
        data_dir: Path,
        *,
        requested_backend: str = "json",
        is_fallback: bool = False,
        fallback_reason: str = "",
    ) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.requests_file = self.data_dir / "requests.json"
        self.donations_file = self.data_dir / "donations.json"
        self.matches_file = self.data_dir / "matches.json"
        self._lock = threading.RLock()
        self._requested_backend = requested_backend
        self._is_fallback = is_fallback
        self._fallback_reason = fallback_reason

        # Ensure files exist as valid JSON arrays.
        for file_path in (self.requests_file, self.donations_file, self.matches_file):
            if not file_path.exists():
                self._write_list(file_path, [])

    def get_status(self) -> StorageStatus:
        if self._is_fallback:
            return StorageStatus(
                active_backend="json",
                requested_backend=self._requested_backend,
                label="Local JSON (Fallback — AWS DynamoDB Not Connected)",
                connected=True,
                is_fallback=True,
                details=self._fallback_reason
                or "DynamoDB could not be reached, so local JSON files are being used.",
            )
        return StorageStatus(
            active_backend="json",
            requested_backend="json",
            label="Local JSON Storage (No AWS Required)",
            connected=True,
            is_fallback=False,
            details=f"Saving locally in {self.data_dir.name}/",
        )

    def _read_list(self, file_path: Path) -> list[dict[str, Any]]:
        with self._lock:
            if not file_path.exists():
                return []
            try:
                raw_text = file_path.read_text(encoding="utf-8").strip()
                if not raw_text:
                    return []
                data = json.loads(raw_text)
                if not isinstance(data, list):
                    raise StorageError(
                        f"Expected a JSON list in {file_path.name}, found {type(data).__name__}."
                    )
                return copy.deepcopy(data)
            except json.JSONDecodeError as exc:
                raise StorageError(
                    f"Could not parse {file_path.name}: {exc}"
                ) from exc

    def _write_list(self, file_path: Path, items: list[dict[str, Any]]) -> None:
        with self._lock:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            tmp_path = file_path.with_suffix(file_path.suffix + ".tmp")
            payload = json.dumps(items, indent=2, ensure_ascii=False)
            tmp_path.write_text(payload, encoding="utf-8")
            tmp_path.replace(file_path)

    # --- Requests ---
    def list_requests(self) -> list[dict[str, Any]]:
        return self._read_list(self.requests_file)

    def get_request(self, request_id: str) -> dict[str, Any] | None:
        for record in self._read_list(self.requests_file):
            if record.get("request_id") == request_id:
                return record
        return None

    def save_request(self, request_record: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            items = self._read_list(self.requests_file)
            record = copy.deepcopy(request_record)
            target_id = record.get("request_id")
            for idx, existing in enumerate(items):
                if existing.get("request_id") == target_id:
                    items[idx] = record
                    self._write_list(self.requests_file, items)
                    return copy.deepcopy(record)
            items.append(record)
            self._write_list(self.requests_file, items)
            return copy.deepcopy(record)

    def delete_request(self, request_id: str) -> bool:
        with self._lock:
            items = self._read_list(self.requests_file)
            filtered = [r for r in items if r.get("request_id") != request_id]
            if len(filtered) == len(items):
                return False
            self._write_list(self.requests_file, filtered)
            return True

    # --- Donations ---
    def list_donations(self) -> list[dict[str, Any]]:
        return self._read_list(self.donations_file)

    def get_donation(self, donation_id: str) -> dict[str, Any] | None:
        for record in self._read_list(self.donations_file):
            if record.get("donation_id") == donation_id:
                return record
        return None

    def save_donation(self, donation_record: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            items = self._read_list(self.donations_file)
            record = copy.deepcopy(donation_record)
            target_id = record.get("donation_id")
            for idx, existing in enumerate(items):
                if existing.get("donation_id") == target_id:
                    items[idx] = record
                    self._write_list(self.donations_file, items)
                    return copy.deepcopy(record)
            items.append(record)
            self._write_list(self.donations_file, items)
            return copy.deepcopy(record)

    def delete_donation(self, donation_id: str) -> bool:
        with self._lock:
            items = self._read_list(self.donations_file)
            filtered = [d for d in items if d.get("donation_id") != donation_id]
            if len(filtered) == len(items):
                return False
            self._write_list(self.donations_file, filtered)
            return True

    # --- Matches ---
    def list_matches(self) -> list[dict[str, Any]]:
        return self._read_list(self.matches_file)

    def record_match(self, match_record: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            items = self._read_list(self.matches_file)
            record = copy.deepcopy(match_record)
            match_id = record.get("match_id")
            for idx, existing in enumerate(items):
                if existing.get("match_id") == match_id:
                    items[idx] = record
                    self._write_list(self.matches_file, items)
                    return copy.deepcopy(record)
            items.append(record)
            self._write_list(self.matches_file, items)
            return copy.deepcopy(record)

    # --- Bulk ---
    def replace_all(
        self,
        requests: list[dict[str, Any]],
        donations: list[dict[str, Any]],
        matches: list[dict[str, Any]],
    ) -> None:
        with self._lock:
            self._write_list(self.requests_file, copy.deepcopy(requests))
            self._write_list(self.donations_file, copy.deepcopy(donations))
            self._write_list(self.matches_file, copy.deepcopy(matches))
