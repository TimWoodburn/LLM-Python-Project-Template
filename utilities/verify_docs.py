import os
import re
from pathlib import Path
from typing import Dict, List, Set, Tuple

# Configuration
# Resolve docs dir relative to this script's location
DOCS_DIR = (Path(__file__).parent.parent / "docs").resolve()

# Regex Patterns
UNICODE_ICON_PATTERN = re.compile(
    r"[\u2600-\u26ff\U0001f300-\U0001f5ff\U0001f600-\U0001f64f\U0001f680-\U0001f6ff\U0001f900-\U0001f9ff]"
)
LINK_PATTERN = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
IMAGE_PATTERN = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
BREADCRUMB_PATTERN = re.compile(r"^\[[^\]]+\]\(.*README\.md\) > ")
HEADER_PATTERN = re.compile(r"^(#{1,6})\s+(.*)")

# Exclusion List
EXCLUDE_PATTERNS = [
    r"governance/adoption_.*",
    r"governance/llm_adoption_policy\.md",
    r"governance/codeweaver_docs_review\.md",
    r"audit_scorecards/.*",
]


def slugify(text: str) -> str:
    """
    Converts a header text to a GitHub-style anchor slug.
    Example: "My Header!" -> "my-header"
    """
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s]+", "-", text)
    return text


def parse_anchors(file_path: Path) -> Tuple[Set[str], List[str]]:
    """
    Parses a markdown file to extract all header anchors.
    Returns:
        anchors (Set[str]): Set of valid slugs.
        issues (List[str]): List of duplicate header issues.
    """
    anchors = set()
    issues = []

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        lines = content.splitlines()

        seen_slugs = {}  # slug -> count
        in_code_block = False

        for i, line in enumerate(lines):
            stripped = line.strip()

            # Toggle code block state
            if stripped.startswith("```"):
                in_code_block = not in_code_block
                continue

            if in_code_block:
                continue

            # Check for headers
            if line.startswith("#"):
                match = HEADER_PATTERN.match(stripped)
                if match:
                    header_text = match.group(2)
                    slug = slugify(header_text)

                    if slug in seen_slugs:
                        seen_slugs[slug] += 1
                        # GitHub handles duplicates by appending -1, -2, etc.
                        slug = f"{slug}-{seen_slugs[slug] - 1}"
                    else:
                        seen_slugs[slug] = 0

                    anchors.add(slug)

    except Exception as e:
        issues.append(f"Could not parse anchors: {e}")

    return anchors, issues


def check_mermaid_block(block: str, line_offset: int) -> List[str]:
    """
    Validates a Mermaid diagram block using heuristic checks.
    """
    issues = []
    lines = block.strip().splitlines()

    # 1. Structure Check: Must have content
    if not lines:
        return [f"Line {line_offset}: Empty Mermaid block"]

    # 2. Keyword Check
    KEYWORDS = [
        "graph",
        "pipeline",
        "flowchart",
        "sequenceDiagram",
        "classDiagram",
        "stateDiagram",
        "stateDiagram-v2",
        "erDiagram",
        "gantt",
        "pie",
        "journey",
        "gitGraph",
        "mindmap",
        "timeline",
        "sankey-beta",
        "xychart-beta",
        "block-beta",
        "packet-beta",
        "kanban",
        "architecture-beta",
    ]

    first_word = lines[0].strip().split()[0] if lines[0].strip() else ""
    if first_word not in KEYWORDS:
        issues.append(
            f"Line {line_offset}: Unknown diagram type '{first_word}' (Must start with graph, flowchart, etc.)"
        )

    # 3. Content Heuristic
    if len(lines) < 2 and first_word in [
        "graph",
        "flowchart",
        "sequenceDiagram",
        "classDiagram",
        "stateDiagram",
        "stateDiagram-v2",
        "erDiagram",
    ]:
        issues.append(f"Line {line_offset}: Diagram has no content (only declaration)")

    # 4. Syntax Safety Check
    open_chars = {"{": "}", "[": "]", "(": ")"}
    for i, line in enumerate(lines):
        line = line.strip()
        if not line or line.startswith("%%"):
            continue
        stack = []
        for char in line:
            if char in open_chars:
                stack.append(char)
            elif char in open_chars.values() and stack and char == open_chars[stack[-1]]:
                stack.pop()
        if stack:
            issues.append(f"Line {line_offset + i}: Potential unclosed brace '{stack[-1]}' in '{line}'")

    return issues


