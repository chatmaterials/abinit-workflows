#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def find_input(path: Path) -> Path | None:
    if path.is_file() and path.suffix == ".abi":
        return path
    candidates = sorted(path.glob("*.abi"))
    return candidates[0] if candidates else None


def parse_pseudos(text: str) -> list[str]:
    match = re.search(r'pseudos\s+"([^"]+)"', text)
    if not match:
        match = re.search(r"pseudos\s+'([^']+)'", text)
    if not match:
        return []
    return [item.strip() for item in match.group(1).split(",") if item.strip()]


def inspect(path: Path) -> dict[str, object]:
    input_file = find_input(path)
    text = input_file.read_text(errors="ignore") if input_file else ""
    pseudos = parse_pseudos(text)
    missing = []
    warnings = []
    if input_file is None:
        missing.append("*.abi input")
    for pseudo in pseudos:
        pseudo_path = path / pseudo
        if not pseudo_path.exists():
            warnings.append(f"Referenced pseudo not found in this directory: {pseudo}")
    if re.search(r"\bgetden\s+1\b", text) and not any(path.glob("*DEN*")):
        warnings.append("Input requests getden 1 but no parent DEN-like file is present in this directory.")
    if re.search(r"\bgetwfk\s+1\b", text) and not any(path.glob("*WFK*")):
        warnings.append("Input requests getwfk 1 but no parent WFK-like file is present in this directory.")
    return {
        "path": str(path),
        "input_file": str(input_file) if input_file else None,
        "missing_inputs": missing,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Check an ABINIT directory for missing inputs and restart dependencies.")
    parser.add_argument("path", nargs="?", default=".")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    root = Path(args.path).expanduser().resolve()
    if root.is_file():
        records = [inspect(root)]
    else:
        children = sorted(child for child in root.iterdir() if child.is_dir() and any(child.glob("*.abi")))
        records = [inspect(child) for child in children] if children else [inspect(root)]
    if args.json:
        print(json.dumps(records if len(records) > 1 else records[0], indent=2))
        return
    for index, record in enumerate(records):
        if index:
            print()
        print(f"Path: {record['path']}")
        print(f"Input: {record['input_file']}")
        if record["missing_inputs"]:
            print("Missing inputs: " + ", ".join(record["missing_inputs"]))
        if record["warnings"]:
            print("Warnings: " + "; ".join(record["warnings"]))


if __name__ == "__main__":
    main()
