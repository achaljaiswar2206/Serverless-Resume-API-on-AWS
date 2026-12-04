"""Local FastAPI server for the Serverless Resume API.

Allows running and demonstrating the entire Resume API locally using
data/resume.json without an AWS account, AWS CLI, SAM CLI, or Docker.
"""

import json
import os
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Security, status
from fastapi.security import APIKeyHeader

DATA_FILE = Path(__file__).resolve().parent / "data" / "resume.json"
LOCAL_API_KEY = os.environ.get("LOCAL_API_KEY", "local-dev-key-123")
SECTIONS = ("personal", "experience", "education", "skills")

api_key_header = APIKeyHeader(name="x-api-key", auto_error=False)

app = FastAPI(
    title="Serverless Resume API (Local)",
    description=(
        "Local FastAPI server mirroring the AWS Lambda + API Gateway "
        "Serverless Resume API. Use x-api-key: local-dev-key-123 to authorize."
    ),
    version="1.0.0",
)


def verify_api_key(api_key: str | None = Security(api_key_header)) -> str:
    """Validate the x-api-key header against the configured local API key."""
    expected_key = os.environ.get("LOCAL_API_KEY", LOCAL_API_KEY)
    if not api_key or api_key != expected_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: invalid or missing x-api-key header.",
        )
    return api_key


def load_resume_data(data_file: Path | None = None) -> dict[str, Any]:
    """Load resume JSON data from disk."""
    target_file = data_file or DATA_FILE
    if not target_file.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume data file not found.",
        )
    try:
        with open(target_file, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Invalid JSON in resume data file: {exc}",
        ) from exc

    if not isinstance(data, dict) or not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume data not found.",
        )
    return data


def _clean_section(section: dict[str, Any]) -> dict[str, Any]:
    """Strip internal DynamoDB PK/SK keys so output matches the AWS API."""
    return {k: v for k, v in section.items() if k not in ("PK", "SK")}


def _get_section(section_name: str) -> dict[str, Any]:
    """Retrieve a single resume section or raise 404 if missing."""
    data = load_resume_data()
    section = data.get(section_name)
    if not section:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume section '{section_name}' not found.",
        )
    return _clean_section(section)


@app.get("/", tags=["Health"])
def root() -> dict[str, str]:
    """Friendly root endpoint pointing to interactive Swagger documentation."""
    return {
        "message": "Serverless Resume API (Local Mode)",
        "docs": "/docs",
    }


@app.get("/resume", tags=["Resume"], dependencies=[Depends(verify_api_key)])
def get_full_resume() -> dict[str, Any]:
    """Return the complete resume combining all available sections."""
    data = load_resume_data()
    resume = {
        name: _clean_section(data[name])
        for name in SECTIONS
        if name in data and isinstance(data[name], dict)
    }
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume data not found.",
        )
    return resume


@app.get("/resume/personal", tags=["Resume"], dependencies=[Depends(verify_api_key)])
def get_personal() -> dict[str, Any]:
    """Return personal information and professional summary."""
    return _get_section("personal")


@app.get("/resume/experience", tags=["Resume"], dependencies=[Depends(verify_api_key)])
def get_experience() -> dict[str, Any]:
    """Return work experience items."""
    return _get_section("experience")


@app.get("/resume/education", tags=["Resume"], dependencies=[Depends(verify_api_key)])
def get_education() -> dict[str, Any]:
    """Return education and certifications."""
    return _get_section("education")


@app.get("/resume/skills", tags=["Resume"], dependencies=[Depends(verify_api_key)])
def get_skills() -> dict[str, Any]:
    """Return technical skills."""
    return _get_section("skills")
