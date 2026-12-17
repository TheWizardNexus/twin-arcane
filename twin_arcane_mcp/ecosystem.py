"""Live Roshi / TWiN ecosystem readiness probe & safe Arcane CLI toolchain runner.

Supports BOTH shipped Arcane OS SDK 1.0.3 workflows AND the upcoming 1.1+ integrations:
  1. Probes local & optional LAN Roshi daemons (Server Manager, Environment, Model Manager, Speech, Agent Board)
     using the shared local Root CA and checks CORS preflight readiness for Browser PWAs.
  2. Performs strictly read-only detection of user-installed AI CLIs (`agy`, `claude`, `codex`, `hermes`, `openclaw`)
     — NEVER bundling, downloading, or silently spawning them.
  3. Evaluates the exact 4-step user-consented Roshi MCP onboarding ladder.
  4. Runs the workspace's pinned `arcane` CLI with strict `dry_run=True` guardrails for mutating/test commands.
"""

from __future__ import annotations

import json
import shutil
import ssl
import subprocess
from pathlib import Path
from typing import Any

import httpx

from .config import TwinArcaneConfig
from .indexer import inspect_sdk_exports_and_upcoming, resolve_sdk_root

# Safe read-only CLI commands vs mutating / test / build commands that MUST default to dry_run=True
READONLY_ARCANE_COMMANDS = {"doctor", "targets", "native-doctor", "verify-bundle"}
ALLOWED_ARCANE_COMMANDS = {
    "new",
    "init",
    "doctor",
    "import-map",
    "test",
    "check",
    "package",
    "verify",
    "bundle",
    "verify-bundle",
    "native-doctor",
    "native-prepare",
    "build",
    "targets",
    "repo",
}

USER_AI_CLIS = (
    ("agy", "Google Antigravity CLI (supports `agy acp` native desktop provider)"),
    ("claude", "Claude Code CLI"),
    ("codex", "OpenAI Codex CLI"),
    ("hermes", "Hermes Open-Source AI CLI"),
    ("openclaw", "OpenClaw CLI"),
)


def _ssl_verify_for_local_ca(cfg: TwinArcaneConfig) -> ssl.SSLContext | bool:
    ca_crt = cfg.shared_certs_dir / "roshi-local-ca.crt"
    if ca_crt.is_file():
        try:
            ctx = ssl.create_default_context()
            ctx.load_verify_locations(cafile=str(ca_crt))
            return ctx
        except Exception:
            pass
    return True


def _probe_service(url: str, *, verify: Any, token: str = "", check_cors: bool = False) -> dict[str, Any]:
    base = (url or "").rstrip("/")
    if not base:
        return {"online": False, "url": ""}
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    out: dict[str, Any] = {"url": base, "online": False}
    try:
        r = httpx.get(f"{base}/api/v1/health", headers=headers, verify=verify, trust_env=False, timeout=2.5)
        out["http_status"] = r.status_code
        out["online"] = r.status_code == 200
        try:
            out["health"] = r.json()
        except Exception:
            out["health_text"] = r.text[:240]
    except Exception as exc:
        out["error"] = str(exc)
        return out

    if check_cors and out["online"]:
        try:
            opt = httpx.options(
                f"{base}/api/v1/health",
                headers={
                    "Origin": "https://app.example.local",
                    "Access-Control-Request-Method": "GET",
                },
                verify=verify,
                trust_env=False,
                timeout=2.0,
            )
            acao = opt.headers.get("access-control-allow-origin", "")
            out["pwa_cors"] = {
                "options_status": opt.status_code,
                "allow_origin": acao,
                "browser_pwa_cors_ready": bool(acao) and opt.status_code in (200, 204),
            }
        except Exception as exc:
            out["pwa_cors"] = {"browser_pwa_cors_ready": False, "error": str(exc)}

    return out


def detect_installed_ai_clis() -> list[dict[str, Any]]:
    """Read-only PATH lookup for user-installed AI CLIs (never executes or downloads them)."""
    found: list[dict[str, Any]] = []
    for name, label in USER_AI_CLIS:
        path = shutil.which(name)
        found.append(
            {
                "cli": name,
                "label": label,
                "installed": bool(path),
                "path": path or "",
            }
        )
    return found


