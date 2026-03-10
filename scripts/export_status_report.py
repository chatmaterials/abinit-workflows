#!/usr/bin/env python3

from __future__ import annotations

import argparse
from pathlib import Path

from check_abinit_job import inspect
from recommend_abinit_recovery import build_recommendation, discover_dirs
from summarize_abinit_run import summarize


def render_markdown(records: list[tuple[dict[str, object], dict[str, object], dict[str, object]]], source: Path) -> str:
    lines = ["# Status Report", "", f"Source: `{source}`", ""]
    for index, (check, summary, recovery) in enumerate(records):
        name = Path(str(check["path"])).name
        lines.extend(
            [
                f"## {name}",
                "",
                f"- Recovery severity: `{recovery['severity']}`",
                f"- Completed: `{str(summary['completed']).lower()}`",
                f"- Input file: `{check['input_file']}`",
                f"- Output file: `{summary['output_file']}`",
            ]
        )
        if summary.get("final_etotal_Ha") is not None:
            lines.append(f"- Final etotal (Ha): `{summary['final_etotal_Ha']:.8f}`")
        lines.extend(["", "### Missing Inputs"])
        missing = check.get("missing_inputs") or []
        lines.extend(f"- {item}" for item in missing) if missing else lines.append("- None")
        lines.extend(["", "### Warnings"])
        warnings = list(check.get("warnings") or []) + list(summary.get("warnings") or [])
        lines.extend(f"- {item}" for item in warnings) if warnings else lines.append("- None")
        lines.extend(["", "### Recommended Actions"])
        lines.extend(f"- {item}" for item in recovery["recommended_actions"])
        lines.extend(["", "### Restart Strategy", recovery["restart_strategy"], ""])
        if index != len(records) - 1:
            lines.append("---")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def default_output(source: Path) -> Path:
    if source.is_file():
        return source.parent / f"{source.stem}.STATUS_REPORT.md"
    return source / "STATUS_REPORT.md"


def main() -> None:
    parser = argparse.ArgumentParser(description="Export a markdown status report for an ABINIT run or staged workflow.")
    parser.add_argument("path", nargs="?", default=".")
    parser.add_argument("--output")
    args = parser.parse_args()

    source = Path(args.path).expanduser().resolve()
    records = []
    for directory in discover_dirs(source):
        records.append((inspect(directory), summarize(directory), build_recommendation(directory)))
    output = Path(args.output).expanduser().resolve() if args.output else default_output(source)
    output.write_text(render_markdown(records, source))
    print(output)


if __name__ == "__main__":
    main()
