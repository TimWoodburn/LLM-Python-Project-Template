[${REPO_NAME}](../../README.md) > [Development](README.md) > Coding Standards
> *Version: 1.0.2 | Last Updated: 2026-03-03*

# \${REPO_NAME} Coding Standards

**Authority**: This document defines the *non-negotiable* engineering standards for the \${REPO_NAME} project. Code that violates these rules will be rejected by the CI pipeline.

> **How to Run Checks**: See **[Frontend Code Quality](frontend_code_quality.md)** or **[Testing Strategy](testing_strategy.md)** for exact commands to run lints, types, and tests.

---

## 1. The Golden Rule
> **"Code is read much more often than it is written."** -> *Guido van Rossum*

We optimize for **Readability** and **Maintainability** over cleverness. If you write "clever" one-liners that Junior Engineers cannot understand, you have failed.

### 1.1 Safety Protocol
**"Trust, but Verify."**
Any tool or action that modifies code is considered a **Destructive Operation**.
*   **Examples**: Auto-Formatters (Black), Dead Code Removal (Vulture/Knip), Manual Refactoring.
*   **Must be followed by**: A dedicated Regression Test (e.g., `pytest` or `npm test`).
*   **Reason**: Removing "unused" code can break dynamic imports or reflection.
*   **Workflow**: `Modify -> Test -> Commit`.

---

## 2. Backend Standards (Python)

We follow **PEP 8** with strict enforcement.

### 2.1 Tooling Stack
| Aspect | Tool | Configuration | Rule |
| :--- | :--- | :--- | :--- |
| **All-in-One** | **Ruff** | `pyproject.toml` | **120 char limit**. Replaces Black, Isort, Pylint, Flake8. Fast, unified linting and formatting. |
| **Types** | **Mypy** | `pyproject.toml` | **Strict Typing**. `strict=True`. No `Any` where possible. Warns on missing return types and Optionals. |
| **Docs** | **Pydocstyle**| `google` | Every public function/class must have a docstring. |
| **Dead Code**| **Vulture**| `whitelist.py`| **Zero Dead Code**. Finds unused functions/classes. |
| **Metrics**| **Radon** | `cc` | **Grade A or B** only. No "C" (Complex) code allowed. |
| **Security**| **Bandit**| `-r` | **No High/Medium issues**. (Finds `exec`, hardcoded secrets). |

### 2.2 PEP 8 Logic Enforcement (The "Code Rules")
**Ruff** enforces the actual coding rules defined in PEP 8 and modern Python practices:

*   **Naming Conventions**:
    *   Variables/Functions: `snake_case` (e.g., `user_id` not `userId`).
    *   Classes: `CapWords` (e.g., `UserFactory` not `user_factory`).
    *   Constants: `UPPER_CASE` (e.g., `MAX_RETRY`).
*   **Imports**: Must be at top of file, grouped by (Standard -> Third Party -> Local).
*   **Safety**:
    *   No "Bare Excepts" (`except:` is banned; must use `except Exception:`).
    *   No unused variables or imports (dead code).
*   **Logging** (enforced by Ruff rule `T201`):
    *   `print()` is **banned**. All output must go through `get_logger()` from `app.logging`.
    *   *Bad*: `print(f"Created item {item.id}")`
    *   *Good*: `log.info("item_created", item_id=str(item.id))`
    *   Use consistent `event=` strings (greppable constants, not sentences).
    *   Pass context as keyword arguments — never embed values in the event string.
    *   Use `exc_info=True` on error/exception calls to attach the full traceback.
    *   See **[Logging Strategy](logging.md)** for the full usage guide and debug commands.

### 2.3 Complexity Thresholds (Hard Limits)
We enforce simple code using **Ruff McCabe checks** and **Radon**.

| Metric | Limit | Rationale |
| :--- | :--- | :--- |
| **Max Branches** | **12** | If you have 12 `if/else`, split the function. |
| **Max Arguments** | **5** | If you need 6 argments, use a Data Class / Config Object. |
| **Max Locals** | **15** | Use helper functions to reduce scope. |
| **Max Statements**| **50** | A function should do *one* thing. |
| **Cyclomatic Complexity** | **< 10** | (Radon Score A). |
| **Maintainability Idx** | **> 50?** | (Radon MI). If low, refactor immediately. |
| **Security Risk** | **Zero** | (Bandit). No `eval()`, `exec()`, or weak crypto. |

### 2.4 Documentation Format (Google Style)
Every function must explain *Args*, *Returns*, and *Raises*.
See **[Documentation Standards](documentation_standards.md)** for full guidelines.

```python
def calculate_metrics(code: str, language: str) -> Dict[str, int]:
    """Calculates complexity metrics for a given source string.

    Args:
        code: The raw source code content.
        language: 'python', 'cpp', or 'javascript'.

    Returns:
        A dictionary containing 'loc', 'complexity', and 'comment_ratio'.

    Raises:
        ValueError: If the language is not supported.
    """
    pass
```

### 2.5 Type Safety
Do not use `list` or `dict` without generics.
*   **Bad**: `def process(items: list):`
*   **Good**: `def process(items: List[str]):`

