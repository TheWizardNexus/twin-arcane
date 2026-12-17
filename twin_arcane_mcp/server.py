"""FastMCP stdio server for TWiN Arcane OS SDK MCP (`twin-arcane`)."""

from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import FastMCP

from . import CANONICAL_URL, DISPLAY_NAME, PLUGIN_ID, __version__
from .config import load_config
from .daemon import manage_hosting_action, start_daemon_background
from .desktop_app import open_dashboard_window
from .engine import TwinArcaneEngine
from .process_identity import apply_current_process_identity

mcp = FastMCP(
    name=PLUGIN_ID,
    instructions=(
        f"{DISPLAY_NAME} v{__version__} — 100% local-first MCP server for Arcane OS SDK development. "
        "Dynamically indexes the exact installed Arcane OS SDK (334+ API members, 95+ runtime modules, "
        "41+ components, 14+ entities, JSON schemas, and docs) into local SQLite FTS5, validates schema-2 "
        "projects and import maps, generates canonical plain-JS/JSON recipes (including forward-compatible "
        "templates for upcoming Roshi AI, agy acp, and bootstrap integrations), safely previews/runs the "
        "pinned `arcane` CLI (`dry_run=True` by default), and probes live Roshi ecosystem readiness."
    ),
)


def _engine() -> TwinArcaneEngine:
    return TwinArcaneEngine(load_config())


def _dump(data: Any) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False)


@mcp.tool()
def arcane_doctor(workspace_path: str = "", sdk_path: str = "") -> str:
    """Inspect Node.js version, installed Arcane OS SDK version & exports (including upcoming 1.1+ capability status), FTS5 index health, optional workspace validation, and live Roshi ecosystem readiness."""
    return _dump(_engine().doctor(workspace_path=workspace_path, sdk_path=sdk_path))


@mcp.tool()
def manage_workspaces(
    action: str = "list",
    path: str = "",
    name: str = "",
    role: str = "app",
) -> str:
    """Register, list, inspect, remove, or set defaults for local Arcane OS application repos, integrated Arcane OS checkouts, and arcane-os-sdk source checkouts."""
    return _dump(_engine().manage_workspaces(action=action, path=path, name=name, role=role))


@mcp.tool()
def index_sdk_reference(sdk_path: str = "", workspace_path: str = "", force: bool = False) -> str:
    """Build or refresh the local SQLite FTS5 vault from the exact installed `arcane-os` package or local `arcane-os-sdk` checkout (auto-discovering new exports, APIs, components, entities, schemas, and docs)."""
    return _dump(_engine().index_sdk(sdk_path=sdk_path, workspace_path=workspace_path, force=force))


@mcp.tool()
def search_sdk(
    query: str,
    kind: str = "all",
    group: str = "",
    limit: int = 15,
) -> str:
    """Full-text FTS5 search across Arcane OS SDK APIs, runtime modules, HTML components, entities, package exports, JSON schemas, docs, and upcoming SDK capabilities. kind: all|api|module|component|entity|export|schema|doc|upcoming."""
    return _dump(_engine().search_sdk(query, kind=kind, group=group, limit=limit))


@mcp.tool()
def get_sdk_symbol(name_or_id: str, kind: str = "auto") -> str:
    """Retrieve the complete, un-truncated contract, signature, exports, schema, or documentation for any Arcane OS SDK symbol, component, entity, schema, or doc page."""
    return _dump(_engine().get_sdk_symbol(name_or_id, kind=kind))


@mcp.tool()
def validate_arcane_project(
    workspace_path: str,
    sdk_path: str = "",
    check_import_map: bool = True,
    check_schemas: bool = True,
    check_rules: bool = True,
) -> str:
    """Non-mutating audit of an Arcane OS project: checks schema-2 `arcane-app.json`, `arcane-packager.json` direct `/node_modules/arcane-os/*` routes, retired `legacyAppPaths`, banned `file:` SDK links, plain-JS & ThemeBootstrap.js hygiene, `OPENAI->TWIN` migration, and `arcane-os/mcp/stdio` `nativeResources`."""
    return _dump(
        _engine().validate_project(
            workspace_path,
            sdk_path=sdk_path,
            check_import_map=check_import_map,
            check_schemas=check_schemas,
            check_rules=check_rules,
        )
    )


