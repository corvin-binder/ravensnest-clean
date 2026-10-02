#!/usr/bin/env python3
"""Generate deterministic people index tables from person-file frontmatter."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
PEOPLE_ROOT = REPO_ROOT / "content" / "people"
CATEGORIES = ("inner_circle", "friends", "professional", "acquaintances")
BEGIN = "<!-- BEGIN GENERATED PEOPLE TABLE -->"
END = "<!-- END GENERATED PEOPLE TABLE -->"


@dataclass(frozen=True)
class Person:
    name: str
    category: str
    relationship: str
    last_contact: str
    next_action: str
    path: Path


def parse_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}
    try:
        block = text.split("---\n", 2)[1]
    except IndexError:
        return {}

    values: dict[str, str] = {}
    for line in block.splitlines():
        match = re.match(r"^([A-Za-z0-9_]+):\s*(.*)$", line)
        if not match:
            continue
        key, value = match.groups()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


def discover_people() -> list[Person]:
    people: list[Person] = []
    for path in sorted(PEOPLE_ROOT.rglob("*.md")):
        relative = path.relative_to(PEOPLE_ROOT)
        if len(relative.parts) < 2:
            continue
        category = relative.parts[0]
        if category not in CATEGORIES:
            continue
        is_direct_record = len(relative.parts) == 2 and not path.name.startswith("_")
        is_nested_record = len(relative.parts) > 2 and path.name == "_index.md"
        if not (is_direct_record or is_nested_record):
            continue
        frontmatter = parse_frontmatter(path)
        if not frontmatter.get("name") or not frontmatter.get("relationship"):
            raise ValueError(
                f"{path.relative_to(REPO_ROOT)} is a person record but lacks name or relationship frontmatter"
            )
        people.append(
            Person(
                name=frontmatter["name"],
                category=category,
                relationship=frontmatter["relationship"],
                last_contact=frontmatter.get("last_contact", "unknown"),
                next_action=frontmatter.get("next_action", "none"),
                path=path,
            )
        )

    people.sort(key=lambda person: (CATEGORIES.index(person.category), person.name.casefold()))
    return people


def table_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").strip()


def person_link(person: Person, relative_to: Path) -> str:
    target = Path(os.path.relpath(person.path, relative_to)).as_posix()
    return f"[{table_cell(person.name)}]({target})"


def root_table(people: list[Person]) -> str:
    lines = [
        "| Name | Category | Relationship | Last Contact | Next Action |",
        "|------|----------|--------------|--------------|-------------|",
    ]
    for person in people:
        lines.append(
            "| "
            + " | ".join(
                (
                    person_link(person, PEOPLE_ROOT),
                    person.category,
                    table_cell(person.relationship),
                    table_cell(person.last_contact),
                    table_cell(person.next_action),
                )
            )
            + " |"
        )
    return "\n".join(lines)


def category_table(category: str, people: list[Person]) -> str:
    lines = [
        "| Name | Relationship | Last contact | Next action |",
        "|------|--------------|--------------|-------------|",
    ]
    matching = [person for person in people if person.category == category]
    if not matching:
        lines.append("| *No entries yet.* | | | |")
    for person in matching:
        lines.append(
            "| "
            + " | ".join(
                (
                    person_link(person, PEOPLE_ROOT / category),
                    table_cell(person.relationship),
                    table_cell(person.last_contact),
                    table_cell(person.next_action),
                )
            )
            + " |"
        )
    return "\n".join(lines)


def render(path: Path, table: str, today: str) -> str:
    text = path.read_text(encoding="utf-8")
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise ValueError(f"{path.relative_to(REPO_ROOT)} must contain one generated-table marker pair")
    before, remainder = text.split(BEGIN, 1)
    _, after = remainder.split(END, 1)
    rendered = before + BEGIN + "\n" + table + "\n" + END + after
    if rendered == text:
        return text
    return re.sub(r"(?m)^last_updated: .*?$", f"last_updated: {today}", rendered, count=1)


def expected_files(today: str) -> dict[Path, str]:
    people = discover_people()
    expected = {
        PEOPLE_ROOT / "_data_view.md": render(PEOPLE_ROOT / "_data_view.md", root_table(people), today)
    }
    for category in CATEGORIES:
        path = PEOPLE_ROOT / category / "_index.md"
        expected[path] = render(path, category_table(category, people), today)
    return expected


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if generated views are stale")
    args = parser.parse_args()
    today = dt.date.today().isoformat()

    try:
        expected = expected_files(today)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2

    stale = [path for path, content in expected.items() if path.read_text(encoding="utf-8") != content]
    if args.check:
        if stale:
            for path in stale:
                print(f"stale: {path.relative_to(REPO_ROOT)}")
            return 1
        print("People views are current.")
        return 0

    for path in stale:
        path.write_text(expected[path], encoding="utf-8")
        print(f"updated: {path.relative_to(REPO_ROOT)}")
    if not stale:
        print("People views are already current.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
