# ABINIT Reference

Load this file for ABINIT-specific syntax, file-flow, and guardrails.

## Common file roles

- input: `.abi`
- main output: `.abo` or scheduler-captured stdout
- restart and dependent artifacts: `DEN`, `WFK`, `HIST`, `GSR`

## Minimum stage patterns

### Ground state

- one dataset or one directory
- explicit pseudo list
- fixed `ecut`, `ngkpt`, `shiftk`, and stopping criterion

### Relaxation

- clear ionic and cell intent
- do not compare relaxation energies directly against tighter production stages
- preserve the final geometry artifact that downstream stages should reuse

### DOS

- parent SCF or GS stage first
- denser sampling than a loose exploratory run
- be explicit about whether the child reads a density or wavefunction restart

### Band structure

- parent SCF stage first
- real k-path source required
- separate parent and child stages to keep dependencies clear

## Conservative workflow defaults

- Keep pseudo family and functional consistent across all stages.
- Converge `ecut` before polishing the k-point mesh.
- Do not copy bulk k-point conventions into slab or molecule cells.
- Metallic or near-metallic systems need special care with occupation and stopping choices.

## Restart guidance

- Reuse `DEN` or `WFK` only when you trust the parent stage and the physics model is unchanged.
- Preserve the original input and output before changing restart knobs.
- If the structure or pseudo set changed materially, a fresh parent stage is usually safer.
