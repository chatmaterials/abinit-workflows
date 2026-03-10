#!/usr/bin/env python3

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], cwd=ROOT, text=True, capture_output=True, check=True)


def run_json(*args: str):
    return json.loads(run(*args).stdout)


def ensure(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    fixture = ROOT / "fixtures" / "completed-gs"
    checked = run_json("scripts/check_abinit_job.py", str(fixture), "--json")
    ensure(checked["missing_inputs"] == [], "fixture should not miss ABINIT input")
    ensure(checked["warnings"] == [], "fixture should not emit warnings")

    summary = run_json("scripts/summarize_abinit_run.py", str(fixture), "--json")
    ensure(summary["completed"] is True, "fixture should be marked completed")
    ensure(abs(summary["final_etotal_Ha"] + 8.7654321) < 1e-6, "fixture etotal should be parsed")

    failure = ROOT / "fixtures" / "missing-restart"
    checked_failure = run_json("scripts/check_abinit_job.py", str(failure), "--json")
    ensure(any("getden 1" in warning for warning in checked_failure["warnings"]), "failure fixture should report missing DEN restart")
    ensure(any("getwfk 1" in warning for warning in checked_failure["warnings"]), "failure fixture should report missing WFK restart")
    recovery = run_json("scripts/recommend_abinit_recovery.py", str(failure), "--json")
    ensure(recovery["severity"] == "error", "missing ABINIT restart artifacts should be an error-level recovery case")
    ensure(any("parent" in action.lower() for action in recovery["recommended_actions"]), "recovery advice should mention rerunning or restoring the parent stage")
    ensure(recovery["safe_to_reuse_existing_state"] is False, "missing ABINIT restart artifacts should not allow state reuse")

    temp_dir = Path(tempfile.mkdtemp(prefix="abinit-regression-"))
    nscf_dir = Path(tempfile.mkdtemp(prefix="abinit-nscf-regression-"))
    try:
        run("scripts/make_abinit_inputs.py", str(temp_dir), "--task", "band", "--scheduler", "none")
        generated = run_json("scripts/check_abinit_job.py", str(temp_dir), "--json")
        ensure(isinstance(generated, list) and len(generated) == 2, "generated band workflow should have two stages")
        ensure(generated[0]["input_file"].endswith("gs.abi"), "first stage should contain gs.abi")
        ensure(generated[1]["input_file"].endswith("band.abi"), "second stage should contain band.abi")
        workflow_plan = (temp_dir / "WORKFLOW_PLAN.md").read_text()
        ensure("# Workflow Plan" in workflow_plan, "generated workflow should include WORKFLOW_PLAN.md")
        ensure("Band Path" in workflow_plan, "workflow plan should describe the band stage")
        plan_path = Path(run("scripts/export_recovery_plan.py", str(failure), "--output", str(temp_dir / "RESTART_PLAN.md")).stdout.strip())
        plan_text = plan_path.read_text()
        ensure("# Recovery Plan" in plan_text, "exported plan should have a recovery-plan heading")
        ensure("parent" in plan_text.lower(), "exported plan should mention the parent-stage dependency")
        status_path = Path(run("scripts/export_status_report.py", str(failure), "--output", str(temp_dir / "STATUS_REPORT.md")).stdout.strip())
        status_text = status_path.read_text()
        ensure("# Status Report" in status_text, "exported status should have a status-report heading")
        ensure("getden" in status_text.lower(), "status report should mention missing restart dependencies")
        suggest_path = Path(run("scripts/export_input_suggestions.py", str(failure), "--output", str(temp_dir / "INPUT_SUGGESTIONS.md")).stdout.strip())
        suggest_text = suggest_path.read_text()
        ensure("# Input Suggestions" in suggest_text, "exported suggestions should have an input-suggestions heading")
        ensure("getden 1" in suggest_text and "getwfk 1" in suggest_text, "ABINIT suggestions should preserve the restart dependency reminder")
        run("scripts/make_abinit_inputs.py", str(nscf_dir), "--task", "nscf", "--scheduler", "none")
        nscf_inputs = sorted(path.name for path in nscf_dir.glob("*/*.abi"))
        ensure(nscf_inputs == ["gs.abi", "nscf.abi"], "generated NSCF workflow should contain gs.abi and nscf.abi")
        nscf_plan = (nscf_dir / "WORKFLOW_PLAN.md").read_text()
        ensure("NSCF" in nscf_plan, "workflow plan should describe the NSCF stage")
    finally:
        shutil.rmtree(temp_dir)
        shutil.rmtree(nscf_dir)

    print("abinit-workflows regression passed")


if __name__ == "__main__":
    main()
