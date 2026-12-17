"""SQLite FTS5 dynamic indexer & searcher for the Arcane OS SDK.

Dynamically inspects whatever Arcane OS SDK checkout or workspace-installed
`node_modules/arcane-os` package is pointed at — indexing:
  - `package.json` public `exports` (automatically picking up upcoming 1.1+ exports!)
  - `docs/reference/inventory/package-api.json`
  - `docs/reference/inventory/runtime-modules.json`
  - `docs/reference/inventory/runtime-components.json`
  - `docs/reference/inventory/runtime-entities.json`
  - `schemas/*.json`
  - `docs/**/*.md` reference & guide documents

Preserves complete content on symbol retrieval (never truncates symbols or schemas).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any

from .config import TwinArcaneConfig, ensure_private_dir


# Planned / upcoming SDK integrations tracked for forward-compatibility awareness.
# Each entry is dynamically checked against the actual installed SDK package.json exports
# so unpublished contracts are ALWAYS honestly labeled as planned until they land.
UPCOMING_SDK_CAPABILITIES: list[dict[str, Any]] = [
    {
        "id": "roshi-models",
        "phase": "Shipped (1.1.0+)",
        "title": "Roshi Model Manager Cross-Host AI Provider",
        "expected_exports": ["./ai/roshi-models"],
        "planned_file": "browser-runtime/ai/roshi-models.mjs",
        "protocol": "arcane-ai-provider/2",
        "availability": "cross-host (Browser PWA, Arcane Native Desktop, Android LAN)",
        "summary": (
            "Cross-host LLM & decision provider targeting https://roshi.models.local (plus Bearer-authenticated LAN URLs). "
            "Uses POST /api/v1/tasks/ensure for collaborative GPU VRAM leasing (surfacing memory_plan when tight), "
            "POST /api/v1/models/start for explicit models, POST /api/v1/leases ({action:'acquire'|'renew'|'release'}) for lease lifecycle, "
            "and OpenAI-compatible streaming /v1/chat/completions with AbortSignal cancellation."
        ),
    },
    {
        "id": "roshi-speech",
        "phase": "Shipped (1.1.0+)",
        "title": "Roshi Speech Cross-Host TTS Provider",
        "expected_exports": ["./ai/roshi-speech"],
        "planned_file": "browser-runtime/ai/roshi-speech.mjs",
        "protocol": "arcane-ai-provider/2",
        "availability": "cross-host (Browser PWA, Arcane Native Desktop, Android LAN)",
        "summary": (
            "Cross-host TTS provider targeting https://roshi.speech.local (plus Bearer-authenticated LAN URLs). "
            "Probes /api/v1/health, /api/v1/status, /voices, /api/v1/profiles and calls POST /v1/audio/speech returning "
            "audio Blobs compatible with AI.fetchTTS / SpeechPlayback, plus optional /speak host-speaker playback."
        ),
    },
    {
        "id": "antigravity-acp",
        "phase": "Shipped (1.1.0+)",
        "title": "Optional User-Installed agy CLI (agy acp) Native Desktop Provider",
        "expected_exports": ["./antigravity/acp", "./core/antigravity", "./ai/antigravity-cli"],
        "planned_file": "src/antigravity/acp.mjs",
        "protocol": "arcane-ai-provider/2 + arcane/1 Core service",
        "availability": "native-desktop-only (Windows, macOS, Linux — strictly user-installed, never bundled)",
        "summary": (
            "Mirrors arcane-os/codex/app-server for Google's official user-installed agy CLI (Google ToS compliant: never bundled "
            "or auto-downloaded). Spawns `agy acp` with cooperative AbortSignal cancellation and defaults strictly to safe "
            "model/chat-only mode (host shell & filesystem tools disabled unless explicitly opted in)."
        ),
    },
    {
        "id": "roshi-bootstrap",
        "phase": "Shipped (1.1.0+)",
        "title": "Cross-Host Agent-Assisted Roshi MCP Bootstrap & Action Bridge",
        "expected_exports": [
            "./core/roshi-bootstrap",
            "./core/roshi-bootstrap-service",
            "./core/roshi-actions",
            "./core/roshi-actions-service",
        ],
        "planned_file": "browser-runtime/core/roshi-bootstrap.mjs",
        "protocol": "arcane-os/core/client + roshi-setup.html",
        "availability": "cross-host (Native Desktop CLI handoff + Browser PWA copyable prompt)",
        "summary": (
            "Shipped in arcane-os@1.1.0: 4-step user-consented onboarding ladder (`createRoshiBootstrapController` + "
            "`roshi-setup.html`) plus permission-gated dry-run action bridge (`createRoshiActionClient` with single-use "
            "`previewId` confirmation and `ROSHI_POLICY_LOCKED` / `ROSHI_PREVIEW_MISMATCH` enforcement)."
        ),
    },
    {
        "id": "mcp-stdio-shared-host",
        "phase": "Shipped (1.0.3+)",
        "title": "Bidirectional Arcane App-to-MCP STDIO Server + Shared Core Host",
        "expected_exports": ["./mcp/stdio", "./core/host"],
        "planned_file": "src/mcp/stdio-server.mjs",
        "protocol": "MCP 2025-11-25 STDIO",
        "availability": "Node / Packaged Native Apps (ArcaneCore.exe --arcane-app-entry)",
        "summary": (
            "Already shipped in arcane-os@1.0.3: lets packaged Arcane apps expose themselves as zero-Python MCP servers "
            "to Antigravity, agy, Claude, Codex, and Hermes while sharing one live Core host via native.launchContext.sharedHost."
        ),
    },
]


def resolve_sdk_root(sdk_path: str = "", workspace_path: str = "", cfg: TwinArcaneConfig | None = None) -> Path | None:
    """Locate an Arcane OS SDK directory (source checkout or workspace `node_modules/arcane-os`)."""
    candidates: list[Path] = []
    if sdk_path:
        candidates.append(Path(sdk_path).expanduser())
    if workspace_path:
        wp = Path(workspace_path).expanduser()
        candidates.append(wp / "node_modules" / "arcane-os")
        candidates.append(wp)
    if cfg and cfg.default_sdk_path:
        candidates.append(Path(cfg.default_sdk_path).expanduser())
    env_sdk = (os.environ.get("ARCANE_OS_SDK_PATH") or "").strip()
    if env_sdk:
        candidates.append(Path(env_sdk).expanduser())

    # Common developer checkout paths (without hardcoding any OS username)
    home = Path.home()
    for rel in (
        home / "Documents" / "GitHub" / "arcane-os-sdk",
        home / "Projects" / "arcane-os-sdk",
        home / "src" / "arcane-os-sdk",
        home / "code" / "arcane-os-sdk",
        home / "arcane-os-sdk",
    ):
        candidates.append(rel)

    seen: set[str] = set()
    for cand in candidates:
        try:
            resolved = cand.resolve()
        except OSError:
            continue
        key = str(resolved).lower()
        if key in seen:
            continue
        seen.add(key)
        pkg = resolved / "package.json"
        if pkg.is_file():
            try:
                data = json.loads(pkg.read_text(encoding="utf-8"))
                if data.get("name") == "arcane-os":
                    return resolved
            except Exception:
                pass
    return None


def inspect_sdk_exports_and_upcoming(sdk_root: Path | None) -> dict[str, Any]:
    """Read package.json exports and evaluate which upcoming SDK capabilities are present vs planned."""
    if sdk_root is None or not (sdk_root / "package.json").is_file():
        return {
            "sdk_found": False,
            "sdk_path": "",
            "sdk_version": "",
            "export_count": 0,
            "exports": {},
            "upcoming_capabilities": [
                {**cap, "status": "unknown_no_sdk_detected", "detected_exports": []}
                for cap in UPCOMING_SDK_CAPABILITIES
            ],
        }

    pkg = json.loads((sdk_root / "package.json").read_text(encoding="utf-8"))
    exports = pkg.get("exports") or {}
    export_keys = set(exports.keys()) if isinstance(exports, dict) else set()

    upcoming_status: list[dict[str, Any]] = []
    for cap in UPCOMING_SDK_CAPABILITIES:
        expected = list(cap["expected_exports"])
        detected = [e for e in expected if e in export_keys]
        if len(detected) == len(expected):
            status = "available"
        elif detected:
            status = "partially_available"
        else:
            status = "planned_not_in_installed_sdk"
        upcoming_status.append(
            {
                **cap,
                "status": status,
                "detected_exports": detected,
                "missing_exports": [e for e in expected if e not in export_keys],
            }
        )

    return {
        "sdk_found": True,
        "sdk_path": str(sdk_root),
        "sdk_version": str(pkg.get("version") or "unknown"),
        "node_engine": str((pkg.get("engines") or {}).get("node") or ""),
        "license": str(pkg.get("license") or ""),
        "export_count": len(export_keys),
        "exports": exports if isinstance(exports, dict) else {},
        "upcoming_capabilities": upcoming_status,
    }


def _init_db(db_path: Path) -> sqlite3.Connection:
    ensure_private_dir(db_path.parent)
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS entries (
            id TEXT PRIMARY KEY,
            kind TEXT NOT NULL,
            name TEXT NOT NULL,
            title TEXT NOT NULL,
            import_path TEXT NOT NULL DEFAULT '',
            group_name TEXT NOT NULL DEFAULT '',
            availability TEXT NOT NULL DEFAULT '',
            summary TEXT NOT NULL DEFAULT '',
            body TEXT NOT NULL DEFAULT '',
            source_file TEXT NOT NULL DEFAULT '',
            metadata_json TEXT NOT NULL DEFAULT '{}'
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS entries_fts USING fts5(
            id UNINDEXED,
            kind,
            name,
            title,
            import_path,
            group_name,
            summary,
            body,
            tokenize='porter unicode61'
        );
        """
    )
    return con


