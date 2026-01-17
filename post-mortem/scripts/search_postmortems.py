#!/usr/bin/env python3
"""
Post-Mortem Search Tool

Search and filter post-mortem reports by various criteria.

Usage:
    python search_postmortems.py <directory> --tags database,timeout
    python search_postmortems.py <directory> --components auth-service
    python search_postmortems.py <directory> --category code-bug
    python search_postmortems.py <directory> --severity P0,P1
    python search_postmortems.py <directory> --text "memory leak"
    python search_postmortems.py <directory> --format json
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    import yaml
except ImportError:
    print("Error: PyYAML is required. Install with: pip install pyyaml")
    sys.exit(1)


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
    except yaml.YAMLError:
        return None, content


class PostMortem:
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.filename = file_path.name

        content = file_path.read_text()
        self.frontmatter, self.body = parse_frontmatter(content)

        if self.frontmatter:
            self.id = self.frontmatter.get("id", "")
            self.title = self.frontmatter.get("title", "")
            self.date = self.frontmatter.get("date")
            self.severity = self.frontmatter.get("severity", "")
            self.status = self.frontmatter.get("status", "")
            self.components = self.frontmatter.get("components", [])
            self.tags = self.frontmatter.get("tags", [])
            self.root_cause_category = self.frontmatter.get("root_cause_category", "")
        else:
            self.id = ""
            self.title = ""
            self.date = None
            self.severity = ""
            self.status = ""
            self.components = []
            self.tags = []
            self.root_cause_category = ""

    def matches_tags(self, search_tags: list[str]) -> bool:
        """Check if document has any of the search tags."""
        if not search_tags:
            return True
        doc_tags = set(t.lower() for t in self.tags)
        search_set = set(t.lower() for t in search_tags)
        return bool(doc_tags & search_set)

    def matches_components(self, search_components: list[str]) -> bool:
        """Check if document affects any of the search components."""
        if not search_components:
            return True
        doc_components = set(c.lower() for c in self.components)
        search_set = set(c.lower() for c in search_components)
        return bool(doc_components & search_set)

    def matches_category(self, categories: list[str]) -> bool:
        """Check if document matches any of the categories."""
        if not categories:
            return True
        return self.root_cause_category.lower() in [c.lower() for c in categories]

    def matches_severity(self, severities: list[str]) -> bool:
        """Check if document matches any of the severities."""
        if not severities:
            return True
        return self.severity.upper() in [s.upper() for s in severities]

    def matches_status(self, statuses: list[str]) -> bool:
        """Check if document matches any of the statuses."""
        if not statuses:
            return True
        return self.status.lower() in [s.lower() for s in statuses]

    def matches_text(self, search_text: str) -> bool:
        """Full-text search in title and body."""
        if not search_text:
            return True
        search_lower = search_text.lower()
        return (
            search_lower in self.title.lower()
            or search_lower in self.body.lower()
        )

    def matches_date_range(
        self,
        start_date: Optional[datetime],
        end_date: Optional[datetime]
    ) -> bool:
        """Check if document date is within range."""
        if not start_date and not end_date:
            return True

        if not self.date:
            return False

        # Convert to datetime if needed
        if isinstance(self.date, str):
            try:
                doc_date = datetime.strptime(self.date, "%Y-%m-%d")
            except ValueError:
                return False
        elif hasattr(self.date, "year"):
            doc_date = datetime(self.date.year, self.date.month, self.date.day)
        else:
            return False

        if start_date and doc_date < start_date:
            return False
        if end_date and doc_date > end_date:
            return False

        return True

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON output."""
        date_str = ""
        if self.date:
            if hasattr(self.date, "isoformat"):
                date_str = self.date.isoformat()
            else:
                date_str = str(self.date)

        return {
            "id": self.id,
            "title": self.title,
            "date": date_str,
            "severity": self.severity,
            "status": self.status,
            "components": self.components,
            "tags": self.tags,
            "root_cause_category": self.root_cause_category,
            "file": self.filename,
        }

    def to_brief(self) -> str:
        """Brief one-line summary."""
        date_str = str(self.date)[:10] if self.date else "unknown"
        return f"{self.id} [{self.severity}] {self.title} ({date_str})"

    def to_table_row(self) -> list[str]:
        """Return data for table format."""
        date_str = str(self.date)[:10] if self.date else ""
        components = ", ".join(self.components[:2])
        if len(self.components) > 2:
            components += f" +{len(self.components) - 2}"
        title = self.title[:40]
        if len(self.title) > 40:
            title += "..."
        return [self.id, self.severity, date_str, title, components]


def load_postmortems(directory: Path) -> list[PostMortem]:
    """Load all post-mortem documents from a directory."""
    documents = []

    for file_path in sorted(directory.glob("*.md")):
        try:
            doc = PostMortem(file_path)
            if doc.frontmatter:  # Only include valid documents
                documents.append(doc)
        except Exception as e:
            print(f"Warning: Could not parse {file_path}: {e}", file=sys.stderr)

    return documents


