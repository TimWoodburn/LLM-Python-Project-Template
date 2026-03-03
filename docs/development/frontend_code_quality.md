[Code Weaver](../README.md) > [Development](README.md) > Frontend Code Quality
> *Version: 0.7.2 | Last Updated: 2026-02-28*

# Frontend Code Quality

This document describes the tools that enforce frontend code quality, how to run each check locally, and what the rules mean in practice.

For the *standards themselves* (naming, component structure, TypeScript patterns) see **[Coding Standards § 3](code_weaver_coding_standards.md#3-frontend-typescript-standards)**.
For *testing* see **[Frontend Testing](frontend_testing.md)**.

---

## 1. Tool Stack

| Tool | Version | Role | Config |
|---|---|---|---|
| **TypeScript** | 5.8 | Static type checker | `tsconfig.app.json` |
| **ESLint** | 9.x | Linter — catches bugs and style | `eslint.config.js` |
| **Prettier** | 3.x | Formatter — enforces consistent style | `.prettierrc` |
| **Knip** | 5.x | Dead-code finder | `knip.config.ts` |
| **Husky** | 9.x | Git hook runner | `.husky/pre-commit` |
| **lint-staged** | 15.x | Runs Prettier + ESLint only on staged files | `package.json` |

---

## 2. Running Checks

> **Windows note**: `npm` is not available in the host PowerShell session because Node is only installed inside Docker. Run all quality checks via the `playwright` service, which has Node + `node_modules` pre-installed:

```bash
# Wrap any npm script with this prefix:
docker compose --profile e2e run --rm playwright sh -c "<npm command>"

# Examples:
docker compose --profile e2e run --rm playwright sh -c "npm run type-check"
docker compose --profile e2e run --rm playwright sh -c "npm run lint"
docker compose --profile e2e run --rm playwright sh -c "npm run format:check"
docker compose --profile e2e run --rm playwright sh -c "npm run format"
docker compose --profile e2e run --rm playwright sh -c "npm run lint:dead"
```

| Command | Requirement |
|---|---|
| `npm run type-check` | Zero errors (strict mode) |
| `npm run lint` | Zero **errors**; warnings are allowed |
| `npm run format:check` | Zero diff — all files already formatted |
| `npm run format` | Writes Prettier changes in-place (dev use, not CI) |
| `npm run lint:dead` | Advisory — review findings, not a hard gate |

**Pre-commit (automatic):**
`lint-staged` runs Prettier + ESLint on every staged `.ts`/`.tsx` file, then `tsc --noEmit` runs across the whole project. A failing hook aborts the commit with the relevant error output.

To bypass in emergencies only:
```bash
git commit --no-verify -m "emergency: ..."
```

---

## 3. TypeScript Strict Mode

`tsconfig.app.json` enables `"strict": true` which activates all seven compiler flags at once:

| Flag | What it catches |
|---|---|
| `strictNullChecks` | Null/undefined dereferences at compile time |
| `strictFunctionTypes` | Unsafe function parameter variance |
| `strictBindCallApply` | Wrong argument types to `.bind`, `.call`, `.apply` |
| `strictPropertyInitialization` | Class properties not initialised in constructors |
| `noImplicitAny` | Variables inferred as `any` without an explicit annotation |
| `noImplicitThis` | `this` with an implicit `any` type |
| `alwaysStrict` | Emits `"use strict"` and enforces strict mode semantics |

Additional flags enabled separately:

| Flag | Meaning |
|---|---|
| `noUnusedLocals` | Variables declared but never read |
| `noUnusedParameters` | Function parameters declared but never used |
| `noFallthroughCasesInSwitch` | `switch` cases that fall through without `break`/`return` |

**Pattern**: Prefer `unknown` over `any` when a type is genuinely dynamic, then narrow with a type guard. The `no-explicit-any` ESLint rule enforces this as a warning so legitimate uses are visible at review time.

---

## 4. ESLint Rules

`eslint.config.js` extends `typescript-eslint/recommended` and adds:

| Rule | Level | What it enforces |
|---|---|---|
| `@typescript-eslint/no-unused-vars` | **error** | Dead variables/imports must be removed. Params starting with `_` are exempt. |
| `@typescript-eslint/no-explicit-any` | **warn** | Prefer `unknown` + narrowing. Warns so reviews surface uses. |
| `react-hooks/rules-of-hooks` | **error** | Hooks must be called at top-level, never inside conditions or loops. |
| `react-hooks/exhaustive-deps` | **warn** | `useEffect`/`useMemo` dependency arrays must be complete. |
| `react-refresh/only-export-components` | **warn** | Vite HMR works best when files only export React components. |

**`_` prefix convention** — an argument or variable intentionally unused can be prefixed with `_` to silence the error:

```typescript
// Unused function parameter: rename to _err
onError: (_err) => {
  // Error toast handled by hook; no extra action needed
}
```

**Shadcn / Radix UI exceptions** — `src/components/ui/**` is excluded from the linter's project scope because those files are Shadcn-generated and may contain patterns (empty interfaces, constant re-exports) that would otherwise produce noise. Do not edit files in `ui/` directly; regenerate them with the Shadcn CLI.

---

## 5. Prettier Configuration

`.prettierrc`:

```json
{
  "semi": true,
  "singleQuote": true,
  "tabWidth": 2,
  "trailingComma": "es5",
  "printWidth": 100,
  "bracketSameLine": false
}
```

Key choices:
- **100-char print width** — matches the 120-char Python limit in spirit; avoids excessive line wrapping without encouraging over-long lines.
- **Single quotes** — consistent with Tailwind class strings and common React style.
- **Trailing commas (ES5)** — cleaner diffs when adding array/object entries.

All 88 source files were validated against this config at introduction — **zero reformatting was required**, confirming the existing style was already consistent.

---

## 6. Knip — Dead Code

Knip finds unused files, exports, and npm dependencies. Its report is **advisory** — review findings manually before deleting anything.

```bash
docker compose --profile e2e run --rm playwright sh -c "npm run lint:dead"
```

### Exclusions

`knip.config.ts` excludes:

| Exclusion | Reason |
|---|---|
| `src/components/ui/**` | Shadcn-generated — not our dead code |
| `src/hooks/use-mobile.tsx` | Used by `ui/sidebar.tsx` (excluded above) |
| `src/hooks/use-toast.ts` | Re-exported via `ui/use-toast.ts` (excluded above) |
| All `@radix-ui/*` packages | Peer-deps of the excluded Shadcn components |
| Other Shadcn peers | `cmdk`, `date-fns`, `vaul`, `zod`, `recharts`, etc. |

### Known remaining findings

Six exported interfaces in `config.ts`, `preciseModeStore.ts`, and `ComponentConfigPanel.tsx` show as unused externally. They are retained as public API surface for potential consumers (e.g., test fixtures, future integrations):

```
ComponentConfigPanelProps   src/components/config/ComponentConfigPanel.tsx
PreciseStoreState           src/store/preciseModeStore.ts
GeneratedCodebase           src/types/config.ts
System                      src/types/config.ts
Subsystem                   src/types/config.ts
Component                   src/types/config.ts
```

To remove their public surface, change `export interface` to `interface` in those files.

### Safe deletion workflow

```
1. docker compose --profile e2e run --rm playwright sh -c "npm run lint:dead"   # review the report
2. Remove the file/export     # targeted edit
3. docker compose --profile e2e run --rm playwright sh -c "npm run type-check"   # confirm no broken imports
4. docker compose --profile e2e run --rm playwright   # confirm all tests pass
5. git commit -m "chore: remove dead code"
```

---

## 7. Pre-commit Gate

`.husky/pre-commit` is configured to run on every `git commit`:

```bash
npx lint-staged    # Prettier + ESLint --fix on staged src/**/*.{ts,tsx}
npm run type-check # Full TypeScript strict check across all files
```

> **Windows note**: `npm` and `npx` are not available in the host shell, so the Husky hook fails silently and commits proceed without it. Use `--no-verify` explicitly when you need to bypass, and run the equivalent checks manually via Docker **before** committing:
>
> ```bash
> docker compose --profile e2e run --rm playwright sh -c "npm run lint"
> docker compose --profile e2e run --rm playwright sh -c "npm run type-check"
> docker compose --profile e2e run --rm playwright sh -c "npm run format:check"
> ```

`lint-staged` config (in `package.json`):
```json
"lint-staged": {
  "src/**/*.{ts,tsx}": [
    "prettier --write",
    "eslint --fix"
  ]
}
```

This means **every committed file is automatically formatted and linted** on systems where npm is in PATH — on Windows, run the Docker checks above manually before each commit.

---

## See Also

- **[Coding Standards](code_weaver_coding_standards.md)** — naming conventions, component structure, TypeScript rules
- **[Frontend Testing](frontend_testing.md)** — Playwright E2E suite
- **[Developer Guide](developer_guide.md)** — full project setup and workflow
- `eslint.config.js`, `.prettierrc`, `knip.config.ts`, `tsconfig.app.json` — config files (in-repo)

---
[Back to Development](README.md) | [Back to Documentation Index](../README.md)