def verify_file(file_path: Path, all_anchors: Dict[Path, Set[str]]) -> List[str]:
    """
    Verifies a single markdown file for compliance standards.
    """
    # Check excludes
    try:
        rel_path = file_path.relative_to(DOCS_DIR).as_posix()
        for pattern in EXCLUDE_PATTERNS:
            if re.match(pattern, rel_path):
                return []
    except ValueError:
        return []

    issues = []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
            lines = content.splitlines()
    except Exception as e:
        return [f"Could not read file: {e}"]

    # Strip code blocks for link checking
    content_no_code = re.sub(r"```[\s\S]*?```", "", content)
    content_no_code = re.sub(r"`[^`\n]+`", "", content_no_code)

    # 1. Breadcrumbs
    is_readme = file_path.name == "README.md"
    if not is_readme:
        has_breadcrumb = False
        for i in range(min(3, len(lines))):
            if BREADCRUMB_PATTERN.match(lines[i]):
                has_breadcrumb = True
                break
        if not has_breadcrumb:
            issues.append("Missing Breadcrumb Header")

    # 2. Footer
    if not is_readme:
        has_footer = False
        for line in lines[-5:]:
            if "[Back to" in line and "README.md)" in line:
                has_footer = True
                break
        if not has_footer and len(lines) > 5:
            issues.append("Missing Navigation Footer")

    # 3. Unicode
    for i, line in enumerate(lines):
        if UNICODE_ICON_PATTERN.search(line):
            issues.append(f"Line {i + 1}: Found Unicode Icon")

    # 4. Links & Anchors
    base_dir = file_path.parent
    for match in LINK_PATTERN.finditer(content_no_code):
        link_text = match.group(1)
        link_target = match.group(2)

        if link_target.startswith("http") or link_target.startswith("mailto"):
            continue
        if link_target.startswith("#"):
            # Self-reference
            anchor = link_target[1:]
            if anchor and anchor not in all_anchors.get(file_path, set()):
                issues.append(f"Broken Anchor: {link_text} -> {link_target} (Header not found in this file)")
            continue

        target_parts = link_target.split("#")
        target_path_str = target_parts[0]
        target_anchor = target_parts[1] if len(target_parts) > 1 else None

        if not target_path_str:
            continue

        target_path = (base_dir / target_path_str).resolve()

        if not target_path.exists():
            issues.append(f"Broken link: {link_text} -> {link_target}")
        elif target_anchor:
            # Check if anchor exists in target file
            # We need to look up target_path in our all_anchors dict
            # keys are absolute paths
            if target_path in all_anchors:
                if target_anchor not in all_anchors[target_path]:
                    issues.append(
                        f"Broken Anchor Link: {link_text} -> {link_target} (File exists, but header '{target_anchor}' not found)"
                    )
            else:
                # Target might not be a markdown file we parsed (e.g. source code)
                if target_path.suffix == ".md":
                    pass  # Should have been parsed?

    # 5. Images
    for match in IMAGE_PATTERN.finditer(content_no_code):
        img_alt = match.group(1)
        img_src = match.group(2)
        if img_src.startswith("http"):
            continue
        target_path = (base_dir / img_src).resolve()
        if not target_path.exists():
            issues.append(f"Broken Image: {img_alt} -> {img_src}")

    # 6. Mermaid
    for match in re.finditer(r"```mermaid([\s\S]*?)```", content):
        block_content = match.group(1)
        start_index = match.start()
        line_number = content[:start_index].count("\n") + 1
        issues.extend(check_mermaid_block(block_content, line_number))

    # 7. Version Tag (Check if Breadcrumb exists)
    if not is_readme:
        # If we have a breadcrumb, we expect a version tag nearby
        has_version_tag = False

        # Look in the first 10 lines
        VERSION_TAG_PATTERN = re.compile(r"^> \*Version: .*? \| Last Updated: .*?\*$")

        for i in range(min(10, len(lines))):
            if VERSION_TAG_PATTERN.match(lines[i].strip()):
                has_version_tag = True
                break

        # Only enforce if breadcrumb is present (some files might be exempt)
        has_breadcrumb = False
        for i in range(min(3, len(lines))):
            if BREADCRUMB_PATTERN.match(lines[i]):
                has_breadcrumb = True
                break

        if has_breadcrumb and not has_version_tag:
            issues.append("Missing Version/Date Tag (Run utilities/add_version_tags.py)")

    return issues


def main():
    import sys

    sys.stdout.reconfigure(encoding="utf-8")

    print("==========================================")
    print("   ${REPO_NAME} Documentation Verifier")
    print("==========================================")

    all_docs = list(DOCS_DIR.rglob("*.md"))
    print(f"Found {len(all_docs)} markdown files.")

    files_with_issues = set()

    # PASS 1: Parse all Anchors
    print("Pass 1: Parsing Anchors & Headers...")
    all_file_anchors = {}
    total_issues = 0

    for doc in all_docs:
        anchors, issues = parse_anchors(doc)
        all_file_anchors[doc] = anchors
        if issues:
            print(f"WARNING: {doc.relative_to(DOCS_DIR)}")
            files_with_issues.add(doc)
            for i in issues:
                print(f"  - {i}")
                total_issues += 1

    print("-" * 40)

    # PASS 2: Verify Content
    print("Pass 2: Verifying Links & Content...")

    for doc in all_docs:
        file_issues = verify_file(doc, all_file_anchors)
        if file_issues:
            files_with_issues.add(doc)
            print(f"FAILED: {doc.relative_to(DOCS_DIR)}")
            for issue in file_issues:
                print(f"  - {issue}")
                total_issues += 1

    print("-" * 40)
    if total_issues == 0:
        print("SUCCESS: Documentation is clean. No issues found.")
    else:
        print(f"FAILURE: Found {total_issues} issues in {len(files_with_issues)} files (and header checks).")


if __name__ == "__main__":
    main()