def search(
    documents: list[PostMortem],
    tags: Optional[list[str]] = None,
    components: Optional[list[str]] = None,
    categories: Optional[list[str]] = None,
    severities: Optional[list[str]] = None,
    statuses: Optional[list[str]] = None,
    text: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
) -> list[PostMortem]:
    """Filter documents based on criteria."""
    results = []

    for doc in documents:
        if not doc.matches_tags(tags or []):
            continue
        if not doc.matches_components(components or []):
            continue
        if not doc.matches_category(categories or []):
            continue
        if not doc.matches_severity(severities or []):
            continue
        if not doc.matches_status(statuses or []):
            continue
        if not doc.matches_text(text or ""):
            continue
        if not doc.matches_date_range(start_date, end_date):
            continue

        results.append(doc)

    return results


def format_table(results: list[PostMortem]) -> str:
    """Format results as a table."""
    if not results:
        return "No results found."

    headers = ["ID", "Sev", "Date", "Title", "Components"]
    rows = [doc.to_table_row() for doc in results]

    # Calculate column widths
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    # Build table
    lines = []

    # Header
    header_line = " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    lines.append(header_line)
    lines.append("-" * len(header_line))

    # Rows
    for row in rows:
        line = " | ".join(cell.ljust(widths[i]) for i, cell in enumerate(row))
        lines.append(line)

    return "\n".join(lines)


def parse_date(date_str: str) -> datetime:
    """Parse date string in YYYY-MM-DD format."""
    return datetime.strptime(date_str, "%Y-%m-%d")


def parse_list(value: str) -> list[str]:
    """Parse comma-separated list."""
    if not value:
        return []
    return [item.strip() for item in value.split(",")]


def main():
    parser = argparse.ArgumentParser(
        description="Search post-mortem reports"
    )
    parser.add_argument(
        "directory",
        help="Directory containing post-mortem files"
    )
    parser.add_argument(
        "--tags",
        help="Filter by tags (comma-separated)"
    )
    parser.add_argument(
        "--components",
        help="Filter by components (comma-separated)"
    )
    parser.add_argument(
        "--category",
        help="Filter by root cause category (comma-separated)"
    )
    parser.add_argument(
        "--severity",
        help="Filter by severity (comma-separated, e.g., P0,P1)"
    )
    parser.add_argument(
        "--status",
        help="Filter by status (comma-separated)"
    )
    parser.add_argument(
        "--text",
        help="Full-text search in title and body"
    )
    parser.add_argument(
        "--start-date",
        help="Filter by start date (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--end-date",
        help="Filter by end date (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--format",
        choices=["table", "json", "brief"],
        default="table",
        help="Output format"
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Limit number of results"
    )
    parser.add_argument(
        "--sort",
        choices=["date", "severity", "id"],
        default="date",
        help="Sort results by field"
    )
    parser.add_argument(
        "--reverse",
        action="store_true",
        help="Reverse sort order"
    )

    args = parser.parse_args()
    directory = Path(args.directory)

    if not directory.is_dir():
        print(f"Error: {directory} is not a directory", file=sys.stderr)
        sys.exit(1)

    documents = load_postmortems(directory)

    if not documents:
        print("No post-mortem documents found.", file=sys.stderr)
        sys.exit(0)

    # Parse filter arguments
    start_date = parse_date(args.start_date) if args.start_date else None
    end_date = parse_date(args.end_date) if args.end_date else None

    results = search(
        documents,
        tags=parse_list(args.tags) if args.tags else None,
        components=parse_list(args.components) if args.components else None,
        categories=parse_list(args.category) if args.category else None,
        severities=parse_list(args.severity) if args.severity else None,
        statuses=parse_list(args.status) if args.status else None,
        text=args.text,
        start_date=start_date,
        end_date=end_date,
    )

    # Sort results
    severity_order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3, "P4": 4}

    if args.sort == "date":
        results.sort(
            key=lambda d: str(d.date) if d.date else "",
            reverse=not args.reverse
        )
    elif args.sort == "severity":
        results.sort(
            key=lambda d: severity_order.get(d.severity, 5),
            reverse=args.reverse
        )
    elif args.sort == "id":
        results.sort(
            key=lambda d: d.id,
            reverse=args.reverse
        )

    # Apply limit
    if args.limit:
        results = results[:args.limit]

    # Output
    if args.format == "json":
        output = {
            "total": len(results),
            "results": [doc.to_dict() for doc in results]
        }
        print(json.dumps(output, indent=2))
    elif args.format == "brief":
        for doc in results:
            print(doc.to_brief())
    else:  # table
        print(format_table(results))
        print(f"\nTotal: {len(results)} result(s)")


if __name__ == "__main__":
    main()
