"""Unit tests for the DynamoDB data access layer using Moto."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from scripts.seed_database import load_resume_data, seed_resume
from src.database import (
    PK_RESUME_PROFILE,
    DatabaseError,
    InvalidSectionError,
    RecordNotFoundError,
    ResumeRepository,
)

SAMPLE_RESUME_PATH = Path(__file__).resolve().parent.parent / "src" / "resume.json"


@pytest.fixture()
def aws_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    """Provide dummy AWS credentials for Moto so no real AWS calls occur."""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_SECURITY_TOKEN", "testing")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("RESUME_TABLE_NAME", "ServerlessResumeTable")


@pytest.fixture()
def dynamodb_table(aws_credentials: None):
    """Create a mocked ServerlessResumeTable in Moto."""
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
        yield table


def test_put_and_get_section_success(dynamodb_table) -> None:
    """Verify PutItem and GetItem store and retrieve a section accurately."""
    repo = ResumeRepository(table=dynamodb_table, table_name="ServerlessResumeTable")
    payload = {"full_name": "Sample User", "title": "Cloud Engineer"}

    stored = repo.put_section("PERSONAL", payload)
    assert stored["PK"] == PK_RESUME_PROFILE
    assert stored["SK"] == "PERSONAL"

    retrieved = repo.get_section("personal")
    assert retrieved == payload


def test_get_section_missing_record_raises_not_found(dynamodb_table) -> None:
    """Verify GetItem raises RecordNotFoundError when record does not exist."""
    repo = ResumeRepository(table=dynamodb_table, table_name="ServerlessResumeTable")

    with pytest.raises(RecordNotFoundError):
        repo.get_section("PROJECTS")


def test_get_section_invalid_name_raises_error(dynamodb_table) -> None:
    """Verify unsupported section keys raise InvalidSectionError."""
    repo = ResumeRepository(table=dynamodb_table, table_name="ServerlessResumeTable")

    with pytest.raises(InvalidSectionError):
        repo.get_section("UNKNOWN_SECTION")


def test_get_full_resume_after_seeding(dynamodb_table) -> None:
    """Verify seeding script populates all sections and Query returns complete resume."""
    resume_data = load_resume_data(SAMPLE_RESUME_PATH)
    seeded = seed_resume(resume_data, table_name="ServerlessResumeTable", region_name="us-east-1")

    assert set(seeded) == {
        "PERSONAL",
        "EXPERIENCE",
        "EDUCATION",
        "SKILLS",
        "PROJECTS",
        "CERTIFICATIONS",
    }

    repo = ResumeRepository(table=dynamodb_table, table_name="ServerlessResumeTable")
    full_resume = repo.get_full_resume()

    assert list(full_resume.keys()) == [
        "personal",
        "experience",
        "education",
        "skills",
        "projects",
        "certifications",
    ]
    assert full_resume["personal"]["full_name"] == resume_data["personal"]["full_name"]


def test_get_full_resume_empty_table_raises_not_found(dynamodb_table) -> None:
    """Verify Query on an empty table raises RecordNotFoundError."""
    repo = ResumeRepository(table=dynamodb_table, table_name="ServerlessResumeTable")

    with pytest.raises(RecordNotFoundError):
        repo.get_full_resume()


def test_dynamodb_client_error_raises_database_error() -> None:
    """Verify boto3 ClientError is wrapped in DatabaseError."""
    mock_table = MagicMock()
    mock_table.get_item.side_effect = ClientError(
        error_response={"Error": {"Code": "InternalServerError", "Message": "Boom"}},
        operation_name="GetItem",
    )
    repo = ResumeRepository(table=mock_table, table_name="ServerlessResumeTable")

    with pytest.raises(DatabaseError):
        repo.get_section("PERSONAL")


def test_dynamodb_query_error_raises_database_error() -> None:
    """Verify Query ClientError is wrapped in DatabaseError."""
    mock_table = MagicMock()
    mock_table.query.side_effect = ClientError(
        error_response={"Error": {"Code": "ProvisionedThroughputExceededException", "Message": "Slow down"}},
        operation_name="Query",
    )
    repo = ResumeRepository(table=mock_table, table_name="ServerlessResumeTable")

    with pytest.raises(DatabaseError):
        repo.get_full_resume()
