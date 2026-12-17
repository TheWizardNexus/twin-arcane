<!-- mcp-name: io.github.TheWizardNexus/twin-arcane -->

<p align="center">
  <a href="https://thewizardnexus.github.io/twin-arcane/">
    <img src="assets/twin-arcane-header.png" alt="TWiN Arcane — Arcane OS SDK &amp; Toolchain Model Context Protocol" width="100%" />
  </a>
</p>

<div align="center">

<h1>TWiN Arcane — Arcane OS SDK MCP</h1>
<p><strong>100% Local-First Model Context Protocol Server, CLI, and Cosmic Studio that makes building, auditing, and upgrading Arcane OS SDK projects effortless across every AI host.</strong></p>

<p>
  <a href="https://thewizardnexus.github.io/twin-arcane/">Documentation Site</a> &middot;
  <a href="https://thewizardnexus.github.io/twin-arcane/tools.html">MCP Tools &amp; CLI</a> &middot;
  <a href="https://thewizardnexus.github.io/twin-arcane/workflows.html">Arcane Workflows &amp; 1.1+</a> &middot;
  <a href="https://thewizardnexus.github.io/twin-arcane/setup.html">Setup &amp; AI Hosts</a> &middot;
  <a href="https://github.com/TheWizardNexus/twin-arcane">GitHub Repository</a>
</p>

<p>
  <img src="https://img.shields.io/badge/version-0.1.0-f2c782" alt="Version" />
  <img src="https://img.shields.io/badge/python-%3E%3D3.10-6ddeff" alt="Python >= 3.10" />
  <img src="https://img.shields.io/badge/Arcane%20OS%20SDK-1.1.0%2B%20Full%20Support-b794ff" alt="Arcane OS SDK" />
  <img src="https://img.shields.io/badge/AI%20Hosts-Hermes%20%7C%20Antigravity%20%7C%20Codex%20%7C%20Claude%20%7C%20VS%20Code-95b8ff" alt="AI Hosts" />
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-334155" alt="Platforms" />
  <img src="https://img.shields.io/badge/license-MIT-6becbe" alt="MIT License" />
</p>

<p align="center">
  <strong>Ecosystem:</strong>
  <a href="https://thewizardnexus.github.io/arcane-os-sdk/">Arcane OS SDK Docs</a> &middot;
  <a href="https://github.com/TheWizardNexus/arcane-os-sdk">Arcane OS SDK Repo</a> &middot;
  <a href="https://www.thewizardnexus.com/">The Wizard Nexus</a>
</p>

> **100% Local-First**: Installed and run entirely on **your own machine, device, or private LAN** — never a cloud SaaS. Your workspace paths, local SQLite FTS5 SDK reference vault, and credentials stay strictly on hardware you control. Optional Intranet (LAN) hosting is strictly opt-in with mandatory Bearer authentication.

</div>

---

## Why `twin-arcane` Makes Arcane OS Development Easier

