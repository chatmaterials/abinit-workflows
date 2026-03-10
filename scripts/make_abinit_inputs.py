#!/usr/bin/env python3

from __future__ import annotations

import argparse
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a conservative ABINIT workflow skeleton.")
    parser.add_argument("directory", help="Output directory for the workflow.")
    parser.add_argument("--task", choices=["gs", "relax", "nscf", "dos", "band"], required=True)
    parser.add_argument("--system", default="ABINIT workflow")
    parser.add_argument("--material", choices=["metal", "semiconductor", "insulator"], default="semiconductor")
    parser.add_argument("--ecut", type=float, default=20.0)
    parser.add_argument("--ngkpt", default="6 6 6")
    parser.add_argument("--nshiftk", type=int, default=1)
    parser.add_argument("--shiftk", default="0.0 0.0 0.0")
    parser.add_argument("--tolvrs", type=float, default=1e-10)
    parser.add_argument("--pseudos", help="Comma-separated pseudo filenames.")
    parser.add_argument("--scheduler", choices=["none", "slurm", "pbs"], default="slurm")
    parser.add_argument("--job-name", default="abinit-job")
    parser.add_argument("--command", default="abinit")
    parser.add_argument("--modules", help="Comma-separated module names to leave in comments.")
    parser.add_argument("--time", default="24:00:00")
    parser.add_argument("--nodes", type=int, default=1)
    parser.add_argument("--ntasks-per-node", type=int, default=32)
    parser.add_argument("--cpus-per-task", type=int, default=1)
    parser.add_argument("--partition")
    parser.add_argument("--account")
    return parser.parse_args()


def pseudo_list(raw: str | None) -> list[str]:
    if not raw:
        return ["replace-with-pseudo.psp8"]
    return [item.strip() for item in raw.split(",") if item.strip()] or ["replace-with-pseudo.psp8"]


def modules_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]


def scheduler_script(args: argparse.Namespace, job_name: str, input_name: str, modules: list[str]) -> str:
    module_lines = ["module purge", "# module load <edit-for-your-cluster>"]
    module_lines.extend(f"# module load {name}" for name in modules)
    cmd = f"{args.command} < {input_name} > {job_name}.abo"
    if args.scheduler == "slurm":
        header = [
            "#!/bin/bash",
            f"#SBATCH --job-name={job_name}",
            f"#SBATCH --nodes={args.nodes}",
            f"#SBATCH --ntasks-per-node={args.ntasks_per_node}",
            f"#SBATCH --cpus-per-task={args.cpus_per_task}",
            f"#SBATCH --time={args.time}",
            f"#SBATCH --output={job_name}.stdout",
            f"#SBATCH --error={job_name}.stderr",
        ]
        if args.partition:
            header.append(f"#SBATCH --partition={args.partition}")
        if args.account:
            header.append(f"#SBATCH --account={args.account}")
        body = ["set -euo pipefail", 'cd "${SLURM_SUBMIT_DIR:-$PWD}"', *module_lines, cmd]
        return "\n".join(header + [""] + body)
    header = [
        "#!/bin/bash",
        f"#PBS -N {job_name}",
        f"#PBS -l select={args.nodes}:ncpus={args.ntasks_per_node * args.cpus_per_task}:mpiprocs={args.ntasks_per_node}:ompthreads={args.cpus_per_task}",
        f"#PBS -l walltime={args.time}",
        f"#PBS -o {job_name}.stdout",
        f"#PBS -e {job_name}.stderr",
    ]
    if args.account:
        header.append(f"#PBS -A {args.account}")
    if args.partition:
        header.append(f"#PBS -q {args.partition}")
    body = ["set -euo pipefail", 'cd "${PBS_O_WORKDIR:-$PWD}"', *module_lines, cmd]
    return "\n".join(header + [""] + body)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n")


def placeholder_structure() -> str:
    return "\n".join(
        [
            "# Replace the placeholder structure and species data below.",
            "natom 1",
            "ntypat 1",
            "znucl 14",
            "typat 1",
            "acell 3*10.20",
            "rprim",
            " 1.0 0.0 0.0",
            " 0.0 1.0 0.0",
            " 0.0 0.0 1.0",
            "xred",
            " 0.0 0.0 0.0",
        ]
    )


def occupations(material: str) -> list[str]:
    if material == "metal":
        return ["occopt 7", "tsmear 0.01"]
    return ["occopt 1"]


def stage_input(args: argparse.Namespace, task: str, *, child: bool = False, band_child: bool = False) -> str:
    lines = [
        f"# {args.system}",
        "chkprim 0",
        f"ecut {args.ecut:.2f}",
        f"ngkpt {args.ngkpt}",
        f"nshiftk {args.nshiftk}",
        f"shiftk {args.shiftk}",
        f"tolvrs {args.tolvrs:.1e}",
        *occupations(args.material),
        f'pseudos "{", ".join(pseudo_list(args.pseudos))}"',
        placeholder_structure(),
    ]
    if task == "relax":
        lines.extend(["ionmov 3", "optcell 0", "ntime 80"])
    else:
        lines.extend(["ionmov 0", "ntime 0"])
    if child:
        lines.extend(["getden 1", "getwfk 1"])
    if task == "nscf":
        lines.extend(["iscf -2"])
    if band_child:
        lines.extend(
            [
                "# Replace with a real k-path source before running this stage.",
                "kptopt -3",
                "ndivsm 20",
                "# kptbounds must be supplied from SeeK-path or literature.",
            ]
        )
    return "\n".join(lines)


