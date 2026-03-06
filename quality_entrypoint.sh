#!/usr/bin/env bash
# quality_entrypoint.sh
#
# Runs the full quality gate and writes all artefacts to /output.
# Exit code 0 = all checks passed.
# Exit code 1 = one or more checks failed.
#
# Mount a host directory to /output to retain artefacts:
#   docker compose --profile quality run --rm quality
#   → artefacts land in ./quality-output/ (see docker-compose.yml)
#
# Each section prints a clear header and its result so the output is
# readable both by humans in a terminal and by an LLM agent parsing logs.

set -euo pipefail

OUTPUT_DIR="${OUTPUT_DIR:-/output}"
mkdir -p "${OUTPUT_DIR}/sbom"

FAILED=0

separator() { echo ""; echo "══════════════════════════════════════════════"; echo "  $1"; echo "══════════════════════════════════════════════"; }
pass()  { echo "  ✓ PASS: $1"; }
fail()  { echo "  ✗ FAIL: $1"; FAILED=1; }

# ── A. Ruff — lint & format check ─────────────────────────────────────────────
separator "A. Lint & Format (ruff)"
if ruff check /app --output-format=concise --no-cache 2>&1 | tee "${OUTPUT_DIR}/ruff_report.txt"; then
    pass "ruff"
else
    fail "ruff — see ${OUTPUT_DIR}/ruff_report.txt"
fi

# ── B. Mypy — static type checking ────────────────────────────────────────────
separator "B. Type Check (mypy)"
if mypy /app/app --ignore-missing-imports 2>&1 | tee "${OUTPUT_DIR}/mypy_report.txt"; then
    pass "mypy"
else
    fail "mypy — see ${OUTPUT_DIR}/mypy_report.txt"
fi

# ── C. Bandit — security scan (source code) ───────────────────────────────────
separator "C. Security Scan — Source (bandit)"
if bandit -r /app/app -f json -o "${OUTPUT_DIR}/bandit_report.json" 2>&1; then
    pass "bandit"
    cat "${OUTPUT_DIR}/bandit_report.json" | jq '.results | length' | xargs -I{} echo "  findings: {}"
else
    fail "bandit — see ${OUTPUT_DIR}/bandit_report.json"
fi

# ── D. Radon — cyclomatic complexity ──────────────────────────────────────────
separator "D. Complexity (radon)"
radon cc /app/app -a -nb 2>&1 | tee "${OUTPUT_DIR}/radon_report.txt" || true
pass "radon (review report for grade C or below)"

# ── E. Vulture — dead code ────────────────────────────────────────────────────
separator "E. Dead Code (vulture)"
vulture /app/app 2>&1 | tee "${OUTPUT_DIR}/vulture_report.txt" || true
pass "vulture (review report for unused code)"

# ── F. pip-audit — CVE scan (Python dependencies) ─────────────────────────────
separator "F. Dependency CVE Scan (pip-audit)"
if pip-audit --format=json 2>&1 | jq . > "${OUTPUT_DIR}/pip_audit_report.json"; then
    VULN_COUNT=$(cat "${OUTPUT_DIR}/pip_audit_report.json" | jq '[.dependencies[].vulns[]] | length')
    if [ "${VULN_COUNT}" -eq 0 ]; then
        pass "pip-audit — no vulnerabilities found"
    else
        fail "pip-audit — ${VULN_COUNT} vulnerability/ies found, see ${OUTPUT_DIR}/pip_audit_report.json"
    fi
else
    fail "pip-audit — see ${OUTPUT_DIR}/pip_audit_report.json"
fi

# ── G. detect-secrets — secrets scan ──────────────────────────────────────────
separator "G. Secrets Scan (detect-secrets)"
detect-secrets scan /app 2>&1 | sed -n '/^{/,$p' | tee "${OUTPUT_DIR}/secrets_scan.json" || true
SECRET_COUNT=$(cat "${OUTPUT_DIR}/secrets_scan.json" | jq '[.results | to_entries[].value[]] | length')
if [ "${SECRET_COUNT}" -eq 0 ]; then
    pass "detect-secrets — no secrets detected"
else
    fail "detect-secrets — ${SECRET_COUNT} potential secret(s) found, see ${OUTPUT_DIR}/secrets_scan.json"
fi

# ── H. pip-licenses — licence compliance ──────────────────────────────────────
separator "H. Licence Compliance (pip-licenses)"
pip-licenses --format=json --output-file="${OUTPUT_DIR}/pip_licenses.json" 2>&1 || true
pip-licenses --format=plain-vertical 2>&1 | tee "${OUTPUT_DIR}/pip_licenses.txt" || true
pass "pip-licenses — licence matrix written to ${OUTPUT_DIR}/pip_licenses.json"

# ── I. cyclonedx-bom — CycloneDX SBOM ────────────────────────────────────────
separator "I. SBOM — CycloneDX (cyclonedx-bom)"
if cyclonedx-py environment \
    --output-format=json \
    --output-file=/dev/stdout 2>&1 | jq . > "${OUTPUT_DIR}/sbom/sbom.cdx.json"; then
    pass "cyclonedx-bom — CycloneDX SBOM written to ${OUTPUT_DIR}/sbom/sbom.cdx.json"
else
    fail "cyclonedx-bom — CycloneDX SBOM generation failed"
fi

# ── J. Syft — SPDX SBOM ───────────────────────────────────────────────────────
separator "J. SBOM — SPDX (syft)"
if syft dir:/app \
    -o spdx-json 2>&1 | jq . > "${OUTPUT_DIR}/sbom/sbom.spdx.json"; then
    pass "syft — SPDX SBOM written to ${OUTPUT_DIR}/sbom/sbom.spdx.json"
else
    fail "syft — SPDX SBOM generation failed"
fi

# ── Summary ───────────────────────────────────────────────────────────────────
separator "Quality Gate Summary"
echo ""
echo "  Artefacts written to: ${OUTPUT_DIR}/"
echo ""
echo "  ruff_report.txt          — lint results"
echo "  mypy_report.txt          — type errors"
echo "  bandit_report.json       — source security findings"
echo "  radon_report.txt         — complexity grades"
echo "  vulture_report.txt       — unused code"
echo "  pip_audit_report.json    — CVE findings"
echo "  secrets_scan.json        — potential secrets"
echo "  pip_licenses.json        — licence matrix"
echo "  sbom/sbom.cdx.json       — CycloneDX SBOM (cyclonedx-bom)"
echo "  sbom/sbom.spdx.json      — SPDX SBOM (syft)"
echo ""

if [ "${FAILED}" -eq 0 ]; then
    echo "  ✓ ALL CHECKS PASSED — exit 0"
    exit 0
else
    echo "  ✗ ONE OR MORE CHECKS FAILED — exit 1"
    exit 1
fi
