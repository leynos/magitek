# Architectural decision record (ADR) 0003: Drop Cranelift from the build standard

## Status

Accepted, 2026-11-14. Cranelift is not part of Magitek's build standard. The
repository builds, tests, measures coverage and releases with the default LLVM
backend. The decision is due for review in May 2027.

## Date

2026-11-14.

## Context and problem statement

The development defaults once selected the Cranelift code-generation backend
alongside `-Zthreads=8`, and the developers' guide offered
`make install-cranelift` to repair it. Cranelift was the development default
only: the coverage lane overrode it with LLVM, and release builds omitted
backend flags. The backend still needed a backend-error control fixture in the
coverage tests and unwinding probes that existed only to describe its behaviour.

The repository owner ruled on 14 November 2026 that Cranelift is abandoned
across the estate until May 2027, that LLVM is the standard backend, and that
Cranelift-only probes and fixtures are removed. The estate's concordat records
the same ruling as its ADR 0004. This record keeps the decision in the
repository, so the guide does not depend on a pull request description as its
only source.

## Decision outcome

- Cargo defaults and the Make targets do not select a codegen backend, so LLVM
  is the default in every lane. Make preserves inherited `RUSTFLAGS`, so a
  contributor can still select an installed alternative backend locally; that
  is outside the build standard.
- Coverage deliberately omits the development frontend and linker flags and
  uses LLVM with lld.
- The `install-cranelift` target and the coverage fixture that forced the
  Cranelift backend into an instrumented run are removed.
- Reinstating Cranelift requires a new ADR that supersedes this one, after the
  May 2027 review.

## Consequences

- One code generator is the default in every lane, so a backend defect cannot
  hide in a lane that defaults to the other one.
- Compile times lose whatever the backend contributed to development builds.
  The `-Zthreads=8` frontend flag remains.
- Contributors who opt in to Cranelift locally do so outside the build
  standard and cannot rely on the repository's targets to install or validate
  it.
