#!/usr/bin/env python3

from __future__ import annotations

import argparse
from pathlib import Path

from check_abinit_job import inspect
from recommend_abinit_recovery import discover_dirs


def render_record(record: dict[str, object]) -> str:
    warnings = list(record.get("warnings") or [])
    name = Path(str(record["path"])).name
    lines = [f"## {name}", ""]

    if any("getden 1" in warning for warning in warnings) or any("getwfk 1" in warning for warning in warnings):
        lines.extend(
            [
                "No safe direct child-stage patch is enough here.",
                "",
                "```text",
                "# Child stage still expects parent restart artifacts:",
                "getden 1",
                "getwfk 1",
                "# Restore or rerun the parent stage before launching this child stage.",
                "```",
                "",
            ]
        )

    if any("Referenced pseudo not found" in warning for warning in warnings):
        lines.extend(
            [
                "No safe direct ABINIT patch is enough here.",
                "",
                "```text",
                "# Restore the missing pseudo file or correct the pseudos list before rerunning.",
                "```",
                "",
            ]
        )

    if len(lines) == 2:
        lines.extend(["No conservative input snippet was required for this path.", ""])

    return "\n".join(lines)


def render_markdown(records: list[dict[str, object]], source: Path) -> str:
    lines = ["# Input Suggestions", "", f"Source: `{source}`", ""]
    for index, record in enumerate(records):
        lines.append(render_record(record).rstrip())
        if index != len(records) - 1:
            lines.extend(["", "---", ""])
    return "\n".join(lines).rstrip() + "\n"


def default_output(source: Path) -> Path:
    if source.is_file():
        return source.parent / f"{source.stem}.INPUT_SUGGESTIONS.md"
    return source / "INPUT_SUGGESTIONS.md"


def main() -> None:
    parser = argparse.ArgumentParser(description="Export conservative ABINIT input suggestion snippets.")
    parser.add_argument("path", nargs="?", default=".")
    parser.add_argument("--output")
    args = parser.parse_args()

    source = Path(args.path).expanduser().resolve()
    records = [inspect(directory) for directory in discover_dirs(source)]
    output = Path(args.output).expanduser().resolve() if args.output else default_output(source)
    output.write_text(render_markdown(records, source))
    print(output)


if __name__ == "__main__":
    main()
