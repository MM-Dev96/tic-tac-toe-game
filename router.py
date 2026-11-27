#!/usr/bin/env python3
"""Router for the tool/skill registry.

Commands:
  status                    show which tools are cloned into ./skills
  list                      show every entry and whether it is verified
  route "<task text>"       rank entries by keyword match for a task
  install <id> [--dry-run]  clone the entry's repo into ./skills/<name>
  manifest                  write ROUTER.md, a system-prompt snippet listing all skills
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGISTRY = HERE / "registry.json"
SKILLS_DIR = HERE / "skills"


def load():
    return json.loads(REGISTRY.read_text(encoding="utf-8"))["skills"]


def cmd_list(_args):
    for s in load():
        flag = "verified" if s["verified"] else "UNVERIFIED"
        print(f'{s["id"]:<24} {s["category"]:<11} {flag:<10} {s["repo"] or "-"}')


def score(entry, task_lower):
    hits = 0
    for kw in entry["keywords"]:
        if kw.lower() in task_lower:
            hits += 1
    return hits


def cmd_route(args):
    if not args:
        sys.exit('usage: router.py route "<task>"')
    task = " ".join(args).lower()
    ranked = sorted(
        ((score(s, task), s) for s in load()), key=lambda x: x[0], reverse=True
    )
    matched = [(n, s) for n, s in ranked if n > 0]
    if not matched:
        print("No keyword match. Ask the user which tool category they mean.")
        return
    for n, s in matched[:5]:
        print(f'[{n}] {s["id"]}: {s["summary_ar"]}')


def cmd_install(args):
    if not args:
        sys.exit("usage: router.py install <id> [--dry-run]")
    dry = "--dry-run" in args
    ids = [a for a in args if not a.startswith("--")]
    entry = next((s for s in load() if s["id"] == ids[0]), None)
    if entry is None:
        sys.exit(f"unknown id: {ids[0]}")
    if not entry["install"]:
        sys.exit(f"{entry['id']} has no repo yet; confirm it first.")
    if not entry["verified"]:
        print(f"warning: {entry['id']} repo is not verified; review before use.")
    cmd = entry["install"]
    print(cmd)
    if dry:
        return
    SKILLS_DIR.mkdir(exist_ok=True)
    target = HERE / cmd.split()[-1]
    if target.exists():
        print(f"already present: {target}")
        return
    subprocess.run(cmd.split(), cwd=HERE, check=True)
    print(f"review {target} (scripts, install hooks, SKILL.md) before running it")


def cmd_manifest(_args):
    lines = [
        "# Tool router",
        "",
        "Pick the smallest set of tools a task needs. Load a tool's docs only when chosen.",
        "Do not run scripts from a tool's repo until they have been reviewed.",
        "",
    ]
    for s in load():
        status = "" if s["verified"] else " (unverified repo)"
        lines.append(f'- **{s["name"]}** [{s["category"]}]{status}: {s["summary_ar"]}')
        if s["repo"]:
            lines.append(f'  repo: {s["repo"]}')
    (HERE / "ROUTER.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote ROUTER.md")


def cmd_status(_args):
    for s in load():
        target = HERE / s["install"].split()[-1] if s["install"] else None
        if target and target.exists():
            docs = [d.name for d in (target / "SKILL.md", target / "README.md") if d.exists()]
            print(f'{s["id"]:<24} installed  docs={docs or "none"}')
        else:
            print(f'{s["id"]:<24} missing')


COMMANDS = {
    "status": cmd_status,
    "list": cmd_list,
    "route": cmd_route,
    "install": cmd_install,
    "manifest": cmd_manifest,
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    COMMANDS[sys.argv[1]](sys.argv[2:])