def inspect_ecosystem_readiness(
    cfg: TwinArcaneConfig,
    *,
    workspace_path: str = "",
    sdk_path: str = "",
    lan_models_url: str = "",
    lan_speech_url: str = "",
) -> dict[str, Any]:
    """Probe live Roshi services, user AI CLIs, SDK upcoming exports, and 4-step bootstrap ladder."""
    verify = _ssl_verify_for_local_ca(cfg)
    models_url = (lan_models_url or cfg.model_manager_url).rstrip("/")
    speech_url = (lan_speech_url or cfg.speech_url).rstrip("/")

    services = {
        "server_manager": _probe_service(cfg.server_manager_url, verify=verify),
        "environment": _probe_service(cfg.env_manager_url, verify=verify),
        "model_manager": _probe_service(models_url, verify=verify, check_cors=True),
        "speech": _probe_service(speech_url, verify=verify, check_cors=True),
        "agent_board": _probe_service(cfg.agent_board_url, verify=verify),
    }

    # Fetch live model count / tasks from Model Manager if online (read-only)
    if services["model_manager"].get("online"):
        try:
            r = httpx.get(f"{models_url}/api/v1/status", verify=verify, trust_env=False, timeout=2.5)
            if r.status_code == 200:
                st = r.json()
                services["model_manager"]["status_summary"] = {
                    "running_count": len(st.get("running") or st.get("instances") or []),
                    "gpu_present": bool(st.get("gpu") or st.get("gpus")),
                }
        except Exception:
            pass

    ai_clis = detect_installed_ai_clis()
    installed_clis = [c["cli"] for c in ai_clis if c["installed"]]

    # Determine 4-step user-consented bootstrap ladder state
    models_up = bool(services["model_manager"].get("online"))
    speech_up = bool(services["speech"].get("online"))
    env_up = bool(services["environment"].get("online"))

    if models_up and speech_up:
        ladder_step = 1
        ladder_state = "ready_all_roshi_ai_services_online"
        recommended_action = "Roshi Model Manager and Roshi Speech are both online and ready for Arcane OS apps."
    elif env_up:
        ladder_step = 1
        ladder_state = "environment_online_missing_ai_siblings"
        missing = [n for n, up in (("roshi-model-manager-mcp", models_up), ("roshi-speech-mcp", speech_up)) if not up]
        recommended_action = (
            f"Roshi Environment is online. Start or install missing sibling(s) via roshi-environment-mcp: {', '.join(missing)}."
        )
    elif installed_clis:
        ladder_step = 2
        ladder_state = "native_ai_cli_detected_for_consented_bootstrap"
        recommended_action = (
            f"Detected user-installed AI CLI(s): {', '.join(installed_clis)}. "
            "Offer an explicit user-clicked handoff to install `RIAEvangelist/roshi-environment-mcp` first."
        )
    else:
        ladder_step = 3
        ladder_state = "no_ai_cli_detected_offer_antigravity_or_direct_cli"
        recommended_action = (
            "No local AI CLI detected. Guide user to free Google Antigravity (https://antigravity.google) "
            "or provide the direct CLI install snippet for `roshi-environment-mcp`."
        )

    sdk_root = resolve_sdk_root(sdk_path=sdk_path, workspace_path=workspace_path, cfg=cfg)
    sdk_info = inspect_sdk_exports_and_upcoming(sdk_root)

    pwa_copy_prompt = (
        "Please install and configure Roshi's Environment MCP from https://github.com/RIAEvangelist/roshi-environment-mcp "
        "first, then use it to ensure roshi-server-manager-mcp, roshi-model-manager-mcp, and roshi-speech-mcp are running "
        "with trusted local HTTPS certificates so my Arcane OS app can connect to https://roshi.models.local and https://roshi.speech.local."
    )

    return {
        "services": services,
        "user_ai_clis": ai_clis,
        "agy_native_desktop_ready": "agy" in installed_clis,
        "bootstrap_ladder": {
            "current_step": ladder_step,
            "state": ladder_state,
            "recommended_action": recommended_action,
            "pwa_copy_prompt": pwa_copy_prompt,
        },
        "sdk": {
            "found": sdk_info["sdk_found"],
            "version": sdk_info["sdk_version"],
            "path": sdk_info["sdk_path"],
            "upcoming_capabilities": sdk_info["upcoming_capabilities"],
        },
        "roshi_api_alignment_notes": [
            "Model Manager task ensure uses `POST /api/v1/tasks/ensure` (`{task, owner, purpose, preferred_runner, max_vram_mb, auto_start, strategy, priority, pinned}`); explicit models use `POST /api/v1/models/start`.",
            "Model Manager lease lifecycle uses `POST /api/v1/leases` with `{action: 'acquire'|'renew'|'release', lease_id}`.",
            "Speech TTS returns an audio Blob via `POST /v1/audio/speech` (compatible with `AI.fetchTTS` / `SpeechPlayback`) or plays on host speakers via `/speak`.",
            "Browser PWAs connecting across origins need CORS `OPTIONS` support on Roshi daemons plus trusted local Root CA (or an opt-in Arcane Core proxy).",
        ],
    }


