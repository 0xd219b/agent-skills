#!/usr/bin/env python3
"""
Post-Mortem Lessons Aggregation Tool

Aggregates lessons learned across multiple post-mortem reports,
identifies patterns, and generates trend analysis.

Usage:
    python aggregate_lessons.py <directory> --by category
    python aggregate_lessons.py <directory> --by component
    python aggregate_lessons.py <directory> --trends --period quarterly
"""

import argparse
import json
import re
import sys
from collections import defaultdict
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


def extract_lessons(body: str) -> list[dict]:
    """Extract lessons with their categories."""
    lessons = []
    pattern = r'<lesson\s+category=["\']([^"\']+)["\']>\s*(.*?)\s*</lesson>'

    for match in re.finditer(pattern, body, re.DOTALL):
        lessons.append({
            "category": match.group(1),
            "content": match.group(2).strip()
        })

    return lessons


def normalize_text(text: str) -> str:
    """Normalize text for comparison."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def get_key_terms(text: str, min_length: int = 4) -> set[str]:
    """Extract key terms from text."""
    words = normalize_text(text).split()
    # Filter common words
    stopwords = {
        "the", "and", "for", "that", "this", "with", "from", "have",
        "should", "would", "could", "need", "when", "where", "what",
        "which", "into", "more", "been", "were", "being", "some",
        "than", "then", "them", "they", "their", "there", "these",
        "will", "about", "after", "before", "during", "each", "other"
    }
    return {w for w in words if len(w) >= min_length and w not in stopwords}


def find_similar_lessons(lessons: list[dict], threshold: float = 0.5) -> list[list[int]]:
    """Group similar lessons together."""
    n = len(lessons)
    groups = []
    used = set()

    for i in range(n):
        if i in used:
            continue

        group = [i]
        terms_i = get_key_terms(lessons[i]["content"])

        for j in range(i + 1, n):
            if j in used:
                continue

            terms_j = get_key_terms(lessons[j]["content"])
            if not terms_i or not terms_j:
                continue

            intersection = terms_i & terms_j
            union = terms_i | terms_j
            similarity = len(intersection) / len(union)

            if similarity >= threshold:
                group.append(j)
                used.add(j)

        if len(group) > 1:
            groups.append(group)
        used.add(i)

    return groups


class PostMortemDocument:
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
            self.components = self.frontmatter.get("components", [])
            self.root_cause_category = self.frontmatter.get("root_cause_category", "")
        else:
            self.id = ""
            self.title = ""
            self.date = None
            self.severity = ""
            self.components = []
            self.root_cause_category = ""

        self.lessons = extract_lessons(self.body)


def load_documents(directory: Path) -> list[PostMortemDocument]:
    """Load all post-mortem documents."""
    documents = []

    for file_path in sorted(directory.glob("*.md")):
        try:
            doc = PostMortemDocument(file_path)
            if doc.frontmatter:
                documents.append(doc)
        except Exception as e:
            print(f"Warning: Could not parse {file_path}: {e}", file=sys.stderr)

    return documents


def aggregate_by_category(documents: list[PostMortemDocument]) -> dict:
    """Aggregate lessons by root cause category."""
    result = defaultdict(lambda: {
        "count": 0,
        "incidents": [],
        "lessons": [],
        "severities": defaultdict(int)
    })

    for doc in documents:
        cat = doc.root_cause_category or "uncategorized"
        result[cat]["count"] += 1
        result[cat]["incidents"].append(doc.id)
        result[cat]["severities"][doc.severity] += 1

        for lesson in doc.lessons:
            result[cat]["lessons"].append({
                "incident": doc.id,
                "category": lesson["category"],
                "content": lesson["content"]
            })

    return dict(result)


def aggregate_by_component(documents: list[PostMortemDocument]) -> dict:
    """Aggregate lessons by component."""
    result = defaultdict(lambda: {
        "count": 0,
        "incidents": [],
        "lessons": [],
        "root_causes": defaultdict(int),
        "severities": defaultdict(int)
    })

    for doc in documents:
        for component in doc.components:
            result[component]["count"] += 1
            result[component]["incidents"].append(doc.id)
            result[component]["root_causes"][doc.root_cause_category] += 1
            result[component]["severities"][doc.severity] += 1

            for lesson in doc.lessons:
                result[component]["lessons"].append({
                    "incident": doc.id,
                    "category": lesson["category"],
                    "content": lesson["content"]
                })

    return dict(result)


def aggregate_by_lesson_category(documents: list[PostMortemDocument]) -> dict:
    """Aggregate by lesson category (detection, prevention, response, process)."""
    result = defaultdict(lambda: {
        "count": 0,
        "lessons": []
    })

    for doc in documents:
        for lesson in doc.lessons:
            cat = lesson["category"]
            result[cat]["count"] += 1
            result[cat]["lessons"].append({
                "incident": doc.id,
                "content": lesson["content"]
            })

    return dict(result)


def calculate_trends(
    documents: list[PostMortemDocument],
    period: str = "quarterly"
) -> dict:
    """Calculate trends over time."""

    def get_period_key(date) -> str:
        if date is None:
            return "unknown"

        if isinstance(date, str):
            try:
                date = datetime.strptime(date, "%Y-%m-%d")
            except ValueError:
                return "unknown"
        elif hasattr(date, "year"):
            date = datetime(date.year, date.month, date.day)
        else:
            return "unknown"

        year = date.year
        if period == "monthly":
            return f"{year}-{date.month:02d}"
        elif period == "quarterly":
            quarter = (date.month - 1) // 3 + 1
            return f"{year}-Q{quarter}"
        else:  # yearly
            return str(year)

    periods = defaultdict(lambda: {
        "total": 0,
        "by_severity": defaultdict(int),
        "by_category": defaultdict(int),
        "by_component": defaultdict(int)
    })

    for doc in documents:
        key = get_period_key(doc.date)
        periods[key]["total"] += 1
        periods[key]["by_severity"][doc.severity] += 1
        periods[key]["by_category"][doc.root_cause_category] += 1
        for component in doc.components:
            periods[key]["by_component"][component] += 1

    # Convert to regular dict
    return {k: {
        "total": v["total"],
        "by_severity": dict(v["by_severity"]),
        "by_category": dict(v["by_category"]),
        "by_component": dict(v["by_component"])
    } for k, v in sorted(periods.items())}


def identify_patterns(documents: list[PostMortemDocument]) -> dict:
    """Identify recurring patterns across incidents."""
    all_lessons = []

    for doc in documents:
        for lesson in doc.lessons:
            all_lessons.append({
                "incident": doc.id,
                "category": lesson["category"],
                "content": lesson["content"]
            })

    similar_groups = find_similar_lessons(all_lessons)

    patterns = []
    for group in similar_groups:
        pattern_lessons = [all_lessons[i] for i in group]
        incidents = list(set(l["incident"] for l in pattern_lessons))

        # Get common terms
        all_terms = [get_key_terms(l["content"]) for l in pattern_lessons]
        common_terms = set.intersection(*all_terms) if all_terms else set()

        patterns.append({
            "occurrences": len(pattern_lessons),
            "incidents": incidents,
            "common_themes": list(common_terms)[:10],
            "examples": [l["content"][:100] + "..." for l in pattern_lessons[:3]]
        })

    # Sort by number of occurrences
    patterns.sort(key=lambda p: p["occurrences"], reverse=True)

    return {
        "total_patterns": len(patterns),
        "patterns": patterns[:20]  # Top 20 patterns
    }


def format_category_report(aggregation: dict) -> str:
    """Format category aggregation as text report."""
    lines = ["=== Lessons by Root Cause Category ===", ""]

    # Sort by count
    sorted_cats = sorted(
        aggregation.items(),
        key=lambda x: x[1]["count"],
        reverse=True
    )

    for category, data in sorted_cats:
        lines.append(f"## {category}")
        lines.append(f"   Incidents: {data['count']}")

        sev_str = ", ".join(f"{k}: {v}" for k, v in sorted(data["severities"].items()))
        lines.append(f"   Severities: {sev_str}")

        lines.append(f"   Lessons: {len(data['lessons'])}")

        # Show top lessons
        if data["lessons"]:
            lines.append("   Top lessons:")
            for lesson in data["lessons"][:3]:
                content = lesson["content"][:80]
                if len(lesson["content"]) > 80:
                    content += "..."
                lines.append(f"     - [{lesson['incident']}] {content}")

        lines.append("")

    return "\n".join(lines)


def format_component_report(aggregation: dict) -> str:
    """Format component aggregation as text report."""
    lines = ["=== Lessons by Component ===", ""]

    # Sort by count
    sorted_comps = sorted(
        aggregation.items(),
        key=lambda x: x[1]["count"],
        reverse=True
    )

    for component, data in sorted_comps:
        lines.append(f"## {component}")
        lines.append(f"   Incidents: {data['count']}")

        sev_str = ", ".join(f"{k}: {v}" for k, v in sorted(data["severities"].items()))
        lines.append(f"   Severities: {sev_str}")

        causes = ", ".join(f"{k}: {v}" for k, v in sorted(
            data["root_causes"].items(), key=lambda x: -x[1]
        )[:3])
        lines.append(f"   Top root causes: {causes}")

        lines.append(f"   Lessons: {len(data['lessons'])}")
        lines.append("")

    return "\n".join(lines)


def format_trends_report(trends: dict, period: str) -> str:
    """Format trends as text report."""
    lines = [f"=== Incident Trends ({period}) ===", ""]

    for period_key, data in trends.items():
        lines.append(f"## {period_key}")
        lines.append(f"   Total incidents: {data['total']}")

        if data["by_severity"]:
            sev_str = ", ".join(f"{k}: {v}" for k, v in sorted(data["by_severity"].items()))
            lines.append(f"   By severity: {sev_str}")

        if data["by_category"]:
            cat_top = sorted(data["by_category"].items(), key=lambda x: -x[1])[:3]
            cat_str = ", ".join(f"{k}: {v}" for k, v in cat_top)
            lines.append(f"   Top categories: {cat_str}")

        lines.append("")

    return "\n".join(lines)


def format_patterns_report(patterns: dict) -> str:
    """Format patterns as text report."""
    lines = ["=== Recurring Patterns ===", ""]
    lines.append(f"Total patterns identified: {patterns['total_patterns']}")
    lines.append("")

    for i, pattern in enumerate(patterns["patterns"][:10], 1):
        lines.append(f"## Pattern {i}")
        lines.append(f"   Occurrences: {pattern['occurrences']}")
        lines.append(f"   Incidents: {', '.join(pattern['incidents'])}")

        if pattern["common_themes"]:
            lines.append(f"   Themes: {', '.join(pattern['common_themes'])}")

        lines.append("   Examples:")
        for example in pattern["examples"]:
            lines.append(f"     - {example}")

        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Aggregate lessons from post-mortem reports"
    )
    parser.add_argument(
        "directory",
        help="Directory containing post-mortem files"
    )
    parser.add_argument(
        "--by",
        choices=["category", "component", "lesson-type"],
        help="Aggregate by field"
    )
    parser.add_argument(
        "--trends",
        action="store_true",
        help="Generate trend analysis"
    )
    parser.add_argument(
        "--period",
        choices=["monthly", "quarterly", "yearly"],
        default="quarterly",
        help="Period for trend analysis"
    )
    parser.add_argument(
        "--patterns",
        action="store_true",
        help="Identify recurring patterns"
    )
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format"
    )

    args = parser.parse_args()
    directory = Path(args.directory)

    if not directory.is_dir():
        print(f"Error: {directory} is not a directory", file=sys.stderr)
        sys.exit(1)

    documents = load_documents(directory)

    if not documents:
        print("No post-mortem documents found.", file=sys.stderr)
        sys.exit(0)

    print(f"Loaded {len(documents)} documents", file=sys.stderr)

    output = {}

    if args.by == "category":
        aggregation = aggregate_by_category(documents)
        if args.format == "json":
            output["by_category"] = aggregation
        else:
            print(format_category_report(aggregation))

    elif args.by == "component":
        aggregation = aggregate_by_component(documents)
        if args.format == "json":
            output["by_component"] = aggregation
        else:
            print(format_component_report(aggregation))

    elif args.by == "lesson-type":
        aggregation = aggregate_by_lesson_category(documents)
        if args.format == "json":
            output["by_lesson_type"] = aggregation
        else:
            for cat, data in sorted(aggregation.items()):
                print(f"## {cat}: {data['count']} lessons")

    if args.trends:
        trends = calculate_trends(documents, args.period)
        if args.format == "json":
            output["trends"] = trends
        else:
            print(format_trends_report(trends, args.period))

    if args.patterns:
        patterns = identify_patterns(documents)
        if args.format == "json":
            output["patterns"] = patterns
        else:
            print(format_patterns_report(patterns))

    if args.format == "json" and output:
        print(json.dumps(output, indent=2))

    if not args.by and not args.trends and not args.patterns:
        # Default: show summary
        print("=== Summary ===")
        print(f"Total documents: {len(documents)}")

        severities = defaultdict(int)
        categories = defaultdict(int)
        all_components = set()
        total_lessons = 0

        for doc in documents:
            severities[doc.severity] += 1
            categories[doc.root_cause_category] += 1
            all_components.update(doc.components)
            total_lessons += len(doc.lessons)

        print(f"Total lessons: {total_lessons}")
        print(f"Unique components: {len(all_components)}")
        print()
        print("By severity:")
        for sev, count in sorted(severities.items()):
            print(f"  {sev}: {count}")
        print()
        print("By category:")
        for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
            print(f"  {cat}: {count}")


if __name__ == "__main__":
    main()
