"""Optional Amazon DynamoDB storage backend using Boto3.

Uses two separate tables:
  - Requests table  (partition key: `request_id`, String)
  - Donations table (partition key: `donation_id`, String)

Match allocations are embedded inside each request and donation item under
`allocations` so no third table is required.

Credentials are NEVER hardcoded. Boto3 reads them from the standard AWS
credential chain (AWS CLI profile, IAM role, or environment variables).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from storage.base import StorageBackend, StorageError, StorageStatus


def _to_dynamodb(value: Any) -> Any:
    """Recursively convert Python floats/ints cleanly for DynamoDB."""
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, list):
        return [_to_dynamodb(item) for item in value]
    if isinstance(value, dict):
        return {str(k): _to_dynamodb(v) for k, v in value.items()}
    return value


def _from_dynamodb(value: Any) -> Any:
    """Recursively convert DynamoDB Decimal numbers back to Python int/float."""
    if isinstance(value, Decimal):
        if value % 1 == 0:
            return int(value)
        return float(value)
    if isinstance(value, list):
        return [_from_dynamodb(item) for item in value]
    if isinstance(value, dict):
        return {k: _from_dynamodb(v) for k, v in value.items()}
    return value


def _format_aws_error(exc: Exception, table_hint: str = "") -> str:
    """Turn common Boto3/Botocore errors into clear student-friendly messages."""
    err_name = type(exc).__name__
    msg = str(exc)

    if err_name == "NoCredentialsError":
        return (
            "No AWS credentials found. Run `aws configure` or set AWS_ACCESS_KEY_ID "
            "and AWS_SECRET_ACCESS_KEY in your environment, or keep STORAGE_BACKEND=json."
        )
    if err_name == "PartialCredentialsError":
        return (
            "Incomplete AWS credentials found. Check both AWS_ACCESS_KEY_ID and "
            "AWS_SECRET_ACCESS_KEY (and AWS_SESSION_TOKEN if using temporary credentials)."
        )
    if err_name == "EndpointConnectionError":
        return (
            f"Could not connect to AWS DynamoDB endpoint ({msg}). "
            "Check your internet connection, AWS_REGION, or DYNAMODB_ENDPOINT_URL."
        )
    if err_name == "ClientError":
        response = getattr(exc, "response", {}) or {}
        error_info = response.get("Error", {}) or {}
        code = error_info.get("Code", "ClientError")
        detail = error_info.get("Message", msg)
        if code == "ResourceNotFoundException":
            table_part = f" '{table_hint}'" if table_hint else ""
            return (
                f"DynamoDB table{table_part} was not found. Create the tables first "
                "using the instructions in README.md (or scripts/create_dynamodb_tables.py)."
            )
        if code in ("AccessDeniedException", "UnrecognizedClientException", "InvalidSignatureException"):
            return f"AWS rejected the request ({code}): {detail}"
        return f"AWS DynamoDB error ({code}): {detail}"
    return f"DynamoDB connection error ({err_name}): {msg}"


class DynamoDBStorage(StorageBackend):
    """Optional Amazon DynamoDB backend implementing StorageBackend."""

    def __init__(
        self,
        *,
        region_name: str,
        requests_table_name: str,
        donations_table_name: str,
        endpoint_url: str | None = None,
        boto3_resource: Any | None = None,
    ) -> None:
        self.region_name = region_name
        self.requests_table_name = requests_table_name
        self.donations_table_name = donations_table_name
        self.endpoint_url = endpoint_url

        try:
            if boto3_resource is None:
                try:
                    import boto3
                except ImportError as exc:
                    raise StorageError(
                        "boto3 is not installed. Run `pip install boto3` to enable DynamoDB."
                    ) from exc

                kwargs: dict[str, Any] = {"region_name": region_name}
                if endpoint_url:
                    kwargs["endpoint_url"] = endpoint_url
                self._dynamodb = boto3.resource("dynamodb", **kwargs)
            else:
                self._dynamodb = boto3_resource

            self._requests_table = self._dynamodb.Table(requests_table_name)
            self._donations_table = self._dynamodb.Table(donations_table_name)

            # Verify credentials, network, and table existence immediately
            # so the UI never pretends AWS is connected when it is not.
            self._verify_table(self._requests_table, requests_table_name)
            self._verify_table(self._donations_table, donations_table_name)
        except StorageError:
            raise
        except Exception as exc:
            raise StorageError(_format_aws_error(exc)) from exc

    def _verify_table(self, table: Any, table_name: str) -> None:
        try:
            table.load()
        except Exception as exc:
            raise StorageError(_format_aws_error(exc, table_name)) from exc

    def get_status(self) -> StorageStatus:
        endpoint_note = f" (endpoint: {self.endpoint_url})" if self.endpoint_url else ""
        return StorageStatus(
            active_backend="dynamodb",
            requested_backend="dynamodb",
            label="Amazon DynamoDB (Connected)",
            connected=True,
            is_fallback=False,
            details=(
                f"Region: {self.region_name}{endpoint_note} | "
                f"Tables: {self.requests_table_name}, {self.donations_table_name}"
            ),
            region=self.region_name,
            requests_table=self.requests_table_name,
            donations_table=self.donations_table_name,
        )

    def _scan_all(self, table: Any, table_name: str) -> list[dict[str, Any]]:
        try:
            items: list[dict[str, Any]] = []
            response = table.scan()
            items.extend(response.get("Items", []))
            while "LastEvaluatedKey" in response:
                response = table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
                items.extend(response.get("Items", []))
            return [_from_dynamodb(item) for item in items]
        except Exception as exc:
            raise StorageError(_format_aws_error(exc, table_name)) from exc

    # --- Requests ---
    def list_requests(self) -> list[dict[str, Any]]:
        return self._scan_all(self._requests_table, self.requests_table_name)

    def get_request(self, request_id: str) -> dict[str, Any] | None:
        try:
            response = self._requests_table.get_item(Key={"request_id": request_id})
            item = response.get("Item")
            return _from_dynamodb(item) if item else None
        except Exception as exc:
            raise StorageError(_format_aws_error(exc, self.requests_table_name)) from exc

    def save_request(self, request_record: dict[str, Any]) -> dict[str, Any]:
        try:
            self._requests_table.put_item(Item=_to_dynamodb(request_record))
            return _from_dynamodb(_to_dynamodb(request_record))
        except Exception as exc:
            raise StorageError(_format_aws_error(exc, self.requests_table_name)) from exc

    def delete_request(self, request_id: str) -> bool:
        try:
            existing = self.get_request(request_id)
            if not existing:
                return False
            self._requests_table.delete_item(Key={"request_id": request_id})
            return True
        except StorageError:
            raise
        except Exception as exc:
            raise StorageError(_format_aws_error(exc, self.requests_table_name)) from exc

    # --- Donations ---
    def list_donations(self) -> list[dict[str, Any]]:
        return self._scan_all(self._donations_table, self.donations_table_name)

    def get_donation(self, donation_id: str) -> dict[str, Any] | None:
        try:
            response = self._donations_table.get_item(Key={"donation_id": donation_id})
            item = response.get("Item")
            return _from_dynamodb(item) if item else None
        except Exception as exc:
            raise StorageError(_format_aws_error(exc, self.donations_table_name)) from exc

    def save_donation(self, donation_record: dict[str, Any]) -> dict[str, Any]:
        try:
            self._donations_table.put_item(Item=_to_dynamodb(donation_record))
            return _from_dynamodb(_to_dynamodb(donation_record))
        except Exception as exc:
            raise StorageError(_format_aws_error(exc, self.donations_table_name)) from exc

    def delete_donation(self, donation_id: str) -> bool:
        try:
            existing = self.get_donation(donation_id)
            if not existing:
                return False
            self._donations_table.delete_item(Key={"donation_id": donation_id})
            return True
        except StorageError:
            raise
        except Exception as exc:
            raise StorageError(_format_aws_error(exc, self.donations_table_name)) from exc

    # --- Matches ---
    def list_matches(self) -> list[dict[str, Any]]:
        """Derive match history from embedded `allocations` on request records.

        This keeps the DynamoDB schema minimal (only 2 tables: requests & donations).
        """
        matches: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for req in self.list_requests():
            for alloc in req.get("allocations", []):
                match_id = alloc.get("match_id", "")
                if match_id and match_id in seen_ids:
                    continue
                if match_id:
                    seen_ids.add(match_id)
                matches.append(
                    {
                        "match_id": match_id,
                        "request_id": req.get("request_id"),
                        "donation_id": alloc.get("donation_id"),
                        "requester_name": req.get("name"),
                        "requester_locality": req.get("locality"),
                        "donor_name": alloc.get("donor_name", ""),
                        "donor_locality": alloc.get("donor_locality", req.get("locality")),
                        "item_type": alloc.get("item_type", req.get("item_type")),
                        "quantity_allocated": int(alloc.get("quantity_allocated", 0)),
                        "matched_at": alloc.get("matched_at", ""),
                        "is_demo": bool(req.get("is_demo", False)),
                    }
                )
        matches.sort(key=lambda m: (m.get("matched_at", ""), m.get("match_id", "")))
        return matches

    def record_match(self, match_record: dict[str, Any]) -> dict[str, Any]:
        # Allocations are persisted directly inside request & donation records
        # by the matching service so no third DynamoDB table is required.
        return dict(match_record)

    # --- Bulk ---
    def replace_all(
        self,
        requests: list[dict[str, Any]],
        donations: list[dict[str, Any]],
        matches: list[dict[str, Any]],
    ) -> None:
        del matches  # Stored embedded inside requests & donations for DynamoDB.
        try:
            for existing_req in self.list_requests():
                self._requests_table.delete_item(
                    Key={"request_id": existing_req["request_id"]}
                )
            for existing_don in self.list_donations():
                self._donations_table.delete_item(
                    Key={"donation_id": existing_don["donation_id"]}
                )
            for req in requests:
                self._requests_table.put_item(Item=_to_dynamodb(req))
            for don in donations:
                self._donations_table.put_item(Item=_to_dynamodb(don))
        except StorageError:
            raise
        except Exception as exc:
            raise StorageError(_format_aws_error(exc)) from exc
