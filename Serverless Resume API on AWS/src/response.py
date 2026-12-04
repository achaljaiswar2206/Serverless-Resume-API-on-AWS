"""HTTP response formatting and JSON serialization helpers."""

from __future__ import annotations

import json
import os
from decimal import Decimal
from typing import Any


class DecimalEncoder(json.JSONEncoder):
    """JSON encoder that converts DynamoDB Decimal values to int or float."""

    def default(self, obj: Any) -> Any:
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super().default(obj)


def get_cors_headers() -> dict[str, str]:
    """Return standard CORS and JSON content-type headers."""
    allow_origin = os.environ.get("CORS_ALLOW_ORIGIN", "*")
    return {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": allow_origin,
        "Access-Control-Allow-Headers": (
            "Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token"
        ),
        "Access-Control-Allow-Methods": "GET,OPTIONS",
    }


def build_response(
    status_code: int,
    body: dict[str, Any],
    extra_headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Build an API Gateway Lambda proxy integration response dictionary."""
    headers = get_cors_headers()
    if extra_headers:
        headers.update(extra_headers)

    return {
        "statusCode": status_code,
        "headers": headers,
        "body": json.dumps(body, cls=DecimalEncoder),
    }


def success_response(data: Any, status_code: int = 200) -> dict[str, Any]:
    """Build a standardized success JSON response."""
    return build_response(
        status_code=status_code,
        body={
            "status": "success",
            "data": data,
        },
    )


def error_response(
    message: str,
    status_code: int = 500,
    error_code: str | None = None,
) -> dict[str, Any]:
    """Build a standardized error JSON response."""
    payload: dict[str, Any] = {
        "status": "error",
        "error": {
            "message": message,
        },
    }
    if error_code:
        payload["error"]["code"] = error_code

    return build_response(status_code=status_code, body=payload)
