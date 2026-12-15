"""Automated Lab 5 & Lab 9 quality gate runner and report generator."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess  # nosec B404
import sys
from typing import Any


@dataclass(frozen=True)
class GateSpec:
    """Configuration for a single static-analysis or test quality gate."""

    name: str
    module: str
    args: tuple[str, ...]
    report_filename: str
    display_command: str


@dataclass(frozen=True)
class GateResult:
    """Structured outcome for a completed quality gate execution."""

    name: str
    passed: bool
    exit_code: int
    report_path: str
    summary_metric: str
    metrics: dict[str, Any]


def _resolve_python_executable(project_root: Path) -> Path:
    """Return the project's virtualenv Python path or current interpreter."""
    venv_python = project_root / ".venv" / "bin" / "python"
    if venv_python.exists():
        return venv_python
    return Path(sys.executable)


def _run_module_command(
    python_exe: Path,
    module: str,
    args: tuple[str, ...],
    project_root: Path,
) -> tuple[int, str]:
    """Execute ``python -m <module> ...`` safely without a shell."""
    cmd: list[str] = [str(python_exe), "-m", module, *args]
    completed = subprocess.run(  # nosec B603
        cmd,
        cwd=str(project_root),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=False,
        check=False,
    )
    return completed.returncode, completed.stdout


def _evaluate_flake8(
    spec: GateSpec,
    exit_code: int,
    output: str,
    report_path: str,
) -> GateResult:
    """Parse flake8 output and evaluate PEP 8 compliance."""
    issue_lines = [line for line in output.splitlines() if line.strip()]
    issues_count = len(issue_lines)
    passed = exit_code == 0 and issues_count == 0
    return GateResult(
        name=spec.name,
        passed=passed,
        exit_code=exit_code,
        report_path=report_path,
        summary_metric=f"{issues_count} issues (max-line-length=79)",
        metrics={
            "status": "passed" if passed else "failed",
            "command": spec.display_command,
            "exit_code": exit_code,
            "issues_count": issues_count,
            "report_path": report_path,
            "max_line_length": 79,
        },
    )


def _evaluate_pylint(
    spec: GateSpec,
    exit_code: int,
    output: str,
    report_path: str,
) -> GateResult:
    """Parse pylint score and verify it meets the >= 9.50/10 threshold."""
    score_match = re.search(r"rated at (-?\d+(?:\.\d+)?)/10", output)
    score = float(score_match.group(1)) if score_match else 0.0
    msg_pattern = re.compile(r"^.+:\d+:\d+: [CRWEF]\d+:", re.MULTILINE)
    messages_count = len(msg_pattern.findall(output))
    threshold = 9.50
    fatal_or_usage_error = (exit_code & 1) != 0 or (exit_code & 32) != 0
    passed = (
        score_match is not None
        and score >= threshold
        and not fatal_or_usage_error
    )
    return GateResult(
        name=spec.name,
        passed=passed,
        exit_code=exit_code,
        report_path=report_path,
        summary_metric=f"{score:.2f} / 10.00 (min {threshold:.2f})",
        metrics={
            "status": "passed" if passed else "failed",
            "command": spec.display_command,
            "exit_code": exit_code,
            "score": round(score, 2),
            "threshold": threshold,
            "report_path": report_path,
            "messages_count": messages_count,
        },
    )


def _evaluate_mypy(
    spec: GateSpec,
    exit_code: int,
    output: str,
    report_path: str,
) -> GateResult:
    """Parse mypy strict type-checking output."""
    success_match = re.search(
        r"Success: no issues found in (\d+) source files?",
        output,
    )
    error_summary_match = re.search(
        r"Found (\d+) errors? in (\d+) files?",
        output,
    )
    if success_match:
        errors_count = 0
        files_checked = int(success_match.group(1))
    elif error_summary_match:
        errors_count = int(error_summary_match.group(1))
        files_checked = int(error_summary_match.group(2))
    else:
        error_lines = [
            line for line in output.splitlines() if ": error:" in line
        ]
        errors_count = len(error_lines)
        files_checked = 0

    passed = exit_code == 0 and errors_count == 0
    return GateResult(
        name=spec.name,
        passed=passed,
        exit_code=exit_code,
        report_path=report_path,
        summary_metric=f"{errors_count} errors ({files_checked} files)",
        metrics={
            "status": "passed" if passed else "failed",
            "command": spec.display_command,
            "exit_code": exit_code,
            "errors_count": errors_count,
            "report_path": report_path,
            "files_checked": files_checked,
        },
    )


