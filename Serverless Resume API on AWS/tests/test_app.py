"""Unit tests for AWS Lambda handler, routing, and response formatting."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import boto3
import pytest
from moto import mock_aws

from scripts.seed_database import load_resume_data, seed_resume
from src.app import handle_request, lambda_handler
from src.database import DatabaseError, ResumeRepository

SAMPLE_RESUME_PATH = Path(__file__).resolve().parent.parent / "src" / "resume.json"


def make_api_event(path: str, method: str = "GET", stage: str = "prod") -> dict[str, Any]:
    """Construct a minimal API Gateway Lambda proxy event."""
    return {
        "resource": path,
        "path": path,
        "httpMethod": method,
        "headers": {"Accept": "application/json", "x-api-key": "test-key"},
        "requestContext": {
            "stage": stage,
            "requestId": "test-req-123",
        },
        "body": None,
        "isBase64Encoded": False,
    }


@pytest.fixture()
def seeded_repo(monkeypatch: pytest.MonkeyPatch):
    """Create a Moto-backed ResumeRepository seeded with src/resume.json."""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("RESUME_TABLE_NAME", "ServerlessResumeTable")

    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        table = dynamodb.create_table(
            TableName="ServerlessResumeTable",
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()
        resume_data = load_resume_data(SAMPLE_RESUME_PATH)
        seed_resume(resume_data, table_name="ServerlessResumeTable", region_name="us-east-1")
        yield ResumeRepository(table=table, table_name="ServerlessResumeTable")


@pytest.mark.parametrize(
    ("path", "expected_key"),
    [
        ("/resume/personal", "full_name"),
        ("/resume/experience", None),
        ("/resume/education", None),
        ("/resume/skills", "skills"),
        ("/resume/projects", None),
        ("/resume/certifications", None),
    ],
)
def test_section_endpoints_return_200(seeded_repo, path: str, expected_key: str | None) -> None:
    """Verify all six section GET endpoints return 200 and valid JSON payload."""
    event = make_api_event(path)
    response = handle_request(event, repository=seeded_repo)

    assert response["statusCode"] == 200
    assert response["headers"]["Content-Type"] == "application/json"
    assert response["headers"]["Access-Control-Allow-Origin"] == "*"

    body = json.loads(response["body"])
    assert body["status"] == "success"
    assert "data" in body
    if expected_key:
        assert expected_key in body["data"]


def test_full_resume_endpoint_returns_200(seeded_repo) -> None:
    """Verify GET /resume returns all six resume sections."""
    event = make_api_event("/resume")
    response = handle_request(event, repository=seeded_repo)

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body["status"] == "success"
    assert set(body["data"].keys()) == {
        "personal",
        "experience",
        "education",
        "skills",
        "projects",
        "certifications",
    }


def test_stage_prefixed_path_is_normalized(seeded_repo) -> None:
    """Verify stage-prefixed paths like /prod/resume/skills resolve correctly."""
    event = make_api_event("/prod/resume/skills", stage="prod")
    response = handle_request(event, repository=seeded_repo)

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body["status"] == "success"
    assert "Python" in body["data"]["skills"]


def test_invalid_route_returns_404(seeded_repo) -> None:
    """Verify unknown routes return HTTP 404 with structured error JSON."""
    event = make_api_event("/resume/nonexistent")
    response = handle_request(event, repository=seeded_repo)

    assert response["statusCode"] == 404
    body = json.loads(response["body"])
    assert body["status"] == "error"
    assert body["error"]["code"] == "ROUTE_NOT_FOUND"


def test_unsupported_http_method_returns_405(seeded_repo) -> None:
    """Verify non-GET methods (e.g., POST) return HTTP 405."""
    event = make_api_event("/resume/personal", method="POST")
    response = handle_request(event, repository=seeded_repo)

    assert response["statusCode"] == 405
    body = json.loads(response["body"])
    assert body["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_options_cors_preflight_returns_200(seeded_repo) -> None:
    """Verify OPTIONS preflight returns 200 with CORS headers."""
    event = make_api_event("/resume/personal", method="OPTIONS")
    response = handle_request(event, repository=seeded_repo)

    assert response["statusCode"] == 200
    assert "GET,OPTIONS" in response["headers"]["Access-Control-Allow-Methods"]


def test_missing_record_returns_404(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify missing DynamoDB record returns HTTP 404."""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("RESUME_TABLE_NAME", "ServerlessResumeTable")

    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        table = dynamodb.create_table(
            TableName="ServerlessResumeTable",
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()
        repo = ResumeRepository(table=table, table_name="ServerlessResumeTable")
        response = handle_request(make_api_event("/resume/education"), repository=repo)

    assert response["statusCode"] == 404
    body = json.loads(response["body"])
    assert body["status"] == "error"
    assert body["error"]["code"] == "NOT_FOUND"


def test_database_error_returns_500() -> None:
    """Verify DatabaseError returns HTTP 500 without leaking internal details."""
    mock_repo = MagicMock(spec=ResumeRepository)
    mock_repo.get_section.side_effect = DatabaseError("Connection failed")

    response = handle_request(make_api_event("/resume/skills"), repository=mock_repo)

    assert response["statusCode"] == 500
    body = json.loads(response["body"])
    assert body["status"] == "error"
    assert body["error"]["code"] == "DATABASE_ERROR"


def test_decimal_values_serialize_cleanly() -> None:
    """Verify DynamoDB Decimal numbers serialize to JSON int/float properly."""
    mock_repo = MagicMock(spec=ResumeRepository)
    mock_repo.get_section.return_value = [
        {"institution": "Sample Univ", "graduation_year": Decimal("2020"), "gpa": Decimal("3.9")}
    ]

    response = handle_request(make_api_event("/resume/education"), repository=mock_repo)
    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body["data"][0]["graduation_year"] == 2020
    assert body["data"][0]["gpa"] == 3.9


def test_lambda_handler_entrypoint_with_moto(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify the top-level lambda_handler delegates and returns 200 end-to-end."""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("RESUME_TABLE_NAME", "ServerlessResumeTable")

    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        table = dynamodb.create_table(
            TableName="ServerlessResumeTable",
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()
        resume_data = load_resume_data(SAMPLE_RESUME_PATH)
        seed_resume(resume_data, table_name="ServerlessResumeTable", region_name="us-east-1")

        event_path = Path(__file__).resolve().parent.parent / "events" / "api_event.json"
        event = json.loads(event_path.read_text(encoding="utf-8"))
        response = lambda_handler(event, None)

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body["status"] == "success"
    assert body["data"]["email"] == resume_data["personal"]["email"]
