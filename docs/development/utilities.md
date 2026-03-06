[${REPO_NAME}](../../README.md) > [Development](README.md) > Utilities
> *Version: 1.0.3 | Last Updated: 2026-03-06*

# Utility Scripts

The `utilities/` directory contains helper scripts for maintaining the codebase, validating documentation, and verifying metrics.

## 1. Add Version Tags (`add_version_tags.py`)

This script automatically adds or updates a version and date tag to all markdown files in the `docs/` directory.

### Usage
```bash
python utilities/add_version_tags.py [--version 0.5.0] [--date 2024-01-01]
```
**Important**: By default, the script reads the latest Git tag (`git describe --tags`). If you are preparing a new release and haven't created the git tag yet, you **must** supply the `--version` argument (e.g., `--version 1.0.2`), otherwise it will stamp the documents with the *previous* version. It only falls back to `package.json` if Git is unavailable.

---

## 2. Verify Documentation (`verify_docs.py`)

This script ensures the documentation is healthy, navigable, and compliant with our standards. It checks for breadcrumbs, broken links, valid Mermaid diagrams, and **Version Tags**.

### Usage
Run from the project root:
```bash
python utilities/verify_docs.py
```

### Checks Performed
1.  **Broken Links**: 
    *   Verifies that related files exist (e.g., `[Link](file.md)`).
    *   **Anchor Validation**: Verifies that fragment links (e.g., `[Link](file.md#header)`) point to actual headers in the target file.
2.  **Mermaid Diagrams**:
    *   Validates that `mermaid` blocks are not empty.
    *   Checks for valid diagram types (e.g., `graph`, `sequenceDiagram`).
    *   Checks for basic syntax errors (e.g., unclosed braces).
3.  **Navigation**:
    *   Ensures Breadcrumbs exist at the top of non-README files.
    *   Ensures a Navigation Footer (`[Back to...]`) exists at the bottom.
4.  **Formatting**:
    *   Detects banned Unicode icons in headers (to prevent rendering issues).

### Dealing with "Duplicate Headers"
The verification script is permissive regarding duplicate headers (e.g., multiple `#### Example` headers are allowed). However, ensure each header is contextually clear.

---

## 2. Verify Metrics (`verify_metrics.py`)

This script validates the JSON output of the code analysis engine against the expected schema.

### Usage
```bash
python utilities/verify_metrics.py
```

### Dependencies
Requires dependencies listed in `utilities/requirements.txt`:
```bash
pip install -r utilities/requirements.txt
```

---

[Back to Development](README.md) | [Back to Documentation Index](../../README.md)
