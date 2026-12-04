"""Database seeding script for the Serverless Resume API.

Reads resume data from src/resume.json and stores each section into
Amazon DynamoDB using the single-table design (PK = RESUME#PROFILE).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import boto3

# Ensure project root is on sys.path when executed as `python scripts/seed_database.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database import PK_RESUME_PROFILE, VALID_SECTIONS, ResumeRepository  # noqa: E402

DEFAULT_RESUME_PATH = PROJECT_ROOT / "src" / "resume.json"


def load_resume_data(file_path: Path) -> dict[str, Any]:
    """Load and validate resume JSON data from disk."""
    if not file_path.exists():
        raise FileNotFoundError(f"Resume JSON file not found: {file_path}")

    with file_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)

    if not isinstance(data, dict):
        raise ValueError("Resume JSON root must be an object.")

    return data


def seed_resume(
    resume_data: dict[str, Any],
    table_name: str,
    region_name: str | None = None,
    dry_run: bool = False,
) -> list[str]:
    """Seed all valid resume sections into the target DynamoDB table."""
    seeded_sections: list[str] = []

    if dry_run:
        for section in VALID_SECTIONS:
            key = section.lower()
            if key in resume_data:
                print(
                    f"[DRY-RUN] Would PutItem PK={PK_RESUME_PROFILE} SK={section} "
                    f"into table '{table_name}'"
                )
                seeded_sections.append(section)
        return seeded_sections

    dynamodb = (
        boto3.resource("dynamodb", region_name=region_name)
        if region_name
        else boto3.resource("dynamodb")
    )
    table = dynamodb.Table(table_name)
    repository = ResumeRepository(table=table, table_name=table_name)

    for section in VALID_SECTIONS:
        key = section.lower()
        if key not in resume_data:
            print(f"[SKIP] Section '{key}' not present in resume JSON.")
            continue

        repository.put_section(section, resume_data[key])
        print(f"[OK] Seeded PK={PK_RESUME_PROFILE} SK={section} into '{table_name}'")
        seeded_sections.append(section)

    return seeded_sections


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for the seeding script."""
    parser = argparse.ArgumentParser(
        description="Seed Amazon DynamoDB with sample resume data from JSON."
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=DEFAULT_RESUME_PATH,
        help="Path to resume JSON file (default: src/resume.json)",
    )
    parser.add_argument(
        "--table-name",
        default=os.environ.get("RESUME_TABLE_NAME", "ServerlessResumeTable"),
        help="Target DynamoDB table name (default: RESUME_TABLE_NAME or ServerlessResumeTable)",
    )
    parser.add_argument(
        "--region",
        default=os.environ.get("AWS_REGION"),
        help="Optional AWS region override",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview items to be written without calling DynamoDB",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for seeding DynamoDB."""
    args = parse_args(argv)
    try:
        resume_data = load_resume_data(args.file)
        seeded = seed_resume(
            resume_data=resume_data,
            table_name=args.table_name,
            region_name=args.region,
            dry_run=args.dry_run,
        )
        print(f"Completed seeding {len(seeded)} section(s).")
        return 0
    except Exception as exc:
        print(f"[ERROR] Seeding failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
