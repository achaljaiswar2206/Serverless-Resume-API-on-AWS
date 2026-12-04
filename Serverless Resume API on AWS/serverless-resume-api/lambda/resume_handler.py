"""AWS Lambda handler for the Serverless Resume API.

Handles GET requests from Amazon API Gateway (REST API Lambda Proxy
Integration) and retrieves resume sections from Amazon DynamoDB.
"""

import json
import logging
import os
from decimal import Decimal
from typing import Any

try:
    import boto3
    from boto3.dynamodb.conditions import Key
except ImportError:  # Allows local unit tests to run without boto3 installed
    boto3 = None
    Key = None

logger = logging.getLogger()
logger.setLevel(logging.INFO)

TABLE_NAME = os.environ.get("TABLE_NAME", "ResumeData")
PARTITION_KEY = "PROFILE"

SECTION_SORT_KEYS = {
    "/resume/personal": "PERSONAL",
    "/resume/experience": "EXPERIENCE",
    "/resume/education": "EDUCATION",
    "/resume/skills": "SKILLS",
}


class DecimalEncoder(json.JSONEncoder):
    """JSON encoder that converts DynamoDB Decimal values to int or float."""

    def default(self, obj: Any) -> Any:
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super().default(obj)


def build_response(status_code: int, body: dict[str, Any]) -> dict[str, Any]:
    """Build a standard API Gateway Lambda Proxy JSON response."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body, cls=DecimalEncoder),
    }


def get_dynamodb_table():
    """Return the DynamoDB Table resource for ResumeData."""
    if boto3 is None:
        raise RuntimeError("boto3 is not installed in this environment.")
    table_name = os.environ.get("TABLE_NAME", TABLE_NAME)
    dynamodb = boto3.resource("dynamodb")
    return dynamodb.Table(table_name)


def _clean_item(item: dict[str, Any]) -> dict[str, Any]:
    """Remove internal DynamoDB keys (PK, SK) from a returned item."""
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


def get_section(table: Any, sort_key: str) -> dict[str, Any]:
    """Fetch a single resume section from DynamoDB by sort key."""
    response = table.get_item(Key={"PK": PARTITION_KEY, "SK": sort_key})
    item = response.get("Item")
    if not item:
        return build_response(
            404,
            {"error": f"Resume section '{sort_key.lower()}' not found."},
        )
    return build_response(200, _clean_item(item))


def get_full_resume(table: Any) -> dict[str, Any]:
    """Fetch all resume sections for PROFILE and combine them into one response."""
    if Key is not None:
        response = table.query(KeyConditionExpression=Key("PK").eq(PARTITION_KEY))
        items = response.get("Items", [])
    else:
        # Fallback for environments without boto3.dynamodb.conditions.Key
        items = []
        for sk in SECTION_SORT_KEYS.values():
            res = table.get_item(Key={"PK": PARTITION_KEY, "SK": sk})
            if "Item" in res:
                items.append(res["Item"])

    if not items:
        return build_response(404, {"error": "Resume data not found."})

    resume: dict[str, Any] = {}
    for item in items:
        sk = item.get("SK", "").lower()
        if sk:
            resume[sk] = _clean_item(item)

    return build_response(200, resume)


def _normalize_path(event: dict[str, Any]) -> str:
    """Extract and normalize the request path from an API Gateway event."""
    raw_path = event.get("resource") or event.get("path") or ""
    normalized = "/" + raw_path.strip("/")
    return normalized


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Entry point for AWS Lambda."""
    http_method = (event.get("httpMethod") or "GET").upper()
    path = _normalize_path(event)

    logger.info("Received %s request for path: %s", http_method, path)

    if http_method != "GET":
        return build_response(
            405,
            {"error": f"Method '{http_method}' not allowed. Only GET is supported."},
        )

    try:
        table = get_dynamodb_table()

        if path == "/resume":
            return get_full_resume(table)

        if path in SECTION_SORT_KEYS:
            return get_section(table, SECTION_SORT_KEYS[path])

        return build_response(404, {"error": f"Route '{path}' not found."})

    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Error processing request: %s", exc)
        return build_response(
            500,
            {"error": "Internal server error while retrieving resume data."},
        )
