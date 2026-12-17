---
name: twin-arcane
description: 100% local-first TWiN MCP server, CLI, and Cosmic Studio (`https://twin.arcane.local/`) for Arcane OS SDK development — dynamic SQLite FTS5 search over 334+ SDK APIs, 95+ runtime modules, 41+ HTML components, 14+ entities, JSON schemas & docs; zero-mutation schema-2 & import-map project auditing; canonical plain-JS recipe forge; dry-run-safe pinned `arcane` CLI runner; and live Roshi AI / `agy acp` / 4-step bootstrap readiness probing. Use whenever creating, inspecting, debugging, validating, or upgrading Arcane OS applications or working with `arcane-os-sdk`.
---

# TWiN Arcane OS SDK MCP (`twin-arcane`)

`twin-arcane` is The Wizard Nexus's local-first MCP companion for building, validating, searching, and modernizing **Arcane OS SDK** applications across **Hermes, Antigravity, Codex, Claude Code, VS Code, Goose, Cline, OpenClaw, and standalone CLI**.

## Quick Orientation

1. **Inspect environment & SDK health**: Call `arcane_doctor(workspace_path=..., sdk_path=...)` to verify Node.js (`>=22.23.2`), exact installed `arcane-os` version & public exports, schema-2 workspace status, live Roshi services, and which upcoming SDK 1.1+ capabilities are present vs. planned.
2. **Search the exact installed SDK (zero hallucination)**:
   - Call `index_sdk_reference(sdk_path=..., workspace_path=...)` once (or with `force=True` right after upgrading `arcane-os`) to index all exports, machine-readable inventories (`package-api.json`, `runtime-modules.json`, `runtime-components.json`, `runtime-entities.json`), JSON schemas, and `docs/**/*.md` into local SQLite FTS5.
   - Call `search_sdk(query="PersistentAIChatSession", kind="all")` and `get_sdk_symbol(name_or_id=...)` for complete, un-truncated contracts and exact import specifiers (`arcane-os/...`).
3. **Audit any Arcane OS project without mutating files**:
   - Call `validate_arcane_project(workspace_path=...)` to check schema-2 `arcane-app.json`, `arcane-packager.json` direct `/node_modules/arcane-os/*` routes, retired `legacyAppPaths`, banned `file:` SDK symlinks, plain-JS & `ThemeBootstrap.js` adoption, `OPENAI -> TWIN` preference tuple migration, and `arcane-os/mcp/stdio` `package.nativeResources` closure.
4. **Generate canonical plain-JS & JSON recipes**:
   - Call `generate_arcane_recipe(recipe="list")` to view all 12 recipes (`hello-app`, `twin-cloud-chat`, `browser-speech`, `browser-wasm-ai`, `text-only-ai`, `event-manager`, `mail-gateway`, `pwa-descriptor`, `app-mcp-stdio`, plus clearly labeled upcoming 1.1+ previews `roshi-ai-providers`, `antigravity-acp-provider`, `roshi-bootstrap-ladder`).
5. **Run the workspace's exact pinned `arcane` CLI safely**:
   - Call `run_arcane_cli(command="doctor", workspace_path=..., dry_run=True)` first to preview the exact resolved project-local binary (`node_modules/arcane-os/bin/arcane.mjs`) and command, then pass `dry_run=False` only when explicitly executing.
6. **Probe live Roshi AI Plane & upcoming SDK 1.1+ readiness**:
   - Call `inspect_ecosystem_readiness(workspace_path=...)` to check `roshi.servers.local`, `roshi.env.local`, `roshi.models.local` (including Browser PWA CORS preflight), `roshi.speech.local`, `roshi.board.local`, read-only user AI CLIs (`agy`, `claude`, `codex`, `hermes`, `openclaw`), and the 4-step user-consented bootstrap ladder.
7. **Open Cosmic Studio (`https://twin.arcane.local/`) & Hosting**:
   - Call `open_dashboard()` to start the on-demand Studio (`auto_start=False`) and open the chromeless desktop app window (with resizable/collapsible rails, Theater Mode `T`, Fullscreen `F`, and PWA install support).
   - Call `manage_hosting(action="status"|"enable_intranet"|"disable_intranet"|"rotate_token")` for Local-Only default vs. opt-in Bearer-authenticated Intranet (LAN) QR sharing.
