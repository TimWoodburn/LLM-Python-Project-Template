# ${REPO_NAME}

${REPO_DESCRIPTION}

This repository serves as a starting template for new projects primarily generated or heavily assisted by Large Language Models (LLMs). It contains boilerplate documentation, standards, and verification utilities to ensure high quality from day one.

> **Note to Engineer:** This template is a strict, generic baseline. Depending on the context of your specific implementation (e.g., a heavy FastAPI web service vs. a data processing cron job), you are expected to manually amend the dependencies, adjust the Docker configuration, and supply your own organizational adoption/HR policies to suit your project.

## What's Included

### 1. Governance (`docs/governance/`)
* **`llm_preferences.md`**: Default architectural and testing preferences given to LLMs to ensure code conforms to enterprise standards (Containerized Testing, Async Management, Decoupled Logic). Includes contextual escape hatches for heavy web frameworks.

### 2. Standards (`docs/development/`)
* **`coding_standards.md`**: Unforgiving complexity and readability limits for Python and TypeScript code.
* **`frontend_code_quality.md`**: Guide for a strict TS/ESLint frontend tooling stack.
* **`documentation_standards.md`**: Rules for structural documentation elements.
* **`logging.md`**: Structured logging setup, `request_id` correlation, and agent-assisted debug commands.
* **`quality_gate.md`**: Ten-check quality gate — lint, types, security, CVE, secrets, licences, and dual SBOM (CycloneDX + SPDX).
* **`testing_strategy.md`**: A conceptual framework outlining containerized testing, coverage, and best practices.
* **`networking.md`**: Understanding Docker service discovery and avoiding the "localhost" trap.
* **`utilities.md`**: A guide to using the validation/metric scripts provided in the `utilities/` folder.

## Path to Fullstack
While this template is a generic Python baseline, it is designed to be the "Engine" of a larger system. If you are adding an Nginx Proxy or a Frontend:
1.  **Switch to Service Names:** Ensure all inter-container communication uses Docker service names instead of `localhost` (see [Networking Guide](docs/development/networking.md)).
2.  **Unified Context:** If your dependency graph becomes complex, move from `pip` to `uv` or `pip-tools` as outlined in [LLM Preferences](docs/governance/llm_preferences.md).
3.  **Governance:** As your project matures, add your own organizational `LLM_ADOPTION_POLICY.md` to define human-ownership boundaries.

### 3. Utilities (`utilities/`)
* **`verify_docs.py`**: A python script that asserts all documentation follows the documentation_standards, including link checks, mermaid checks, and structural verification.
* **`add_version_tags.py`**: A helper script to keep document versions up-to-date.
* **`requirements.txt`**: Python requirements for the utility scripts.
