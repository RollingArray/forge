"""
FORGE Release Evidence Tests

Author:
-------
Ranjoy Sen

Purpose:
--------
Verifies generation and recording of release validation evidence.

Responsibilities:
-----------------
- Test backend Pytest summary generation.
- Verify E2E failure evidence recording.
- Verify E2E pass evidence recording.
"""


import json
import stat
from pathlib import Path

import pytest

from scripts.release.evidence import (
    generate_pytest_summary,
    initialize_e2e_gate,
    record_e2e_failure,
    record_e2e_pass,
    validate_e2e_gate,
)


def test_generates_valid_pytest_summary(tmp_path: Path):
    report = tmp_path / "pytest.xml"
    log = tmp_path / "pytest.log"
    output = tmp_path / "summary.json"

    report.write_text("""<?xml version="1.0"?>
<testsuites>
  <testsuite tests="2" failures="0" errors="0" skipped="0">
    <testcase classname="sample" name="test_one" time="0.10"/>
    <testcase classname="sample" name="test_two" time="0.20"/>
  </testsuite>
</testsuites>
""")
    log.write_text("2 passed, 1 warning in 0.30s\n")

    result = generate_pytest_summary(report, log, output)

    assert result["status"] == "PASSED"
    assert result["discovered"] == 2
    assert result["passed"] == 2
    assert result["failed"] == 0
    assert result["warning_count"] == 1
    assert result["duration_seconds"] == 0.3
    assert json.loads(output.read_text()) == result


def test_rejects_pytest_failure(tmp_path: Path):
    report = tmp_path / "pytest.xml"
    log = tmp_path / "pytest.log"
    output = tmp_path / "summary.json"

    report.write_text("""<testsuites>
  <testsuite tests="2" failures="1" errors="0" skipped="0">
    <testcase classname="sample" name="test_one" time="0.1">
      <failure message="failed">assert False</failure>
    </testcase>
    <testcase classname="sample" name="test_two" time="0.2"/>
  </testsuite>
</testsuites>
""")
    log.write_text("1 failed, 1 passed in 0.30s\n")

    with pytest.raises(ValueError, match="100% release requirement"):
        generate_pytest_summary(report, log, output)

    summary = json.loads(output.read_text())
    assert summary["status"] == "FAILED"
    assert summary["discovered"] == 2
    assert summary["failed"] == 1
    assert summary["passed"] == 1


def test_rejects_missing_pytest_report(tmp_path: Path):
    with pytest.raises(ValueError, match="JUnit report is missing"):
        generate_pytest_summary(
            tmp_path / "missing.xml",
            tmp_path / "pytest.log",
            tmp_path / "summary.json",
        )



def _prepare_candidate(tmp_path: Path):
    test_runs = tmp_path / "test-runs"
    run_dir = test_runs / "candidate-1"
    run_dir.mkdir(parents=True)

    active = test_runs / "active.json"
    active_data = {
        "candidate_id": "candidate-1",
        "sha256": "abc123",
        "status": "PREPARED",
        "created_at": "2026-11-17T09:00:00+00:00",
        "run_dir": str(run_dir.resolve()),
        "runtime": str(run_dir / "runtime" / "forge-deployment"),
        "api_pid": 12345,
        "nginx_pid": 12346,
        "api_url": "http://127.0.0.1:18875",
        "ui_url": "http://127.0.0.1:18876",
    }
    active.write_text(json.dumps(active_data, indent=2) + "\n")
    active_bytes = active.read_bytes()

    gate = initialize_e2e_gate(
        active,
        run_dir,
        "candidate-1",
        "abc123",
    )

    return active, run_dir, active_bytes, gate


def test_initializes_prepared_e2e_gate_atomically(tmp_path: Path):
    active, run_dir, active_bytes, result = _prepare_candidate(tmp_path)
    gate_path = run_dir / "release-gate.json"

    assert result["status"] == "PREPARED"
    assert result["candidate_id"] == "candidate-1"
    assert result["sha256"] == "abc123"
    assert result["run_dir"] == str(run_dir.resolve())
    assert json.loads(gate_path.read_text()) == result
    assert stat.S_IMODE(gate_path.stat().st_mode) == 0o600
    assert not (run_dir / ".release-gate.json.tmp").exists()
    assert active.read_bytes() == active_bytes


def test_rejects_duplicate_gate_initialization(tmp_path: Path):
    active, run_dir, _, _ = _prepare_candidate(tmp_path)

    with pytest.raises(ValueError, match="already exists"):
        initialize_e2e_gate(
            active, run_dir, "candidate-1", "abc123"
        )


