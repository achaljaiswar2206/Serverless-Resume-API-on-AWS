"""Local unit tests for the Serverless Resume API Lambda handler.

Uses unittest.mock to simulate Amazon DynamoDB responses so tests run
offline without AWS credentials.
"""

import json
import sys
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add the lambda/ directory to sys.path so we can import resume_handler
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "lambda"))

import resume_handler  # noqa: E402


def _load_sample_resume() -> dict:
    with open(PROJECT_ROOT / "data" / "resume.json", "r", encoding="utf-8") as fh:
        return json.load(fh)


def _make_mock_table(sample_data: dict) -> MagicMock:
    """Create a mock DynamoDB Table backed by data/resume.json."""
    items_by_sk = {
        "PERSONAL": sample_data["personal"],
        "EXPERIENCE": sample_data["experience"],
        "EDUCATION": sample_data["education"],
        "SKILLS": sample_data["skills"],
    }

    mock_table = MagicMock()

    def fake_get_item(Key):  # noqa: N803 (matches boto3 signature)
        sk = Key.get("SK")
        if Key.get("PK") == "PROFILE" and sk in items_by_sk:
            return {"Item": items_by_sk[sk]}
        return {}

    def fake_query(**kwargs):
        return {"Items": list(items_by_sk.values())}

    mock_table.get_item.side_effect = fake_get_item
    mock_table.query.side_effect = fake_query
    return mock_table


def test_get_full_resume():
    sample = _load_sample_resume()
    mock_table = _make_mock_table(sample)

    with patch.object(resume_handler, "get_dynamodb_table", return_value=mock_table):
        response = resume_handler.lambda_handler(
            {"httpMethod": "GET", "path": "/resume"},
            None,
        )

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert set(body.keys()) == {"personal", "experience", "education", "skills"}
    assert body["personal"]["full_name"] == sample["personal"]["full_name"]
    assert "PK" not in body["personal"]
    assert "SK" not in body["personal"]


def test_get_personal_section():
    sample = _load_sample_resume()
    mock_table = _make_mock_table(sample)

    with patch.object(resume_handler, "get_dynamodb_table", return_value=mock_table):
        response = resume_handler.lambda_handler(
            {"httpMethod": "GET", "path": "/resume/personal"},
            None,
        )

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body["email"] == sample["personal"]["email"]
    assert "summary" in body


def test_get_experience_section():
    sample = _load_sample_resume()
    mock_table = _make_mock_table(sample)

    with patch.object(resume_handler, "get_dynamodb_table", return_value=mock_table):
        response = resume_handler.lambda_handler(
            {"httpMethod": "GET", "path": "/resume/experience"},
            None,
        )

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert len(body["items"]) == len(sample["experience"]["items"])


def test_get_education_section():
    sample = _load_sample_resume()
    mock_table = _make_mock_table(sample)

    with patch.object(resume_handler, "get_dynamodb_table", return_value=mock_table):
        response = resume_handler.lambda_handler(
            {"httpMethod": "GET", "path": "/resume/education"},
            None,
        )

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert "items" in body
    assert "certifications" in body


def test_get_skills_section():
    sample = _load_sample_resume()
    mock_table = _make_mock_table(sample)

    with patch.object(resume_handler, "get_dynamodb_table", return_value=mock_table):
        response = resume_handler.lambda_handler(
            {"httpMethod": "GET", "path": "/resume/skills"},
            None,
        )

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert "Python" in body["programming_languages"]
    assert "AWS Lambda" in body["aws_services"]


def test_missing_section_returns_404():
    mock_table = MagicMock()
    mock_table.get_item.return_value = {}

    with patch.object(resume_handler, "get_dynamodb_table", return_value=mock_table):
        response = resume_handler.lambda_handler(
            {"httpMethod": "GET", "path": "/resume/skills"},
            None,
        )

    assert response["statusCode"] == 404
    body = json.loads(response["body"])
    assert "error" in body


def test_empty_full_resume_returns_404():
    mock_table = MagicMock()
    mock_table.get_item.return_value = {}
    mock_table.query.return_value = {"Items": []}

    with patch.object(resume_handler, "get_dynamodb_table", return_value=mock_table):
        response = resume_handler.lambda_handler(
            {"httpMethod": "GET", "path": "/resume"},
            None,
        )

    assert response["statusCode"] == 404


def test_unknown_route_returns_404():
    mock_table = MagicMock()

    with patch.object(resume_handler, "get_dynamodb_table", return_value=mock_table):
        response = resume_handler.lambda_handler(
            {"httpMethod": "GET", "path": "/resume/unknown"},
            None,
        )

    assert response["statusCode"] == 404


def test_unsupported_method_returns_405():
    response = resume_handler.lambda_handler(
        {"httpMethod": "POST", "path": "/resume"},
        None,
    )

    assert response["statusCode"] == 405
    body = json.loads(response["body"])
    assert "not allowed" in body["error"].lower()


def test_dynamodb_error_returns_500():
    mock_table = MagicMock()
    mock_table.get_item.side_effect = RuntimeError("DynamoDB connection failed")

    with patch.object(resume_handler, "get_dynamodb_table", return_value=mock_table):
        response = resume_handler.lambda_handler(
            {"httpMethod": "GET", "path": "/resume/personal"},
            None,
        )

    assert response["statusCode"] == 500
    body = json.loads(response["body"])
    assert "internal server error" in body["error"].lower()


def test_decimal_serialization():
    mock_table = MagicMock()
    mock_table.get_item.return_value = {
        "Item": {
            "PK": "PROFILE",
            "SK": "EDUCATION",
            "gpa": Decimal("3.8"),
            "graduation_year": Decimal("2026"),
        }
    }

    with patch.object(resume_handler, "get_dynamodb_table", return_value=mock_table):
        response = resume_handler.lambda_handler(
            {"httpMethod": "GET", "path": "/resume/education"},
            None,
        )

    assert response["statusCode"] == 200
    body = json.loads(response["body"])
    assert body["gpa"] == 3.8
    assert body["graduation_year"] == 2026
