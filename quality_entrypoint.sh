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

# Helper to reliably extract JSON from chatty tools that print warnings to stdout.
extract_valid_json() {
    local input_file="$1"
    local output_file="$2"
    
    if [ ! -s "$input_file" ]; then
        return 1
    fi

    # Use python to extract the JSON object. It will read the file and try to parse it.
    if python3 -c '
import sys, json, re
def extract(text):
    # Try parsing whole text
    try: return json.loads(text)
    except: pass
    # Try finding the first JSON-like structure
    match = re.search(r"(\{|\[).*(?:\}|\])", text, re.DOTALL)
    if match:
        try: return json.loads(match.group(0))
        except: pass
    return None

try:
    with open(sys.argv[1], "r", encoding="utf-8") as f: data = f.read()
    j = extract(data)
    if j is not None:
        with open(sys.argv[2], "w", encoding="utf-8") as f: json.dump(j, f, indent=2)
        sys.exit(0)
    sys.exit(1)
except Exception as e:
    sys.exit(1)
' "$input_file" "${output_file}.tmp"; then
        mv "${output_file}.tmp" "$output_file"
        return 0
    fi
    
    rm -f "${output_file}.tmp"
    return 1
}

# ── A. Ruff — lint & format check ─────────────────────────────────────────────
separator "A. Lint & Format (ruff)"
ruff check /app --output-format=concise --no-cache > "${OUTPUT_DIR}/ruff_report.txt" 2>&1 || true
if grep -q "All checks passed!" "${OUTPUT_DIR}/ruff_report.txt"; then
    pass "ruff"
else
    cat "${OUTPUT_DIR}/ruff_report.txt"
    fail "ruff — see ${OUTPUT_DIR}/ruff_report.txt"
fi

# ── B. Mypy — static type checking ────────────────────────────────────────────
separator "B. Type Check (mypy)"
mypy /app/app --ignore-missing-imports > "${OUTPUT_DIR}/mypy_report.txt" 2>&1 || true
if grep -q "Success:" "${OUTPUT_DIR}/mypy_report.txt"; then
    pass "mypy"
else
    cat "${OUTPUT_DIR}/mypy_report.txt"
    fail "mypy — see ${OUTPUT_DIR}/mypy_report.txt"
fi

# ── C. Bandit — security scan (source code) ───────────────────────────────────
separator "C. Security Scan — Source (bandit)"
bandit -r /app/app -f json -o "${OUTPUT_DIR}/bandit_report.tmp.json" >/dev/null 2>&1 || true
if extract_valid_json "${OUTPUT_DIR}/bandit_report.tmp.json" "${OUTPUT_DIR}/bandit_report.json"; then
    rm -f "${OUTPUT_DIR}/bandit_report.tmp.json"
    BANDIT_COUNT=$(jq '.results | length' "${OUTPUT_DIR}/bandit_report.json" 2>/dev/null || echo "-1")
    pass "bandit"
    if [ "${BANDIT_COUNT}" != "0" ] && [ "${BANDIT_COUNT}" != "-1" ]; then
        echo "  findings: ${BANDIT_COUNT}"
    fi
else
    fail "bandit — Failed to generate valid JSON report"
fi

# ── D. Radon — cyclomatic complexity ──────────────────────────────────────────
separator "D. Complexity (radon)"
if radon cc /app/app -a -nb 2>&1 | tee "${OUTPUT_DIR}/radon_report.txt"; then
    pass "radon (review report for grade C or below)"
else
    # Radon exits with 1 if there are any C or below grades, but it's advisory.
    pass "radon (review report for grade C or below)"
fi

# ── E. Vulture — dead code ────────────────────────────────────────────────────
separator "E. Dead Code (vulture)"
if vulture /app/app 2>&1 | tee "${OUTPUT_DIR}/vulture_report.txt"; then
    pass "vulture (review report for unused code)"
else
    # Vulture exits with 1 if there is dead code, but it's advisory.
    pass "vulture (review report for unused code)"
fi

# ── F. pip-audit — CVE scan (Python dependencies) ─────────────────────────────
separator "F. Dependency CVE Scan (pip-audit)"
pip-audit --format=json -f json -o "${OUTPUT_DIR}/pip_audit_report.tmp.json" >/dev/null 2>&1 || true
if extract_valid_json "${OUTPUT_DIR}/pip_audit_report.tmp.json" "${OUTPUT_DIR}/pip_audit_report.json"; then
    rm -f "${OUTPUT_DIR}/pip_audit_report.tmp.json"
    VULN_COUNT=$(jq '[.dependencies[].vulns[]] | length' "${OUTPUT_DIR}/pip_audit_report.json" 2>/dev/null || echo "-1")
    if [ "${VULN_COUNT}" = "0" ]; then
        pass "pip-audit — no vulnerabilities found"
    else
        fail "pip-audit — ${VULN_COUNT} vulnerability/ies found, see ${OUTPUT_DIR}/pip_audit_report.json"
    fi
else
    fail "pip-audit — Failed to generate valid JSON report"
fi