def test_records_e2e_failure_without_mutating_active_metadata(
    tmp_path: Path,
):
    active, run_dir, active_bytes, _ = _prepare_candidate(tmp_path)

    result = record_e2e_failure(
        active,
        run_dir,
        "candidate-1",
        "abc123",
        "2026-11-17T10:00:00+00:00",
        "automated-e2e",
    )

    assert result["status"] == "FAILED"
    assert result["failed_stage"] == "automated-e2e"
    assert result["candidate_id"] == "candidate-1"
    assert result["sha256"] == "abc123"
    assert json.loads((run_dir / "release-gate.json").read_text()) == result
    assert active.read_bytes() == active_bytes
    assert json.loads(active.read_text())["api_pid"] == 12345


def test_records_successful_e2e_release_gate_without_mutating_active(
    tmp_path: Path,
):
    active, run_dir, active_bytes, _ = _prepare_candidate(tmp_path)
    candidate_dir = tmp_path / "candidates" / "candidate-1"

    (run_dir / "reports").mkdir()
    (run_dir / "evidence").mkdir()
    candidate_dir.mkdir(parents=True)

    automated = {"discovered": 99, "passed": 99, "status": "PASSED"}
    real_email = {"discovered": 1, "passed": 1, "status": "PASSED"}
    backend = {"discovered": 531, "passed": 531, "status": "PASSED"}

    (run_dir / "reports" / "automated-summary.json").write_text(
        json.dumps(automated)
    )
    (run_dir / "reports" / "real-email-summary.json").write_text(
        json.dumps(real_email)
    )
    (candidate_dir / "manifest.json").write_text(
        json.dumps({"backend_pytest": backend})
    )

    result = record_e2e_pass(
        active,
        run_dir,
        "candidate-1",
        "abc123",
        "2026-11-17T10:00:00+00:00",
    )

    assert result["status"] == "PASSED"
    assert result["automated_tests_expected"] == 99
    assert result["real_email_tests_expected"] == 1
    assert result["backend_pytest_expected"] == 531
    assert result["real_email_completion"] == (
        "User completed visible browser verification"
    )
    assert result["run_dir"] == str(run_dir.resolve())
    assert json.loads((run_dir / "release-gate.json").read_text()) == result
    assert active.read_bytes() == active_bytes
    assert json.loads(active.read_text())["status"] == "PREPARED"


def test_rejects_success_when_backend_pytest_evidence_is_missing(
    tmp_path: Path,
):
    active, run_dir, active_bytes, _ = _prepare_candidate(tmp_path)
    candidate_dir = tmp_path / "candidates" / "candidate-1"

    (run_dir / "reports").mkdir()
    candidate_dir.mkdir(parents=True)

    (run_dir / "reports" / "automated-summary.json").write_text(
        json.dumps({"discovered": 99})
    )
    (run_dir / "reports" / "real-email-summary.json").write_text(
        json.dumps({"discovered": 1})
    )
    (candidate_dir / "manifest.json").write_text(
        json.dumps({"backend_pytest": {"status": "FAILED"}})
    )

    with pytest.raises(ValueError, match="Backend Pytest evidence"):
        record_e2e_pass(
            active,
            run_dir,
            "candidate-1",
            "abc123",
            "2026-11-17T10:00:00+00:00",
        )

    assert active.read_bytes() == active_bytes
    assert json.loads(
        (run_dir / "release-gate.json").read_text()
    )["status"] == "PREPARED"


def test_rejects_active_candidate_identity_mismatch(tmp_path: Path):
    active, run_dir, _, _ = _prepare_candidate(tmp_path)

    with pytest.raises(ValueError, match="candidate ID"):
        validate_e2e_gate(
            active, run_dir, "different-candidate", "abc123"
        )


def test_rejects_release_gate_sha_mismatch(tmp_path: Path):
    active, run_dir, _, _ = _prepare_candidate(tmp_path)
    gate_path = run_dir / "release-gate.json"
    gate = json.loads(gate_path.read_text())
    gate["sha256"] = "wrong-sha"
    gate_path.write_text(json.dumps(gate))

    with pytest.raises(ValueError, match="SHA-256"):
        validate_e2e_gate(
            active, run_dir, "candidate-1", "abc123"
        )


@pytest.mark.parametrize("terminal_status", ["FAILED", "PASSED"])
def test_rejects_reuse_of_terminal_e2e_gate(
    tmp_path: Path,
    terminal_status: str,
):
    active, run_dir, _, _ = _prepare_candidate(tmp_path)
    gate_path = run_dir / "release-gate.json"
    gate = json.loads(gate_path.read_text())
    gate["status"] = terminal_status
    gate_path.write_text(json.dumps(gate))

    with pytest.raises(ValueError, match="not PREPARED"):
        validate_e2e_gate(
            active, run_dir, "candidate-1", "abc123"
        )


def test_rejects_active_run_directory_mismatch(tmp_path: Path):
    active, run_dir, _, _ = _prepare_candidate(tmp_path)
    active_data = json.loads(active.read_text())
    active_data["run_dir"] = str(tmp_path / "another-run")
    active.write_text(json.dumps(active_data))

    with pytest.raises(ValueError, match="run directory"):
        validate_e2e_gate(
            active, run_dir, "candidate-1", "abc123"
        )
