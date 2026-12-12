"""Check that the Vietnamese and English docs share the same structure.

The text is translated, but the skeleton must match: same files, same heading
levels, and the same sequence of blocks (paragraphs, lists, code fences,
tables, admonitions, tabs, and grid cards) in every section.

Run from the repository root:

    uv run python scripts/check_docs_parity.py
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
VIETNAMESE = DOCS / "vi"
ENGLISH = DOCS / "en"

HEADING = re.compile(r"^(#{1,6})\s+(.*)")
FENCE = re.compile(r"^```(.*)$")
LIST_ITEM = re.compile(r"^(\s*)(-|\d+\.)\s+")
ADMONITION = re.compile(r'^!!!\s+(\w+)(?:\s+"([^"]*)")?')
TAB = re.compile(r'^===\s+"')
GRID_OPEN = re.compile(r'^<div class="grid cards"')
NEXT_LINE = re.compile(r"^(Next|Tiếp theo):")
TABLE_ROW = re.compile(r"^\|")
TABLE_SEPARATOR = re.compile(r"^:?-+:?$")


@dataclass
class Section:
    title: str
    level: int
    blocks: list = field(default_factory=list)


def parse(path: Path) -> list[Section]:
    sections = [Section("(root)", 0)]
    current = sections[0]
    paragraph: list[str] = []
    list_block: list | None = None
    table_block: list | None = None
    in_fence = False

    def end_list() -> None:
        nonlocal list_block
        list_block = None

    def end_table() -> None:
        nonlocal table_block
        table_block = None

    def flush_paragraph() -> None:
        if paragraph:
            current.blocks.append(("p",))
            paragraph.clear()

    def boundary() -> None:
        flush_paragraph()
        end_list()
        end_table()

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        stripped = line.strip()

        if in_fence:
            if stripped.startswith("```"):
                in_fence = False
            continue

        fence = FENCE.match(stripped)
        if fence:
            boundary()
            language = fence.group(1).strip().split()[0] if fence.group(1).strip() else ""
            current.blocks.append(("code", language))
            in_fence = True
            continue

        heading = HEADING.match(line)
        if heading:
            boundary()
            current = Section(heading.group(2).strip(), len(heading.group(1)))
            sections.append(current)
            continue

        if not stripped:
            boundary()
            continue

        admonition = ADMONITION.match(stripped)
        if admonition:
            boundary()
            current.blocks.append(
                ("admonition", admonition.group(1), bool(admonition.group(2)))
            )
            continue

        if TAB.match(stripped):
            boundary()
            current.blocks.append(("tab",))
            continue

        if GRID_OPEN.match(stripped):
            boundary()
            current.blocks.append(("grid",))
            continue

        if stripped.startswith("</div>"):
            boundary()
            continue

        if NEXT_LINE.match(stripped):
            boundary()
            current.blocks.append(("next",))
            continue

        if TABLE_ROW.match(stripped):
            flush_paragraph()
            end_list()
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            is_separator = cells and all(TABLE_SEPARATOR.match(cell) for cell in cells)
            if table_block is None:
                table_block = ["table", 0, len(cells)]
                current.blocks.append(table_block)
            elif not is_separator:
                table_block[1] += 1
            continue

        end_table()

        item = LIST_ITEM.match(line)
        if item:
            flush_paragraph()
            if list_block is None:
                list_block = ["list", 0, 0]
                current.blocks.append(list_block)
            ordered = item.group(2)[0].isdigit()
            list_block[1] += 1
            list_block[2 if ordered else 1] += 1
            continue

        # An indented line after a list marker is list content, not a block.
        if list_block is not None and line[:1].isspace():
            continue

        end_list()
        paragraph.append(stripped)

    boundary()

    for section in sections:
        section.blocks = [
            tuple(block) if isinstance(block, list) else block
            for block in section.blocks
        ]

    return sections


def check() -> list[str]:
    errors: list[str] = []

    for path in sorted(DOCS.rglob("*.md")):
        if VIETNAMESE not in path.parents and ENGLISH not in path.parents:
            errors.append(f"doc outside docs/vi or docs/en: {path.relative_to(DOCS)}")

    vi_rel = {p.relative_to(VIETNAMESE) for p in VIETNAMESE.rglob("*.md")}
    en_rel = {p.relative_to(ENGLISH) for p in ENGLISH.rglob("*.md")}

    for missing in sorted(vi_rel - en_rel):
        errors.append(f"missing English file: docs/en/{missing}")
    for extra in sorted(en_rel - vi_rel):
        errors.append(f"missing Vietnamese file: docs/vi/{extra}")

    for rel in sorted(vi_rel & en_rel):
        vi_sections = parse(VIETNAMESE / rel)
        en_sections = parse(ENGLISH / rel)

        if len(vi_sections) != len(en_sections):
            errors.append(
                f"{rel}: {len(vi_sections)} sections in Vietnamese, "
                f"{len(en_sections)} in English"
            )
            continue

        for index, (vi_section, en_section) in enumerate(
            zip(vi_sections, en_sections), start=1
        ):
            if vi_section.level != en_section.level:
                errors.append(
                    f"{rel}: section {index} ({vi_section.title} / "
                    f"{en_section.title}) has heading level {vi_section.level} "
                    f"in Vietnamese and {en_section.level} in English"
                )
            if vi_section.blocks != en_section.blocks:
                errors.append(
                    f"{rel}: section {index} ({vi_section.title} / "
                    f"{en_section.title}) differs:\n"
                    f"  vi: {vi_section.blocks}\n"
                    f"  en: {en_section.blocks}"
                )

    return errors


def main() -> int:
    errors = check()
    if errors:
        print("Docs structure mismatch:\n")
        for error in errors:
            print(f"- {error}")
        return 1

    print("Docs structure matches between docs/vi and docs/en.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
