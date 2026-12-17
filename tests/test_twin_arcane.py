"""Comprehensive unit & integration tests for TWiN Arcane OS SDK MCP (`twin-arcane`)."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

import httpx
import pytest

from twin_arcane_mcp import CANONICAL_HOSTNAME, PLUGIN_ID
from twin_arcane_mcp.config import TwinArcaneConfig, ensure_daemon_token, save_hosting_settings
from twin_arcane_mcp.daemon import build_arcane_http_server
from twin_arcane_mcp.engine import TwinArcaneEngine
from twin_arcane_mcp.indexer import ArcaneSdkIndex, inspect_sdk_exports_and_upcoming
from twin_arcane_mcp.recipes import RECIPES, generate_recipe
from twin_arcane_mcp.validator import validate_workspace

REPO_ROOT = Path(__file__).resolve().parent.parent


def _make_synthetic_sdk(root: Path, *, include_upcoming: bool = False) -> Path:
    sdk = root / "arcane-os-sdk"
    (sdk / "bin").mkdir(parents=True)
    (sdk / "docs" / "reference" / "inventory").mkdir(parents=True)
    (sdk / "schemas").mkdir(parents=True)

    exports: dict[str, str] = {
        ".": "./src/index.mjs",
        "./ai": "./runtime/arcane/modules/AI.js",
        "./mcp/stdio": "./src/mcp/stdio-server.mjs",
        "./core/host": "./src/core/host.mjs",
    }
    if include_upcoming:
        exports["./ai/roshi-models"] = "./browser-runtime/ai/roshi-models.mjs"
        exports["./ai/roshi-speech"] = "./browser-runtime/ai/roshi-speech.mjs"

    (sdk / "package.json").write_text(
        json.dumps(
            {
                "name": "arcane-os",
                "version": "1.1.0" if include_upcoming else "1.0.3",
                "engines": {"node": ">=22.23.2"},
                "license": "AGPL-3.0-only",
                "exports": exports,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (sdk / "bin" / "arcane.mjs").write_text("console.log(JSON.stringify({ok:true}));\n", encoding="utf-8")
    (sdk / "docs" / "reference" / "inventory" / "package-api.json").write_text(
        json.dumps(
            {
                "sdkVersion": "1.0.3",
                "memberCount": 1,
                "members": [
                    {
                        "id": "mcp-stdio:createMcpStdioServer",
                        "name": "createMcpStdioServer",
                        "displayName": "createMcpStdioServer(options)",
                        "kind": "function",
                        "signature": "createMcpStdioServer(options)",
                        "entrypoints": ["arcane-os/mcp/stdio"],
                        "primaryImport": "arcane-os/mcp/stdio",
                        "group": "MCP STDIO",
                        "availability": "node",
                        "summary": "Create an application-owned MCP 2025-11-25 STDIO server.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (sdk / "docs" / "reference" / "inventory" / "runtime-modules.json").write_text(
        json.dumps(
            {
                "artifacts": [
                    {
                        "file": "runtime/arcane/modules/ThemeBootstrap.js",
                        "name": "ThemeBootstrap.js",
                        "kind": "esm",
                        "exports": ["default"],
                        "purpose": "Applies canonical Arcane OS theming before first paint.",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    (sdk / "docs" / "reference" / "inventory" / "runtime-components.json").write_text(
        json.dumps(
            {
                "artifacts": [
                    {
                        "file": "runtime/arcane/components/app-bar.html",
                        "name": "app-bar.html",
                        "purpose": "Responsive Arcane application navigation bar.",
                        "methods": ["setNavigation()", "setActiveRoute()"],
                        "events": ["app-bar-ready"],
                        "slots": ["brand-mark", "navigation"],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    (sdk / "docs" / "reference" / "inventory" / "runtime-entities.json").write_text(
        json.dumps(
            {
                "modules": [
                    {
                        "file": "runtime/arcane/entities/UserEntity.js",
                        "exports": ["default"],
                        "availability": "cross-host",
                        "normalization": "normalized",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    (sdk / "schemas" / "arcane-app.schema.json").write_text(
        json.dumps({"title": "Arcane App Descriptor", "type": "object", "required": ["schemaVersion", "id"]}),
        encoding="utf-8",
    )
    (sdk / "docs" / "guide.md").write_text(
        "# Arcane Guide\n\nUse ThemeBootstrap.js and direct /node_modules/arcane-os/ routes.\n",
        encoding="utf-8",
    )
    return sdk


def test_indexer_fts5_and_upcoming_flip(tmp_path: Path) -> None:
    cfg = TwinArcaneConfig(home_dir=tmp_path / "home")
    sdk_103 = _make_synthetic_sdk(tmp_path / "v103", include_upcoming=False)
    idx = ArcaneSdkIndex(cfg)
    stats = idx.build_index(sdk_103)
    assert stats["indexed"] is True
    assert stats["counts"]["api"] == 1
    assert stats["counts"]["component"] == 1
    assert stats["counts"]["module"] == 1
    assert stats["counts"]["entity"] == 1
    assert stats["counts"]["schema"] == 1

    res = idx.search("createMcpStdioServer")
    assert res["count"] >= 1
    assert res["results"][0]["import_path"] == "arcane-os/mcp/stdio"

    sym = idx.get_symbol("app-bar.html")
    assert sym["found"] is True
    assert "setNavigation()" in sym["entry"]["body"]

    # Check upcoming status transitions cleanly when exports land
    exp_103 = inspect_sdk_exports_and_upcoming(sdk_103)
    rm_103 = next(c for c in exp_103["upcoming_capabilities"] if c["id"] == "roshi-models")
    assert rm_103["status"] == "planned_not_in_installed_sdk"
    mcp_103 = next(c for c in exp_103["upcoming_capabilities"] if c["id"] == "mcp-stdio-shared-host")
    assert mcp_103["status"] == "available"

    sdk_110 = _make_synthetic_sdk(tmp_path / "v110", include_upcoming=True)
    exp_110 = inspect_sdk_exports_and_upcoming(sdk_110)
    rm_110 = next(c for c in exp_110["upcoming_capabilities"] if c["id"] == "roshi-models")
    assert rm_110["status"] == "available"


def test_validator_detects_arcane_contract_violations(tmp_path: Path) -> None:
    sdk = _make_synthetic_sdk(tmp_path)
    app = tmp_path / "bad-app"
    (app / "native").mkdir(parents=True)
    (app / "src").mkdir(parents=True)

    (app / "package.json").write_text(
        json.dumps({"name": "bad-app", "devDependencies": {"arcane-os": "file:../arcane-os-sdk"}}),
        encoding="utf-8",
    )
    (app / "arcane-app.json").write_text(
        json.dumps({"schemaVersion": 1, "id": "bad-app", "targets": ["browser", "windows-x64"]}),
        encoding="utf-8",
    )
    (app / "arcane-packager.json").write_text(json.dumps({"legacyAppPaths": ["old/"]}), encoding="utf-8")
    (app / "index.html").write_text('<script type="importmap">{"imports":{"arcane/AI.js":"/a.js"}}</script>', encoding="utf-8")
    (app / "native" / "bad-mcp.mjs").write_text("export {};\n", encoding="utf-8")
    (app / "src" / "legacy.ts").write_text("const x: number = 1;\n", encoding="utf-8")

    res = validate_workspace(str(app), sdk_path=str(sdk))
    assert res["ok"] is False
    err_codes = {e["code"] for e in res["errors"]}
    warn_codes = {w["code"] for w in res["warnings"]}
    assert "BANNED_FILE_LINK_DEPENDENCY" in err_codes
    assert "LEGACY_DESCRIPTOR_SCHEMA" in warn_codes
    assert "NATIVE_TARGET_MISSING_ICON" in warn_codes
    assert "MCP_ENTRY_MISSING_NATIVE_RESOURCES" in warn_codes
    assert "RETIRED_LEGACY_APP_PATHS" in warn_codes
    assert "LEGACY_ARCANE_IMPORT_ALIAS" in warn_codes
    assert "TYPESCRIPT_DETECTED" in warn_codes


def test_all_recipes_generate_clean_plain_js() -> None:
    for key in RECIPES:
        out = generate_recipe(key, app_name="demo-studio")
        assert out["ok"] is True
        assert out["files"], f"Recipe {key} must output at least one file"
        for f in out["files"]:
            assert not f["path"].endswith(".ts")
            assert not f["path"].endswith(".tsx")


def test_cli_runner_defaults_to_dry_run(tmp_path: Path) -> None:
    cfg = TwinArcaneConfig(home_dir=tmp_path / "home")
    sdk = _make_synthetic_sdk(tmp_path)
    eng = TwinArcaneEngine(cfg)
    preview = eng.run_cli("targets", workspace_path=str(sdk), sdk_path=str(sdk))
    assert preview["ok"] is True
    assert preview["status"] == "dry_run_preview"
    assert "--output" in preview["command"]


def test_http_daemon_health_manifest_and_search(tmp_path: Path) -> None:
    cfg = TwinArcaneConfig(home_dir=tmp_path / "home", daemon_port=0)
    sdk = _make_synthetic_sdk(tmp_path)
    eng = TwinArcaneEngine(cfg)
    eng.index.build_index(sdk)
    ensure_daemon_token(cfg)
    save_hosting_settings(cfg, hosting_mode="local_only")

    httpd, port = build_arcane_http_server(eng, host="127.0.0.1", port=0)
    t = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        h = httpx.get(f"{base}/api/v1/health", trust_env=False, timeout=5)
        assert h.status_code == 200
        assert h.json()["service"] == PLUGIN_ID

        m = httpx.get(f"{base}/manifest.webmanifest", trust_env=False, timeout=5)
        assert m.status_code == 200
        assert m.json()["display"] == "standalone"

        sw = httpx.get(f"{base}/sw.js", trust_env=False, timeout=5)
        assert sw.status_code == 200
        assert "fetch(event.request)" in sw.text

        s = httpx.get(f"{base}/api/v1/search?q=ThemeBootstrap", trust_env=False, timeout=5)
        assert s.status_code == 200
        assert s.json()["count"] >= 1

        dash = httpx.get(f"{base}/", trust_env=False, timeout=5)
        assert dash.status_code == 200
        assert CANONICAL_HOSTNAME in dash.text
        assert "mokugyo.png" in dash.text
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_manifests_and_site_integrity() -> None:
    manifests = [
        "plugin.json",
        "mcp_config.json",
        ".mcp.json",
        "server.json",
        "glama.json",
        ".claude-plugin/plugin.json",
        ".claude-plugin/mcp.json",
        ".claude-plugin/marketplace.json",
        ".codex-plugin/plugin.json",
        ".agents/plugins/marketplace.json",
    ]
    for rel in manifests:
        data = json.loads((REPO_ROOT / rel).read_text(encoding="utf-8"))
        assert isinstance(data, dict)

    pj = json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))
    assert pj["name"] == "twin-arcane"
    assert pj["daemon"]["hostname"] == "twin.arcane.local"

    for rel in (
        "site/index.html",
        "site/tools.html",
        "site/workflows.html",
        "site/setup.html",
        "site/styles.css",
        "site/app.js",
        "site/.nojekyll",
        "site/assets/logo.png",
        "site/assets/twin-arcane-header.png",
        "site/assets/twin-arcane-workflow-banner.png",
        "assets/logo.png",
        "assets/mokugyo.png",
        "assets/mokugyo-mallet.png",
    ):
        assert (REPO_ROOT / rel).is_file(), f"Missing required file: {rel}"