The [Arcane OS SDK](https://github.com/TheWizardNexus/arcane-os-sdk) (`1.1.0`) ships **370+ public API members** across **82 entrypoints**, **95+ runtime modules**, **42 reusable HTML components** (including `roshi-setup.html`), **14 shared entities**, **8 JSON schemas**, and a strict cross-host toolchain contract spanning Browser PWAs, Portable payloads, Windows x64, Linux x64/ARM64, and Android ARM64.

Without a dedicated local MCP, developers and AI assistants frequently guess import paths, copy retired `arcane/*` aliases, miss schema-2 fields, or accidentally trigger heavy tests/builds. **`twin-arcane`** eliminates that friction:

- **Zero-Hallucination Dynamic SDK Reference (SQLite FTS5)**: Dynamically indexes the *exact* `arcane-os` version installed in your workspace (or local `arcane-os-sdk` checkout) — every `package.json` export, machine-readable inventory, JSON schema, and `docs/**/*.md` guide. When new SDK exports ship, one re-index makes them immediately searchable.
- **Zero-Mutation Schema-2 & Contract Auditor**: Instantly validates `arcane-app.json` (schema-2), `arcane-packager.json` direct `/node_modules/arcane-os/*` browser routes, retired `legacyAppPaths`, banned `file:` SDK symlinks, plain-JS / `ThemeBootstrap.js` adoption, `OPENAI -> TWIN` preference tuple migration, and `arcane-os/mcp/stdio` `package.nativeResources` closures.
- **Canonical Plain-JS Recipe Forge (12 Templates)**: Generates copy-ready plain-JavaScript & JSON starters following Arcane OS SDK rules (`ThemeBootstrap.js`, direct `arcane-os/*` imports, zero TypeScript/TSX) — from TWiN Cloud streaming chat and Kokoro/Whisper browser speech to bidirectional `arcane-os/mcp/stdio` servers and forward-compatible previews for upcoming SDK 1.1+ providers.
- **Dry-Run-Safe Pinned `arcane` CLI Runner**: Resolves the workspace's exact pinned `node_modules/arcane-os/bin/arcane.mjs` (never an ambiguous global install), parses `--output json|ndjson`, and defaults strictly to `dry_run=True` so tests, packaging, and native builds never run implicitly.
- **Full Support for Arcane OS SDK `1.1.0` Ecosystem Integrations**: Dynamically detects installed exports and probes live readiness for:
  1. **Roshi Local AI Plane (`arcane-os/ai/roshi-models` & `arcane-os/ai/roshi-speech`)** — cross-host `arcane-ai-provider/2` (`createRoshiModelsProvider` & `createRoshiSpeechProvider`) over `https://roshi.models.local` and `https://roshi.speech.local` (plus clinic/home LAN failover), collaborative VRAM leasing (`POST /api/v1/tasks/ensure`, `POST /api/v1/leases`), and Browser PWA CORS preflight checks.
  2. **Optional User-Installed `agy CLI` (`agy acp`) Native Desktop Provider** — read-only PATH detection (`arcane-os/antigravity/acp`, `arcane-os/core/antigravity`, `arcane-os/ai/antigravity-cli`), ToS-compliant (never bundled), defaulting strictly to `toolAccess: 'none'` model-only mode.
  3. **4-Step User-Consented Roshi MCP Bootstrap & Dry-Run Action Bridge** — `arcane-os/core/roshi-bootstrap`, `arcane-os/core/roshi-actions`, and `roshi-setup.html` adapting automatically between Native Desktop CLI handoff (`agy`, `claude`, `codex`, `hermes`, `openclaw`) and Browser PWA copyable prompts.
  4. **Bidirectional `arcane-os/mcp/stdio` + `sharedHost` Synergy** — audit and scaffold packaged Arcane apps that expose themselves as zero-Python MCP servers back to any AI host.

<p align="center">
  <img src="assets/twin-arcane-workflow-banner.png" alt="TWiN Arcane MCP connecting Hermes, Antigravity, Codex, Claude Code, and VS Code to Arcane OS Browser, Desktop, Android, and Roshi AI targets" width="100%" />
</p>

---

## MCP Tools (11 Tools + 2 Resources)

| Tool | Purpose |
| --- | --- |
| `arcane_doctor` | Full environment & project health check: Node.js `>=22.23.2`, installed `arcane-os` version & exports, FTS5 index stats, workspace validation, and live Roshi readiness. |
| `manage_workspaces` | Register, list, inspect, remove, or set default Arcane app repos, integrated `Arcane OS` checkouts, and `arcane-os-sdk` source checkouts. |
| `index_sdk_reference` | Build or refresh the local SQLite FTS5 vault directly from the workspace's installed `arcane-os` package or local SDK checkout. |
| `search_sdk` | Instant FTS5 search across `api`, `module`, `component`, `entity`, `export`, `schema`, `doc`, and `upcoming` entries. |
| `get_sdk_symbol` | Retrieve the complete, un-truncated contract, signature, methods/events/slots, JSON schema, or doc page for any symbol. |
| `validate_arcane_project` | Zero-mutation audit of schema-2 descriptors, direct browser routes, lockfile/dependency hygiene, plain-JS rules, and `nativeResources` closures. |
| `generate_arcane_recipe` | Generate canonical plain-JS & JSON recipes (12 built-in templates spanning 1.0.3+ shipped contracts and clearly tagged 1.1+ previews). |
| `run_arcane_cli` | Dry-run-first structured JSON runner for the workspace's exact pinned `arcane` CLI (`doctor`, `import-map`, `package`, `verify-bundle`, `targets`, etc.). |
| `inspect_ecosystem_readiness` | Live probe of `roshi.servers.local`, `roshi.env.local`, `roshi.models.local` (with PWA CORS check), `roshi.speech.local`, `roshi.board.local`, read-only user AI CLIs, and 4-step bootstrap state. |
| `manage_hosting` | Manage `local_only` default vs. opt-in Bearer-authenticated `intranet` (LAN) hosting with offline QR pairing and single-label mDNS. |
| `open_dashboard` | Start the on-demand Cosmic Studio daemon (`auto_start=False`), verify canonical HTTPS at `https://twin.arcane.local/`, and open the chromeless desktop app window. |

---

## Quick Start (Hermes, Antigravity, Codex, Claude Code, VS Code & CLI)

```bash
git clone https://github.com/TheWizardNexus/twin-arcane.git
cd twin-arcane

# Zero-config MCP stdio server (auto-bootstraps isolated venv & branded launcher)
python bootstrap_mcp.py

# Standalone CLI (works with any shell, script, or local open-source AI stack)
python run_cli.py doctor
python run_cli.py index --force
python run_cli.py search "SpeechPlayback"
python run_cli.py validate /path/to/my-arcane-app
python run_cli.py recipe app-mcp-stdio --app my-arcane-app
python run_cli.py readiness
python run_cli.py dashboard   # opens https://twin.arcane.local/
```

### Connect to Any AI Host

- **Antigravity**: Copy or install into `~/.gemini/config/plugins/twin-arcane/` (auto-discovered via `plugin.json` and `.mcp.json`).
- **Hermes / OpenClaw / Goose / Cline / Continue / VS Code / Cursor / Codex / Claude Code**: Point your MCP server config at `python /path/to/twin-arcane/bootstrap_mcp.py` — see the full per-host snippets on the [Setup & AI Hosts page](https://thewizardnexus.github.io/twin-arcane/setup.html).

Canonical local Studio URL: **[https://twin.arcane.local/](https://twin.arcane.local/)** (on-demand via `roshi-server-manager-mcp`, `auto_start=False`, port `8820`).

---

## Storage, Privacy & Ecosystem Standards

- **Unified OS-Native Private Storage**: All runtime state, workspace registries, SQLite FTS5 vaults (`arcane_index.db`), hosting configs, exports, and logs live strictly outside source repositories under `%LOCALAPPDATA%\TWiN\Roshi-MCP\twin-arcane\` (Windows), `~/Library/Application Support/TWiN/Roshi-MCP/twin-arcane/` (macOS), or `${XDG_DATA_HOME:-~/.local/share}/TWiN/Roshi-MCP/twin-arcane/` (Linux), overridable via `TWIN_ARCANE_HOME` or `TWIN_ROSHI_HOME`.
- **Zero-PII-in-Code**: No hardcoded personal paths, credentials, tokens, or private repository data.
- **Sibling Ecosystem Awareness**: Self-registers with `roshi-server-manager-mcp` (`https://roshi.servers.local/`), coordinates with `roshi-agent-board-mcp` (`https://roshi.board.local/`), and delegates local AI/speech inspection to `roshi-environment-mcp` (`https://roshi.env.local/`), `roshi-model-manager-mcp` (`https://roshi.models.local/`), and `roshi-speech-mcp` (`https://roshi.speech.local/`), while degrading cleanly standalone if any sibling is absent.
