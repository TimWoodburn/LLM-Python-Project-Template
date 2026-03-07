#!/usr/bin/env python3
"""
quality_gate.py

A pure Python orchestrator for the LLM-Python project template quality gate.
Executed inside the `quality` Docker container.

This script runs all code quality, security, and supply-chain tools, correctly
manages their exit codes, captures and formats their JSON output (filtering out
terminal noise), and records structural metrics.

Artefacts are dumped locally with `indent=2` into /output.
"""

import json
import os
import subprocess
import sys
from datetime import datetime
from typing import Any

OUTPUT_DIR = os.environ.get("OUTPUT_DIR", "/output")


def separator(title: str) -> None:
    print("\n══════════════════════════════════════════════")
    print(f"  {title}")
    print("══════════════════════════════════════════════")


def pass_msg(msg: str) -> None:
    print(f"  ✓ PASS: {msg}")


def fail_msg(msg: str) -> None:
    print(f"  ✗ FAIL: {msg}")


def run_cmd_capture(cmd: list[str], cwd: str = "/app") -> subprocess.CompletedProcess:
    """Run a shell command, capture stdout/stderr, and return the process result."""
    return subprocess.run(cmd, capture_output=True, cwd=cwd, text=True)


def write_json(data: Any, filepath: str) -> None:
    """Safely write JSON to disk with strict formatting."""
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def extract_json_from_output(text: str) -> Any | None:
    """
    Robustly extract a JSON object from a string that might be polluted
    by terminal warnings or setup logs.
    """
    if not text.strip():
        return None

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Search for the outermost JSON array or object using string indices
    start_obj = text.find("{")
    start_arr = text.find("[")

    if start_obj == -1 and start_arr == -1:
        return None

    start = start_obj if start_obj != -1 and (start_arr == -1 or start_obj < start_arr) else start_arr
    end_char = "}" if start == start_obj else "]"
    end = text.rfind(end_char)

    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass

    return None


