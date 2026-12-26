#!/usr/bin/env python3
"""Local, auditable Antigravity bridge for MRE AXIOMA."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


def home() -> Path:
    configured = None
    # scripts/ -> mre-axioma/ -> skills/ -> plugin/
    config = Path(__file__).resolve().parents[3] / "mre_axioma.config.json"
    if config.is_file():
        configured = (read_json(config) or {}).get("axioma_home")
    root = Path(os.environ.get("MRE_AXIOMA_HOME") or configured or r"D:\MRE_AXIOMA_PORTABLE").resolve()
    if not root.is_dir():
        raise RuntimeError(f"MRE_AXIOMA_HOME fehlt: {root}")
    return root


def inside(root: Path, candidate: Path) -> Path:
    resolved = candidate.resolve()
    if resolved != root and root not in resolved.parents:
        raise RuntimeError(f"Pfad ausserhalb von MRE_AXIOMA_HOME verweigert: {resolved}")
    return resolved


def exe(root: Path) -> Path:
    value = root / "build-axioma" / "Release" / "math_research_v03.exe"
    if not value.is_file():
        raise RuntimeError(f"AXIOMA-Executable fehlt: {value}")
    return value


def source_db(root: Path) -> Path:
    value = root / "data" / "math_re" / "research.sqlite"
    if not value.is_file():
        raise RuntimeError(f"Math_re-Quelle fehlt: {value}")
    return value


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return None


def latest_run(root: Path) -> Path | None:
    runs = root / "axioma_runs"
    if not runs.is_dir():
        return None
    found = [p for p in runs.iterdir() if p.is_dir()]
    return max(found, key=lambda p: p.stat().st_mtime) if found else None


def portable_env(root: Path) -> dict[str, str]:
    runtime = root / ".runtime" / "antigravity-plugin"
    paths = {
        "TEMP": runtime / "tmp",
        "TMP": runtime / "tmp",
        "HOME": runtime / "home",
        "USERPROFILE": runtime / "home",
        "APPDATA": runtime / "appdata",
        "LOCALAPPDATA": runtime / "localappdata",
        "XDG_CACHE_HOME": runtime / "cache",
        "PYTHONPYCACHEPREFIX": runtime / "pycache",
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    environment.update({name: str(path) for name, path in paths.items()})
    return environment


def run(command: list[str], cwd: Path) -> int:
    print("$ " + subprocess.list2cmdline(command), flush=True)
    return subprocess.run(command, cwd=cwd, env=portable_env(cwd), check=False).returncode


def cmd_status(_: argparse.Namespace) -> int:
    root = home()
    recent = latest_run(root)
    lean = root / "runtime" / "lean-toolchain" / "bin" / "lean.exe"
    payload: dict[str, Any] = {
        "mre_axioma_home": str(root),
        "executable_ready": exe(root).is_file(),
        "math_re_source_ready": source_db(root).is_file(),
        "lean_executable_ready": lean.is_file(),
        "latest_run": str(recent) if recent else None,
    }
    if recent:
        manifest = read_json(recent / "manifest.json") or {}
        outcome = read_json(recent / "team_outcome.json") or {}
        payload["latest_run_summary"] = {
            "math_re_source_readable": manifest.get("math_re_source_readable"),
            "lean_ready": manifest.get("math_re_lean_environment_ready"),
            "structured_roles": outcome.get("structured_roles"),
            "outcome": outcome.get("outcome"),
            "formally_proven": outcome.get("formally_proven"),
        }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_discover(args: argparse.Namespace) -> int:
    root = home()
    stamp = datetime.now().strftime("%Y-%m-%d_%H_%M_%S")
    destination = inside(root, root / "research_discovery" / f"discovery_{stamp}.sqlite")
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [str(exe(root)), "discover", str(source_db(root)), str(destination),
               str(args.count), str(args.seed), args.strategy]
    if args.domain:
        command.append(args.domain)
    rc = run(command, root)
    print(json.dumps({"discovery_database": str(destination), "exit_code": rc}, ensure_ascii=False))
    return rc


def cmd_research(args: argparse.Namespace) -> int:
    root = home()
    runner = root / "RUN_AXIOMA_RESEARCH.ps1"
    if not runner.is_file():
        raise RuntimeError(f"AXIOMA-Starter fehlt: {runner}")
    command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(runner),
               "-Topic", args.topic, "-AgentCount", str(args.agents),
               "-MaxOutputTokens", str(args.tokens)]
    if args.auto_formalizer:
        command.append("-AutoFormalizer")
    rc = run(command, root)
    recent = latest_run(root)
    print(json.dumps({"run_directory": str(recent) if recent else None, "exit_code": rc}, ensure_ascii=False))
    return rc


def cmd_report(args: argparse.Namespace) -> int:
    root = home()
    run_dir = inside(root, Path(args.run))
    if not run_dir.is_dir():
        raise RuntimeError(f"Laufverzeichnis fehlt: {run_dir}")
    command = [str(exe(root)), "axioma-export-html", str(run_dir), "http://127.0.0.1:9381", str(args.tokens)]
    return run(command, root)


def main() -> int:
    parser = argparse.ArgumentParser(description="Antigravity bridge for local MRE AXIOMA")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status").set_defaults(handler=cmd_status)
    discover = sub.add_parser("discover")
    discover.add_argument("--count", type=int, default=32)
    discover.add_argument("--seed", type=int, default=41)
    discover.add_argument("--strategy", choices=["type_synthesis", "systematic", "random", "cross_domain", "mutation", "iterative"], default="cross_domain")
    discover.add_argument("--domain", default="")
    discover.set_defaults(handler=cmd_discover)
    research = sub.add_parser("research")
    research.add_argument("--topic", required=True)
    research.add_argument("--agents", choices=[1, 2, 4], type=int, default=4)
    research.add_argument("--tokens", type=int, default=1024)
    research.add_argument("--auto-formalizer", action="store_true")
    research.set_defaults(handler=cmd_research)
    report = sub.add_parser("report")
    report.add_argument("--run", required=True)
    report.add_argument("--tokens", type=int, default=1024)
    report.set_defaults(handler=cmd_report)
    args = parser.parse_args()
    try:
        return args.handler(args)
    except RuntimeError as error:
        print(f"MRE AXIOMA bridge: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
