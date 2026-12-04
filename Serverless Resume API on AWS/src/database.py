"""Amazon DynamoDB data access layer for the Serverless Resume API."""

from __future__ import annotations

import logging
import os
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import BotoCoreError, ClientError

logger = logging.getLogger(__name__)

PK_RESUME_PROFILE = "RESUME#PROFILE"

VALID_SECTIONS: tuple[str, ...] = (
    "PERSONAL",
    "EXPERIENCE",
    "EDUCATION",
    "SKILLS",
    "PROJECTS",
    "CERTIFICATIONS",
)


class DatabaseError(Exception):
    """Raised when an unexpected DynamoDB error occurs."""


class RecordNotFoundError(Exception):
    """Raised when a requested resume record does not exist in DynamoDB."""


class InvalidSectionError(ValueError):
    """Raised when an unsupported resume section key is requested."""


def get_table_name() -> str:
    """Resolve the DynamoDB table name from environment variables."""
    table_name = os.environ.get("RESUME_TABLE_NAME", "ServerlessResumeTable").strip()
    if not table_name:
        raise DatabaseError("RESUME_TABLE_NAME environment variable is empty.")
    return table_name


class ResumeRepository:
    """Repository encapsulating single-table DynamoDB operations for resume data."""

    def __init__(self, table: Any | None = None, table_name: str | None = None) -> None:
        self._table_name = table_name or get_table_name()
        self._table = table

    @property
    def table(self) -> Any:
        """Lazily initialize and return the boto3 DynamoDB Table resource."""
        if self._table is None:
            dynamodb = boto3.resource("dynamodb")
            self._table = dynamodb.Table(self._table_name)
        return self._table

    @staticmethod
    def validate_section(section: str) -> str:
        """Validate and normalize a resume section sort key."""
        if not section or not isinstance(section, str):
            raise InvalidSectionError("Section name must be a non-empty string.")
        normalized = section.strip().upper()
        if normalized not in VALID_SECTIONS:
            raise InvalidSectionError(
                f"Invalid section '{section}'. Expected one of: {', '.join(VALID_SECTIONS)}."
            )
        return normalized

    def get_section(self, section: str) -> Any:
        """Retrieve a single resume section from DynamoDB using GetItem."""
        normalized_sk = self.validate_section(section)
        try:
            response = self.table.get_item(
                Key={"PK": PK_RESUME_PROFILE, "SK": normalized_sk}
            )
        except (ClientError, BotoCoreError) as exc:
            logger.exception(
                "DynamoDB GetItem failed",
                extra={"table_name": self._table_name, "sk": normalized_sk},
            )
            raise DatabaseError(f"Failed to retrieve section '{normalized_sk}'.") from exc

        item = response.get("Item")
        if not item or "data" not in item:
            raise RecordNotFoundError(
                f"Resume section '{normalized_sk}' was not found."
            )

        return item["data"]

    def get_full_resume(self) -> dict[str, Any]:
        """Retrieve all resume sections from DynamoDB using Query."""
        try:
            items: list[dict[str, Any]] = []
            query_kwargs: dict[str, Any] = {
                "KeyConditionExpression": Key("PK").eq(PK_RESUME_PROFILE)
            }

            while True:
                response = self.table.query(**query_kwargs)
                items.extend(response.get("Items", []))
                last_key = response.get("LastEvaluatedKey")
                if not last_key:
                    break
                query_kwargs["ExclusiveStartKey"] = last_key

        except (ClientError, BotoCoreError) as exc:
            logger.exception(
                "DynamoDB Query failed",
                extra={"table_name": self._table_name, "pk": PK_RESUME_PROFILE},
            )
            raise DatabaseError("Failed to query complete resume.") from exc

        if not items:
            raise RecordNotFoundError("Complete resume profile was not found.")

        resume_by_sk: dict[str, Any] = {}
        for item in items:
            sk = item.get("SK")
            if sk in VALID_SECTIONS and "data" in item:
                resume_by_sk[sk.lower()] = item["data"]

        if not resume_by_sk:
            raise RecordNotFoundError("No valid resume sections found in database.")

        ordered_resume: dict[str, Any] = {}
        for section in VALID_SECTIONS:
            key = section.lower()
            if key in resume_by_sk:
                ordered_resume[key] = resume_by_sk[key]

        return ordered_resume

    def put_section(self, section: str, data: Any) -> dict[str, Any]:
        """Store or overwrite a single resume section in DynamoDB using PutItem."""
        normalized_sk = self.validate_section(section)
        item = {
            "PK": PK_RESUME_PROFILE,
            "SK": normalized_sk,
            "section": normalized_sk.lower(),
            "data": data,
        }
        try:
            self.table.put_item(Item=item)
        except (ClientError, BotoCoreError) as exc:
            logger.exception(
                "DynamoDB PutItem failed",
                extra={"table_name": self._table_name, "sk": normalized_sk},
            )
            raise DatabaseError(f"Failed to store section '{normalized_sk}'.") from exc

        return item