def _extract_severity_count(output: str, label: str) -> int:
    """Extract a Bandit severity count line such as ``Medium: 0``."""
    match = re.search(rf"^\s*{re.escape(label)}:\s*(\d+)\s*$", output, re.M)
    return int(match.group(1)) if match else 0


def _evaluate_bandit(
    spec: GateSpec,
    exit_code: int,
    output: str,
    report_path: str,
) -> GateResult:
    """Parse Bandit SAST severity metrics."""
    by_sev_section = output.split("Total issues (by severity):", maxsplit=1)
    sev_block = (
        by_sev_section[1].split("Total issues (by confidence):", maxsplit=1)[0]
        if len(by_sev_section) > 1
        else ""
    )
    low_count = _extract_severity_count(sev_block, "Low")
    medium_count = _extract_severity_count(sev_block, "Medium")
    high_count = _extract_severity_count(sev_block, "High")
    undefined_count = _extract_severity_count(sev_block, "Undefined")
    issues_total = low_count + medium_count + high_count + undefined_count

    loc_match = re.search(r"Total lines of code:\s*(\d+)", output)
    lines_of_code = int(loc_match.group(1)) if loc_match else 0

    passed = exit_code == 0 and issues_total == 0
    return GateResult(
        name=spec.name,
        passed=passed,
        exit_code=exit_code,
        report_path=report_path,
        summary_metric=f"{issues_total} issues ({lines_of_code} LOC)",
        metrics={
            "status": "passed" if passed else "failed",
            "command": spec.display_command,
            "exit_code": exit_code,
            "issues_total": issues_total,
            "high": high_count,
            "medium": medium_count,
            "low": low_count,
            "report_path": report_path,
            "lines_of_code": lines_of_code,
        },
    )


def _evaluate_unittest(
    spec: GateSpec,
    exit_code: int,
    output: str,
    report_path: str,
) -> GateResult:
    """Parse unittest discovery output and verify 100% pass rate."""
    ran_match = re.search(r"Ran (\d+) tests? in ([0-9.]+)s", output)
    tests_run = int(ran_match.group(1)) if ran_match else 0
    duration_seconds = float(ran_match.group(2)) if ran_match else 0.0

    failures = _extract_unittest_counter(output, "failures")
    errors = _extract_unittest_counter(output, "errors")
    skipped = _extract_unittest_counter(output, "skipped")

    passed = (
        exit_code == 0
        and tests_run > 0
        and failures == 0
        and errors == 0
        and skipped == 0
    )
    return GateResult(
        name=spec.name,
        passed=passed,
        exit_code=exit_code,
        report_path=report_path,
        summary_metric=f"{tests_run} passed in {duration_seconds:.2f}s",
        metrics={
            "status": "passed" if passed else "failed",
            "command": spec.display_command,
            "exit_code": exit_code,
            "tests_run": tests_run,
            "failures": failures,
            "errors": errors,
            "skipped": skipped,
            "report_path": report_path,
            "duration_seconds": round(duration_seconds, 3),
        },
    )


def _extract_unittest_counter(output: str, label: str) -> int:
    """Extract failure/error/skipped counts from unittest summary lines."""
    match = re.search(rf"{re.escape(label)}=(\d+)", output)
    return int(match.group(1)) if match else 0


_EVALUATORS = {
    "flake8": _evaluate_flake8,
    "pylint": _evaluate_pylint,
    "mypy": _evaluate_mypy,
    "bandit": _evaluate_bandit,
    "unittest": _evaluate_unittest,
}

