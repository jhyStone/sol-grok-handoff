#!/usr/bin/env python3
"""Initialize, route, inspect, and validate Sol-Grok handoff files."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


SKILL_ROOT = Path(__file__).resolve().parents[1]
ASSETS = SKILL_ROOT / "assets"
PACKAGE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")
ACTORS = {"SOL", "GROK", "NONE"}
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}\b"),
    re.compile(r"\b(?:Password|Pwd)=[^;\s]{4,}", re.IGNORECASE),
    re.compile(r"\b(?:Bearer|Basic)\s+[A-Za-z0-9._~+/=-]{20,}", re.IGNORECASE),
]


def handoff_root(repo: Path) -> Path:
    direct = repo / ".agent-handoffs"
    if (direct / "NEXT.md").is_file():
        return direct
    candidates = sorted(repo.glob("*/.agent-handoffs/NEXT.md"))
    if len(candidates) == 1:
        return candidates[0].parent
    if len(candidates) > 1:
        rendered = ", ".join(str(path) for path in candidates)
        raise ValueError(f"multiple handoff roots found; pass the project root: {rendered}")
    return direct


def find_git_root(path: Path) -> Path | None:
    current = path.resolve()
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def ignore_pattern(project: Path, git_root: Path | None) -> tuple[Path, str]:
    if git_root is None:
        return project / ".gitignore", ".agent-handoffs/"
    relative = project.resolve().relative_to(git_root.resolve()).as_posix()
    pattern = ".agent-handoffs/" if relative == "." else f"{relative}/.agent-handoffs/"
    return git_root / ".gitignore", pattern


def ensure_gitignored(project: Path) -> None:
    git_root = find_git_root(project)
    gitignore, pattern = ignore_pattern(project, git_root)
    existing = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
    lines = {line.strip() for line in existing.splitlines()}
    if pattern in lines:
        return
    prefix = "" if not existing or existing.endswith("\n") else "\n"
    gitignore.parent.mkdir(parents=True, exist_ok=True)
    gitignore.write_text(existing + prefix + pattern + "\n", encoding="utf-8", newline="\n")


def is_gitignored(project: Path, path: Path) -> bool:
    git_root = find_git_root(project)
    if git_root is not None:
        result = subprocess.run(
            ["git", "-C", str(git_root), "check-ignore", "-q", str(path)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return result.returncode == 0
    gitignore, pattern = ignore_pattern(project, None)
    if not gitignore.exists():
        return False
    return pattern in {line.strip() for line in gitignore.read_text(encoding="utf-8").splitlines()}


def package_root(repo: Path, package: str) -> Path:
    require_package(package)
    return handoff_root(repo) / package


def require_package(package: str) -> None:
    if not PACKAGE_RE.fullmatch(package):
        raise ValueError(f"invalid work package id: {package!r}")


def render(asset: str, **values: str) -> str:
    text = (ASSETS / asset).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace(f"__{key.upper()}__", value)
    return text


def write_new(path: Path, content: str, force: bool) -> None:
    if path.exists() and not force:
        raise FileExistsError(f"refusing to overwrite: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def init_package(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    ensure_gitignored(repo)
    pkg = package_root(repo, args.package)
    values = {
        "package": args.package,
        "openspec": args.openspec,
        "objective": args.objective,
    }
    write_new(pkg / "TASK.md", render("TASK.template.md", **values), args.force)
    write_new(pkg / "GROK-HANDOFF.md", render("GROK-HANDOFF.template.md", **values), args.force)
    write_new(pkg / "SOL-REVIEW.md", render("SOL-REVIEW.template.md", **values), args.force)
    write_new(handoff_root(repo) / "NEXT.md", render("NEXT.template.md", **values), args.force)
    print(json.dumps({"repo": str(repo), "package": args.package, "actor": "GROK", "action": "IMPLEMENT"}))
    return 0


def parse_next(path: Path) -> dict[str, str]:
    if not path.exists():
        raise FileNotFoundError(f"missing NEXT.md: {path}")
    result: dict[str, str] = {}
    fields = {
        "Updated by": "updated_by",
        "Next actor": "actor",
        "Work package": "package",
        "Action": "action",
        "User command": "user_command",
    }
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^- ([^:]+):\s*`?([^`]+?)`?\s*$", line)
        if match and match.group(1) in fields:
            result[fields[match.group(1)]] = match.group(2).strip()
    missing = [name for name in ("actor", "package", "action") if not result.get(name)]
    if missing:
        raise ValueError(f"NEXT.md missing fields: {', '.join(missing)}")
    result["actor"] = result["actor"].upper()
    result["package"] = result["package"].strip()
    result["action"] = result["action"].strip()
    require_package(result["package"])
    if result["actor"] not in ACTORS:
        raise ValueError(f"invalid Next actor: {result['actor']}")
    return result


def show_next(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    result = parse_next(handoff_root(repo) / "NEXT.md")
    result["repo"] = str(repo)
    result["package_dir"] = str(package_root(repo, result["package"]))
    if args.actor and result["actor"] != args.actor.upper():
        print(json.dumps(result, ensure_ascii=False))
        print(f"ACTOR_MISMATCH expected={result['actor']} current={args.actor.upper()}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


def set_next(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    actor = args.actor.upper()
    updated_by = args.updated_by.upper()
    require_package(args.package)
    if actor not in ACTORS or updated_by not in {"SOL", "GROK"}:
        raise ValueError("actor must be SOL, GROK, or NONE; updated-by must be SOL or GROK")
    if actor != "NONE" and not package_root(repo, args.package).is_dir():
        raise FileNotFoundError(f"package directory does not exist: {package_root(repo, args.package)}")
    text = f"""# Next Agent Action

