#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


WARNING_PATTERNS = {
    "convergence failed": "Self-consistent convergence appears to have failed.",
    "ERROR": "ABINIT reported an error line.",
    "warning": "ABINIT emitted at least one warning line.",
}


def find_output(path: Path) -> Path | None:
    if path.is_file():
        return path
    for name in ("run.abo", "abinit.abo"):
        candidate = path / name
        if candidate.exists():
            return candidate
    abo_files = sorted(path.glob("*.abo")) + sorted(path.glob("*.out"))
    return abo_files[0] if abo_files else None


def summarize(path: Path) -> dict[str, object]:
    output = find_output(path)
    text = output.read_text(errors="ignore") if output else ""
    energies = re.findall(r"\betotal\b\s+([\-0-9.DdEe+]+)", text)
    warnings = []
    lower = text.lower()
    for pattern, message in WARNING_PATTERNS.items():
        if pattern.lower() in lower:
            warnings.append(message)
    if output is None:
        warnings.append("No ABINIT output file was found in this path yet.")
    return {
        "path": str(path),
        "output_file": str(output) if output else None,
        "completed": "Calculation completed." in text or "leave_new" in text,
        "final_etotal_Ha": float(energies[-1].replace("d", "e").replace("D", "e")) if energies else None,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Summarize an ABINIT run directory or output.")
    parser.add_argument("path", nargs="?", default=".")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    root = Path(args.path).expanduser().resolve()
    if root.is_file():
        records = [summarize(root)]
    else:
        children = sorted(
            child
            for child in root.iterdir()
            if child.is_dir() and (any(child.glob("*.abo")) or any(child.glob("*.out")) or any(child.glob("*.abi")))
        )
        records = [summarize(child) for child in children] if children else [summarize(root)]
    if args.json:
        print(json.dumps(records if len(records) > 1 else records[0], indent=2))
        return
    for index, record in enumerate(records):
        if index:
            print()
        print(f"Path: {record['path']}")
        print(f"Output: {record['output_file']}")
        print(f"Completed: {record['completed']}")
        if record["final_etotal_Ha"] is not None:
            print(f"Final etotal: {record['final_etotal_Ha']:.8f} Ha")
        if record["warnings"]:
            print("Warnings: " + "; ".join(record["warnings"]))


if __name__ == "__main__":
    main()
