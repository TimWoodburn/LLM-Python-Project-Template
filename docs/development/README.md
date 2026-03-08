[${REPO_NAME}](../../README.md) > Development Overview
> *Version: 1.1.1 | Last Updated: 2026-03-08*

# Development Standards

This directory contains the core development rules and utilities necessary to contribute to the codebase effectively. These documents serve as constraints for both human engineers and LLMs to prevent architectural drift.

## Index

*   **[Coding Standards](coding_standards.md)**: Unforgiving complexity and readability limits for Python and TypeScript code.
*   **[Documentation Standards](documentation_standards.md)**: Required structural elements, Mermaid diagram rules, and verification paths.
*   **[Frontend Code Quality](frontend_code_quality.md)**: Guide for the strict TS/ESLint frontend tooling stack.
*   **[Logging Strategy](logging.md)**: Structured logging setup, request ID correlation, and agent-assisted debug workflow.
*   **[Quality Gate](quality_gate.md)**: Ten-check quality gate — lint, types, security, CVE, secrets, licences, and dual SBOM generation.
*   **[Testing Strategy](testing_strategy.md)**: A conceptual framework outlining containerized testing, coverage, and best practices.
*   **[Networking & Service Discovery](networking.md)**: Guide to Docker networking and avoiding "localhost" pitfalls.
*   **[Utilities](utilities.md)**: A guide to using the validation/metric scripts provided in the `utilities/` folder (e.g., `verify_docs.py`).

---
[Back to \${REPO_NAME} Index](../../README.md)