@mcp.tool()
def generate_arcane_recipe(
    recipe: str,
    app_name: str = "my-app",
    options_json: str = "",
) -> str:
    """Generate canonical plain-JavaScript & JSON starter templates following Arcane OS SDK rules. Pass recipe='list' to view all recipes (hello-app, twin-cloud-chat, browser-speech, browser-wasm-ai, text-only-ai, event-manager, mail-gateway, pwa-descriptor, app-mcp-stdio, roshi-ai-providers, antigravity-acp-provider, roshi-bootstrap-ladder)."""
    eng = _engine()
    if (recipe or "").strip().lower() in ("", "list"):
        return _dump({"recipes": eng.list_recipes()})
    opts = None
    if options_json:
        try:
            opts = json.loads(options_json)
        except Exception:
            opts = None
    return _dump(eng.generate_recipe(recipe, app_name=app_name, options=opts))


@mcp.tool()
def run_arcane_cli(
    command: str,
    workspace_path: str = "",
    sdk_path: str = "",
    args: list[str] | None = None,
    dry_run: bool = True,
    timeout_seconds: int = 120,
) -> str:
    """Preview or execute the workspace's pinned `arcane` CLI (`new`, `init`, `doctor`, `import-map`, `test`, `check`, `package`, `verify`, `bundle`, `verify-bundle`, `native-doctor`, `native-prepare`, `build`, `targets`, `repo`) with structured JSON output. Defaults strictly to dry_run=True so tests, builds, and mutations never run implicitly."""
    return _dump(
        _engine().run_cli(
            command=command,
            workspace_path=workspace_path,
            sdk_path=sdk_path,
            args=args,
            dry_run=dry_run,
            timeout_seconds=timeout_seconds,
        )
    )


@mcp.tool()
def inspect_ecosystem_readiness(
    workspace_path: str = "",
    sdk_path: str = "",
    lan_models_url: str = "",
    lan_speech_url: str = "",
) -> str:
    """Probe live Roshi ecosystem daemons (Server Manager, Environment, Model Manager, Speech, Agent Board), Browser PWA CORS readiness, read-only user AI CLI presence (agy, claude, codex, hermes, openclaw), 4-step bootstrap ladder state, and installed vs. upcoming Arcane SDK 1.1+ exports."""
    return _dump(
        _engine().ecosystem_readiness(
            workspace_path=workspace_path,
            sdk_path=sdk_path,
            lan_models_url=lan_models_url,
            lan_speech_url=lan_speech_url,
        )
    )


@mcp.tool()
def manage_hosting(action: str = "status", port: int = 0) -> str:
    """Manage local-only vs. opt-in Bearer-authenticated Intranet (LAN) hosting for TWiN Arcane Studio (`https://twin.arcane.local/`). Actions: status|start|stop|enable_intranet|disable_intranet|rotate_token."""
    return _dump(manage_hosting_action(action=action, port=(port or None)))


@mcp.tool()
def open_dashboard(url_path: str = "/") -> str:
    """Start the local TWiN Arcane Studio daemon if needed, verify canonical HTTPS viability at `https://twin.arcane.local/`, and open the native chromeless desktop app window."""
    cfg = load_config()
    return _dump(
        open_dashboard_window(
            cfg,
            ensure_daemon_fn=lambda: start_daemon_background(cfg),
            url_path=url_path,
        )
    )


@mcp.resource("twin-arcane://status")
def resource_status() -> str:
    """Live JSON summary of TWiN Arcane OS SDK MCP, SDK index stats, and ecosystem readiness."""
    return _dump(_engine().doctor())


@mcp.resource("twin-arcane://recipes")
def resource_recipes() -> str:
    """Catalog of canonical Arcane OS SDK plain-JS & JSON recipes."""
    return _dump({"canonical_url": f"{CANONICAL_URL}/", "recipes": _engine().list_recipes()})


def main() -> None:
    apply_current_process_identity(PLUGIN_ID, DISPLAY_NAME)
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
