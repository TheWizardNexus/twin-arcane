"""Unified engine for TWiN Arcane OS SDK MCP."""

from __future__ import annotations

import datetime as dt
import socket
from pathlib import Path
from typing import Any

from . import CANONICAL_HOSTNAME, CANONICAL_URL, DISPLAY_NAME, PLUGIN_ID, __version__
from .config import (
    TwinArcaneConfig,
    load_config,
    load_workspaces_registry,
    save_hosting_settings,
    save_workspaces_registry,
)
from .ecosystem import inspect_ecosystem_readiness, run_arcane_cli
from .indexer import ArcaneSdkIndex, inspect_sdk_exports_and_upcoming, resolve_sdk_root
from .recipes import generate_recipe, list_recipes
from .validator import detect_node_version, detect_workspace_profile, validate_workspace


def get_lan_ipv4_addresses() -> list[str]:
    ips: list[str] = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except Exception:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127.") and ip not in ips:
            ips.insert(0, ip)
    except Exception:
        pass
    return ips


class TwinArcaneEngine:
    """High-level coordinator powering MCP tools, CLI commands, and the Studio dashboard."""

    def __init__(self, cfg: TwinArcaneConfig | None = None) -> None:
        self.cfg = cfg or load_config()
        self.cfg.ensure_dirs()
        self.index = ArcaneSdkIndex(self.cfg)

    def doctor(self, *, workspace_path: str = "", sdk_path: str = "") -> dict[str, Any]:
        ws = (workspace_path or self.cfg.default_workspace_path or "").strip()
        sdk_root = resolve_sdk_root(sdk_path=sdk_path, workspace_path=ws, cfg=self.cfg)
        sdk_exports = inspect_sdk_exports_and_upcoming(sdk_root)
        idx_stats = self.index.get_index_stats()
        ws_validation = validate_workspace(ws, sdk_path=str(sdk_root or "")) if ws else None
        readiness = inspect_ecosystem_readiness(self.cfg, workspace_path=ws, sdk_path=str(sdk_root or ""))

        return {
            "plugin_id": PLUGIN_ID,
            "display_name": DISPLAY_NAME,
            "version": __version__,
            "canonical_url": f"{CANONICAL_URL}/",
            "canonical_hostname": CANONICAL_HOSTNAME,
            "node": detect_node_version(),
            "sdk": {
                "found": sdk_exports["sdk_found"],
                "path": sdk_exports["sdk_path"],
                "version": sdk_exports["sdk_version"],
                "node_engine": sdk_exports.get("node_engine", ""),
                "export_count": sdk_exports["export_count"],
                "upcoming_capabilities": sdk_exports["upcoming_capabilities"],
            },
            "index": idx_stats,
            "workspace": ws_validation,
            "ecosystem": {
                "services": readiness["services"],
                "user_ai_clis": readiness["user_ai_clis"],
                "bootstrap_ladder": readiness["bootstrap_ladder"],
            },
            "hosting": self.cfg.to_safe_dict(),
        }

    def manage_workspaces(
        self,
        action: str = "list",
        *,
        path: str = "",
        name: str = "",
        role: str = "app",
    ) -> dict[str, Any]:
        act = (action or "list").strip().lower()
        reg = load_workspaces_registry(self.cfg)
        items: list[dict[str, Any]] = list(reg.get("workspaces") or [])

        if act == "list":
            enriched = []
            for item in items:
                p = Path(item.get("path", ""))
                entry = dict(item)
                entry["exists"] = p.is_dir()
                if p.is_dir():
                    prof = detect_workspace_profile(p)
                    entry["profile"] = prof["profile"]
                    entry["installed_arcane_os_version"] = prof["installed_arcane_os_version"]
                    entry["app_count"] = len(prof["apps"])
                enriched.append(entry)
            return {
                "workspaces": enriched,
                "default_workspace": reg.get("default_workspace", ""),
                "default_sdk": reg.get("default_sdk", ""),
            }

        if act == "register":
            if not path:
                return {"ok": False, "error": "path is required for register."}
            target = Path(path).expanduser().resolve()
            if not target.is_dir():
                return {"ok": False, "error": f"Directory not found: {target}"}
            prof = detect_workspace_profile(target)
            label = (name or prof.get("package_name") or target.name).strip()
            entry = {
                "name": label,
                "path": str(target),
                "role": "sdk" if prof["profile"] == "sdk-source-repo" else (role or "app"),
                "profile": prof["profile"],
                "added_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            items = [x for x in items if str(Path(x.get("path", "")).resolve()).lower() != str(target).lower()]
            items.append(entry)
            reg["workspaces"] = items
            if prof["profile"] == "sdk-source-repo" and not reg.get("default_sdk"):
                reg["default_sdk"] = str(target)
                save_hosting_settings(self.cfg, default_sdk_path=str(target))
            elif not reg.get("default_workspace"):
                reg["default_workspace"] = str(target)
                save_hosting_settings(self.cfg, default_workspace_path=str(target))
            save_workspaces_registry(self.cfg, reg)
            return {"ok": True, "registered": entry, "profile": prof}

        if act == "remove":
            if not path and not name:
                return {"ok": False, "error": "path or name is required for remove."}
            before = len(items)
            needle = (path or name).strip().lower()
            items = [
                x
                for x in items
                if x.get("name", "").lower() != needle and str(x.get("path", "")).lower() != needle
            ]
            reg["workspaces"] = items
            save_workspaces_registry(self.cfg, reg)
            return {"ok": True, "removed": before - len(items), "remaining": len(items)}

        if act == "set_default":
            if not path:
                return {"ok": False, "error": "path is required for set_default."}
            target = Path(path).expanduser().resolve()
            if not target.is_dir():
                return {"ok": False, "error": f"Directory not found: {target}"}
            prof = detect_workspace_profile(target)
            if prof["profile"] == "sdk-source-repo" or role == "sdk":
                reg["default_sdk"] = str(target)
                save_hosting_settings(self.cfg, default_sdk_path=str(target))
            else:
                reg["default_workspace"] = str(target)
                save_hosting_settings(self.cfg, default_workspace_path=str(target))
            save_workspaces_registry(self.cfg, reg)
            return {"ok": True, "default_workspace": reg["default_workspace"], "default_sdk": reg["default_sdk"]}

        if act == "inspect":
            target_str = (path or reg.get("default_workspace") or "").strip()
            if not target_str:
                return {"ok": False, "error": "Provide path or set a default workspace first."}
            return validate_workspace(target_str, sdk_path=reg.get("default_sdk") or self.cfg.default_sdk_path)

        return {"ok": False, "error": f"Unknown action '{action}'. Use list|register|remove|inspect|set_default."}

    def index_sdk(self, *, sdk_path: str = "", workspace_path: str = "", force: bool = False) -> dict[str, Any]:
        return self.index.ensure_indexed(sdk_path=sdk_path, workspace_path=workspace_path, force=force)

    def search_sdk(self, query: str, *, kind: str = "all", group: str = "", limit: int = 15) -> dict[str, Any]:
        return self.index.search(query, kind=kind, group=group, limit=limit)

    def get_sdk_symbol(self, name_or_id: str, *, kind: str = "auto") -> dict[str, Any]:
        return self.index.get_symbol(name_or_id, kind=kind)

    def validate_project(
        self,
        workspace_path: str,
        *,
        sdk_path: str = "",
        check_import_map: bool = True,
        check_schemas: bool = True,
        check_rules: bool = True,
    ) -> dict[str, Any]:
        return validate_workspace(
            workspace_path,
            sdk_path=sdk_path or self.cfg.default_sdk_path,
            check_import_map=check_import_map,
            check_schemas=check_schemas,
            check_rules=check_rules,
        )

    def list_recipes(self) -> list[dict[str, Any]]:
        return list_recipes()

    def generate_recipe(self, recipe: str, *, app_name: str = "my-app", options: dict[str, Any] | None = None) -> dict[str, Any]:
        return generate_recipe(recipe, app_name=app_name, options=options)

    def run_cli(
        self,
        command: str,
        *,
        workspace_path: str = "",
        sdk_path: str = "",
        args: list[str] | None = None,
        dry_run: bool = True,
        timeout_seconds: int = 120,
    ) -> dict[str, Any]:
        return run_arcane_cli(
            command,
            workspace_path=workspace_path,
            sdk_path=sdk_path,
            args=args,
            dry_run=dry_run,
            timeout_seconds=timeout_seconds,
            cfg=self.cfg,
        )

    def ecosystem_readiness(
        self,
        *,
        workspace_path: str = "",
        sdk_path: str = "",
        lan_models_url: str = "",
        lan_speech_url: str = "",
    ) -> dict[str, Any]:
        return inspect_ecosystem_readiness(
            self.cfg,
            workspace_path=workspace_path or self.cfg.default_workspace_path,
            sdk_path=sdk_path or self.cfg.default_sdk_path,
            lan_models_url=lan_models_url,
            lan_speech_url=lan_speech_url,
        )
