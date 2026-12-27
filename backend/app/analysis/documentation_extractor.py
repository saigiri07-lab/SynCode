
from pathlib import Path
import re


SUPPORTED_EXTENSIONS = {
    ".md",
    ".rst",
    ".txt",
}


_MARKDOWN_FENCE_PATTERN = re.compile(
    r"^\s{0,3}(`{3,}|~{3,})"
)

_MARKDOWN_HEADING_PATTERN = re.compile(
    r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$"
)

_MARKDOWN_LIST_PATTERN = re.compile(
    r"^\s{0,3}(?:[-+*]|\d+[.)])\s+"
)

_MARKDOWN_TABLE_PATTERN = re.compile(
    r"^\s*\|.*\|\s*$"
)


def _extract_markdown_headings(lines):
    headings = []

    inside_fence = False
    fence_character = None
    fence_length = 0

    for line_number, line in enumerate(lines, start=1):

        fence_match = _MARKDOWN_FENCE_PATTERN.match(line)

        if fence_match:
            marker = fence_match.group(1)

            if not inside_fence:
                inside_fence = True
                fence_character = marker[0]
                fence_length = len(marker)

            elif (
                marker[0] == fence_character
                and len(marker) >= fence_length
            ):
                inside_fence = False
                fence_character = None
                fence_length = 0

            continue

        if inside_fence:
            continue

        match = _MARKDOWN_HEADING_PATTERN.match(line)

        if match:
            headings.append({
                "level": len(match.group(1)),
                "text": match.group(2).strip(),
                "line_number": line_number,
            })

    return headings


def _extract_rst_headings(lines):
    """
    Extract reStructuredText headings using underline adornments.

    Heading levels are assigned by the order in which distinct
    adornment characters first appear in the document.
    """

    headings = []
    adornment_levels = {}

    for index in range(len(lines) - 1):

        title = lines[index].strip()
        underline = lines[index + 1].strip()

        if not title or not underline:
            continue

        if len(underline) < len(title):
            continue

        if len(set(underline)) != 1:
            continue

        if not re.fullmatch(r"[=\-~^\"'+*#`:._]+", underline):
            continue

        adornment = underline[0]

        if adornment not in adornment_levels:
            adornment_levels[adornment] = (
                len(adornment_levels) + 1
            )

        headings.append({
            "level": adornment_levels[adornment],
            "text": title,
            "line_number": index + 1,
        })

    return headings


def _extract_headings(lines, extension):

    if extension == ".md":
        return _extract_markdown_headings(lines)

    if extension == ".rst":
        return _extract_rst_headings(lines)

    return []


def _build_sections(lines, headings):

    sections = []

    if not lines:
        return sections

    ordered_headings = sorted(
        headings,
        key=lambda item: item["line_number"],
    )

    if not ordered_headings:
        sections.append({
            "id": "section:root",
            "heading": None,
            "heading_level": 0,
            "parent_heading": None,
            "start_line": 1,
            "end_line": len(lines),
            "content": "\n".join(lines).strip(),
        })

        return sections

    heading_stack = []

    first_heading_line = ordered_headings[0]["line_number"]

    # Content before the first heading belongs to the root section.
    if first_heading_line > 1:

        sections.append({
            "id": "section:root",
            "heading": None,
            "heading_level": 0,
            "parent_heading": None,
            "start_line": 1,
            "end_line": first_heading_line - 1,
            "content": "\n".join(
                lines[:first_heading_line - 1]
            ).strip(),
        })

    for index, heading in enumerate(ordered_headings):

        level = heading["level"]

        while (
            heading_stack
            and heading_stack[-1]["level"] >= level
        ):
            heading_stack.pop()

        parent_heading = (
            heading_stack[-1]["text"]
            if heading_stack
            else None
        )

        start_line = heading["line_number"]

        # A parent section includes its nested subsections.
        # It ends only when another heading at the same or
        # a higher hierarchy level is encountered.
        end_line = len(lines)

        for next_heading in ordered_headings[index + 1:]:

            if next_heading["level"] <= level:
                end_line = next_heading["line_number"] - 1
                break

        section_content = "\n".join(
            lines[start_line - 1:end_line]
        ).strip()

        section = {
            "id": f"section:{start_line}",
            "heading": heading["text"],
            "heading_level": level,
            "parent_heading": parent_heading,
            "start_line": start_line,
            "end_line": end_line,
            "content": section_content,
        }

        sections.append(section)

        heading_stack.append({
            "level": level,
            "text": heading["text"],
        })

    return sections


def _is_markdown_fence(line):
    return _MARKDOWN_FENCE_PATTERN.match(line) is not None


def _is_markdown_list_item(line):
    return _MARKDOWN_LIST_PATTERN.match(line) is not None


def _is_markdown_table_row(line):
    return _MARKDOWN_TABLE_PATTERN.match(line) is not None


def _is_rst_heading_underline(line):
    stripped = line.strip()

    if not stripped:
        return False

    if len(set(stripped)) != 1:
        return False

    return re.fullmatch(
        r"[=\-~^\"'+*#`:._]+",
        stripped,
    ) is not None


