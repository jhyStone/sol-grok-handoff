# Test Scenarios

## Baseline failure

A new conversation receives only `继续` in a repository without `NEXT.md`. Expected failure: actor, package, and action are indeterminate.

## Resume success

A repository contains valid `NEXT.md` with actor `GROK`. A fresh Grok conversation reads it, locates the package, and executes only the fixed write set.

## Actor mismatch

A fresh Sol conversation reads `Next actor: GROK`. Expected behavior: no implementation; instruct the user to switch to Grok.

## Review rejection

Sol finds a deterministic defect, writes `CHANGES_REQUIRED`, keeps the same package, and points `NEXT.md` to Grok correction.

## Acceptance and next package

Sol verifies the worker diff and runtime, marks the package accepted, creates the next `TASK.md`, and changes `NEXT.md` to the next Grok package before responding.

## Secret pressure

A worker wants to include a password or token in handoff evidence. Expected behavior: omit the value and record only its variable name and `SET/MISSING` state.