# ── G. detect-secrets — secrets scan ──────────────────────────────────────────
separator "G. Secrets Scan (detect-secrets)"
detect-secrets scan /app > "${OUTPUT_DIR}/secrets_scan.tmp.json" 2>&1 || true
if extract_valid_json "${OUTPUT_DIR}/secrets_scan.tmp.json" "${OUTPUT_DIR}/secrets_scan.json"; then
    rm -f "${OUTPUT_DIR}/secrets_scan.tmp.json"
    SECRET_COUNT=$(jq '[.results | to_entries[].value[]] | length' "${OUTPUT_DIR}/secrets_scan.json" 2>/dev/null || echo "-1")
    if [ "${SECRET_COUNT}" = "0" ]; then
        pass "detect-secrets — no secrets detected"
    else
        fail "detect-secrets — ${SECRET_COUNT} potential secret(s) found, see ${OUTPUT_DIR}/secrets_scan.json"
    fi
else
    fail "detect-secrets — Failed to generate valid JSON report"
fi

# ── H. pip-licenses — licence compliance ──────────────────────────────────────
separator "H. Licence Compliance (pip-licenses)"
pip-licenses --format=json --output-file="${OUTPUT_DIR}/pip_licenses.tmp.json" >/dev/null 2>&1 || true
if extract_valid_json "${OUTPUT_DIR}/pip_licenses.tmp.json" "${OUTPUT_DIR}/pip_licenses.json"; then
    rm -f "${OUTPUT_DIR}/pip_licenses.tmp.json"
    pip-licenses --format=plain-vertical 2>&1 | tee "${OUTPUT_DIR}/pip_licenses.txt" || true
    pass "pip-licenses — licence matrix written to ${OUTPUT_DIR}/pip_licenses.json"
else
    fail "pip-licenses — Failed to generate valid JSON report"
fi

# ── I. cyclonedx-bom — CycloneDX SBOM ────────────────────────────────────────
separator "I. SBOM — CycloneDX (cyclonedx-bom)"
cyclonedx-py environment --output-format=json --output-file="${OUTPUT_DIR}/sbom/sbom.cdx.tmp.json" >/dev/null 2>&1 || true
if extract_valid_json "${OUTPUT_DIR}/sbom/sbom.cdx.tmp.json" "${OUTPUT_DIR}/sbom/sbom.cdx.json"; then
    rm -f "${OUTPUT_DIR}/sbom/sbom.cdx.tmp.json"
    pass "cyclonedx-bom — CycloneDX SBOM written to ${OUTPUT_DIR}/sbom/sbom.cdx.json"
else
    fail "cyclonedx-bom — CycloneDX SBOM generation failed (invalid JSON or tool error)"
fi

# ── J. Syft — SPDX SBOM ───────────────────────────────────────────────────────
separator "J. SBOM — SPDX (syft)"
SYFT_CHECK_FOR_APP_UPDATE=false syft dir:/app -q -o spdx-json="${OUTPUT_DIR}/sbom/sbom.spdx.tmp.json" >/dev/null 2>&1 || true
if extract_valid_json "${OUTPUT_DIR}/sbom/sbom.spdx.tmp.json" "${OUTPUT_DIR}/sbom/sbom.spdx.json"; then
    rm -f "${OUTPUT_DIR}/sbom/sbom.spdx.tmp.json"
    pass "syft — SPDX SBOM written to ${OUTPUT_DIR}/sbom/sbom.spdx.json"
else
    fail "syft — SPDX SBOM generation failed (invalid JSON or tool error)"
fi

# ── K. cloc — Lines of Code Metric (Advisory) ─────────────────────────────────
separator "K. Lines of Code (cloc)"
cloc /app --exclude-dir=quality-output,.git,__pycache__ --json --out="${OUTPUT_DIR}/cloc_report.tmp.json" >/dev/null 2>&1 || true
if extract_valid_json "${OUTPUT_DIR}/cloc_report.tmp.json" "${OUTPUT_DIR}/cloc_report.json"; then
    rm -f "${OUTPUT_DIR}/cloc_report.tmp.json"
    pass "cloc — structural lines of code metric written to ${OUTPUT_DIR}/cloc_report.json"
else
    fail "cloc — Failed to generate valid JSON report"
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
echo "  cloc_report.json         — lines of code metrics"
echo "  metadata.json            — provenance and tool versions"
echo "  sbom/sbom.cdx.json       — CycloneDX SBOM (cyclonedx-bom)"
echo "  sbom/sbom.spdx.json      — SPDX SBOM (syft)"
echo ""

# ── Provenance Metadata ───────────────────────────────────────────────────────
cat << EOF > "${OUTPUT_DIR}/metadata.json"
{
  "timestamp_utc": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "tools": {
    "ruff": "$(ruff --version)",
    "mypy": "$(mypy --version)",
    "bandit": "$(bandit --version 2>/dev/null | head -n 1)",
    "cyclonedx-bom": "$(cyclonedx-py --version)",
    "syft": "$(syft --version)",
    "cloc": "v$(cloc --version)"
  }
}
EOF

# ── Force Pretty-Print All JSON Artefacts ─────────────────────────────────────
# Ensure every single JSON file generated in the output directory is nicely 
# formatted as a multi-line structure for human readability.
find "${OUTPUT_DIR}" -type f -name "*.json" | while read -r json_file; do
    if jq . "$json_file" > "${json_file}.tmp" 2>/dev/null; then
        mv "${json_file}.tmp" "$json_file"
    else
        rm -f "${json_file}.tmp"
    fi
done

if [ "${FAILED}" -eq 0 ]; then
    echo "  ✓ ALL CHECKS PASSED — exit 0"
    exit 0
else
    echo "  ✗ ONE OR MORE CHECKS FAILED — exit 1"
    exit 1
fi