### 2.6 Framework specific: Pydantic V2 Only
LLMs frequently attempt to use obsolete Pydantic V1 APIs which will break modern apps.
*   **Dict Conversion**: NEVER use `.dict()`. Always use `.model_dump()` or `.model_dump_json()`.
*   **Parsing**: NEVER use `.parse_obj()`. Always use `.model_validate()`.
*   **Config**: Use `model_config = ConfigDict(...)` instead of `class Config:`.

---

## 3. Frontend & TypeScript Standards

We prioritize **Accessibility (a11y)** and **Type Integrity**.

### 3.1 Tooling Stack

> For commands and full config details see **[Frontend Code Quality](frontend_code_quality.md)**.

| Aspect | Tool | Config | Rule | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Style** | **Prettier 3.x** | `.prettierrc` | Run on save / pre-commit via lint-staged | ✓ Configured |
| **Lint** | **ESLint 9.x** | `eslint.config.js` | Zero errors; `no-unused-vars` active; `no-explicit-any` warns | ✓ Configured |
| **Types** | **TSC 5.8** | `tsconfig.app.json` | `strict: true` + `noUnusedLocals` + `noUnusedParameters`. Zero errors. | ✓ Configured |
| **Dead Code** | **Knip 5.x** | `knip.config.ts` | No unused files or exports (Shadcn ui/ excluded) | ✓ Configured |
| **Gate** | **Husky + lint-staged** | `.husky/pre-commit` | Blocks commits that fail Prettier, ESLint, or `tsc` | ✓ Configured |

### 3.2 React Components
*   **Functional Components Only**: No Class bindings.
*   **Props Interface**: Must be defined immediately above the component.
*   **Hooks**: Logic should be extracted to `use[Feature]` hooks if it exceeds 20 lines.

```tsx
// Good Component Structure
interface Props {
  title: string;
  isActive?: boolean;
}

export const StatusBadge = ({ title, isActive = false }: Props) => {
  return (
    <div className={isActive ? "bg-green-500" : "bg-gray-500"}>
      {title}
    </div>
  );
};
```

### 3.3 TypeScript Purity
*   **Strict Mode**: `strict: true` in `tsconfig.app.json` — all seven compiler flags active (see **[Frontend Code Quality § 3](frontend_code_quality.md#3-typescript-strict-mode)**).
*   **No Enums**: Use Union Types instead.
    *   *Bad*: `enum Status { Active, Inactive }`
    *   *Good*: `type Status = 'active' | 'inactive';`
*   **No `any`**: Use `unknown` if truly dynamic, then narrow it. The `@typescript-eslint/no-explicit-any` ESLint rule surfaces any remaining uses as warnings.
*   **Unused params**: prefix with `_` (e.g., `_err`, `_e`) to silence the `no-unused-vars` rule when the variable must be declared but not consumed.

---

## 4. Testing Strategy

Code without tests is **Legacy Code**.

### 4.1 Coverage Targets
*   **Global**: > 80% Line Coverage.
*   **Core Logic**: > 90% Line Coverage (Generator, Parsers).

### 4.2 Backend (Pytest)
*   **Unit Tests**: Mock external services (S3, Redis).
*   **Integration Tests**: Use the Docker container to test real flows.
*   **Naming**: Files must be `test_*.py`. Functions must be `test_scenario_expectation`.

### 4.3 Frontend (Vitest)
*   **Behavioral**: Test what the user *sees* (`screen.getByText`), not implementation details (`wrapper.state`).
*   **Mocking**: Mock network requests using `msw` or `vi.spyOn`.

---

## 5. Version Control (Git)

We use **Conventional Commits** to automate our changelog.

### Format
`type(scope): subject`

*   **feat**: A new feature (e.g., `feat(generator): add support for Rust`)
*   **fix**: A bug fix (e.g., `fix(ui): resolve overlap in sidebar`)
*   **docs**: Documentation only (e.g., `docs: update coding standards`)
*   **chore**: Maintenance (e.g., `chore: update dependencies`)
*   **refactor**: Code change that neither fixes a bug nor adds a feature

### Rules: Commit Format
1.  **Atomic Commits**: One logical change per commit.
2.  **No "WIP"**: Squash your "work in progress" commits before merging.
3.  **Review**: No code merges to `main` without one approval.

---

## 6. Infrastructure Standards (Docker)

Dockerfiles are code. Treat them with the same respect.

### 6.1 Dockerfile Rules
1.  **Pin Versions**: Never use `:latest` in production.
    *   *Bad*: `FROM python:3`
    *   *Good*: `FROM python:3.10-slim-bullseye`
    *   *Why*: Reproducibility.
2.  **Multi-Stage Builds**: Separate Build from Run.
    *   Your final image should not match your build image.
    *   Result: Smaller, safer images (no compiler tools in prod).
3.  **Non-Root User**: Always switch to a generic user (`appuser`) at the end.
    *   *Why*: If compromised, the attacker is not root.

### 6.2 Docker Compose Rules
1.  **Service Naming**: Use snake_case (e.g., `builder_service`).
2.  **Environment Variables**: No secrets in `docker-compose.yml`. Use `.env` or secrets.
3.  **Restart Policy**: `restart: unless-stopped` for persistent services.
4.  **Healthchecks**: Every service must define a `healthcheck` so dependent services wait properly.

---
[Back to Development](README.md) | [Back to Documentation Index](../../README.md)

