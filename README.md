# LLM-Derived Python Project Template

This repository serves as a starting template for new projects primarily generated or heavily assisted by Large Language Models (LLMs). It contains boilerplate documentation, standards, and verification utilities to ensure high quality from day one.

## What's Included

### 1. Governance (`docs/governance/`)
* **`llm_adoption_policy.md`**: The official 5-phase SOP for adopting LLM-generated code into human ownership.
* **`llm_preferences.md`**: Default architectural and testing preferences given to LLMs to ensure code conforms to enterprise standards (Containerized Testing, Async Management, Decoupled Logic).

### 2. Standards (`docs/development/`)
* **`coding_standards.md`**: Unforgiving complexity and readability limits for Python and TypeScript code.
* **`frontend_code_quality.md`**: Guide for a strict TS/ESLint frontend tooling stack.
* **`documentation_standards.md`**: Rules for structural documentation elements.
* **`testing_strategy.md`**: A conceptual framework outlining containerized testing, coverage, and best practices.
* **`utilities.md`**: A guide to using the validation/metric scripts provided in the `utilities/` folder.

### 3. Utilities (`utilities/`)
* **`verify_docs.py`**: A python script that asserts all documentation follows the documentation_standards, including link checks, mermaid checks, and structural verification.
* **`add_version_tags.py`**: A helper script to keep document versions up-to-date.
* **`requirements.txt`**: Python requirements for the utility scripts.

## Using this Template in Gitea

Gitea supports Repository Templates! When you create a new repository in Gitea, select this repository from the **Template Repository** dropdown. 

All files and folder structures will automatically copy over to the new repository, giving you an immediate, rigorous baseline to start building.

### Variable Injection
If desired, you can create a `.gitea/template` file in this repository to automatically replace strings (like project names) when a new repository is created. Refer to the Gitea documentation for advanced templating usage.
