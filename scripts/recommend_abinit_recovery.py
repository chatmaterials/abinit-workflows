#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path

from check_abinit_job import inspect
from summarize_abinit_run import summarize


def discover_dirs(root: Path) -> list[Path]:
    if root.is_file():
        return [root]
    children = sorted(child for child in root.iterdir() if child.is_dir() and any(child.glob("*.abi")))
    return children if children else [root]


def build_recommendation(path: Path) -> dict[str, object]:
    check = inspect(path)
    summary = summarize(path)
    warnings = list(check.get("warnings") or []) + list(summary.get("warnings") or [])
    missing_inputs = list(check.get("missing_inputs") or [])
    actions: list[str] = []
    issues: list[str] = []
    severity = "info"
    safe_restart = False
    restart_strategy = "No recovery action is needed yet."

    if missing_inputs:
        severity = "error"
        issues.append("The directory is missing an ABINIT input file.")
        actions.append("Create or restore the required .abi input before attempting a run or restart.")

    if any("Referenced pseudo not found" in warning for warning in warnings):
        severity = "error"
        issues.append("A required pseudopotential file is missing.")
        actions.append("Restore the missing pseudo file or correct the pseudo list before rerunning.")
        restart_strategy = "Do not restart until the pseudopotential set is complete and consistent."

    if any("getden 1" in warning for warning in warnings) or any("getwfk 1" in warning for warning in warnings):
        severity = "error"
        issues.append("The child stage is missing required parent restart artifacts.")
        actions.append("Rerun or restore the parent stage so the expected DEN and WFK files exist before running this child stage.")
        restart_strategy = "Do not restart this child stage standalone; rerun or restore the parent artifacts first."

    if summary.get("output_file") is None and not issues:
        severity = "warning"
        issues.append("No ABINIT output file is present yet.")
        actions.append("Run the stage first or check whether the scheduler redirected output elsewhere.")
        restart_strategy = "No restart is possible yet because there is no output state to reuse."

    if summary.get("output_file") and not summary.get("completed"):
        severity = "warning" if severity == "info" else severity
        issues.append("An ABINIT output exists but the run does not look complete.")
        actions.append("Inspect the tail of the output and scheduler logs before deciding whether the current restart state is trustworthy.")
        restart_strategy = "Reuse restart artifacts only if the stopping point was clean and the physics model is unchanged."
        safe_restart = True

    if not issues:
        issues.append("No critical recovery issues were detected.")
        actions.append("Proceed with the next planned stage or analysis step.")

    return {
        "path": str(path),
        "severity": severity,
        "issues": issues,
        "recommended_actions": actions,
        "restart_strategy": restart_strategy,
        "safe_to_reuse_existing_state": safe_restart,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Recommend ABINIT recovery or restart actions from a run directory.")
    parser.add_argument("directory", nargs="?", default=".")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    root = Path(args.directory).expanduser().resolve()
    records = [build_recommendation(directory) for directory in discover_dirs(root)]
    if args.json:
        print(json.dumps(records if len(records) > 1 else records[0], indent=2))
        return
    for index, record in enumerate(records):
        if index:
            print()
        print(f"[{Path(str(record['path'])).name}] {record['severity']}")
        print("Issues: " + "; ".join(record["issues"]))
        for action in record["recommended_actions"]:
            print("- " + action)
        print("Restart strategy: " + record["restart_strategy"])


if __name__ == "__main__":
    main()
