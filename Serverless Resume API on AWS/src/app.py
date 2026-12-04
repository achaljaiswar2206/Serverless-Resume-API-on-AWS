"""AWS Lambda handler and routing logic for the Serverless Resume REST API."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any

from src.database import (
    DatabaseError,
    InvalidSectionError,
    RecordNotFoundError,
    ResumeRepository,
)
from src.response import error_response, success_response

SECTION_ROUTES: dict[str, str] = {
    "/resume/personal": "PERSONAL",
    "/resume/experience": "EXPERIENCE",
    "/resume/education": "EDUCATION",
    "/resume/skills": "SKILLS",
    "/resume/projects": "PROJECTS",
    "/resume/certifications": "CERTIFICATIONS",
}

FULL_RESUME_ROUTE = "/resume"


class StructuredJsonFormatter(logging.Formatter):
    """Format log records as single-line JSON for Amazon CloudWatch."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for attr in ("request_id", "http_method", "path", "status_code", "table_name", "pk", "sk"):
            value = getattr(record, attr, None)
            if value is not None:
                log_entry[attr] = value

        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_entry)


def configure_logging() -> logging.Logger:
    """Configure root structured JSON logging for the Lambda runtime."""
    log_level_name = os.environ.get("LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, log_level_name, logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    if not root_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(StructuredJsonFormatter())
        root_logger.addHandler(handler)
    else:
        for handler in root_logger.handlers:
            handler.setFormatter(StructuredJsonFormatter())

    return logging.getLogger(__name__)


logger = configure_logging()


def normalize_path(raw_path: str | None, stage: str | None = None) -> str:
    """Normalize an API Gateway request path by stripping stage prefix and trailing slash."""
    if not raw_path or not isinstance(raw_path, str):
        return "/"

    path = raw_path.strip()
    if stage:
        stage_prefix = f"/{stage.strip('/')}"
        if path == stage_prefix:
            path = "/"
        elif path.startswith(f"{stage_prefix}/"):
            path = path[len(stage_prefix):]

    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")

    return path or "/"


def extract_request_metadata(event: dict[str, Any], context: Any) -> tuple[str, str, str]:
    """Extract HTTP method, normalized path, and request ID from API Gateway event."""
    request_context = event.get("requestContext") or {}
    stage = request_context.get("stage")
    http_method = (event.get("httpMethod") or "").upper()
    raw_path = event.get("path") or event.get("resource") or "/"
    normalized_path = normalize_path(raw_path, stage=stage)
    request_id = (
        getattr(context, "aws_request_id", None)
        or request_context.get("requestId")
        or "local-request"
    )
    return http_method, normalized_path, request_id


def handle_request(
    event: dict[str, Any],
    context: Any = None,
    repository: ResumeRepository | None = None,
) -> dict[str, Any]:
    """Route an API Gateway proxy event and return an HTTP response."""
    if not isinstance(event, dict):
        return error_response("Invalid event payload.", status_code=400, error_code="BAD_REQUEST")

    http_method, path, request_id = extract_request_metadata(event, context)

    logger.info(
        "Incoming API request",
        extra={"request_id": request_id, "http_method": http_method, "path": path},
    )

    if http_method == "OPTIONS":
        return success_response({"message": "CORS preflight OK"}, status_code=200)

    if http_method != "GET":
        return error_response(
            f"HTTP method '{http_method or 'UNKNOWN'}' is not allowed.",
            status_code=405,
            error_code="METHOD_NOT_ALLOWED",
        )

    repo = repository or ResumeRepository()

    try:
        if path == FULL_RESUME_ROUTE:
            data = repo.get_full_resume()
            response = success_response(data, status_code=200)
        elif path in SECTION_ROUTES:
            section_sk = SECTION_ROUTES[path]
            data = repo.get_section(section_sk)
            response = success_response(data, status_code=200)
        else:
            response = error_response(
                f"Resource '{path}' not found.",
                status_code=404,
                error_code="ROUTE_NOT_FOUND",
            )
    except RecordNotFoundError as exc:
        logger.warning(
            str(exc),
            extra={"request_id": request_id, "http_method": http_method, "path": path},
        )
        response = error_response(str(exc), status_code=404, error_code="NOT_FOUND")
    except InvalidSectionError as exc:
        logger.warning(
            str(exc),
            extra={"request_id": request_id, "http_method": http_method, "path": path},
        )
        response = error_response(str(exc), status_code=400, error_code="BAD_REQUEST")
    except DatabaseError as exc:
        logger.error(
            str(exc),
            extra={"request_id": request_id, "http_method": http_method, "path": path},
        )
        response = error_response(
            "A database error occurred while retrieving resume data.",
            status_code=500,
            error_code="DATABASE_ERROR",
        )
    except Exception:
        logger.exception(
            "Unhandled exception while processing request",
            extra={"request_id": request_id, "http_method": http_method, "path": path},
        )
        response = error_response(
            "An unexpected internal server error occurred.",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR",
        )

    logger.info(
        "Completed API request",
        extra={
            "request_id": request_id,
            "http_method": http_method,
            "path": path,
            "status_code": response["statusCode"],
        },
    )
    return response


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """AWS Lambda entrypoint."""
    return handle_request(event, context)
