"""Unit tests for the local FastAPI server (local_api.py)."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import local_api  # noqa: E402

client = TestClient(local_api.app)
VALID_HEADERS = {"x-api-key": local_api.LOCAL_API_KEY}


def _load_sample_resume() -> dict:
    with open(PROJECT_ROOT / "data" / "resume.json", "r", encoding="utf-8") as fh:
        return json.load(fh)


def test_local_get_full_resume():
    sample = _load_sample_resume()
    response = client.get("/resume", headers=VALID_HEADERS)
    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {"personal", "experience", "education", "skills"}
    assert body["personal"]["full_name"] == sample["personal"]["full_name"]
    assert "PK" not in body["personal"]
    assert "SK" not in body["personal"]


def test_local_get_personal():
    sample = _load_sample_resume()
    response = client.get("/resume/personal", headers=VALID_HEADERS)
    assert response.status_code == 200
    assert response.json()["email"] == sample["personal"]["email"]


def test_local_get_experience():
    sample = _load_sample_resume()
    response = client.get("/resume/experience", headers=VALID_HEADERS)
    assert response.status_code == 200
    assert len(response.json()["items"]) == len(sample["experience"]["items"])


def test_local_get_education():
    response = client.get("/resume/education", headers=VALID_HEADERS)
    assert response.status_code == 200
    body = response.json()
    assert "items" in body
    assert "certifications" in body


def test_local_get_skills():
    response = client.get("/resume/skills", headers=VALID_HEADERS)
    assert response.status_code == 200
    assert "Python" in response.json()["programming_languages"]


def test_local_missing_api_key_returns_403():
    response = client.get("/resume")
    assert response.status_code == 403


def test_local_invalid_api_key_returns_403():
    response = client.get("/resume/personal", headers={"x-api-key": "wrong-key"})
    assert response.status_code == 403


def test_local_missing_section_data_returns_404():
    with patch.object(local_api, "load_resume_data", return_value={"personal": {"full_name": "Test"}}):
        response = client.get("/resume/skills", headers=VALID_HEADERS)
    assert response.status_code == 404


def test_local_missing_data_file_returns_404(tmp_path):
    missing_file = tmp_path / "does_not_exist.json"
    with patch.object(local_api, "DATA_FILE", missing_file):
        response = client.get("/resume", headers=VALID_HEADERS)
    assert response.status_code == 404


def test_local_unknown_endpoint_returns_404():
    response = client.get("/resume/unknown", headers=VALID_HEADERS)
    assert response.status_code == 404