_GATE_SPECS: tuple[GateSpec, ...] = (
    GateSpec(
        name="flake8",
        module="flake8",
        args=("backend", "tests", "run.py", "scripts"),
        report_filename="flake8_report.txt",
        display_command="flake8 backend tests run.py scripts",
    ),
    GateSpec(
        name="pylint",
        module="pylint",
        args=("backend", "run.py", "scripts"),
        report_filename="pylint_report.txt",
        display_command="pylint backend run.py scripts",
    ),
    GateSpec(
        name="mypy",
        module="mypy",
        args=("backend", "run.py", "scripts"),
        report_filename="mypy_report.txt",
        display_command="mypy backend run.py scripts",
    ),
    GateSpec(
        name="bandit",
        module="bandit",
        args=("-r", "backend", "run.py", "scripts"),
        report_filename="bandit_report.txt",
        display_command="bandit -r backend run.py scripts",
    ),
    GateSpec(
        name="unittest",
        module="unittest",
        args=("discover", "-s", "tests", "-v"),
        report_filename="unittest_report.txt",
        display_command="python -m unittest discover -s tests -v",
    ),
)


def _write_report(report_file: Path, content: str) -> None:
    """Write normalized tool output to a quality report text file."""
    normalized = content if content.endswith("\n") else f"{content}\n"
    report_file.write_text(normalized, encoding="utf-8")


def _print_summary_table(
    results: list[GateResult],
    overall_passed: bool,
) -> None:
    """Render an aligned console summary table of all executed gates."""
    border = (
        "+" + "-" * 12 + "+" + "-" * 10 + "+"
        + "-" * 34 + "+" + "-" * 42 + "+"
    )
    header = (
        f"| {'Gate':<10} | {'Status':<8} | {'Metric':<32} | "
        f"{'Report':<40} |"
    )
    print(border)
    print(header)
    print(border)
    for result in results:
        status_text = "PASSED" if result.passed else "FAILED"
        row = (
            f"| {result.name:<10} | {status_text:<8} | "
            f"{result.summary_metric:<32} | {result.report_path:<40} |"
        )
        print(row)
    print(border)
    overall_label = "PASSED" if overall_passed else "FAILED"
    print(f"Overall Quality Status: {overall_label}")


def run_all_gates(
    project_root: Path | None = None,
) -> tuple[bool, dict[str, Any]]:
    """Execute all 5 quality gates, write reports, and return summary JSON."""
    root = (
        project_root
        if project_root is not None
        else Path(__file__).resolve().parent.parent
    )
    reports_dir = root / "docs" / "quality_reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    python_exe = _resolve_python_executable(root)

    results: list[GateResult] = []
    gates_payload: dict[str, dict[str, Any]] = {}

    for spec in _GATE_SPECS:
        exit_code, output = _run_module_command(
            python_exe=python_exe,
            module=spec.module,
            args=spec.args,
            project_root=root,
        )
        report_file = reports_dir / spec.report_filename
        _write_report(report_file, output)
        rel_report = f"docs/quality_reports/{spec.report_filename}"
        evaluator = _EVALUATORS[spec.name]
        result = evaluator(spec, exit_code, output, rel_report)
        results.append(result)
        gates_payload[spec.name] = result.metrics

    overall_passed = all(result.passed for result in results)
    summary: dict[str, Any] = {
        "status": "passed" if overall_passed else "failed",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "pylint_score": gates_payload["pylint"]["score"],
        "unittest_count": gates_payload["unittest"]["tests_run"],
        "gates": gates_payload,
    }

    summary_path = reports_dir / "summary.json"
    summary_path.write_text(
        json.dumps(summary, indent=2) + "\n",
        encoding="utf-8",
    )
    _print_summary_table(results, overall_passed)
    return overall_passed, summary


def main() -> int:
    """CLI entrypoint for executing all quality gates."""
    passed, _ = run_all_gates()
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
