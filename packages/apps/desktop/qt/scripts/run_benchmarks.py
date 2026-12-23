"""Run validation benchmarks and write reproducible reports."""

from __future__ import annotations

import json
from pathlib import Path

from emotive_eeg_desktop.core.benchmarks import run_benchmarks

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmarks"


def markdown_report(report: dict[str, object]) -> str:
    lines = [
        "# Validation benchmark results",
        "",
        f"Generated: `{report['generated_at']}`  ",
        f"Passed: **{report['passed']}/{report['total']}** in {report['duration_seconds']} s",
        "",
        "| Benchmark | Value | Target | Result |",
        "|---|---:|---:|---|",
    ]
    for row in report["results"]:
        status = "PASS" if row["passed"] else "FAIL"
        lines.append(
            f"| {row['name']} | {row['value']} {row['unit']} | {row['target']} | {status} |"
        )
    lines.extend(["", "## Limitations", ""])
    lines.extend(f"- {item}" for item in report["limitations"])
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    report = run_benchmarks()
    OUT.mkdir(exist_ok=True)
    (OUT / "benchmark-results.json").write_text(json.dumps(report, indent=2) + "\n")
    (OUT / "benchmark-results.md").write_text(markdown_report(report))
    print(markdown_report(report))
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
