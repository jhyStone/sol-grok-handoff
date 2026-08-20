---
name: sol-grok-handoff
description: Use when Sol and Grok must implement and review fixed-write-set work packages across separate or new conversations; when the user says "继续", "Grok 执行", "Sol 审核", or wants file-based handoffs without copying prompts. Establishes NEXT.md routing, Grok [W] implementation, Sol [S] review, correction loops, and persistent handoff documents.
---

# Sol–Grok Handoff

Keep Grok as `[W]` implementer and Sol as `[S]` final reviewer. Persist all context in files so a fresh conversation can resume from the word `继续`.

## Core law

1. Read the current project's gitignored `.agent-handoffs/NEXT.md` before acting.
2. Execute only when `Next actor` matches the current model.
3. Grok never approves its own work or checks OpenSpec boxes.
4. Sol never substitutes for Grok's `[W]` implementation.
5. Worker summaries are clues; Sol verifies actual diff and tests.

If actor mismatches, stop with one instruction: `请切换到 <ACTOR> 并说“继续”。`

## Resume on `继续`

1. Resolve the project or repository root and applicable `CLAUDE.md` / `AGENTS.md`. The CLI auto-discovers one direct child project containing `NEXT.md`.
2. Run:

```powershell
python <skill>/scripts/handoff.py show --repo <repo>
```

3. Read the package files named by `NEXT.md`:

```text
TASK.md
GROK-HANDOFF.md
SOL-REVIEW.md
```

4. Follow the matching actor workflow below.

If `NEXT.md` is absent, use `init` only when the user asks to initialize this mechanism.

## Grok `[W]` workflow

1. Read `TASK.md`, latest `SOL-REVIEW.md`, and related OpenSpec.
2. Use Superpowers TDD and completion verification.
3. Modify only the fixed product write set plus:
   - package `.agent-handoffs/<ID>/GROK-HANDOFF.md`
   - project `.agent-handoffs/NEXT.md`
4. Run focused verification without exposing secrets.
5. Write `GROK-HANDOFF.md` using the bundled template.
6. Set `NEXT.md`: actor `SOL`, same package, review action.
7. End with: `子任务实现已结束，请返回 Sol 主会话进行独立审核；当前状态不是最终完成。`

## Sol `[S]` workflow

1. Read all three package files.
2. Check actual changed files against the fixed write set.
3. Review requirements, security, data integrity, and failure paths.
4. Independently rerun focused tests, module regression, and required runtime/browser checks.
5. Write `SOL-REVIEW.md` with `ACCEPTED`, `CHANGES_REQUIRED`, or `BLOCKED`.
6. Update OpenSpec boxes only after independent evidence passes.
7. Update `NEXT.md`:
   - correction → Grok, same package;
   - next `[W]` → Grok, new smallest package;
   - remaining `[S]` gate → Sol;
   - finished → actor `NONE`, action `COMPLETE`.

After acceptance, Sol must write the next task before returning control to the user.

## Initialize or repair

```powershell
python <skill>/scripts/handoff.py init --repo <repo> --package <ID> \
  --openspec <relative-path> --objective "<single objective>"
python <skill>/scripts/handoff.py validate --repo <repo>
```

Use `set-next` for deterministic pointer updates:

```powershell
python <skill>/scripts/handoff.py set-next --repo <repo> \
  --actor GROK --package <ID> --action IMPLEMENT --updated-by SOL
```

Read `references/protocol.md` when defining a new package or resolving ownership ambiguity. Copy templates from `assets/` rather than inventing a new handoff format.

## Secret boundary

Never place passwords, OTPs, JWTs, cookies, connection strings, private keys, or raw HAR content in handoff files. Record variable names, `SET/MISSING`, redacted identifiers, status codes, and hashes only. The project `.agent-handoffs/` directory must be ignored by Git.

## Completion gate

Before claiming the mechanism or a package is ready:

```powershell
python <skill>/scripts/handoff.py validate --repo <repo>
```

Validation success does not replace Sol's code and runtime review.