def resolve_arcane_cli_command(workspace: Path, sdk_root: Path | None) -> tuple[list[str], str]:
    """Resolve the workspace's exact pinned `arcane` CLI executable (never an arbitrary global install)."""
    local_bin = workspace / "node_modules" / "arcane-os" / "bin" / "arcane.mjs"
    if local_bin.is_file():
        return (["node", str(local_bin)], "workspace-installed-node_modules")
    self_bin = workspace / "bin" / "arcane.mjs"
    if self_bin.is_file():
        return (["node", str(self_bin)], "sdk-source-checkout")
    if sdk_root is not None and (sdk_root / "bin" / "arcane.mjs").is_file():
        return (["node", str(sdk_root / "bin" / "arcane.mjs")], "resolved-sdk-checkout")
    return ([], "not_found")


def run_arcane_cli(
    command: str,
    *,
    workspace_path: str = "",
    sdk_path: str = "",
    args: list[str] | None = None,
    dry_run: bool = True,
    timeout_seconds: int = 120,
    cfg: TwinArcaneConfig | None = None,
) -> dict[str, Any]:
    """Safely invoke or preview an `arcane` CLI command with `--output json` structured parsing."""
    cmd_name = (command or "").strip().lower()
    if cmd_name not in ALLOWED_ARCANE_COMMANDS:
        return {
            "ok": False,
            "error": f"Unsupported arcane CLI command '{command}'. Allowed: {', '.join(sorted(ALLOWED_ARCANE_COMMANDS))}",
        }

    if not shutil.which("node"):
        return {"ok": False, "error": "Node.js (`node`) was not found on PATH."}

    ws_str = (workspace_path or (cfg.default_workspace_path if cfg else "") or "").strip()
    workspace = Path(ws_str).expanduser().resolve() if ws_str else Path.cwd()
    if not workspace.is_dir():
        return {"ok": False, "error": f"Workspace directory does not exist: {workspace}"}

    sdk_root = resolve_sdk_root(sdk_path=sdk_path, workspace_path=str(workspace), cfg=cfg)
    base_cmd, source = resolve_arcane_cli_command(workspace, sdk_root)
    if not base_cmd:
        return {
            "ok": False,
            "error": (
                "Could not locate `node_modules/arcane-os/bin/arcane.mjs` or an `arcane-os-sdk` checkout. "
                "Install `arcane-os` in the workspace or pass `sdk_path`."
            ),
        }

    extra_args = [str(a) for a in (args or [])]
    # Enforce dry_run for mutating/test/build/repo-write commands unless explicitly disabled
    is_readonly = cmd_name in READONLY_ARCANE_COMMANDS or (cmd_name == "repo" and extra_args[:1] == ["status"])
    full_cmd = [*base_cmd, cmd_name, *extra_args]
    if "--output" not in extra_args:
        full_cmd.extend(["--output", "json"])

    if dry_run:
        return {
            "ok": True,
            "status": "dry_run_preview",
            "readonly_command": is_readonly,
            "cli_source": source,
            "workspace": str(workspace),
            "command": full_cmd,
            "command_display": " ".join(full_cmd),
            "note": (
                "Dry-run preview only (nothing was executed). Pass `dry_run=False` to execute this exact command."
            ),
        }

    timeout = max(5, min(int(timeout_seconds or 120), 600))
    try:
        proc = subprocess.run(
            full_cmd,
            cwd=str(workspace),
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "status": "timeout",
            "command": full_cmd,
            "workspace": str(workspace),
            "timeout_seconds": timeout,
        }
    except Exception as exc:
        return {"ok": False, "status": "exec_error", "error": str(exc), "command": full_cmd}

    stdout = proc.stdout or ""
    stderr = proc.stderr or ""
    parsed_json: Any = None
    try:
        parsed_json = json.loads(stdout)
    except Exception:
        # Try NDJSON line parsing if multiple JSON objects emitted
        lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
        nd: list[Any] = []
        for ln in lines:
            try:
                nd.append(json.loads(ln))
            except Exception:
                nd = []
                break
        if nd:
            parsed_json = nd

    return {
        "ok": proc.returncode == 0,
        "status": "completed" if proc.returncode == 0 else "failed",
        "exit_code": proc.returncode,
        "cli_source": source,
        "workspace": str(workspace),
        "command": full_cmd,
        "parsed": parsed_json,
        "stdout": stdout if parsed_json is None else "",
        "stderr": stderr,
    }