def main() -> None:  # noqa: C901
    os.makedirs(f"{OUTPUT_DIR}/sbom", exist_ok=True)
    failed = False

    # ── A. Ruff ──────────────────────────────────────────────────────────────────
    separator("A. Lint & Format (ruff)")
    res_ruff = run_cmd_capture(["ruff", "check", "/app", "--output-format=concise", "--no-cache"])
    with open(f"{OUTPUT_DIR}/ruff_report.txt", "w", encoding="utf-8") as f:
        f.write(res_ruff.stdout)
    if "All checks passed!" in res_ruff.stdout:
        pass_msg("ruff")
    else:
        print(res_ruff.stdout)
        fail_msg(f"ruff — see {OUTPUT_DIR}/ruff_report.txt")
        failed = True

    # ── B. Mypy ──────────────────────────────────────────────────────────────────
    separator("B. Type Check (mypy)")
    res_mypy = run_cmd_capture(["mypy", "/app/app", "--ignore-missing-imports"])
    with open(f"{OUTPUT_DIR}/mypy_report.txt", "w", encoding="utf-8") as f:
        f.write(res_mypy.stdout)
    if "Success:" in res_mypy.stdout:
        pass_msg("mypy")
    else:
        print(res_mypy.stdout)
        fail_msg(f"mypy — see {OUTPUT_DIR}/mypy_report.txt")
        failed = True

    # ── C. Bandit ────────────────────────────────────────────────────────────────
    separator("C. Security Scan — Source (bandit)")
    # Bandit exits with 1 on finding issues, 0 on success.
    res_bandit = run_cmd_capture(["bandit", "-r", "/app/app", "-f", "json", "-q"])
    j_bandit = extract_json_from_output(res_bandit.stdout)
    if j_bandit is not None:
        write_json(j_bandit, f"{OUTPUT_DIR}/bandit_report.json")
        findings = len(j_bandit.get("results", []))
        pass_msg("bandit")
        if findings > 0:
            print(f"  findings: {findings}")
    else:
        fail_msg("bandit — Failed to generate valid JSON report")
        failed = True

    # ── D. Radon ─────────────────────────────────────────────────────────────────
    separator("D. Complexity (radon)")
    res_radon = run_cmd_capture(["radon", "cc", "/app/app", "-a", "-nb"])
    with open(f"{OUTPUT_DIR}/radon_report.txt", "w", encoding="utf-8") as f:
        f.write(res_radon.stdout)
    # Radon is advisory
    pass_msg("radon (review report for grade C or below)")

    # ── E. Vulture ───────────────────────────────────────────────────────────────
    separator("E. Dead Code (vulture)")
    res_vulture = run_cmd_capture(["vulture", "/app/app"])
    with open(f"{OUTPUT_DIR}/vulture_report.txt", "w", encoding="utf-8") as f:
        f.write(res_vulture.stdout)
    # Vulture is advisory
    pass_msg("vulture (review report for unused code)")

    # ── F. pip-audit ─────────────────────────────────────────────────────────────
    separator("F. Dependency CVE Scan (pip-audit)")
    res_audit = run_cmd_capture(["pip-audit", "--format=json"])
    j_audit = extract_json_from_output(res_audit.stdout)
    if j_audit is not None:
        write_json(j_audit, f"{OUTPUT_DIR}/pip_audit_report.json")

        # Count total vulnerabilities (if 'dependencies' array exists)
        vuln_count = 0
        deps = j_audit.get("dependencies", [])
        for dep in deps:
            vuln_count += len(dep.get("vulns", []))

        if vuln_count == 0:
            pass_msg("pip-audit — no vulnerabilities found")
        else:
            fail_msg(f"pip-audit — {vuln_count} vulnerability/ies found, see {OUTPUT_DIR}/pip_audit_report.json")
            failed = True
    else:
        fail_msg("pip-audit — Failed to generate valid JSON report")
        failed = True

    # ── G. detect-secrets ────────────────────────────────────────────────────────
    separator("G. Secrets Scan (detect-secrets)")
    res_secrets = run_cmd_capture(["detect-secrets", "scan", "/app"])
    j_secrets = extract_json_from_output(res_secrets.stdout)
    if j_secrets is not None:
        write_json(j_secrets, f"{OUTPUT_DIR}/secrets_scan.json")
        finding_count = sum(len(hits) for hits in j_secrets.get("results", {}).values())
        if finding_count == 0:
            pass_msg("detect-secrets — no secrets detected")
        else:
            fail_msg(f"detect-secrets — {finding_count} potential secret(s) found, see {OUTPUT_DIR}/secrets_scan.json")
            failed = True
    else:
        fail_msg("detect-secrets — Failed to generate valid JSON report")
        failed = True

    # ── H. pip-licenses ──────────────────────────────────────────────────────────
    separator("H. Licence Compliance (pip-licenses)")
    res_lic_json = run_cmd_capture(["pip-licenses", "--format=json"])
    j_lic = extract_json_from_output(res_lic_json.stdout)
    if j_lic is not None:
        write_json(j_lic, f"{OUTPUT_DIR}/pip_licenses.json")

    res_lic_txt = run_cmd_capture(["pip-licenses", "--format=plain-vertical"])
    with open(f"{OUTPUT_DIR}/pip_licenses.txt", "w", encoding="utf-8") as f:
        f.write(res_lic_txt.stdout)

    if j_lic is not None:
        pass_msg(f"pip-licenses — licence matrix written to {OUTPUT_DIR}/pip_licenses.json")
    else:
        fail_msg("pip-licenses — Failed to generate valid JSON report")
        failed = True

    # ── I. cyclonedx-bom ─────────────────────────────────────────────────────────
    separator("I. SBOM — CycloneDX (cyclonedx-bom)")
    res_cdx = run_cmd_capture(["cyclonedx-py", "environment", "--output-format=json"])
    j_cdx = extract_json_from_output(res_cdx.stdout)
    if j_cdx is not None:
        write_json(j_cdx, f"{OUTPUT_DIR}/sbom/sbom.cdx.json")
        pass_msg(f"cyclonedx-bom — CycloneDX SBOM written to {OUTPUT_DIR}/sbom/sbom.cdx.json")
    else:
        fail_msg("cyclonedx-bom — CycloneDX SBOM generation failed")
        failed = True

    # ── J. Syft ──────────────────────────────────────────────────────────────────
    separator("J. SBOM — SPDX (syft)")
    env = os.environ.copy()
    env["SYFT_CHECK_FOR_APP_UPDATE"] = "false"
    res_syft = subprocess.run(
        ["syft", "dir:/app", "-q", "-o", "spdx-json"],
        capture_output=True,
        cwd="/app",
        text=True,
        env=env,
    )
    j_syft = extract_json_from_output(res_syft.stdout)
    if j_syft is not None:
        write_json(j_syft, f"{OUTPUT_DIR}/sbom/sbom.spdx.json")
        pass_msg(f"syft — SPDX SBOM written to {OUTPUT_DIR}/sbom/sbom.spdx.json")
    else:
        fail_msg("syft — SPDX SBOM generation failed")
        failed = True

    # ── K. cloc ──────────────────────────────────────────────────────────────────
    separator("K. Lines of Code (cloc)")
    res_cloc = run_cmd_capture(["cloc", "/app", "--exclude-dir=quality-output,.git,__pycache__", "--json"])
    j_cloc = extract_json_from_output(res_cloc.stdout)
    if j_cloc is not None:
        write_json(j_cloc, f"{OUTPUT_DIR}/cloc_report.json")
        pass_msg(f"cloc — structural lines of code metric written to {OUTPUT_DIR}/cloc_report.json")
    else:
        fail_msg("cloc — Failed to generate valid JSON report")
        failed = True

    # ── Summary ──────────────────────────────────────────────────────────────────
    separator("Quality Gate Summary")
    print(f"\n  Artefacts written to: {OUTPUT_DIR}/\n")
    print("  ruff_report.txt          — lint results")
    print("  mypy_report.txt          — type errors")
    print("  bandit_report.json       — source security findings")
    print("  radon_report.txt         — complexity grades")
    print("  vulture_report.txt       — unused code")
    print("  pip_audit_report.json    — CVE findings")
    print("  secrets_scan.json        — potential secrets")
    print("  pip_licenses.json        — licence matrix")
    print("  cloc_report.json         — lines of code metrics")
    print("  metadata.json            — provenance and tool versions")
    print("  sbom/sbom.cdx.json       — CycloneDX SBOM (cyclonedx-bom)")
    print("  sbom/sbom.spdx.json      — SPDX SBOM (syft)\n")

    # ── Provenance Metadata ──────────────────────────────────────────────────────
    def get_tool_version(cmd: list[str]) -> str:
        try:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            return res.stdout.strip().split("\n")[0]
        except Exception:
            return "unknown"

    metadata = {
        "timestamp_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tools": {
            "ruff": get_tool_version(["ruff", "--version"]),
            "mypy": get_tool_version(["mypy", "--version"]),
            "bandit": get_tool_version(["bandit", "--version"]),
            "cyclonedx-bom": get_tool_version(["cyclonedx-py", "--version"]),
            "syft": get_tool_version(["syft", "--version"]),
            "cloc": "v" + get_tool_version(["cloc", "--version"]),
        },
    }
    write_json(metadata, f"{OUTPUT_DIR}/metadata.json")

    # ── Exit ─────────────────────────────────────────────────────────────────────
    if not failed:
        print("  ✓ ALL CHECKS PASSED — exit 0")
        sys.exit(0)
    else:
        print("  ✗ ONE OR MORE CHECKS FAILED — exit 1")
        sys.exit(1)


if __name__ == "__main__":
    main()