- Updated by: `{updated_by}`
- Next actor: `{actor}`
- Work package: `{args.package}`
- Action: `{args.action}`
- User command: `继续`

## Read first

1. `.agent-handoffs/{args.package}/TASK.md`
2. `.agent-handoffs/{args.package}/SOL-REVIEW.md`
3. `.agent-handoffs/{args.package}/GROK-HANDOFF.md`

## Stop boundary

If the current model does not match `Next actor`, do not execute the task.
"""
    path = handoff_root(repo) / "NEXT.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps({"actor": actor, "package": args.package, "action": args.action, "updated_by": updated_by}))
    return 0


def scan_secrets(paths: list[Path]) -> list[str]:
    findings: list[str] = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                findings.append(f"secret-like content: {path.name} pattern={pattern.pattern}")
    return findings


def validate(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    root = handoff_root(repo)
    errors: list[str] = []
    try:
        state = parse_next(root / "NEXT.md")
    except (FileNotFoundError, ValueError) as exc:
        print(f"INVALID {exc}")
        return 1
    package = args.package or state["package"]
    try:
        pkg = package_root(repo, package)
    except ValueError as exc:
        print(f"INVALID {exc}")
        return 1
    required = [root / "NEXT.md", pkg / "TASK.md", pkg / "GROK-HANDOFF.md", pkg / "SOL-REVIEW.md"]
    for path in required:
        if not path.is_file():
            errors.append(f"missing: {path}")
            continue
        data = path.read_bytes()
        if data.startswith(b"\xef\xbb\xbf"):
            errors.append(f"unexpected BOM: {path}")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"invalid UTF-8: {path}: {exc}")
            continue
        if "\ufffd" in text:
            errors.append(f"replacement character: {path}")
    existing = [p for p in required if p.is_file()]
    errors.extend(scan_secrets(existing))
    project = root.parent
    if not is_gitignored(project, root / "NEXT.md"):
        errors.append(f"handoff root is not gitignored: {root}")
    if state["package"] != package and not args.package:
        errors.append("NEXT package mismatch")
    if errors:
        for error in errors:
            print(f"INVALID {error}")
        return 1
    print(json.dumps({"status": "VALID", "actor": state["actor"], "package": package, "action": state["action"]}))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init")
    init.add_argument("--repo", required=True)
    init.add_argument("--package", required=True)
    init.add_argument("--openspec", required=True)
    init.add_argument("--objective", required=True)
    init.add_argument("--force", action="store_true")
    init.set_defaults(func=init_package)
    show = sub.add_parser("show")
    show.add_argument("--repo", required=True)
    show.add_argument("--actor", choices=["SOL", "GROK", "NONE"])
    show.set_defaults(func=show_next)
    set_cmd = sub.add_parser("set-next")
    set_cmd.add_argument("--repo", required=True)
    set_cmd.add_argument("--actor", required=True)
    set_cmd.add_argument("--package", required=True)
    set_cmd.add_argument("--action", required=True)
    set_cmd.add_argument("--updated-by", required=True)
    set_cmd.set_defaults(func=set_next)
    check = sub.add_parser("validate")
    check.add_argument("--repo", required=True)
    check.add_argument("--package")
    check.set_defaults(func=validate)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except (FileExistsError, FileNotFoundError, ValueError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