def emit_stage(args: argparse.Namespace, stage_dir: Path, input_name: str, text: str, modules: list[str], job_name: str) -> None:
    write(stage_dir / input_name, text)
    if args.scheduler != "none":
        suffix = "slurm" if args.scheduler == "slurm" else "pbs"
        write(stage_dir / f"run.{suffix}", scheduler_script(args, job_name, input_name, modules))


def write_workflow_plan(root: Path, task: str, notes: list[str], stages: list[dict[str, object]]) -> None:
    lines = ["# Workflow Plan", "", f"- Task: `{task}`", "", "## Stages", ""]
    for stage in stages:
        lines.extend(
            [
                f"### {stage['name']}",
                f"- Directory: `{stage['directory']}`",
                f"- Purpose: {stage['purpose']}",
                f"- Depends on: {stage['depends_on']}",
                f"- Files: {', '.join(stage['files'])}",
                "",
            ]
        )
    lines.extend(["## Notes", ""])
    lines.extend(f"- {note}" for note in notes)
    write(root / "WORKFLOW_PLAN.md", "\n".join(lines))


def main() -> None:
    args = parse_args()
    root = Path(args.directory).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    modules = modules_list(args.modules)
    notes = [
        f"Task: {args.task}",
        f"Material class assumption: {args.material}",
        "Replace placeholder structure, znucl, typat, and pseudo filenames before running.",
    ]
    stages: list[dict[str, object]] = []

    if args.task == "gs":
        emit_stage(args, root, "gs.abi", stage_input(args, "gs"), modules, args.job_name)
        stages.append(
            {
                "name": "Ground State",
                "directory": ".",
                "purpose": "Run a ground-state ABINIT calculation.",
                "depends_on": "Validated pseudo files and structure data",
                "files": ["gs.abi", "run.<scheduler>"],
            }
        )
    elif args.task == "relax":
        emit_stage(args, root, "relax.abi", stage_input(args, "relax"), modules, args.job_name)
        notes.append("Do not compare production energies from the loose relaxation stage without a consistent tighter follow-up.")
        stages.append(
            {
                "name": "Relaxation",
                "directory": ".",
                "purpose": "Relax the structure in ABINIT.",
                "depends_on": "Validated pseudo files and structure data",
                "files": ["relax.abi", "run.<scheduler>"],
            }
        )
    elif args.task == "nscf":
        emit_stage(args, root / "01-gs", "gs.abi", stage_input(args, "gs"), modules, f"{args.job_name}-gs")
        emit_stage(args, root / "02-nscf", "nscf.abi", stage_input(args, "nscf", child=True), modules, f"{args.job_name}-nscf")
        notes.extend(
            [
                "Run 01-gs first and confirm the parent DEN and WFK files exist before starting 02-nscf.",
                "Use the NSCF child only when the parent ground-state stage is already numerically stable.",
            ]
        )
        stages.extend(
            [
                {
                    "name": "Ground State",
                    "directory": "01-gs",
                    "purpose": "Generate the parent ABINIT state.",
                    "depends_on": "Validated pseudo files and structure data",
                    "files": ["gs.abi", "run.<scheduler>"],
                },
                {
                    "name": "NSCF",
                    "directory": "02-nscf",
                    "purpose": "Reuse the parent restart artifacts for non-self-consistent sampling.",
                    "depends_on": "Parent DEN and WFK from 01-gs",
                    "files": ["nscf.abi", "run.<scheduler>"],
                },
            ]
        )
    elif args.task == "dos":
        emit_stage(args, root / "01-gs", "gs.abi", stage_input(args, "gs"), modules, f"{args.job_name}-gs")
        emit_stage(args, root / "02-dos", "dos.abi", stage_input(args, "gs", child=True), modules, f"{args.job_name}-dos")
        notes.extend(
            [
                "Run 01-gs first and verify the parent density or wavefunction files exist before starting 02-dos.",
                "Increase ngkpt for the DOS child if the spectrum remains jagged.",
            ]
        )
        stages.extend(
            [
                {
                    "name": "Ground State",
                    "directory": "01-gs",
                    "purpose": "Generate the parent ABINIT state.",
                    "depends_on": "Validated pseudo files and structure data",
                    "files": ["gs.abi", "run.<scheduler>"],
                },
                {
                    "name": "DOS",
                    "directory": "02-dos",
                    "purpose": "Run a child stage that reuses parent restart artifacts for DOS-oriented analysis.",
                    "depends_on": "Parent DEN and WFK from 01-gs",
                    "files": ["dos.abi", "run.<scheduler>"],
                },
            ]
        )
    else:
        emit_stage(args, root / "01-gs", "gs.abi", stage_input(args, "gs"), modules, f"{args.job_name}-gs")
        emit_stage(args, root / "02-band", "band.abi", stage_input(args, "gs", child=True, band_child=True), modules, f"{args.job_name}-band")
        notes.extend(
            [
                "Run 01-gs first and confirm the parent restart files exist before starting 02-band.",
                "Replace the placeholder k-path instructions in 02-band/band.abi with a real path source before running.",
            ]
        )
        stages.extend(
            [
                {
                    "name": "Ground State",
                    "directory": "01-gs",
                    "purpose": "Generate the parent ABINIT state.",
                    "depends_on": "Validated pseudo files and structure data",
                    "files": ["gs.abi", "run.<scheduler>"],
                },
                {
                    "name": "Band Path",
                    "directory": "02-band",
                    "purpose": "Run a child stage that reuses parent restart artifacts for path-based band analysis.",
                    "depends_on": "Parent DEN and WFK from 01-gs plus a finalized k-path",
                    "files": ["band.abi", "run.<scheduler>"],
                },
            ]
        )

    write(root / "README.next-steps", "\n".join(f"- {line}" for line in notes))
    write_workflow_plan(root, args.task, notes, stages)


if __name__ == "__main__":
    main()
