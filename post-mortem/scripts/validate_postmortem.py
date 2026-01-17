#!/usr/bin/env python3
"""
Post-Mortem Document Validator

Validates post-mortem documents against the format specification.
Can also generate the next available ID for new reports.

Usage:
    python validate_postmortem.py <file_path>
    python validate_postmortem.py --check-id <directory>
"""

import argparse
import re
import sys
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional

try:
    import yaml
except ImportError:
    print("Error: PyYAML is required. Install with: pip install pyyaml")
    sys.exit(1)


# Valid enum values
VALID_SEVERITIES = {"P0", "P1", "P2", "P3", "P4"}
VALID_STATUSES = {"draft", "review", "final"}
VALID_ROOT_CAUSE_CATEGORIES = {
    "code-bug",
    "process-change",
    "scaling-issue",
    "architectural-misalignment",
    "dependency-failure",
    "observability-gap",
    "configuration-error",
    "human-error-systemic",
}

# Required frontmatter fields
REQUIRED_FIELDS = [
    "id",
    "title",
    "date",
    "severity",
    "status",
    "components",
    "tags",
    "root_cause_category",
]

# Required sections in the markdown body
REQUIRED_SECTIONS = [
    "Executive Summary",
    "Timeline",
    "Impact Assessment",
    "Root Cause Analysis",
    "Lessons Learned",
    "Corrective Actions",
]

# ID pattern
ID_PATTERN = re.compile(r"^PM-(\d{4})-(\d{4})$")


class ValidationError:
    def __init__(self, message: str, severity: str = "error"):
        self.message = message
        self.severity = severity  # "error" or "warning"

    def __str__(self):
        prefix = "ERROR" if self.severity == "error" else "WARNING"
        return f"[{prefix}] {self.message}"


def parse_frontmatter(content: str) -> tuple[Optional[dict], str]:
    """Extract YAML frontmatter and markdown body from content."""
    if not content.startswith("---"):
        return None, content

    parts = content.split("---", 2)
    if len(parts) < 3:
        return None, content

    try:
        frontmatter = yaml.safe_load(parts[1])
        body = parts[2].strip()
        return frontmatter, body
    except yaml.YAMLError as e:
        return None, content


def validate_id(id_value: str) -> list[ValidationError]:
    """Validate the ID format."""
    errors = []
    if not id_value:
        errors.append(ValidationError("ID is missing"))
        return errors

    match = ID_PATTERN.match(id_value)
    if not match:
        errors.append(
            ValidationError(f"ID '{id_value}' does not match pattern PM-YYYY-NNNN")
        )
    return errors


def validate_date(date_value) -> list[ValidationError]:
    """Validate the date format."""
    errors = []
    if date_value is None:
        errors.append(ValidationError("Date is missing"))
        return errors

    # Handle datetime.date objects from YAML
    if isinstance(date_value, datetime):
        return errors
    if hasattr(date_value, "isoformat"):
        return errors

    # Handle string dates
    if isinstance(date_value, str):
        try:
            datetime.strptime(date_value, "%Y-%m-%d")
        except ValueError:
            errors.append(
                ValidationError(
                    f"Date '{date_value}' is not in ISO 8601 format (YYYY-MM-DD)"
                )
            )
    else:
        errors.append(
            ValidationError(f"Date must be a string in YYYY-MM-DD format, got {type(date_value)}")
        )

    return errors


def validate_frontmatter(frontmatter: dict) -> list[ValidationError]:
    """Validate all frontmatter fields."""
    errors = []

    # Check required fields
    for field in REQUIRED_FIELDS:
        if field not in frontmatter:
            errors.append(ValidationError(f"Required field '{field}' is missing"))

    if not frontmatter:
        return errors

    # Validate specific fields
    if "id" in frontmatter:
        errors.extend(validate_id(frontmatter["id"]))

    if "date" in frontmatter:
        errors.extend(validate_date(frontmatter["date"]))

    if "severity" in frontmatter:
        if frontmatter["severity"] not in VALID_SEVERITIES:
            errors.append(
                ValidationError(
                    f"Invalid severity '{frontmatter['severity']}'. "
                    f"Must be one of: {', '.join(sorted(VALID_SEVERITIES))}"
                )
            )

    if "status" in frontmatter:
        if frontmatter["status"] not in VALID_STATUSES:
            errors.append(
                ValidationError(
                    f"Invalid status '{frontmatter['status']}'. "
                    f"Must be one of: {', '.join(sorted(VALID_STATUSES))}"
                )
            )

    if "root_cause_category" in frontmatter:
        if frontmatter["root_cause_category"] not in VALID_ROOT_CAUSE_CATEGORIES:
            errors.append(
                ValidationError(
                    f"Invalid root_cause_category '{frontmatter['root_cause_category']}'. "
                    f"Must be one of: {', '.join(sorted(VALID_ROOT_CAUSE_CATEGORIES))}"
                )
            )

    if "title" in frontmatter:
        title = frontmatter["title"]
        if len(title) > 100:
            errors.append(
                ValidationError(
                    f"Title exceeds 100 characters ({len(title)} chars)",
                    severity="warning"
                )
            )

    if "components" in frontmatter:
        if not isinstance(frontmatter["components"], list):
            errors.append(ValidationError("Components must be a list"))
        elif len(frontmatter["components"]) == 0:
            errors.append(
                ValidationError("Components list is empty", severity="warning")
            )

    if "tags" in frontmatter:
        if not isinstance(frontmatter["tags"], list):
            errors.append(ValidationError("Tags must be a list"))

    return errors


