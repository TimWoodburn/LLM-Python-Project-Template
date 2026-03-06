[${REPO_NAME}](../../README.md) > [Development](README.md) > Documentation Standards
> *Version: 1.0.4 | Last Updated: 2026-03-06*

# Documentation Standards

This document defines the standards for writing, organizing, and maintaining documentation in \${REPO_NAME}.

## 1. Principles
1.  **breadcrumbs**: Documents serve as explicit "breadcrumbs" for subsequent LLM sessions and junior engineers. Write them to be easily adoption-able.
2.  **Single Source of Truth**: Do not duplicate information. Link to the authoritative source.
3.  **Navigable**: Every page must have Breadcrumbs at the top and a Footer linking back to `README.md`. Every subdirectory must have an `index/README.md` file.
4.  **Verifiable**: Documentation is treated as code and validated via scripts.

## 2. Structure & Hierarchy
*   **README.md**: Entry point for every module/directory. **Mandatory** for all subdirectories.
*   **development/**: Guides for contributors (Coding Standards, Setup).
*   **governance/**: Policies, Reviews, and RFCs.
*   **reference/**: deeply technical details. 
    *   *Note*: Architecture documents must *only* focus on high-level design. Exclude low-level implementation details.

## 3. Formatting Rules

### 3.1 Headers
*   Use `ATX` style headers (`#`).
*   **Hierarchy**:
    *   `# Title` (Once per file)
    *   `## Section`
    *   `### Subsection`
*   **Anchors**: Headers are automatically anchored. Use relatively stable names.

### 3.2 Verification Tags
*   **Version Tag**: Every document must include a version tag block below the breadcrumbs to track currency.
    ```markdown
    > *Version: 0.5.0 | Last Updated: 2026-02-16*
    ```
*   **Validation**: `verify_docs.py` enforces the presence of this tag.

### 3.3 Links
*   **Relative Links**: Always use relative paths (`../folder/file.md`), never absolute paths.
*   **Validation**: All links are validated by `verify_docs.py`.
*   More details on the validator: **[Utilities & Verification](utilities.md)**.

### 3.4 Diagrams (Mermaid)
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

[Back to Development](README.md) | [Back to Documentation Index](../../README.md)
