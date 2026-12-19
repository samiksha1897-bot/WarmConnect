"""Tests for JSON storage, DynamoDB mock integration, and backend factory."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from config import AppConfig
from services.models import build_donation_record, build_request_record
from storage import (
    DynamoDBStorage,
    JSONStorage,
    StorageError,
    get_storage_backend,
)


def test_json_storage_crud_persistence(tmp_path: Path):
    store = JSONStorage(tmp_path)

    req = build_request_record(
        name="Test Shelter",
        contact="test@example.org",
        locality="Rohini",
        item_type="Blankets",
        quantity=6,
        request_id="REQ-T1",
    )
    store.save_request(req)

    don = build_donation_record(
        name="Test Donor",
        contact="+91-98765-43210",
        locality="Rohini",
        item_type="Blankets",
        quantity=4,
        donation_id="DON-T1",
    )
    store.save_donation(don)

    # Reload a fresh JSONStorage instance against the same folder to confirm disk persistence.
    reloaded = JSONStorage(tmp_path)
    assert reloaded.get_request("REQ-T1")["item_type"] == "Blankets"
    assert reloaded.get_donation("DON-T1")["quantity_available"] == 4

    req["status"] = "Partially Matched"
    reloaded.save_request(req)
    assert reloaded.get_request("REQ-T1")["status"] == "Partially Matched"

    assert reloaded.delete_request("REQ-T1") is True
    assert reloaded.delete_request("REQ-T1") is False
    assert reloaded.get_request("REQ-T1") is None


def test_json_storage_default_factory(tmp_path: Path):
    cfg = AppConfig(
        storage_backend="json",
        data_dir=tmp_path,
        aws_region="ap-south-1",
        dynamodb_requests_table="WarmConnectRequests",
        dynamodb_donations_table="WarmConnectDonations",
        dynamodb_endpoint_url=None,
    )
    backend = get_storage_backend(cfg)
    status = backend.get_status()
    assert status.active_backend == "json"
    assert status.is_fallback is False
    assert "No AWS Required" in status.label


def test_dynamodb_missing_table_falls_back_honestly(tmp_path: Path, monkeypatch):
    def fake_init(self, **kwargs):
        raise StorageError("DynamoDB table 'WarmConnectRequests' was not found.")

    monkeypatch.setattr(DynamoDBStorage, "__init__", fake_init)

    cfg = AppConfig(
        storage_backend="dynamodb",
        data_dir=tmp_path,
        aws_region="ap-south-1",
        dynamodb_requests_table="WarmConnectRequests",
        dynamodb_donations_table="WarmConnectDonations",
        dynamodb_endpoint_url=None,
    )
    backend = get_storage_backend(cfg, allow_fallback=True)
    status = backend.get_status()
    assert status.active_backend == "json"
    assert status.requested_backend == "dynamodb"
    assert status.is_fallback is True
    assert "not found" in status.details

    with pytest.raises(StorageError):
        get_storage_backend(cfg, allow_fallback=False)


def test_dynamodb_storage_with_mock_resource():
    mock_req_table = MagicMock()
    mock_don_table = MagicMock()
    mock_req_table.load.return_value = None
    mock_don_table.load.return_value = None

    sample_req = build_request_record(
        name="Mock Shelter",
        contact="mock@example.org",
        locality="Dwarka",
        item_type="Shawls",
        quantity=3,
        request_id="REQ-M1",
    )
    sample_req["allocations"] = [
        {
            "match_id": "MAT-M1",
            "donation_id": "DON-M1",
            "donor_name": "Mock Donor",
            "donor_locality": "Dwarka",
            "item_type": "Shawls",
            "quantity_allocated": 3,
            "matched_at": "2026-12-18T10:00:00+00:00",
        }
    ]
    mock_req_table.scan.return_value = {"Items": [sample_req]}
    mock_req_table.get_item.return_value = {"Item": sample_req}
    mock_don_table.scan.return_value = {"Items": []}

    mock_resource = MagicMock()
    mock_resource.Table.side_effect = lambda name: (
        mock_req_table if name == "ReqTable" else mock_don_table
    )

    store = DynamoDBStorage(
        region_name="ap-south-1",
        requests_table_name="ReqTable",
        donations_table_name="DonTable",
        boto3_resource=mock_resource,
    )
    status = store.get_status()
    assert status.active_backend == "dynamodb"
    assert status.is_fallback is False
    assert status.connected is True

    reqs = store.list_requests()
    assert len(reqs) == 1
    assert reqs[0]["request_id"] == "REQ-M1"

    matches = store.list_matches()
    assert len(matches) == 1
    assert matches[0]["match_id"] == "MAT-M1"
    assert matches[0]["quantity_allocated"] == 3
