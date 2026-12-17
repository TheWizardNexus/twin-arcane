# TWiN Arcane OS SDK MCP (`twin-arcane`) Safety, SDK Contract & Ecosystem Rules

- **Respect Arcane OS SDK Source & Runtime Boundaries**:
  - Never instruct application repositories to hand-edit generated SDK projections or edit `node_modules/arcane-os/`. Reusable SDK capabilities belong in `TheWizardNexus/arcane-os-sdk`; product-specific behavior stays in the owning application.
  - Always distinguish honestly between **shipped SDK exports** (dynamically verified from the installed `package.json` `exports`) and **planned upcoming SDK 1.1+ capabilities** (`arcane-os/ai/roshi-models`, `arcane-os/ai/roshi-speech`, `arcane-os/antigravity/acp`, `arcane-os/core/antigravity`, `arcane-os/ai/antigravity-cli`, `arcane-os/core/roshi-bootstrap`). Unpublished source is never delivered support.
- **Dry-Run First for Mutating, Test, Package, or Build CLI Commands**:
  - `run_arcane_cli` MUST default strictly to `dry_run=True`. Never implicitly run `arcane test`, `arcane check`, `arcane package`, `arcane bundle`, `arcane build`, or `arcane repo push/pull` unless explicitly requested by the user.
- **Strict Plain-JS & Zero-PII-in-Code Standard**:
  - Keep generated Arcane OS SDK recipes in plain JavaScript (ESM) and web standards — never introduce TypeScript or TSX.
  - Never hardcode credentials, TWiN Cloud access keys, LAN Bearer tokens, personal user paths (`C:\Users\<name>`), or private data inside source repositories, recipes, tests, or documentation.
- **User-Installed AI CLIs Only (ToS & Consent)**:
  - `inspect_ecosystem_readiness` performs strictly read-only PATH detection for `agy`, `claude`, `codex`, `hermes`, and `openclaw`. Never silently bundle, download, or spawn user AI CLIs without explicit user action.
- **Unified OS-Native Storage**:
  - Store all runtime state, workspace registry, SQLite FTS5 SDK reference vault (`arcane_index.db`), hosting config, exports, and logs strictly outside source repositories under `%LOCALAPPDATA%\TWiN\Roshi-MCP\twin-arcane\` (Windows), `~/Library/Application Support/TWiN/Roshi-MCP/twin-arcane/` (macOS), or `${XDG_DATA_HOME:-~/.local/share}/TWiN/Roshi-MCP/twin-arcane/` (Linux), overridable via `TWIN_ARCANE_HOME` or `TWIN_ROSHI_HOME`.
- **Canonical HTTPS Hostname ONLY & On-Demand Policy**:
  - Always surface `https://twin.arcane.local/` (never raw `http://127.0.0.1:8820`). Register on-demand (`auto_start=False`) with `roshi-server-manager-mcp` (`https://roshi.servers.local/`). Keep `hosting.json` on `local_only` unless opt-in Bearer-authenticated Intranet (LAN) sharing is explicitly enabled.
  - Delegate any local AI model or speech needs through `roshi-environment-mcp` (`https://roshi.env.local/`), `roshi-model-manager-mcp` (`https://roshi.models.local/`), or `roshi-speech-mcp` (`https://roshi.speech.local/`).