def _safe_fts_query(query: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9_./:-]+", query or "")
    if not tokens:
        return ""
    escaped = ['"' + t.replace('"', '""') + '"' for t in tokens]
    return " AND ".join(escaped)


class ArcaneSdkIndex:
    """SQLite FTS5 index over an Arcane OS SDK checkout or installed package."""

    def __init__(self, cfg: TwinArcaneConfig) -> None:
        self.cfg = cfg

    def get_index_stats(self) -> dict[str, Any]:
        if not self.cfg.db_path.is_file():
            return {"indexed": False, "db_path": str(self.cfg.db_path), "counts": {}}
        con = _init_db(self.cfg.db_path)
        try:
            meta = {r["key"]: r["value"] for r in con.execute("SELECT key, value FROM meta")}
            counts = {
                r["kind"]: int(r["cnt"])
                for r in con.execute("SELECT kind, COUNT(*) AS cnt FROM entries GROUP BY kind ORDER BY kind")
            }
            total = sum(counts.values())
            return {
                "indexed": total > 0,
                "db_path": str(self.cfg.db_path),
                "total_entries": total,
                "counts": counts,
                "meta": meta,
            }
        finally:
            con.close()

    def build_index(self, sdk_root: Path) -> dict[str, Any]:
        """Rebuild the FTS5 vault from the specified Arcane OS SDK directory."""
        pkg_path = sdk_root / "package.json"
        if not pkg_path.is_file():
            raise FileNotFoundError(f"package.json not found in {sdk_root}")
        pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
        sdk_version = str(pkg.get("version") or "unknown")

        rows: list[tuple[str, str, str, str, str, str, str, str, str, str, str]] = []

        # 1. Package exports
        exports = pkg.get("exports") or {}
        if isinstance(exports, dict):
            for subpath, target in exports.items():
                import_spec = "arcane-os" if subpath == "." else f"arcane-os/{subpath.lstrip('./')}"
                target_str = target if isinstance(target, str) else json.dumps(target)
                rows.append(
                    (
                        f"export:{import_spec}",
                        "export",
                        import_spec,
                        import_spec,
                        import_spec,
                        "Package Exports",
                        "package-export",
                        f"Public package export `{import_spec}` mapped to `{target_str}`.",
                        f"import ... from '{import_spec}';\nTarget: {target_str}",
                        "package.json",
                        json.dumps({"subpath": subpath, "target": target}),
                    )
                )

        # 2. Machine-readable inventories (docs/reference/inventory/*.json)
        inv_dir = sdk_root / "docs" / "reference" / "inventory"

        pkg_api_file = inv_dir / "package-api.json"
        if pkg_api_file.is_file():
            data = json.loads(pkg_api_file.read_text(encoding="utf-8"))
            for m in data.get("members") or []:
                mid = str(m.get("id") or f"api:{m.get('name')}")
                name = str(m.get("name") or mid)
                disp = str(m.get("displayName") or name)
                primary_import = str(m.get("primaryImport") or "")
                group = str(m.get("group") or "")
                avail = str(m.get("availability") or "")
                summary = str(m.get("summary") or "")
                sig = str(m.get("signature") or disp)
                entrypoints = m.get("entrypoints") or []
                body = "\n".join(
                    part
                    for part in (
                        f"Signature: {sig}",
                        f"Kind: {m.get('kind', '')}",
                        f"Primary Import: {primary_import}",
                        f"Entrypoints: {', '.join(str(e) for e in entrypoints)}",
                        f"Availability: {avail}",
                        summary,
                    )
                    if part
                )
                rows.append(
                    (
                        f"api:{mid}",
                        "api",
                        name,
                        disp,
                        primary_import,
                        group,
                        avail,
                        summary,
                        body,
                        str(m.get("source") or "docs/reference/inventory/package-api.json"),
                        json.dumps(m),
                    )
                )

        rt_mods_file = inv_dir / "runtime-modules.json"
        if rt_mods_file.is_file():
            data = json.loads(rt_mods_file.read_text(encoding="utf-8"))
            for art in data.get("artifacts") or []:
                fname = str(art.get("name") or art.get("file") or "")
                rel = str(art.get("file") or "")
                exports_list = art.get("exports") or []
                import_path = f"arcane-os/modules/{fname}" if fname.endswith((".js", ".mjs")) else rel
                summary = str(art.get("purpose") or art.get("summary") or f"Shipped runtime module {fname}")
                body = "\n".join(
                    [
                        f"File: {rel}",
                        f"Kind: {art.get('kind', '')}",
                        f"Import: {import_path}",
                        f"Exports: {', '.join(str(x) for x in exports_list)}",
                        summary,
                    ]
                )
                rows.append(
                    (
                        f"module:{fname}",
                        "module",
                        fname,
                        fname,
                        import_path,
                        "Runtime Modules",
                        str(art.get("availability") or "browser"),
                        summary,
                        body,
                        rel,
                        json.dumps(art),
                    )
                )

        rt_comps_file = inv_dir / "runtime-components.json"
        if rt_comps_file.is_file():
            data = json.loads(rt_comps_file.read_text(encoding="utf-8"))
            for comp in data.get("artifacts") or []:
                cname = str(comp.get("name") or comp.get("file") or "")
                rel = str(comp.get("file") or "")
                purpose = str(comp.get("purpose") or f"Reusable Arcane HTML component {cname}")
                methods = comp.get("methods") or []
                events = comp.get("events") or []
                slots = comp.get("slots") or []
                body = "\n".join(
                    [
                        f"Component: {cname} ({rel})",
                        f"Purpose: {purpose}",
                        f"Methods: {', '.join(str(x) for x in methods)}",
                        f"Events: {', '.join(str(x) for x in events)}",
                        f"Slots: {', '.join(str(x) for x in slots)}",
                    ]
                )
                rows.append(
                    (
                        f"component:{cname}",
                        "component",
                        cname,
                        cname,
                        rel,
                        "Runtime Components",
                        "browser",
                        purpose,
                        body,
                        rel,
                        json.dumps(comp),
                    )
                )

        rt_ent_file = inv_dir / "runtime-entities.json"
        if rt_ent_file.is_file():
            data = json.loads(rt_ent_file.read_text(encoding="utf-8"))
            for ent in data.get("modules") or []:
                rel = str(ent.get("file") or "")
                ename = Path(rel).name if rel else str(ent.get("name") or "")
                exports_list = ent.get("exports") or []
                import_path = f"arcane-os/entities/{ename}" if ename else rel
                avail = str(ent.get("availability") or "cross-host")
                summary = f"Shared Arcane entity `{ename}` ({avail}, exports: {', '.join(str(e) for e in exports_list)})"
                body = f"File: {rel}\nImport: {import_path}\nAvailability: {avail}\nNormalization: {ent.get('normalization', '')}\nExports: {', '.join(str(e) for e in exports_list)}"
                rows.append(
                    (
                        f"entity:{ename}",
                        "entity",
                        ename,
                        ename,
                        import_path,
                        "Runtime Entities",
                        avail,
                        summary,
                        body,
                        rel,
                        json.dumps(ent),
                    )
                )

        # 3. JSON Schemas (schemas/*.json)
        schemas_dir = sdk_root / "schemas"
        if schemas_dir.is_dir():
            for sf in sorted(schemas_dir.glob("*.json")):
                raw = sf.read_text(encoding="utf-8")
                try:
                    parsed = json.loads(raw)
                    title = str(parsed.get("title") or sf.name)
                    desc = str(parsed.get("description") or f"JSON Schema {sf.name}")
                except Exception:
                    title = sf.name
                    desc = f"JSON Schema {sf.name}"
                short_export = f"arcane-os/schemas/{sf.name.replace('.schema.json', '.json')}"
                rows.append(
                    (
                        f"schema:{sf.name}",
                        "schema",
                        sf.name,
                        title,
                        short_export,
                        "JSON Schemas",
                        "schema",
                        desc,
                        raw,
                        f"schemas/{sf.name}",
                        json.dumps({"filename": sf.name, "export": short_export}),
                    )
                )

        # 4. Reference & guide Markdown documents (docs/**/*.md + README.md)
        doc_files: list[Path] = []
        if (sdk_root / "README.md").is_file():
            doc_files.append(sdk_root / "README.md")
        docs_dir = sdk_root / "docs"
        if docs_dir.is_dir():
            doc_files.extend(sorted(docs_dir.rglob("*.md")))

        for df in doc_files:
            try:
                text = df.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            rel = str(df.relative_to(sdk_root)).replace("\\", "/")
            heading_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
            title = heading_match.group(1).strip() if heading_match else df.stem
            # First non-heading paragraph as summary
            summary = ""
            for para in text.split("\n\n"):
                cleaned = para.strip()
                if cleaned and not cleaned.startswith("#") and not cleaned.startswith("[![") and not cleaned.startswith("<"):
                    summary = re.sub(r"\s+", " ", cleaned)[:320]
                    break
            group = "SDK Guides" if rel.startswith("docs/guides") else ("Core Reference" if "docs/reference/core" in rel else "SDK Documentation")
            rows.append(
                (
                    f"doc:{rel}",
                    "doc",
                    df.stem,
                    title,
                    rel,
                    group,
                    "docs",
                    summary or title,
                    text,
                    rel,
                    json.dumps({"rel_path": rel, "bytes": len(text.encode("utf-8"))}),
                )
            )

        # 5. Upcoming SDK capabilities (clearly tagged with live availability status)
        exp_info = inspect_sdk_exports_and_upcoming(sdk_root)
        for cap in exp_info["upcoming_capabilities"]:
            rows.append(
                (
                    f"upcoming:{cap['id']}",
                    "upcoming",
                    cap["id"],
                    f"{cap['title']} [{cap['status']}]",
                    ", ".join(cap["expected_exports"]),
                    f"Upcoming SDK ({cap['phase']})",
                    cap["availability"],
                    cap["summary"],
                    json.dumps(cap, indent=2),
                    cap["planned_file"],
                    json.dumps(cap),
                )
            )

        con = _init_db(self.cfg.db_path)
        try:
            with con:
                con.execute("DELETE FROM entries")
                con.execute("DELETE FROM entries_fts")
                con.executemany(
                    """
                    INSERT OR REPLACE INTO entries
                    (id, kind, name, title, import_path, group_name, availability, summary, body, source_file, metadata_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    rows,
                )
                con.executemany(
                    """
                    INSERT INTO entries_fts
                    (id, kind, name, title, import_path, group_name, summary, body)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [(r[0], r[1], r[2], r[3], r[4], r[5], r[7], r[8]) for r in rows],
                )
                now = dt.datetime.now(dt.timezone.utc).isoformat()
                for k, v in (
                    ("sdk_path", str(sdk_root)),
                    ("sdk_version", sdk_version),
                    ("indexed_at", now),
                    ("total_entries", str(len(rows))),
                ):
                    con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (k, v))
        finally:
            con.close()

        return self.get_index_stats()

    def ensure_indexed(self, sdk_path: str = "", workspace_path: str = "", force: bool = False) -> dict[str, Any]:
        stats = self.get_index_stats()
        sdk_root = resolve_sdk_root(sdk_path=sdk_path, workspace_path=workspace_path, cfg=self.cfg)
        if not force and stats.get("indexed"):
            if sdk_root is None or stats.get("meta", {}).get("sdk_path") == str(sdk_root):
                return stats
        if sdk_root is None:
            return {
                "indexed": False,
                "error": "No Arcane OS SDK checkout or workspace node_modules/arcane-os found. Pass sdk_path or workspace_path.",
                "counts": {},
            }
        return self.build_index(sdk_root)

    def search(
        self,
        query: str,
        *,
        kind: str = "all",
        group: str = "",
        limit: int = 15,
    ) -> dict[str, Any]:
        stats = self.ensure_indexed()
        if not stats.get("indexed"):
            return {"query": query, "results": [], "total": 0, "index": stats}

        limit = max(1, min(int(limit or 15), 100))
        fts_q = _safe_fts_query(query)
        con = _init_db(self.cfg.db_path)
        try:
            where = []
            params: list[Any] = []
            if kind and kind != "all":
                where.append("e.kind = ?")
                params.append(kind)
            if group:
                where.append("LOWER(e.group_name) LIKE ?")
                params.append(f"%{group.lower()}%")

            if fts_q:
                where_sql = (" AND " + " AND ".join(where)) if where else ""
                sql = f"""
                    SELECT e.id, e.kind, e.name, e.title, e.import_path, e.group_name,
                           e.availability, e.summary, e.source_file,
                           snippet(entries_fts, 7, '[', ']', '...', 28) AS snippet,
                           bm25(entries_fts, 1.0, 6.0, 5.0, 4.0, 2.0, 3.0, 1.0) AS rank
                    FROM entries_fts
                    JOIN entries e ON e.id = entries_fts.id
                    WHERE entries_fts MATCH ? {where_sql}
                    ORDER BY rank
                    LIMIT ?
                """
                rows = con.execute(sql, [fts_q, *params, limit]).fetchall()
            else:
                where_sql = ("WHERE " + " AND ".join(where)) if where else ""
                sql = f"""
                    SELECT e.id, e.kind, e.name, e.title, e.import_path, e.group_name,
                           e.availability, e.summary, e.source_file,
                           '' AS snippet, 0.0 AS rank
                    FROM entries e
                    {where_sql}
                    ORDER BY e.kind, e.name
                    LIMIT ?
                """
                rows = con.execute(sql, [*params, limit]).fetchall()

            results = [dict(r) for r in rows]
            return {
                "query": query,
                "kind": kind,
                "group": group,
                "count": len(results),
                "sdk_version": stats.get("meta", {}).get("sdk_version", ""),
                "sdk_path": stats.get("meta", {}).get("sdk_path", ""),
                "results": results,
            }
        finally:
            con.close()

    def get_symbol(self, name_or_id: str, *, kind: str = "auto") -> dict[str, Any]:
        stats = self.ensure_indexed()
        if not stats.get("indexed"):
            return {"found": False, "error": "SDK index not available.", "index": stats}

        needle = (name_or_id or "").strip()
        if not needle:
            return {"found": False, "error": "name_or_id is required."}

        con = _init_db(self.cfg.db_path)
        try:
            kind_clause = ""
            extra: list[Any] = []
            if kind and kind != "auto":
                kind_clause = " AND kind = ?"
                extra.append(kind)

            # Exact id / name / import_path match first
            row = con.execute(
                f"""
                SELECT * FROM entries
                WHERE (LOWER(id) = LOWER(?) OR LOWER(name) = LOWER(?) OR LOWER(import_path) = LOWER(?) OR LOWER(source_file) = LOWER(?))
                {kind_clause}
                LIMIT 1
                """,
                [needle, needle, needle, needle, *extra],
            ).fetchone()

            if row is None:
                row = con.execute(
                    f"""
                    SELECT * FROM entries
                    WHERE (LOWER(id) LIKE LOWER(?) OR LOWER(name) LIKE LOWER(?) OR LOWER(title) LIKE LOWER(?) OR LOWER(import_path) LIKE LOWER(?))
                    {kind_clause}
                    ORDER BY LENGTH(name) ASC
                    LIMIT 1
                    """,
                    [f"%{needle}%", f"%{needle}%", f"%{needle}%", f"%{needle}%", *extra],
                ).fetchone()

            if row is None:
                return {"found": False, "query": needle, "kind": kind}

            item = dict(row)
            try:
                item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
            except Exception:
                item["metadata"] = {}
            return {
                "found": True,
                "sdk_version": stats.get("meta", {}).get("sdk_version", ""),
                "entry": item,
            }
        finally:
            con.close()
