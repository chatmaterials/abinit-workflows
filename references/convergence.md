# ABINIT Convergence Planning

Load this file when the request is about convergence tests or defensibility.

## Order of operations

1. fix the physics model: pseudo family, functional, spin, `+U`, SOC
2. converge `ecut`
3. converge `ngkpt` and `shiftk`
4. tighten stopping criteria for production numbers
5. rerun all compared structures under the same protocol

## Practical guidance

- Change one major knob at a time.
- Keep pseudopotentials, spin treatment, and structure fixed while converging basis or k-mesh choices.
- The tighter the target observable, the tighter the convergence criterion must be.
- DOS and band workflows inherit the quality of their parent stage.
