#!/usr/bin/env python3
"""
Post-Mortem Conflict Detection

Detects conflicts between post-mortem reports including:
- ID duplicates
- Similar titles
- Overlapping lessons
- Contradictory recommendations for same component

Usage:
    python detect_conflicts.py <directory>
    python detect_conflicts.py <directory> --new <new_file>
    python detect_conflicts.py <directory> --format json
"""

import argparse
import json
import re
import sys
from collections import defaultdict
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


def normalize_text(text: str) -> str:
    """Normalize text for comparison."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def jaccard_similarity(text1: str, text2: str) -> float:
    """Calculate Jaccard similarity between two texts."""
    words1 = set(normalize_text(text1).split())
    words2 = set(normalize_text(text2).split())

    if not words1 or not words2:
        return 0.0

    intersection = words1 & words2
    union = words1 | words2

    return len(intersection) / len(union)


def extract_lessons(body: str) -> list[str]:
    """Extract lesson content from body."""
    lessons = re.findall(r"<lesson[^>]*>(.*?)</lesson>", body, re.DOTALL)
    return [lesson.strip() for lesson in lessons]


def extract_actions(body: str) -> list[str]:
    """Extract action items from corrective actions table."""
    # Match table rows: | ID | Action | Owner | ...
    pattern = r"\|\s*\d+\s*\|\s*([^|]+)\|"
    matches = re.findall(pattern, body)
    return [match.strip() for match in matches]


class Conflict:
    def __init__(
        self,
        conflict_type: str,
        severity: str,
        files: list[str],
        description: str,
        resolution: str
    ):
        self.type = conflict_type
        self.severity = severity  # "high", "medium", "low"
        self.files = files
        self.description = description
        self.resolution = resolution

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "severity": self.severity,
            "files": self.files,
            "description": self.description,
            "resolution": self.resolution,
        }

    def __str__(self) -> str:
        severity_icon = {"high": "!", "medium": "~", "low": "."}
        icon = severity_icon.get(self.severity, "?")
        files_str = ", ".join(self.files)
        return f"[{icon}] {self.type}: {self.description}\n    Files: {files_str}\n    Resolution: {self.resolution}"


class PostMortemDocument:
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.filename = file_path.name

        content = file_path.read_text()
        self.frontmatter, self.body = parse_frontmatter(content)

        if self.frontmatter:
            self.id = self.frontmatter.get("id", "")
            self.title = self.frontmatter.get("title", "")
            self.components = self.frontmatter.get("components", [])
            self.root_cause_category = self.frontmatter.get("root_cause_category", "")
            self.severity = self.frontmatter.get("severity", "")
        else:
            self.id = ""
            self.title = ""
            self.components = []
            self.root_cause_category = ""
            self.severity = ""

        self.lessons = extract_lessons(self.body)
        self.actions = extract_actions(self.body)


def detect_id_conflicts(documents: list[PostMortemDocument]) -> list[Conflict]:
    """Detect duplicate IDs."""
    conflicts = []
    id_to_files = defaultdict(list)

    for doc in documents:
        if doc.id:
            id_to_files[doc.id].append(doc.filename)

    for doc_id, files in id_to_files.items():
        if len(files) > 1:
            conflicts.append(Conflict(
                conflict_type="id_duplicate",
                severity="high",
                files=files,
                description=f"Duplicate ID: {doc_id}",
                resolution="Reassign ID to one of the documents using --check-id"
            ))

    return conflicts


def detect_title_conflicts(
    documents: list[PostMortemDocument],
    threshold: float = 0.8
) -> list[Conflict]:
    """Detect similar titles."""
    conflicts = []

    for i, doc1 in enumerate(documents):
        for doc2 in documents[i + 1:]:
            if not doc1.title or not doc2.title:
                continue

            similarity = jaccard_similarity(doc1.title, doc2.title)
            if similarity >= threshold:
                conflicts.append(Conflict(
                    conflict_type="title_similar",
                    severity="medium",
                    files=[doc1.filename, doc2.filename],
                    description=f"Similar titles ({similarity:.0%} match): '{doc1.title}' vs '{doc2.title}'",
                    resolution="Cross-reference documents or differentiate titles"
                ))

    return conflicts


def detect_lesson_conflicts(
    documents: list[PostMortemDocument],
    threshold: float = 0.7
) -> list[Conflict]:
    """Detect overlapping lessons across documents."""
    conflicts = []

    for i, doc1 in enumerate(documents):
        for doc2 in documents[i + 1:]:
            for lesson1 in doc1.lessons:
                for lesson2 in doc2.lessons:
                    similarity = jaccard_similarity(lesson1, lesson2)
                    if similarity >= threshold:
                        # Truncate for display
                        l1_short = lesson1[:50] + "..." if len(lesson1) > 50 else lesson1
                        l2_short = lesson2[:50] + "..." if len(lesson2) > 50 else lesson2
                        conflicts.append(Conflict(
                            conflict_type="lesson_overlap",
                            severity="low",
                            files=[doc1.filename, doc2.filename],
                            description=f"Similar lessons ({similarity:.0%} match)",
                            resolution=f"Consider merging or cross-referencing. Lessons: '{l1_short}' and '{l2_short}'"
                        ))

    return conflicts


def detect_category_conflicts(documents: list[PostMortemDocument]) -> list[Conflict]:
    """Detect same component with different root cause categories."""
    conflicts = []
    component_categories = defaultdict(list)

    for doc in documents:
        for component in doc.components:
            if doc.root_cause_category:
                component_categories[component].append({
                    "category": doc.root_cause_category,
                    "file": doc.filename,
                    "severity": doc.severity
                })

    for component, entries in component_categories.items():
        categories = set(e["category"] for e in entries)
        if len(categories) > 1:
            files = [e["file"] for e in entries]
            cat_list = ", ".join(categories)
            conflicts.append(Conflict(
                conflict_type="category_mismatch",
                severity="medium",
                files=files,
                description=f"Component '{component}' has incidents with different root cause categories: {cat_list}",
                resolution="Review if these are truly different root causes or if categorization should be aligned"
            ))

    return conflicts


def detect_action_conflicts(
    documents: list[PostMortemDocument],
    threshold: float = 0.8
) -> list[Conflict]:
    """Detect potentially contradictory actions for same components."""
    conflicts = []

    # Group documents by component
    component_docs = defaultdict(list)
    for doc in documents:
        for component in doc.components:
            component_docs[component].append(doc)

    for component, docs in component_docs.items():
        if len(docs) < 2:
            continue

        # Compare actions within same component
        for i, doc1 in enumerate(docs):
            for doc2 in docs[i + 1:]:
                for action1 in doc1.actions:
                    for action2 in doc2.actions:
                        # Look for similar actions that might conflict
                        sim = jaccard_similarity(action1, action2)
                        if 0.5 <= sim < threshold:  # Similar but not identical
                            conflicts.append(Conflict(
                                conflict_type="action_potential_conflict",
                                severity="low",
                                files=[doc1.filename, doc2.filename],
                                description=f"Component '{component}' has similar but different actions",
                                resolution=f"Review actions for potential conflicts: '{action1[:40]}...' vs '{action2[:40]}...'"
                            ))

    return conflicts


def detect_all_conflicts(
    documents: list[PostMortemDocument],
    new_doc: Optional[PostMortemDocument] = None
) -> list[Conflict]:
    """Run all conflict detection checks."""
    all_docs = documents.copy()
    if new_doc:
        all_docs.append(new_doc)

    conflicts = []
    conflicts.extend(detect_id_conflicts(all_docs))
    conflicts.extend(detect_title_conflicts(all_docs))
    conflicts.extend(detect_lesson_conflicts(all_docs))
    conflicts.extend(detect_category_conflicts(all_docs))
    conflicts.extend(detect_action_conflicts(all_docs))

    return conflicts


def load_documents(directory: Path) -> list[PostMortemDocument]:
    """Load all post-mortem documents from a directory."""
    documents = []

    for file_path in directory.glob("*.md"):
        try:
            doc = PostMortemDocument(file_path)
            if doc.frontmatter:  # Only include valid documents
                documents.append(doc)
        except Exception as e:
            print(f"Warning: Could not parse {file_path}: {e}", file=sys.stderr)

    return documents


def main():
    parser = argparse.ArgumentParser(
        description="Detect conflicts between post-mortem reports"
    )
    parser.add_argument(
        "directory",
        help="Directory containing post-mortem files"
    )
    parser.add_argument(
        "--new",
        help="Path to new file to check against existing"
    )
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format"
    )
    parser.add_argument(
        "--severity",
        choices=["all", "high", "medium", "low"],
        default="all",
        help="Filter by severity"
    )

    args = parser.parse_args()
    directory = Path(args.directory)

    if not directory.is_dir():
        print(f"Error: {directory} is not a directory", file=sys.stderr)
        sys.exit(1)

    documents = load_documents(directory)

    new_doc = None
    if args.new:
        new_path = Path(args.new)
        if not new_path.exists():
            print(f"Error: {new_path} not found", file=sys.stderr)
            sys.exit(1)
        new_doc = PostMortemDocument(new_path)

    conflicts = detect_all_conflicts(documents, new_doc)

    # Filter by severity
    if args.severity != "all":
        conflicts = [c for c in conflicts if c.severity == args.severity]

    # Sort by severity
    severity_order = {"high": 0, "medium": 1, "low": 2}
    conflicts.sort(key=lambda c: severity_order.get(c.severity, 3))

    if args.format == "json":
        output = {
            "total_documents": len(documents) + (1 if new_doc else 0),
            "total_conflicts": len(conflicts),
            "conflicts": [c.to_dict() for c in conflicts]
        }
        print(json.dumps(output, indent=2))
    else:
        print(f"=== Conflict Detection Report ===")
        print(f"Documents analyzed: {len(documents) + (1 if new_doc else 0)}")
        print(f"Conflicts found: {len(conflicts)}")
        print()

        if conflicts:
            # Group by severity
            by_severity = defaultdict(list)
            for c in conflicts:
                by_severity[c.severity].append(c)

            for severity in ["high", "medium", "low"]:
                if severity in by_severity:
                    print(f"--- {severity.upper()} ---")
                    for conflict in by_severity[severity]:
                        print(conflict)
                        print()
        else:
            print("No conflicts detected.")

    sys.exit(1 if any(c.severity == "high" for c in conflicts) else 0)


if __name__ == "__main__":
    main()
