"""Local HTTP dashboard & REST API daemon for TWiN Arcane OS SDK MCP.

- Defaults strictly to `local_only` (`127.0.0.1:8820`) and supports opt-in `intranet` (`0.0.0.0:8820`)
  with mandatory Bearer token + offline QR / HttpOnly session cookie pairing (`lan_share.py`).
- Uses `bind_http_server_with_fallback` so busy ports auto-bind a free port and register with
  `roshi-server-manager-mcp` (`https://twin.arcane.local/`, `auto_start=False`).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import httpx

from . import CANONICAL_HOSTNAME, DEFAULT_DASHBOARD_PORT, DISPLAY_NAME, PLUGIN_ID, __version__
from .config import (
    TwinArcaneConfig,
    ensure_daemon_token,
    load_config,
    save_hosting_settings,
)
from .dashboard import render_dashboard_html
from .desktop_app import (
    SERVICE_WORKER_JS,
    build_web_manifest,
    get_app_install_status,
    mark_app_install_state,
    open_dashboard_window,
)
from .engine import TwinArcaneEngine, get_lan_ipv4_addresses
from .lan_share import (
    bind_http_server_with_fallback,
    build_clear_session_cookie_header,
    build_lan_share_payload,
    build_session_set_cookie_header,
    render_lan_signin_gate_html,
    verify_bearer_or_cookie,
)
from .process_identity import apply_current_process_identity, ensure_branded_launcher

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def _is_loopback_ip(ip: str | None) -> bool:
    s = (ip or "").strip().lower()
    return s in ("127.0.0.1", "::1", "::ffff:127.0.0.1", "localhost")


def _active_daemon_port(cfg: TwinArcaneConfig) -> int:
    if cfg.daemon_port_path.is_file():
        try:
            p = int(cfg.daemon_port_path.read_text(encoding="utf-8").strip())
            if p > 0:
                return p
        except Exception:
            pass
    return int(cfg.daemon_port or DEFAULT_DASHBOARD_PORT)


def is_daemon_running(cfg: TwinArcaneConfig) -> tuple[bool, dict[str, Any]]:
    port = _active_daemon_port(cfg)
    try:
        r = httpx.get(f"http://127.0.0.1:{port}/api/v1/health", trust_env=False, timeout=1.5)
        if r.status_code == 200:
            return (True, r.json())
    except Exception:
        pass
    return (False, {"running": False, "port": port, "dashboard_url": cfg.dashboard_url})


def register_with_server_manager(cfg: TwinArcaneConfig, *, port: int) -> dict[str, Any]:
    """Best-effort self-registration with Roshi Server Manager (`auto_start=False`, on-demand)."""
    try:
        ca_crt = cfg.shared_certs_dir / "roshi-local-ca.crt"
        verify: Any = str(ca_crt) if ca_crt.is_file() else False
        payload = {
            "id": PLUGIN_ID,
            "name": DISPLAY_NAME,
            "blurb": "TWiN's local-first Arcane OS SDK MCP — FTS5 API search, schema-2 validator, CLI runner, recipe forge & Roshi AI readiness.",
            "port": int(port),
            "local_hostname": CANONICAL_HOSTNAME,
            "health_path": "/api/v1/health",
            "category": "twin-mcp",
            "expected_exposure": "intranet" if cfg.hosting_mode == "intranet" else "local_only",
            "auto_start": False,
        }
        r = httpx.post(
            f"{cfg.server_manager_url.rstrip('/')}/api/v1/servers",
            json=payload,
            verify=verify,
            trust_env=False,
            timeout=2.5,
        )
        return {"registered": r.status_code < 400, "status_code": r.status_code}
    except Exception as exc:
        return {"registered": False, "error": str(exc)}


def start_daemon_background(cfg: TwinArcaneConfig | None = None, *, port: int | None = None) -> dict[str, Any]:
    cfg = cfg or load_config()
    cfg.ensure_dirs()
    up, info = is_daemon_running(cfg)
    if up:
        return {"status": "already_running", "dashboard_url": cfg.dashboard_url, **info}

    use_port = int(port or cfg.daemon_port or DEFAULT_DASHBOARD_PORT)
    repo_root = Path(__file__).resolve().parent.parent
    py_exe = Path(sys.executable)
    env = dict(os.environ)
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(repo_root) + (os.pathsep + existing_pp if existing_pp else "")
    try:
        logo_png = ASSETS_DIR / "logo.png"
        branded, extra_env = ensure_branded_launcher(
            plugin_id=PLUGIN_ID,
            display_name=DISPLAY_NAME,
            venv_dir=py_exe.parent.parent,
            logo_png_path=logo_png if logo_png.is_file() else None,
            version=__version__,
        )
        if branded.exists():
            py_exe = branded
            env.update(extra_env)
    except Exception:
        pass

    log_path = cfg.logs_dir / "daemon.log"
    log_f = open(log_path, "ab")
    cmd = [str(py_exe), "-m", "twin_arcane_mcp.cli", "hosting", "serve", "--port", str(use_port)]
    kwargs: dict[str, Any] = {
        "cwd": str(repo_root),
        "env": env,
        "stdout": log_f,
        "stderr": log_f,
        "stdin": subprocess.DEVNULL,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = (
            getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
            | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        )
    else:
        kwargs["start_new_session"] = True

    proc = subprocess.Popen(cmd, **kwargs)
    log_f.close()

    deadline = time.monotonic() + 8.0
    while time.monotonic() < deadline:
        ok, hinfo = is_daemon_running(cfg)
        if ok:
            return {"status": "started", "pid": proc.pid, "dashboard_url": cfg.dashboard_url, **hinfo}
        time.sleep(0.15)
    return {
        "status": "starting",
        "pid": proc.pid,
        "dashboard_url": cfg.dashboard_url,
        "log_path": str(log_path),
    }


def stop_daemon_background(cfg: TwinArcaneConfig | None = None) -> dict[str, Any]:
    cfg = cfg or load_config()
    port = _active_daemon_port(cfg)
    try:
        r = httpx.post(f"http://127.0.0.1:{port}/api/v1/daemon/shutdown", json={}, trust_env=False, timeout=2.0)
        if r.status_code < 400:
            time.sleep(0.3)
            return {"status": "stopped"}
    except Exception:
        pass
    return {"status": "not_running"}


def manage_hosting_action(
    action: str = "status",
    *,
    cfg: TwinArcaneConfig | None = None,
    port: int | None = None,
) -> dict[str, Any]:
    cfg = cfg or load_config()
    act = (action or "status").strip().lower().replace("-", "_")

    if act == "status":
        running, health = is_daemon_running(cfg)
        return {
            "running": running,
            "health": health,
            "hosting": cfg.to_safe_dict(),
            "lan_ips": get_lan_ipv4_addresses(),
        }

    if act == "start":
        return start_daemon_background(cfg, port=port)

    if act == "stop":
        return stop_daemon_background(cfg)

    if act == "enable_intranet":
        ensure_daemon_token(cfg, rotate=False)
        save_hosting_settings(cfg, hosting_mode="intranet", daemon_host="0.0.0.0", require_auth=True)
        running, _ = is_daemon_running(cfg)
        if running:
            stop_daemon_background(cfg)
            start_daemon_background(cfg)
        register_with_server_manager(cfg, port=_active_daemon_port(cfg))
        return {"status": "intranet_enabled", "hosting": cfg.to_safe_dict(), "lan_ips": get_lan_ipv4_addresses()}

    if act == "disable_intranet":
        save_hosting_settings(cfg, hosting_mode="local_only", daemon_host="127.0.0.1", require_auth=False)
        running, _ = is_daemon_running(cfg)
        if running:
            stop_daemon_background(cfg)
            start_daemon_background(cfg)
        register_with_server_manager(cfg, port=_active_daemon_port(cfg))
        return {"status": "local_only_enabled", "hosting": cfg.to_safe_dict()}

    if act == "rotate_token":
        ensure_daemon_token(cfg, rotate=True)
        return {"status": "token_rotated", "hosting": cfg.to_safe_dict()}

    return {"error": f"Unknown hosting action '{action}'. Use status|start|stop|enable_intranet|disable_intranet|rotate_token."}


def build_arcane_http_server(
    engine: TwinArcaneEngine,
    *,
    host: str | None = None,
    port: int | None = None,
) -> tuple[Any, int]:
    cfg = engine.cfg
    bind_host = host or ("0.0.0.0" if cfg.hosting_mode == "intranet" else "127.0.0.1")
    bind_port = int(cfg.daemon_port if port is None else port)
    stop_event = threading.Event()

    class ArcaneHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _client_ip(self) -> str:
            xff = (self.headers.get("X-Forwarded-For") or "").strip()
            if xff and _is_loopback_ip(self.client_address[0]):
                return xff.split(",")[0].strip()
            return str(self.client_address[0] if self.client_address else "")

        def _is_loopback(self) -> bool:
            return _is_loopback_ip(self._client_ip())

        def _send_json(self, code: int, payload: Any, extra_headers: dict[str, str] | None = None) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def _send_bytes(self, code: int, body: bytes, content_type: str, cache: str = "no-store") -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache)
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0:
                return {}
            raw = self.rfile.read(min(length, 2_000_000))
            try:
                data = json.loads(raw.decode("utf-8"))
                return data if isinstance(data, dict) else {}
            except Exception:
                return {}

        def _require_auth_if_needed(self) -> bool:
            if self._is_loopback():
                return True
            if cfg.hosting_mode != "intranet":
                self._send_json(403, {"error": "LAN access disabled (local_only mode)."})
                return False
            if not cfg.require_auth:
                return True
            ok = verify_bearer_or_cookie(self.headers, cfg.daemon_token)
            if not ok:
                self._send_json(401, {"error": "Unauthorized — Bearer token or LAN session required."})
                return False
            return True

        def do_GET(self) -> None:  # noqa: N802
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)

            # Public static / health / PWA endpoints
            if path == "/api/v1/health":
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "service": PLUGIN_ID,
                        "display_name": DISPLAY_NAME,
                        "version": __version__,
                        "canonical_url": f"https://{CANONICAL_HOSTNAME}/",
                        "hosting_mode": cfg.hosting_mode,
                        "port": actual_port,
                    },
                )
                return

            if path == "/manifest.webmanifest":
                self._send_bytes(
                    200,
                    json.dumps(build_web_manifest()).encode("utf-8"),
                    "application/manifest+json; charset=utf-8",
                )
                return

            if path == "/sw.js":
                self._send_bytes(200, SERVICE_WORKER_JS.encode("utf-8"), "application/javascript; charset=utf-8")
                return

            if path.startswith("/assets/"):
                fname = Path(path[len("/assets/"):]).name
                asset = ASSETS_DIR / fname
                if asset.is_file():
                    ctype = "image/png" if asset.suffix.lower() == ".png" else "application/octet-stream"
                    self._send_bytes(200, asset.read_bytes(), ctype, cache="public, max-age=300")
                    return
                self._send_json(404, {"error": "Asset not found."})
                return

            if path in ("/", "/index.html"):
                if not self._is_loopback():
                    if cfg.hosting_mode != "intranet":
                        self._send_json(403, {"error": "LAN access disabled (local_only mode)."})
                        return
                    if cfg.require_auth and not verify_bearer_or_cookie(self.headers, cfg.daemon_token):
                        gate = render_lan_signin_gate_html(
                            DISPLAY_NAME,
                            canonical_hostname=CANONICAL_HOSTNAME,
                        )
                        self._send_bytes(200, gate, "text/html; charset=utf-8")
                        return
                html = render_dashboard_html(cfg)
                self._send_bytes(200, html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if not self._require_auth_if_needed():
                return

            if path == "/api/v1/doctor":
                ws = (qs.get("workspace") or [""])[0]
                sdk = (qs.get("sdk") or [""])[0]
                self._send_json(200, engine.doctor(workspace_path=ws, sdk_path=sdk))
                return

            if path == "/api/v1/workspaces":
                self._send_json(200, engine.manage_workspaces("list"))
                return

            if path == "/api/v1/search":
                q = (qs.get("q") or [""])[0]
                kind = (qs.get("kind") or ["all"])[0]
                group = (qs.get("group") or [""])[0]
                limit = int((qs.get("limit") or ["25"])[0] or "25")
                self._send_json(200, engine.search_sdk(q, kind=kind, group=group, limit=limit))
                return

            if path == "/api/v1/symbol":
                name = (qs.get("name") or [""])[0]
                kind = (qs.get("kind") or ["auto"])[0]
                self._send_json(200, engine.get_sdk_symbol(name, kind=kind))
                return

            if path == "/api/v1/recipes":
                self._send_json(200, {"recipes": engine.list_recipes()})
                return

            if path == "/api/v1/readiness":
                ws = (qs.get("workspace") or [""])[0]
                self._send_json(200, engine.ecosystem_readiness(workspace_path=ws))
                return

            if path == "/api/v1/hosting":
                self._send_json(
                    200,
                    {
                        "hosting": cfg.to_safe_dict(),
                        "lan_ips": get_lan_ipv4_addresses(),
                        "port": actual_port,
                    },
                )
                return

            if path == "/api/v1/hosting/share":
                if not self._is_loopback():
                    self._send_json(403, {"error": "Share QR payload is loopback-only."})
                    return
                payload = build_lan_share_payload(
                    service_name=DISPLAY_NAME,
                    local_hostname=CANONICAL_HOSTNAME,
                    port=actual_port,
                    lan_ips=get_lan_ipv4_addresses(),
                    bearer_token=cfg.daemon_token,
                    intranet_enabled=(cfg.hosting_mode == "intranet"),
                )
                self._send_json(200, payload)
                return

            if path == "/api/v1/app/status":
                self._send_json(200, get_app_install_status(cfg.state_dir))
                return

            self._send_json(404, {"error": f"Unknown endpoint: {path}"})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            body = self._read_json_body()

            if path == "/api/v1/hosting/session":
                token = str(body.get("token") or "")
                if cfg.daemon_token and token == cfg.daemon_token:
                    cookie = build_session_set_cookie_header(token)
                    self._send_json(200, {"ok": True}, extra_headers={"Set-Cookie": cookie})
                else:
                    self._send_json(401, {"error": "Invalid pairing token."})
                return

            if path == "/api/v1/hosting/logout":
                self._send_json(200, {"ok": True}, extra_headers={"Set-Cookie": build_clear_session_cookie_header()})
                return

            if not self._require_auth_if_needed():
                return

            if path == "/api/v1/daemon/shutdown":
                if not self._is_loopback():
                    self._send_json(403, {"error": "Shutdown is loopback-only."})
                    return
                self._send_json(200, {"status": "shutting_down"})
                stop_event.set()
                threading.Thread(target=httpd.shutdown, daemon=True).start()
                return

            if path == "/api/v1/index":
                res = engine.index_sdk(
                    sdk_path=str(body.get("sdk_path") or ""),
                    workspace_path=str(body.get("workspace_path") or ""),
                    force=bool(body.get("force", True)),
                )
                self._send_json(200, res)
                return

            if path == "/api/v1/workspaces":
                res = engine.manage_workspaces(
                    action=str(body.get("action") or "list"),
                    path=str(body.get("path") or ""),
                    name=str(body.get("name") or ""),
                    role=str(body.get("role") or "app"),
                )
                self._send_json(200, res)
                return

            if path == "/api/v1/validate":
                ws = str(body.get("workspace_path") or cfg.default_workspace_path or "")
                res = engine.validate_project(ws, sdk_path=str(body.get("sdk_path") or ""))
                self._send_json(200, res)
                return

            if path == "/api/v1/recipe":
                res = engine.generate_recipe(
                    str(body.get("recipe") or ""),
                    app_name=str(body.get("app_name") or "my-app"),
                    options=body.get("options") if isinstance(body.get("options"), dict) else None,
                )
                self._send_json(200, res)
                return

            if path == "/api/v1/cli":
                # Studio endpoint strictly defaults to dry_run=True unless explicitly false
                res = engine.run_cli(
                    command=str(body.get("command") or ""),
                    workspace_path=str(body.get("workspace_path") or ""),
                    sdk_path=str(body.get("sdk_path") or ""),
                    args=body.get("args") if isinstance(body.get("args"), list) else None,
                    dry_run=bool(body.get("dry_run", True)),
                )
                self._send_json(200, res)
                return

            if path == "/api/v1/hosting":
                if not self._is_loopback():
                    self._send_json(403, {"error": "Hosting changes are loopback-only."})
                    return
                act = str(body.get("action") or "status")
                self._send_json(200, manage_hosting_action(act, cfg=cfg))
                return

            if path == "/api/v1/app/install":
                if not self._is_loopback():
                    self._send_json(403, {"error": "Loopback-only."})
                    return
                self._send_json(200, mark_app_install_state(cfg.state_dir, installed=True, dismissed=False))
                return

            if path == "/api/v1/app/dismiss-install":
                self._send_json(200, mark_app_install_state(cfg.state_dir, dismissed=True))
                return

            if path == "/api/v1/app/open":
                if not self._is_loopback():
                    self._send_json(403, {"error": "Loopback-only."})
                    return
                self._send_json(200, open_dashboard_window(cfg, url_path=str(body.get("url_path") or "/")))
                return

            self._send_json(404, {"error": f"Unknown endpoint: {path}"})

    httpd, actual_port, _fell_back = bind_http_server_with_fallback(
        ThreadingHTTPServer,
        bind_host,
        bind_port,
        ArcaneHandler,
    )
    return httpd, actual_port


def serve_daemon_forever(*, port: int | None = None, host: str | None = None) -> int:
    apply_current_process_identity(PLUGIN_ID, DISPLAY_NAME)
    cfg = load_config()
    engine = TwinArcaneEngine(cfg)
    httpd, actual_port = build_arcane_http_server(engine, host=host, port=port)
    cfg.ensure_dirs()
    cfg.daemon_pid_path.write_text(str(os.getpid()), encoding="utf-8")
    cfg.daemon_port_path.write_text(str(actual_port), encoding="utf-8")
    register_with_server_manager(cfg, port=actual_port)
    try:
        httpd.serve_forever(poll_interval=0.4)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        for f in (cfg.daemon_pid_path, cfg.daemon_port_path):
            try:
                f.unlink(missing_ok=True)
            except OSError:
                pass
    return 0
