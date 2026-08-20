# Protocol Reference

## Directory contract

```text
.agent-handoffs/
├── NEXT.md
└── <WORK_PACKAGE_ID>/
    ├── TASK.md
    ├── GROK-HANDOFF.md
    └── SOL-REVIEW.md
```

## Ownership

| Artifact | Writer | Required transition |
|---|---|---|
| `TASK.md` | Sol | Defines one bounded `[W]` package |
| `GROK-HANDOFF.md` | Grok | Moves pointer to Sol review |
| `SOL-REVIEW.md` | Sol | Accepts, rejects, or blocks |
| `NEXT.md` | Actor finishing current phase | Names the next actor/package/action |

## States

```text
READY_FOR_GROK
→ GROK_DONE | GROK_BLOCKED
→ SOL_REVIEWING
→ ACCEPTED | CHANGES_REQUIRED | BLOCKED
```

## Required invariant

`NEXT.md` is the sole cross-conversation pointer. Handoff documents carry evidence; chat history is optional and must never be the only source of task state. `.agent-handoffs/` is project-local and must be gitignored.

## New-conversation behavior

- User says `继续`.
- Model reads repository instructions and `NEXT.md`.
- Actor match: resume exact action.
- Actor mismatch: give switch instruction and leave files untouched.

## Correction loop

Sol writes exact evidence and required corrections in `SOL-REVIEW.md`, keeps the same package, and sets actor to Grok. Grok updates its own handoff with a higher attempt number. After three repeats of the same root cause, Sol marks `BLOCKED` and requests a scope decision.

## Fixed write-set exception

Coordination files `GROK-HANDOFF.md` and `NEXT.md` are allowed operational outputs and are not product-code scope expansion. Any other additional file requires Sol approval.