def validate_body(body: str) -> list[ValidationError]:
    """Validate the markdown body structure."""
    errors = []

    # Check for required sections
    for section in REQUIRED_SECTIONS:
        pattern = rf"^##\s+{re.escape(section)}"
        if not re.search(pattern, body, re.MULTILINE):
            errors.append(ValidationError(f"Required section '{section}' is missing"))

    # Check for at least one lesson tag
    lesson_pattern = r"<lesson\s+category=[\"'][^\"']+[\"']>"
    if not re.search(lesson_pattern, body):
        errors.append(
            ValidationError(
                "No <lesson> tags found. At least one lesson is required.",
                severity="warning"
            )
        )

    # Check for corrective actions table
    if "| ID |" not in body and "| Action |" not in body:
        errors.append(
            ValidationError(
                "Corrective Actions table not found or malformed",
                severity="warning"
            )
        )

    return errors


def calculate_content_hash(body: str) -> str:
    """Calculate hash of lessons and actions for conflict detection."""
    # Extract lessons
    lessons = re.findall(r"<lesson[^>]*>(.*?)</lesson>", body, re.DOTALL)

    # Extract action items from table (simplified)
    actions = re.findall(r"\|\s*\d+\s*\|([^|]+)\|", body)

    content = "".join(lessons) + "".join(actions)
    content = re.sub(r"\s+", " ", content).strip()

    return hashlib.sha256(content.encode()).hexdigest()[:12]


def get_next_id(directory: Path) -> str:
    """Generate the next available ID based on existing files."""
    current_year = datetime.now().year
    max_number = 0

    for file in directory.glob("*.md"):
        content = file.read_text()
        frontmatter, _ = parse_frontmatter(content)
        if frontmatter and "id" in frontmatter:
            match = ID_PATTERN.match(frontmatter["id"])
            if match:
                year = int(match.group(1))
                number = int(match.group(2))
                if year == current_year and number > max_number:
                    max_number = number

    next_number = max_number + 1
    return f"PM-{current_year}-{next_number:04d}"


def validate_file(file_path: Path) -> list[ValidationError]:
    """Validate a single post-mortem file."""
    errors = []

    if not file_path.exists():
        errors.append(ValidationError(f"File not found: {file_path}"))
        return errors

    content = file_path.read_text()
    frontmatter, body = parse_frontmatter(content)

    if frontmatter is None:
        errors.append(ValidationError("Could not parse YAML frontmatter"))
        return errors

    errors.extend(validate_frontmatter(frontmatter))
    errors.extend(validate_body(body))

    return errors


def main():
    parser = argparse.ArgumentParser(
        description="Validate post-mortem documents"
    )
    parser.add_argument(
        "path",
        help="Path to post-mortem file or directory"
    )
    parser.add_argument(
        "--check-id",
        action="store_true",
        help="Generate next available ID for the directory"
    )
    parser.add_argument(
        "--hash",
        action="store_true",
        help="Calculate and display content hash"
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Only output errors, no success messages"
    )

    args = parser.parse_args()
    path = Path(args.path)

    if args.check_id:
        if not path.is_dir():
            print(f"Error: {path} is not a directory", file=sys.stderr)
            sys.exit(1)
        next_id = get_next_id(path)
        print(next_id)
        sys.exit(0)

    if path.is_file():
        files = [path]
    elif path.is_dir():
        files = list(path.glob("*.md"))
    else:
        print(f"Error: {path} not found", file=sys.stderr)
        sys.exit(1)

    total_errors = 0
    total_warnings = 0

    for file in files:
        errors = validate_file(file)

        if errors or not args.quiet:
            print(f"\n=== {file.name} ===")

        if args.hash and file.exists():
            content = file.read_text()
            _, body = parse_frontmatter(content)
            print(f"Content Hash: {calculate_content_hash(body)}")

        if errors:
            for error in errors:
                print(f"  {error}")
                if error.severity == "error":
                    total_errors += 1
                else:
                    total_warnings += 1
        elif not args.quiet:
            print("  Valid")

    print(f"\n--- Summary ---")
    print(f"Files checked: {len(files)}")
    print(f"Errors: {total_errors}")
    print(f"Warnings: {total_warnings}")

    sys.exit(1 if total_errors > 0 else 0)


if __name__ == "__main__":
    main()
