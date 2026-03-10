# ABINIT Failure Modes

Load this file when the user provides an ABINIT output with warnings, non-convergence, or restart questions.

## Review sequence

1. identify whether the failure is physical, numerical, or scheduler-related
2. preserve the original `.abi` and output
3. change the fewest variables that plausibly address the failure
4. say explicitly whether the restart reuses `DEN`, `WFK`, or only the geometry

## Common patterns

### SCF fails to converge

- inspect whether `ecut`, k-mesh, or the structure are too poor for a stable run
- check whether the stopping criterion is unrealistically tight for an exploratory stage
- if restarting, be clear whether the parent `WFK` or `DEN` is still trustworthy

### Restart artifacts missing

- do not claim a restart is possible if the required `DEN` or `WFK` file is absent
- recommend a clean parent rerun when dependencies are gone

### Band or DOS child stage is inconsistent

- verify that the child stage uses a compatible parent density or wavefunction
- confirm that the k-path or denser mesh matches the intended observable