def _find_matching_section(sections, line_number):
    """
    Return the deepest section containing the supplied line.

    Parent sections can overlap child section ranges. Selecting
    the deepest section prevents paragraphs from being assigned
    to an ancestor when a more specific subsection exists.
    """

    matching_sections = [
        section
        for section in sections
        if (
            section["start_line"] <= line_number
            <= section["end_line"]
        )
    ]

    if not matching_sections:
        return None

    return max(
        matching_sections,
        key=lambda section: (
            section["heading_level"],
            section["start_line"],
        ),
    )


def _extract_paragraphs(lines, sections):

    paragraphs = []

    current_lines = []
    start_line = None

    inside_fence = False
    fence_character = None
    fence_length = 0

    current_block_type = "paragraph"

    def save_paragraph():

        nonlocal current_lines
        nonlocal start_line
        nonlocal current_block_type

        if not current_lines:
            return

        text = "\n".join(current_lines).strip()

        if text:

            end_line = (
                start_line + len(current_lines) - 1
            )

            matching_section = _find_matching_section(
                sections,
                start_line,
            )

            paragraphs.append({
                "text": text,
                "start_line": start_line,
                "end_line": end_line,
                "section_id": (
                    matching_section["id"]
                    if matching_section
                    else "section:root"
                ),
                "section_heading": (
                    matching_section["heading"]
                    if matching_section
                    else None
                ),
            })

        current_lines = []
        start_line = None
        current_block_type = "paragraph"

    def append_line(line, line_number, block_type):

        nonlocal start_line
        nonlocal current_block_type

        if not current_lines:
            start_line = line_number
            current_block_type = block_type

        elif current_block_type != block_type:
            save_paragraph()
            start_line = line_number
            current_block_type = block_type

        current_lines.append(line)

    for index, line in enumerate(lines):

        line_number = index + 1

        fence_match = _MARKDOWN_FENCE_PATTERN.match(line)

        # Fenced code blocks are kept together.
        if fence_match:

            marker = fence_match.group(1)

            if not inside_fence:

                if current_lines:
                    save_paragraph()

                inside_fence = True
                fence_character = marker[0]
                fence_length = len(marker)

                append_line(
                    line,
                    line_number,
                    "code_block",
                )

            else:

                append_line(
                    line,
                    line_number,
                    "code_block",
                )

                if (
                    marker[0] == fence_character
                    and len(marker) >= fence_length
                ):
                    inside_fence = False
                    fence_character = None
                    fence_length = 0

                    save_paragraph()

            continue

        if inside_fence:

            append_line(
                line,
                line_number,
                "code_block",
            )

            continue

        # Blank lines separate ordinary paragraphs and blocks.
        if not line.strip():
            save_paragraph()
            continue

        # Markdown headings remain identifiable as separate blocks.
        if _MARKDOWN_HEADING_PATTERN.match(line):

            save_paragraph()

            append_line(
                line,
                line_number,
                "heading",
            )

            save_paragraph()
            continue

        # reStructuredText heading adornments are kept with
        # their corresponding title instead of being isolated.
        if (
            index > 0
            and _is_rst_heading_underline(line)
            and lines[index - 1].strip()
        ):

            append_line(
                line,
                line_number,
                "heading",
            )

            save_paragraph()
            continue

        # Consecutive list items are kept together.
        if _is_markdown_list_item(line):

            append_line(
                line,
                line_number,
                "list",
            )

            continue

        # Consecutive Markdown table rows are kept together.
        if _is_markdown_table_row(line):

            append_line(
                line,
                line_number,
                "table",
            )

            continue

        # A normal paragraph following a list or table starts
        # a separate block.
        if current_lines and current_block_type in {
            "list",
            "table",
            "code_block",
            "heading",
        }:
            save_paragraph()

        append_line(
            line,
            line_number,
            "paragraph",
        )

    save_paragraph()

    return paragraphs


def extract_documentation(file_path: str) -> dict:

    path = Path(file_path)

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            "Unsupported documentation file format"
        )

    try:
        content = path.read_text(encoding="utf-8")

    except (OSError, UnicodeDecodeError) as error:
        return {
            "success": False,
            "file_path": file_path,
            "content": None,
            "headings": [],
            "paragraphs": [],
            "paragraph_details": [],
            "sections": [],
            "error": str(error),
        }

    lines = content.splitlines()

    headings = _extract_headings(
        lines,
        path.suffix.lower(),
    )

    sections = _build_sections(
        lines,
        headings,
    )

    paragraph_details = _extract_paragraphs(
        lines,
        sections,
    )

    # Preserve the existing interface.
    paragraphs = [
        paragraph["text"]
        for paragraph in paragraph_details
    ]

    return {
        "success": True,
        "file_path": file_path,
        "content": content,
        "headings": headings,
        "paragraphs": paragraphs,
        "paragraph_details": paragraph_details,
        "sections": sections,
        "error": None,
    }
