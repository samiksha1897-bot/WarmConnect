"""Optional manual helper to create WarmConnect DynamoDB tables.

This script is NOT called by the Streamlit app automatically.
Run it ONLY after reading AWS_BILLING_SAFETY.md and verifying your AWS
account plan, credits, Free Tier eligibility, and budget alerts.

Usage (PowerShell):
    python scripts/create_dynamodb_tables.py --confirm-create
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config import get_config  # noqa: E402


def create_table_if_missing(dynamodb, table_name: str, partition_key: str) -> None:
    """Create a single PAY_PER_REQUEST DynamoDB table if it does not exist."""
    import botocore.exceptions

    existing = [t.name for t in dynamodb.tables.all()]
    if table_name in existing:
        print(f"[SKIP] Table '{table_name}' already exists.")
        return

    print(f"[CREATE] Creating table '{table_name}' (PK: {partition_key}, On-Demand)...")
    try:
        table = dynamodb.create_table(
            TableName=table_name,
            KeySchema=[{"AttributeName": partition_key, "KeyType": "HASH"}],
            AttributeDefinitions=[
                {"AttributeName": partition_key, "AttributeType": "S"}
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()
        print(f"[OK] Table '{table_name}' is now ACTIVE.")
    except botocore.exceptions.ClientError as exc:
        print(f"[ERROR] Failed to create '{table_name}': {exc}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Manually create optional DynamoDB tables for WarmConnect."
    )
    parser.add_argument(
        "--confirm-create",
        action="store_true",
        help="Required flag to confirm you intend to create AWS DynamoDB tables.",
    )
    args = parser.parse_args()

    cfg = get_config()
    print("WarmConnect Optional DynamoDB Table Setup")
    print(f"  Region          : {cfg.aws_region}")
    print(f"  Requests table  : {cfg.dynamodb_requests_table} (PK: request_id)")
    print(f"  Donations table : {cfg.dynamodb_donations_table} (PK: donation_id)")
    print("  Billing mode    : PAY_PER_REQUEST (check current AWS pricing before use)")

    if not args.confirm_create:
        print(
            "\nDry run only — no AWS resources were created.\n"
            "Read AWS_BILLING_SAFETY.md first, then re-run with --confirm-create."
        )
        return

    import boto3

    kwargs = {"region_name": cfg.aws_region}
    if cfg.dynamodb_endpoint_url:
        kwargs["endpoint_url"] = cfg.dynamodb_endpoint_url

    dynamodb = boto3.resource("dynamodb", **kwargs)
    create_table_if_missing(dynamodb, cfg.dynamodb_requests_table, "request_id")
    create_table_if_missing(dynamodb, cfg.dynamodb_donations_table, "donation_id")
    print("\nDone! Set STORAGE_BACKEND=dynamodb in your environment to use them.")


if __name__ == "__main__":
    main()
