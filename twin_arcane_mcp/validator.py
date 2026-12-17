"""Arcane OS project inspector, schema-2 descriptor validator, and SDK contract auditor.

Zero-mutation static analysis of any Arcane OS project:
  - Workspace profile detection (`external-root`, `external-multi-app`, `integrated-arcane-os`, `sdk-source-repo`)
  - `arcane-app.json` schema-2 validation (targets, icons, PWA config, native launchContext)
  - `arcane-packager.json` direct `/node_modules/arcane-os/...` browser route audit + retired `legacyAppPaths` check
  - `package.json` dependency hygiene (`arcane-os` in `dependencies`, no `file:` symlink deps, Node engine `>=22.23.2`)
  - Plain JS / `ThemeBootstrap.js` / `arcane-os/*` import hygiene (flags legacy `arcane/*` aliases and TypeScript/TSX)
  - `AI.js` preference tuple migration (`OPENAI` -> `TWIN`) & pre-init speech opt-out diagnostics
  - `arcane-os/mcp/stdio` `package.nativeResources` closure check when an app exposes an MCP entry
  - Upcoming SDK 1.1+ (`roshi-models`, `roshi-speech`, `antigravity-acp`, `roshi-bootstrap`) export & `connectOrigins` readiness
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .indexer import inspect_sdk_exports_and_upcoming, resolve_sdk_root

SUPPORTED_TARGETS = {
    "browser",
    "portable",
    "windows-x64",
    "linux-x64",
    "linux-arm64",
    "android-arm64",
}

NATIVE_TARGETS = SUPPORTED_TARGETS - {"browser"}


def _read_json(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    if not path.is_file():
        return None, None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None, f"{path.name} must contain a JSON object."
        return data, None
    except Exception as exc:
        return None, f"Invalid JSON in {path.name}: {exc}"


def detect_node_version() -> dict[str, Any]:
    node = shutil.which("node")
    if not node:
        return {"installed": False, "executable": "", "version": "", "meets_sdk_baseline": False}
    try:
        proc = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=5)
        ver = (proc.stdout or "").strip().lstrip("v")
        parts = [int(p) for p in ver.split(".")[:3] if p.isdigit()]
        meets = tuple(parts + [0, 0, 0])[:3] >= (22, 23, 2)
        return {
            "installed": True,
            "executable": node,
            "version": ver,
            "required": ">=22.23.2",
            "meets_sdk_baseline": meets,
        }
    except Exception as exc:
        return {"installed": True, "executable": node, "version": "", "error": str(exc), "meets_sdk_baseline": False}


def detect_workspace_profile(workspace: Path) -> dict[str, Any]:
    """Identify workspace type, apps, installed SDK version, and CLI binary path."""
    pkg, pkg_err = _read_json(workspace / "package.json")
    packager, packager_err = _read_json(workspace / "arcane-packager.json")
    root_descriptor, root_desc_err = _read_json(workspace / "arcane-app.json")

    profile = "unknown"
    if pkg and pkg.get("name") == "arcane-os" and (workspace / "bin" / "arcane.mjs").is_file():
        profile = "sdk-source-repo"
    elif (workspace / "apps").is_dir() and (
        (workspace / "core").is_dir() or (pkg and "arcane-os" in str(pkg.get("name", "")).lower())
    ):
        profile = "integrated-arcane-os"
    elif root_descriptor is not None:
        profile = "external-root"
    elif (workspace / "apps").is_dir():
        profile = "external-multi-app"
    elif pkg is not None and (
        "arcane-os" in (pkg.get("dependencies") or {})
        or "arcane-os" in (pkg.get("devDependencies") or {})
    ):
        profile = "external-root"

    # Discover apps
    apps: list[dict[str, Any]] = []
    if root_descriptor is not None:
        apps.append(
            {
                "id": str(root_descriptor.get("id") or workspace.name),
                "displayName": str(root_descriptor.get("displayName") or root_descriptor.get("name") or workspace.name),
                "descriptor_path": str(workspace / "arcane-app.json"),
                "schemaVersion": root_descriptor.get("schemaVersion"),
                "targets": _extract_declared_targets(root_descriptor),
                "pwa_enabled": bool((root_descriptor.get("pwa") or {}).get("enabled", False))
                if isinstance(root_descriptor.get("pwa"), dict)
                else bool(root_descriptor.get("pwa")),
            }
        )
    apps_dir = workspace / "apps"
    if apps_dir.is_dir():
        for child in sorted(apps_dir.iterdir()):
            if not child.is_dir():
                continue
            desc_file = child / "arcane-app.json"
            desc, _ = _read_json(desc_file)
            if desc is not None:
                apps.append(
                    {
                        "id": str(desc.get("id") or child.name),
                        "displayName": str(desc.get("displayName") or desc.get("name") or child.name),
                        "descriptor_path": str(desc_file),
                        "schemaVersion": desc.get("schemaVersion"),
                        "targets": _extract_declared_targets(desc),
                        "pwa_enabled": bool((desc.get("pwa") or {}).get("enabled", False))
                        if isinstance(desc.get("pwa"), dict)
                        else bool(desc.get("pwa")),
                    }
                )

    # Installed SDK detection
    installed_sdk_pkg = workspace / "node_modules" / "arcane-os" / "package.json"
    installed_sdk_version = ""
    if installed_sdk_pkg.is_file():
        ins, _ = _read_json(installed_sdk_pkg)
        if ins:
            installed_sdk_version = str(ins.get("version") or "")
    elif profile == "sdk-source-repo" and pkg:
        installed_sdk_version = str(pkg.get("version") or "")

    declared_dep = ""
    dep_section = ""
    if pkg:
        for sec in ("dependencies", "devDependencies", "optionalDependencies"):
            block = pkg.get(sec)
            if isinstance(block, dict) and "arcane-os" in block:
                declared_dep = str(block["arcane-os"])
                dep_section = sec
                break

    # HTTPS dev certs
    cert_pem = workspace / ".arcane" / "dev" / "server-cert.pem"
    key_pem = workspace / ".arcane" / "dev" / "server-key.pem"

    return {
        "workspace_path": str(workspace),
        "profile": profile,
        "package_name": str((pkg or {}).get("name") or workspace.name),
        "package_version": str((pkg or {}).get("version") or ""),
        "declared_arcane_os": declared_dep,
        "declared_arcane_os_section": dep_section,
        "installed_arcane_os_version": installed_sdk_version,
        "has_package_lock": (workspace / "package-lock.json").is_file(),
        "has_packager_config": packager is not None,
        "has_dev_https_certs": cert_pem.is_file() and key_pem.is_file(),
        "apps": apps,
        "parse_errors": [e for e in (pkg_err, packager_err, root_desc_err) if e],
    }


def _extract_declared_targets(descriptor: dict[str, Any]) -> list[str]:
    targets = descriptor.get("targets")
    if isinstance(targets, list):
        out: list[str] = []
        for t in targets:
            if isinstance(t, str):
                out.append(t)
            elif isinstance(t, dict) and t.get("target"):
                out.append(str(t["target"]))
        return out
    if isinstance(targets, dict):
        return [str(k) for k in targets.keys()]
    return []


def validate_workspace(
    workspace_path: str,
    *,
    sdk_path: str = "",
    check_import_map: bool = True,
    check_schemas: bool = True,
    check_rules: bool = True,
) -> dict[str, Any]:
    """Run comprehensive non-mutating validation against Arcane OS SDK contracts."""
    workspace = Path(workspace_path).expanduser().resolve()
    if not workspace.is_dir():
        return {
            "ok": False,
            "workspace_path": str(workspace),
            "errors": [{"code": "WORKSPACE_NOT_FOUND", "message": f"Directory does not exist: {workspace}"}],
            "warnings": [],
            "infos": [],
        }

    info = detect_workspace_profile(workspace)
    sdk_root = resolve_sdk_root(sdk_path=sdk_path, workspace_path=str(workspace))
    sdk_exports = inspect_sdk_exports_and_upcoming(sdk_root)

    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    infos: list[dict[str, Any]] = []

    for perr in info.get("parse_errors") or []:
        errors.append({"code": "JSON_PARSE_ERROR", "message": perr})

    # 1. Dependency & lockfile checks
    if info["profile"] in ("external-root", "external-multi-app"):
        decl = info["declared_arcane_os"]
        sec = info["declared_arcane_os_section"]
        if not decl:
            warnings.append(
                {
                    "code": "MISSING_ARCANE_OS_DEP",
                    "message": "No `arcane-os` dependency found in package.json. Run `npm install --save-exact arcane-os@latest` (or set `latest` in dependencies).",
                }
            )
        else:
            if decl.startswith("file:"):
                errors.append(
                    {
                        "code": "BANNED_FILE_LINK_DEPENDENCY",
                        "message": "Local directory `file:` dependencies are rejected by Arcane SDK because npm may symlink them. Use a packed `.tgz` (`npm run pack:local`) or published registry version.",
                    }
                )
            if info["profile"] == "external-root" and sec == "devDependencies":
                warnings.append(
                    {
                        "code": "SDK_IN_DEV_DEPENDENCIES",
                        "message": "Root standalone Arcane apps should declare `arcane-os` in runtime `dependencies` (not `devDependencies`) so `/node_modules/arcane-os/...` browser routes resolve cleanly.",
                    }
                )
        if not info["has_package_lock"]:
            warnings.append(
                {
                    "code": "MISSING_PACKAGE_LOCK",
                    "message": "No `package-lock.json` found. Commit `package-lock.json` so development apps keep a deterministic SDK resolution and `npm ci --ignore-scripts` succeeds in CI.",
                }
            )
        if not info["has_dev_https_certs"]:
            infos.append(
                {
                    "code": "DEV_HTTPS_CERTS_NOT_CONFIGURED",
                    "message": "No `.arcane/dev/server-cert.pem` + `server-key.pem` found yet. `npm run dev` defaults to HTTPS (or pass `--http` for explicit HTTP source dev).",
                }
            )

    # 2. Schema-2 arcane-app.json validation
    if check_schemas:
        for app in info["apps"]:
            dpath = Path(app["descriptor_path"])
            desc, derr = _read_json(dpath)
            if derr or desc is None:
                errors.append({"code": "DESCRIPTOR_INVALID", "file": str(dpath), "message": derr or "Unreadable descriptor"})
                continue

            sv = desc.get("schemaVersion")
            if sv is not None and sv != 2:
                warnings.append(
                    {
                        "code": "LEGACY_DESCRIPTOR_SCHEMA",
                        "file": str(dpath),
                        "message": f"`arcane-app.json` has schemaVersion={sv}; schemaVersion 2 is the canonical Arcane OS SDK 1.x descriptor.",
                    }
                )
            elif sv is None:
                warnings.append(
                    {
                        "code": "MISSING_SCHEMA_VERSION",
                        "file": str(dpath),
                        "message": "Missing `schemaVersion: 2` in `arcane-app.json`.",
                    }
                )

            if not desc.get("id"):
                errors.append({"code": "DESCRIPTOR_MISSING_ID", "file": str(dpath), "message": "`arcane-app.json` requires a non-empty `id`."})

            declared_targets = _extract_declared_targets(desc)
            unknown_targets = [t for t in declared_targets if t not in SUPPORTED_TARGETS]
            if unknown_targets:
                warnings.append(
                    {
                        "code": "UNKNOWN_TARGETS",
                        "file": str(dpath),
                        "message": f"Unrecognized targets in `arcane-app.json`: {', '.join(unknown_targets)}. Supported: {', '.join(sorted(SUPPORTED_TARGETS))}.",
                    }
                )

            # Native icon check when native targets are declared
            has_native = any(t in NATIVE_TARGETS for t in declared_targets)
            if has_native and not desc.get("icon") and not desc.get("icons"):
                warnings.append(
                    {
                        "code": "NATIVE_TARGET_MISSING_ICON",
                        "file": str(dpath),
                        "message": "Native targets declared in `arcane-app.json` require a raster icon entry.",
                    }
                )

            # Check MCP stdio nativeResources closure if native/*mcp*.mjs exists
            native_dir = dpath.parent / "native"
            if native_dir.is_dir():
                mcp_entries = list(native_dir.glob("*mcp*.mjs"))
                if mcp_entries:
                    pkg_cfg = desc.get("package") or {}
                    nat_res = (pkg_cfg.get("nativeResources") or {}).get("include") or []
                    if "native" not in nat_res and not any(str(x).startswith("native") for x in nat_res):
                        warnings.append(
                            {
                                "code": "MCP_ENTRY_MISSING_NATIVE_RESOURCES",
                                "file": str(dpath),
                                "message": (
                                    f"Found native MCP entry ({mcp_entries[0].name}), but `package.nativeResources.include` "
                                    "does not include `native`. Add `native` so `ArcaneCore.exe --arcane-app-entry` can import it."
                                ),
                            }
                        )

    # 3. arcane-packager.json & import-map checks
    if check_import_map:
        packager, _ = _read_json(workspace / "arcane-packager.json")
        if packager is not None:
            if "legacyAppPaths" in packager:
                warnings.append(
                    {
                        "code": "RETIRED_LEGACY_APP_PATHS",
                        "file": str(workspace / "arcane-packager.json"),
                        "message": "Remove retired `legacyAppPaths` from `arcane-packager.json` (retired in Arcane OS SDK 1.x).",
                    }
                )

        # Scan index.html for import map and legacy `arcane/*` aliases
        for html_candidate in [workspace / "index.html", *(Path(a["descriptor_path"]).parent / "index.html" for a in info["apps"])]:
            if not html_candidate.is_file():
                continue
            try:
                html_text = html_candidate.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if '"arcane/' in html_text or "'arcane/" in html_text:
                warnings.append(
                    {
                        "code": "LEGACY_ARCANE_IMPORT_ALIAS",
                        "file": str(html_candidate),
                        "message": (
                            "Found legacy `arcane/*` import alias. Root/direct Arcane SDK 1.x import maps use "
                            "`arcane-os/modules/<file>` and `arcane-os/entities/<file>` pointing to `/node_modules/arcane-os/...`. "
                            "Run `arcane import-map` to refresh."
                        ),
                    }
                )

    # 4. Plain JS, ThemeBootstrap, TypeScript/TSX, & OPENAI->TWIN migration rules
    if check_rules:
        ts_files: list[str] = []
        uses_theme_bootstrap = False
        legacy_openai_sentinel_files: list[str] = []
        scanned = 0
        skip_dirs = {"node_modules", ".git", "dist", ".arcane", ".venv", "__pycache__", "site"}

        for p in workspace.rglob("*"):
            if any(part in skip_dirs for part in p.parts):
                continue
            if not p.is_file():
                continue
            if p.suffix.lower() in (".ts", ".tsx"):
                ts_files.append(str(p.relative_to(workspace)))
                continue
            if p.suffix.lower() in (".js", ".mjs"):
                scanned += 1
                if scanned > 250:
                    break
                try:
                    txt = p.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                if "ThemeBootstrap.js" in txt:
                    uses_theme_bootstrap = True
                if re.search(r"['\"]OPENAI['\"]", txt) and ("AIPreference" in txt or "preference" in txt.lower() or "AI.js" in txt):
                    legacy_openai_sentinel_files.append(str(p.relative_to(workspace)))

        if ts_files:
            warnings.append(
                {
                    "code": "TYPESCRIPT_DETECTED",
                    "message": (
                        f"Arcane OS SDK baseline is plain JavaScript & web standards (no TypeScript/TSX). "
                        f"Found {len(ts_files)} TS/TSX file(s): {', '.join(ts_files[:5])}."
                    ),
                }
            )
        if info["profile"] in ("external-root", "external-multi-app") and scanned > 0 and not uses_theme_bootstrap:
            infos.append(
                {
                    "code": "THEME_BOOTSTRAP_NOT_DETECTED",
                    "message": "Did not detect `arcane-os/modules/ThemeBootstrap.js` import in scanned JS files. Arcane apps should import and await `ThemeBootstrap.js` for consistent theming.",
                }
            )
        if legacy_openai_sentinel_files:
            infos.append(
                {
                    "code": "CHECK_TWIN_PREFERENCE_MIGRATION",
                    "message": (
                        "Detected `OPENAI` literal near AI preference code in: "
                        + ", ".join(legacy_openai_sentinel_files[:5])
                        + ". Ensure saved preference tuple slot 0/3 migrates `OPENAI` -> `TWIN` before importing `AI.js`."
                    ),
                }
            )

    return {
        "ok": len(errors) == 0,
        "workspace": info,
        "node": detect_node_version(),
        "sdk": {
            "found": sdk_exports["sdk_found"],
            "path": sdk_exports["sdk_path"],
            "version": sdk_exports["sdk_version"],
            "export_count": sdk_exports["export_count"],
            "upcoming_capabilities": sdk_exports["upcoming_capabilities"],
        },
        "summary": {
            "error_count": len(errors),
            "warning_count": len(warnings),
            "info_count": len(infos),
        },
        "errors": errors,
        "warnings": warnings,
        "infos": infos,
    }
