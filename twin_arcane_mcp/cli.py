"""Standalone cross-platform CLI for TWiN Arcane OS SDK MCP (`twin-arcane`)."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from . import DISPLAY_NAME, PLUGIN_ID, __version__
from .config import load_config
from .daemon import manage_hosting_action, serve_daemon_forever, start_daemon_background
from .desktop_app import open_dashboard_window
from .engine import TwinArcaneEngine


def _print(data: Any) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=PLUGIN_ID,
        description=f"{DISPLAY_NAME} v{__version__} — Local-first CLI & Studio for Arcane OS SDK development.",
    )
    sub = parser.add_subparsers(dest="cmd")

    p_doc = sub.add_parser("doctor", help="Inspect Node, Arcane OS SDK, FTS5 index, workspace, and Roshi readiness")
    p_doc.add_argument("--workspace", default="")
    p_doc.add_argument("--sdk", default="")

    p_ws = sub.add_parser("workspaces", help="Manage registered Arcane OS workspaces")
    p_ws.add_argument("action", nargs="?", default="list", choices=["list", "register", "remove", "inspect", "set_default"])
    p_ws.add_argument("--path", default="")
    p_ws.add_argument("--name", default="")
    p_ws.add_argument("--role", default="app")

    p_idx = sub.add_parser("index", help="Build or refresh the local SQLite FTS5 SDK reference vault")
    p_idx.add_argument("--sdk", default="")
    p_idx.add_argument("--workspace", default="")
    p_idx.add_argument("--force", action="store_true")

    p_s = sub.add_parser("search", help="Full-text search across Arcane OS SDK APIs, modules, components, entities, schemas & docs")
    p_s.add_argument("query", nargs="?", default="")
    p_s.add_argument("--kind", default="all")
    p_s.add_argument("--group", default="")
    p_s.add_argument("--limit", type=int, default=15)

    p_sym = sub.add_parser("symbol", help="Fetch full contract for a specific SDK symbol, component, entity, schema, or doc")
    p_sym.add_argument("name")
    p_sym.add_argument("--kind", default="auto")

    p_val = sub.add_parser("validate", help="Audit an Arcane OS workspace against schema-2, import-map & SDK rules")
    p_val.add_argument("workspace")
    p_val.add_argument("--sdk", default="")

    p_rec = sub.add_parser("recipe", help="List or generate canonical Arcane OS SDK plain-JS/JSON recipes")
    p_rec.add_argument("name", nargs="?", default="list")
    p_rec.add_argument("--app", default="my-app")

    p_cli = sub.add_parser("cli", help="Preview or execute the workspace's pinned `arcane` CLI")
    p_cli.add_argument("arcane_cmd")
    p_cli.add_argument("--workspace", default="")
    p_cli.add_argument("--sdk", default="")
    p_cli.add_argument("--execute", action="store_true", help="Actually execute (default is dry-run preview)")
    p_cli.add_argument("extra", nargs=argparse.REMAINDER)

    p_rdy = sub.add_parser("readiness", help="Probe live Roshi AI daemons, PWA CORS, user AI CLIs & 4-step bootstrap ladder")
    p_rdy.add_argument("--workspace", default="")
    p_rdy.add_argument("--sdk", default="")
    p_rdy.add_argument("--lan-models-url", default="")
    p_rdy.add_argument("--lan-speech-url", default="")

    p_host = sub.add_parser("hosting", help="Manage Local-Only vs. Intranet (LAN) daemon & Studio hosting")
    p_host.add_argument(
        "action",
        nargs="?",
        default="status",
        choices=["status", "start", "stop", "serve", "enable-intranet", "disable-intranet", "rotate-token", "open-dashboard"],
    )
    p_host.add_argument("--port", type=int, default=0)
    p_host.add_argument("--host", default="")

    sub.add_parser("dashboard", help="Start daemon if needed and open https://twin.arcane.local/ desktop Studio")

    args = parser.parse_args(argv)
    cfg = load_config()
    engine = TwinArcaneEngine(cfg)

    if args.cmd == "doctor":
        _print(engine.doctor(workspace_path=args.workspace, sdk_path=args.sdk))
        return 0
    if args.cmd == "workspaces":
        _print(engine.manage_workspaces(action=args.action, path=args.path, name=args.name, role=args.role))
        return 0
    if args.cmd == "index":
        _print(engine.index_sdk(sdk_path=args.sdk, workspace_path=args.workspace, force=args.force))
        return 0
    if args.cmd == "search":
        _print(engine.search_sdk(args.query, kind=args.kind, group=args.group, limit=args.limit))
        return 0
    if args.cmd == "symbol":
        _print(engine.get_sdk_symbol(args.name, kind=args.kind))
        return 0
    if args.cmd == "validate":
        res = engine.validate_project(args.workspace, sdk_path=args.sdk)
        _print(res)
        return 0 if res.get("ok") else 1
    if args.cmd == "recipe":
        if args.name == "list":
            _print({"recipes": engine.list_recipes()})
        else:
            _print(engine.generate_recipe(args.name, app_name=args.app))
        return 0
    if args.cmd == "cli":
        extra = [x for x in (args.extra or []) if x != "--"]
        res = engine.run_cli(
            command=args.arcane_cmd,
            workspace_path=args.workspace,
            sdk_path=args.sdk,
            args=extra,
            dry_run=not args.execute,
        )
        _print(res)
        return 0 if res.get("ok") else 1
    if args.cmd == "readiness":
        _print(
            engine.ecosystem_readiness(
                workspace_path=args.workspace,
                sdk_path=args.sdk,
                lan_models_url=args.lan_models_url,
                lan_speech_url=args.lan_speech_url,
            )
        )
        return 0
    if args.cmd == "hosting":
        if args.action == "serve":
            return serve_daemon_forever(port=(args.port or None), host=(args.host or None))
        if args.action == "open-dashboard":
            _print(open_dashboard_window(cfg, ensure_daemon_fn=lambda: start_daemon_background(cfg)))
            return 0
        _print(manage_hosting_action(args.action, cfg=cfg, port=(args.port or None)))
        return 0
    if args.cmd == "dashboard":
        _print(open_dashboard_window(cfg, ensure_daemon_fn=lambda: start_daemon_background(cfg)))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
