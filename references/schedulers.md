# ABINIT Scheduler Guidance

Load this file when the request involves Slurm, PBS, MPI launching, or scratch management.

## Principles

- keep the scheduler layer separate from the physics choices
- log stdout and stderr to stable filenames
- preserve restart-relevant artifacts before the job exits
- map each workflow stage to a distinct job name and directory

## What the bundled generator does

- emits simple Slurm or PBS scripts
- keeps module lines editable instead of guessing cluster-specific names
- leaves the `abinit < input > output` style command visible and easy to patch

These scripts are safe starting points, not site-specific truth.
