[Code Weaver](../README.md) > [Development](README.md) > Documentation Standards
> *Version: 0.7.2 | Last Updated: 2026-02-28*

# Documentation Standards

This document defines the standards for writing, organizing, and maintaining documentation in Code Weaver.

## 1. Principles
1.  **Single Source of Truth**: Do not duplicate information. Link to the authoritative source.
2.  **Navigable**: Every page must have Breadcrumbs and a Footer.
3.  **Verifiable**: Documentation is treated as code and validated via scripts.

## 2. Structure & Hierarchy
*   **README.md**: Entry point for the module/directory.
*   **development/**: Guides for contributors (Coding Standards, Setup).
*   **governance/**: Policies, Reviews, and RFCs.
*   **reference/**: deeply technical details (API, Architecture).

## 3. Formatting Rules

### 3.1 Headers
*   Use `ATX` style headers (`#`).
*   **Hierarchy**:
    *   `# Title` (Once per file)
    *   `## Section`
    *   `### Subsection`
*   **Anchors**: Headers are automatically anchored. Use relatively stable names.

### 3.4 Verification Tags
*   **Version Tag**: Every document must include a version tag block below the breadcrumbs to track currency.
    ```markdown
    > *Version: 0.5.0 | Last Updated: 2026-02-16*
    ```
*   **Validation**: `verify_docs.py` enforces the presence of this tag.

### 3.2 Links
*   **Relative Links**: Always use relative paths (`../folder/file.md`), never absolute paths.
*   **Validation**: All links are validated by `verify_docs.py`.
*   More details on the validator: **[Utilities & Verification](utilities.md)**.

### 3.3 Diagrams (Mermaid)
We use **Mermaid** for all diagrams.
*   **Code Blocks**: Use a code block with the `mermaid` language identifier.
*   **Validation**: The script checks for syntax errors and empty blocks.

Example:

````markdown
```mermaid
graph TD
    A["Input"] --> B["Process"]
    B --> C["Output"]
```
````

## 4. Verification Workflow
Before submitting specific documentation changes, run the verification script:

```bash
python utilities/verify_docs.py
```

See **[Utility Scripts](utilities.md)** for detailed usage.

---

[Back to Development](README.md) | [Back to Documentation Index](../README.md)
