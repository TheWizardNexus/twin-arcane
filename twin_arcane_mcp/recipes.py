"""Canonical plain-JavaScript & JSON recipe forge for Arcane OS SDK applications.

All generated snippets strictly follow Arcane OS SDK conventions:
  - Plain JavaScript (ESM) & web standards — zero TypeScript/TSX
  - `ThemeBootstrap.js` adoption
  - Direct `arcane-os/*` package imports (never legacy `arcane/*` aliases)
  - Honest distinction between shipped `1.0.3` contracts and planned `1.1+` extensions
"""

from __future__ import annotations

import re
from typing import Any


def _slug(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9-]+", "-", (name or "my-app").strip().lower()).strip("-")
    return cleaned or "my-app"


def _title(name: str) -> str:
    raw = (name or "My Arcane App").strip()
    if "-" in raw or "_" in raw:
        return " ".join(part.capitalize() for part in re.split(r"[-_]+", raw) if part)
    return raw


RECIPES: dict[str, dict[str, Any]] = {
    "hello-app": {
        "title": "Standalone Browser App Starter (ThemeBootstrap + Direct SDK Imports)",
        "sdk_status": "shipped (arcane-os@1.0.3+)",
        "category": "Starter",
        "description": "Minimal root-layout Arcane browser app using ThemeBootstrap.js and direct /node_modules/arcane-os/* imports.",
    },
    "twin-cloud-chat": {
        "title": "TWiN Cloud Streaming Chat + PersistentAIChatSession",
        "sdk_status": "shipped (arcane-os@1.0.3+)",
        "category": "AI Runtime",
        "description": "Streaming TWiN Cloud chat with reasoningEffort, PersistentAIChatSession, and OPENAI->TWIN tuple migration.",
    },
    "browser-speech": {
        "title": "Browser Speech (Kokoro TTS + Whisper STT + Ordered SpeechPlayback)",
        "sdk_status": "shipped (arcane-os@1.0.3+)",
        "category": "Speech & Voice",
        "description": "App-owned browser speech configuration with NPU/GPU/WASM auto-selection and FIFO ordered SpeechPlayback.",
    },
    "browser-wasm-ai": {
        "title": "Browser-Local Wllama AI + Resumable DBOPFS Model Cache",
        "sdk_status": "shipped (arcane-os@1.0.3+)",
        "category": "Local AI",
        "description": "App-owned GGUF model catalog (monolithic or split shards) with parallel resumable Range downloads into DBOPFS.",
    },
    "text-only-ai": {
        "title": "Pre-Init Text-Only & Per-Role Speech Opt-Out",
        "sdk_status": "shipped (arcane-os@1.0.3+ / main)",
        "category": "AI Runtime",
        "description": "Symmetric pre-init opt-out so text-only apps never initialize LOCAL_SPEACH or trigger unwanted speech setup.",
    },
    "event-manager": {
        "title": "Central EventManager + Opt-In Time-Travel Instrumentation",
        "sdk_status": "shipped (arcane-os@1.0.3+)",
        "category": "Observability",
        "description": "Use arcane-os/event-manager (arcaneEvents) with explicit opt-in time-travel recording and PII-safe defaults.",
    },
    "mail-gateway": {
        "title": "Arcane Mail Gateway + Per-Domain Routing (`domainProfiles`)",
        "sdk_status": "shipped (arcane-os@1.0.3+)",
        "category": "Services",
        "description": "Configure arcane.config.json.mail and ignored .arcane.env.json.mail with per-domain sender profiles.",
    },
    "pwa-descriptor": {
        "title": "Schema-2 `arcane-app.json` with PWA & Multi-Target Declarations",
        "sdk_status": "shipped (arcane-os@1.0.3+)",
        "category": "Packaging & PWA",
        "description": "Canonical schema-2 app descriptor enabling atomic PWA caching, offline routes, and optional native targets.",
    },
    "app-mcp-stdio": {
        "title": "Bidirectional Arcane App-to-MCP STDIO Server (`arcane-os/mcp/stdio`)",
        "sdk_status": "shipped (arcane-os@1.0.3+)",
        "category": "MCP & Native Core",
        "description": "Expose a packaged Arcane app as a zero-Python MCP server via ArcaneCore.exe --arcane-app-entry + sharedHost.",
    },
    "roshi-ai-providers": {
        "title": "Roshi Model Manager + Roshi Speech Cross-Host AI Providers",
        "sdk_status": "planned (upcoming SDK Phase 1 — verify export availability in installed SDK)",
        "category": "Upcoming SDK 1.1+",
        "description": "Cross-host arcane-ai-provider/2 adapters for https://roshi.models.local & https://roshi.speech.local (localhost + LAN Bearer auth, VRAM memory_plan, clean fallback).",
    },
    "antigravity-acp-provider": {
        "title": "Optional User-Installed `agy acp` Native Desktop LLM Provider",
        "sdk_status": "planned (upcoming SDK Phase 2 — verify export availability in installed SDK)",
        "category": "Upcoming SDK 1.1+",
        "description": "ToS-compliant native desktop wrapper for user-installed `agy` CLI defaulting strictly to safe model/chat-only mode.",
    },
    "roshi-bootstrap-ladder": {
        "title": "4-Step User-Consented Agent-Assisted Roshi MCP Bootstrap",
        "sdk_status": "planned (upcoming SDK Phase 3 — verify export availability in installed SDK)",
        "category": "Upcoming SDK 1.1+",
        "description": "Cross-host onboarding helper adapting automatically between Native Desktop CLI handoff and Browser PWA copyable prompt.",
    },
}


def list_recipes() -> list[dict[str, Any]]:
    return [{"id": k, **v} for k, v in RECIPES.items()]


def generate_recipe(recipe_id: str, *, app_name: str = "my-app", options: dict[str, Any] | None = None) -> dict[str, Any]:
    key = (recipe_id or "").strip().lower()
    if key not in RECIPES:
        return {
            "ok": False,
            "error": f"Unknown recipe '{recipe_id}'. Available: {', '.join(sorted(RECIPES.keys()))}",
            "available_recipes": list_recipes(),
        }

    opts = options or {}
    slug = _slug(app_name)
    title = _title(app_name)
    meta = RECIPES[key]
    files: list[dict[str, str]] = []
    notes: list[str] = []

    if key == "hello-app":
        files = [
            {
                "path": "modules/App.js",
                "language": "javascript",
                "content": f"""import arcaneThemeReady from 'arcane-os/modules/ThemeBootstrap.js';
import {{ getInstalledCoreClient }} from 'arcane-os/core/client';

await arcaneThemeReady;

const coreClient = getInstalledCoreClient();
const hostMode = coreClient ? 'Arcane Native Core' : 'Browser Runtime';

const main = document.createElement('main');
main.style.cssText = 'max-width:720px;margin:3rem auto;padding:1.5rem;font-family:inherit;';
main.innerHTML = `
  <h1>{title}</h1>
  <p>Running in <strong>${{hostMode}}</strong> with shared Arcane theming.</p>
`;
document.body.append(main);
""",
            },
            {
                "path": "package.json (excerpt)",
                "language": "json",
                "content": f"""{{
  "name": "{slug}",
  "version": "1.0.0",
  "type": "module",
  "scripts": {{
    "dev": "arcane dev --app {slug}",
    "import-map": "arcane import-map --app {slug}",
    "package": "arcane package --app {slug}"
  }},
  "dependencies": {{
    "arcane-os": "latest"
  }}
}}
""",
            },
        ]
        notes = [
            "Run `npm install` and commit `package-lock.json`.",
            "Run `npm exec -- arcane import-map` after updating `arcane-os` to refresh direct `/node_modules/arcane-os/...` routes.",
            "Keep `arcane-os` in `dependencies` (not `devDependencies`) for standalone root browser apps.",
        ]

    elif key == "twin-cloud-chat":
        model = str(opts.get("model") or "openai-gpt-oss-120b")
        effort = str(opts.get("reasoningEffort") or "medium")
        files = [
            {
                "path": "modules/chat-setup.js",
                "language": "javascript",
                "content": f"""import arcaneThemeReady from 'arcane-os/modules/ThemeBootstrap.js';
import DBOPFS from 'arcane-os/modules/DBOPFS.js';

await arcaneThemeReady;

// 1. Migrate legacy OPENAI preference tuple slots (slot 0 & slot 3 only) BEFORE importing AI.js
export function migrateSavedPreferenceTuple(tuple) {{
  if (!Array.isArray(tuple)) return tuple;
  const next = [...tuple];
  if (next[0] === 'OPENAI') next[0] = 'TWIN';
  if (next[3] === 'OPENAI') next[3] = 'TWIN';
  return next;
}}

// 2. Dynamic import AFTER preference migration
const {{ default: AI }} = await import('arcane-os/ai');

export async function createTwinCloudSession({{ accessKey, controller }}) {{
  const dbopfs = new DBOPFS();
  await dbopfs.readyPromise;

  const ai = new AI();
  ai.twinKey = accessKey; // Present in UI as "TWiN access key" for "TWiN Cloud"

  const response = await ai.streamRequest({{
    model: '{model}',
    reasoningEffort: '{effort}',
    messages: [{{ role: 'user', content: 'Summarize Arcane OS SDK architecture.' }}],
    signal: controller?.signal,
  }});
  return {{ ai, dbopfs, response }};
}}
""",
            }
        ]
        notes = [
            "Present the service and credential as **TWiN Cloud** and **TWiN access key**.",
            "Never hardcode access keys in source repositories; obtain them from user settings or `.arcane.env.json`.",
        ]

    elif key == "browser-speech":
        files = [
            {
                "path": "modules/speech-demo.js",
                "language": "javascript",
                "content": f"""import arcaneThemeReady from 'arcane-os/modules/ThemeBootstrap.js';
import AI, {{ AI_BROWSER_SPEECH_CONFIGURATION_PROTOCOL }} from 'arcane-os/ai';
import DBOPFS from 'arcane-os/modules/DBOPFS.js';
import SpeechPlayback from 'arcane-os/speech-playback';

await arcaneThemeReady;

export async function initBrowserSpeech(speechSelection) {{
  const dbopfs = new DBOPFS();
  await dbopfs.readyPromise;

  const ai = new AI();
  await ai.configureBrowserSpeech({{
    protocol: AI_BROWSER_SPEECH_CONFIGURATION_PROTOCOL,
    id: '{slug}-speech',
    dbopfs,
    tts: {{
      providerId: '{slug}-kokoro',
      model: speechSelection.model,
      runtime: speechSelection.runtime,
      offline: false,
    }},
  }});

  const audio = document.body.appendChild(document.createElement('audio'));
  audio.controls = true;

  const narration = new SpeechPlayback({{
    audio,
    speech: ai,
    onState(detail) {{
      console.log('Speech state:', detail.state);
    }},
  }});

  return {{ ai, narration, audio }};
}}
""",
            }
        ]
        notes = [
            "Applications explicitly supply `speechSelection` (runtime, model, dtype, voice) — the SDK does not embed a CDN default.",
            "For Kokoro WebGPU, `fp32` is recommended; up to 4 Worker slots synthesize concurrently while playing in exact FIFO order.",
        ]

    elif key == "browser-wasm-ai":
        files = [
            {
                "path": "modules/wasm-model-catalog.js",
                "language": "javascript",
                "content": f"""import {{ createBrowserModelSource }} from 'arcane-os/ai/browser-wasm';

// Application-owned catalog (monolithic or split GGUF shards share the same contract)
export const localModelSource = createBrowserModelSource({{
  id: '{slug}-local-gguf',
  files: [
    {{
      name: 'model-00001-of-00002.gguf',
      url: 'https://models.example.invalid/{slug}/model-00001-of-00002.gguf',
      bytes: 1073741824, // Optional observational metadata for progress & Range planning
    }},
    {{
      name: 'model-00002-of-00002.gguf',
      url: 'https://models.example.invalid/{slug}/model-00002-of-00002.gguf',
      bytes: 536870912,
    }},
  ],
}});
""",
            }
        ]
        notes = [
            "Completed shards and 4 MB HTTP 206 Range parts survive interrupted downloads and resume automatically in DBOPFS.",
            "`bytes` is observational transfer metadata only — never an admission or integrity gate.",
        ]

    elif key == "text-only-ai":
        files = [
            {
                "path": "modules/text-only-ai.js",
                "language": "javascript",
                "content": """import AI from 'arcane-os/ai';

// Opt out of speech before initialization so LOCAL_SPEACH is never registered
export function createTextOnlyAI() {
  const ai = new AI({
    speech: {
      stt: null,
      tts: null,
    },
  });
  return ai;
}
""",
            }
        ]
        notes = [
            "Eliminates unnecessary `LOCAL_SPEACH` initialization noise in console logs for text-only Arcane apps.",
            "Supports symmetric per-role opt-out (`stt: null` and/or `tts: null`).",
        ]

    elif key == "event-manager":
        files = [
            {
                "path": "modules/events-setup.js",
                "language": "javascript",
                "content": f"""import {{ arcaneEvents }} from 'arcane-os/event-manager';

// Subscribe to SDK or app-owned domain events
const unsubscribe = arcaneEvents.on('{slug}:status', (detail) => {{
  console.info('Status event:', detail);
}});

// Publish normalized event
arcaneEvents.emit('{slug}:status', {{ ready: true }});

// Recording / time-travel is OFF by default — enable only on explicit developer opt-in
export function enableDiagnosticsRecording() {{
  return arcaneEvents.startRecording({{ timeTravel: true }});
}}

export {{ unsubscribe }};
""",
            }
        ]
        notes = [
            "Password fields, clipboard data, URL attributes, and common credential keys are redacted/excluded by default.",
        ]

    elif key == "mail-gateway":
        files = [
            {
                "path": "arcane.config.json (mail excerpt)",
                "language": "json",
                "content": f"""{{
  "mail": {{
    "host": "127.0.0.1",
    "port": 4433,
    "allowedOrigins": ["https://{slug}.example.com"],
    "domainProfiles": {{
      "{slug}.example.com": {{
        "from": "no-reply@{slug}.example.com",
        "provider": "resend"
      }}
    }}
  }}
}}
""",
            },
            {
                "path": ".arcane.env.json (gitignored — secrets only)",
                "language": "json",
                "content": """{
  "mail": {
    "resend": {
      "apiKey": "<SET_LOCALLY_NEVER_COMMIT>"
    }
  }
}
""",
            },
        ]
        notes = [
            "Keep `.arcane.env.json` strictly gitignored.",
            "Connections whose source IP matches the server IP skip subscription verification automatically for local dev; other LAN machines still require verification when configured.",
        ]

    elif key == "pwa-descriptor":
        files = [
            {
                "path": "arcane-app.json",
                "language": "json",
                "content": f"""{{
  "schemaVersion": 2,
  "id": "{slug}",
  "displayName": "{title}",
  "version": "1.0.0",
  "entry": "index.html",
  "icon": "assets/icon-512.png",
  "targets": ["browser", "portable", "windows-x64"],
  "pwa": {{
    "enabled": true,
    "shortName": "{title[:12]}",
    "themeColor": "#040915",
    "backgroundColor": "#020610",
    "display": "standalone",
    "offlineFallback": "index.html"
  }}
}}
""",
            }
        ]
        notes = [
            "Run `npm exec -- arcane import-map` to regenerate managed import maps and root PWA files.",
            "Include a 512x512 raster PNG icon whenever declaring native targets alongside `browser`.",
        ]

    elif key == "app-mcp-stdio":
        files = [
            {
                "path": f"native/{slug}-mcp.mjs",
                "language": "javascript",
                "content": f"""import {{ createMcpStdioServer }} from 'arcane-os/mcp/stdio';
import {{ readCoreLaunchContext }} from 'arcane-os/core/host';

const launchContext = await readCoreLaunchContext().catch(() => null);

const server = createMcpStdioServer({{
  serverInfo: {{ name: '{slug}-mcp', version: '1.0.0' }},
  instructions: 'MCP STDIO interface for {title} sharing its live Arcane Core host.',
  tools: [
    {{
      name: '{slug}.status',
      description: 'Return live {title} status and shared Core host context.',
      inputSchema: {{ type: 'object', properties: {{}} }},
      annotations: {{ readOnlyHint: true }},
      handler(_args, {{ signal }}) {{
        signal.throwIfAborted();
        const payload = {{
          app: '{slug}',
          sharedHostConnected: Boolean(launchContext),
        }};
        return {{
          content: [{{ type: 'text', text: JSON.stringify(payload, null, 2) }}],
          structuredContent: payload,
        }};
      }},
    }},
  ],
}});

server.start();
try {{
  await server.closed;
}} catch {{
  process.exitCode = 1;
}}
""",
            },
            {
                "path": "arcane-app.json (package.nativeResources excerpt)",
                "language": "json",
                "content": """{
  "package": {
    "nativeResources": {
      "include": ["native", "modules", "package.json"]
    }
  },
  "native": {
    "launchContext": {
      "sharedHost": {}
    }
  }
}
""",
            },
        ]
        notes = [
            "Do NOT wrap startup inside `if (import.meta.main)` — `--arcane-app-entry` loads this file via dynamic `import()`.",
            "Reserve `stdout` exclusively for MCP JSON-RPC frames; send all logs/diagnostics to `stderr`.",
            f"Launch packaged Windows artifact as: `<artifact>/runtime/ArcaneCore.exe --arcane-app-entry native/{slug}-mcp.mjs`.",
        ]

    elif key == "roshi-ai-providers":
        files = [
            {
                "path": "modules/roshi-ai-setup.js (Upcoming SDK Phase 1 Contract)",
                "language": "javascript",
                "content": f"""// NOTE: Targets upcoming Arcane OS SDK Phase 1 exports:
//   - arcane-os/ai/roshi-models  (browser-runtime/ai/roshi-models.mjs)
//   - arcane-os/ai/roshi-speech  (browser-runtime/ai/roshi-speech.mjs)
// Verify availability via `twin-arcane` `arcane_doctor` before deploying.

import {{ createRoshiModelManagerProvider }} from 'arcane-os/ai/roshi-models';
import {{ createRoshiSpeechProvider }} from 'arcane-os/ai/roshi-speech';

export function createRoshiProviders({{
  modelsBaseUrl = 'https://roshi.models.local',
  speechBaseUrl = 'https://roshi.speech.local',
  lanBearerToken = '',
  onMemoryPlan = null,
}} = {{}}) {{
  const llmProvider = createRoshiModelManagerProvider({{
    baseUrl: modelsBaseUrl,
    token: lanBearerToken || undefined,
    owner: '{slug}',
    purpose: '{title} local inference',
    // Live Roshi Model Manager API alignment:
    //   - POST /api/v1/tasks/ensure ({{task, owner, purpose, ...}})
    //   - POST /api/v1/models/start for explicit model selection
    //   - POST /api/v1/leases ({{action: 'acquire'|'renew'|'release', lease_id}})
    onMemoryPlan(plan) {{
      if (typeof onMemoryPlan === 'function') onMemoryPlan(plan);
    }},
  }});

  const ttsProvider = createRoshiSpeechProvider({{
    baseUrl: speechBaseUrl,
    token: lanBearerToken || undefined,
    // Calls POST /v1/audio/speech returning audio Blob for AI.fetchTTS / SpeechPlayback
    mode: 'audio-blob',
  }});

  return {{ llmProvider, ttsProvider }};
}}
""",
            }
        ]
        notes = [
            "UNPUBLISHED PREVIEW: `arcane-os/ai/roshi-models` and `arcane-os/ai/roshi-speech` are Phase 1 of the in-progress SDK upgrade.",
            "Always release leases on `unload()` / window close via `POST /api/v1/leases` (`{action: 'release'}`).",
            "Browser PWAs calling across origins require CORS `OPTIONS` support + trusted Roshi Root CA (or an opt-in Arcane Core proxy).",
            "Never log or persist raw LAN Bearer tokens in diagnostics or exported snapshots.",
        ]

    elif key == "antigravity-acp-provider":
        files = [
            {
                "path": "modules/antigravity-cli-setup.js (Upcoming SDK Phase 2 Contract)",
                "language": "javascript",
                "content": f"""// NOTE: Targets upcoming Arcane OS SDK Phase 2 exports (Native Desktop ONLY):
//   - arcane-os/antigravity/acp   (Node Core)
//   - arcane-os/core/antigravity  (Core service)
//   - arcane-os/ai/antigravity-cli (Renderer arcane-ai-provider/2 adapter)
// STRICTLY USER-INSTALLED: Never bundle or auto-download `agy` (Google ToS compliance).

import {{ getInstalledCoreClient }} from 'arcane-os/core/client';
import {{ createAntigravityCliProvider }} from 'arcane-os/ai/antigravity-cli';

export async function createOptionalAgyProvider() {{
  const core = getInstalledCoreClient();
  if (!core) {{
    return null; // Plain Browser PWA / Android — native desktop only
  }}

  return createAntigravityCliProvider({{
    core,
    appId: '{slug}',
    // Safety lockout: default strictly to model/chat-only mode (shell & filesystem tools disabled)
    allowHostTools: false,
  }});
}}
""",
            }
        ]
        notes = [
            "UNPUBLISHED PREVIEW: Phase 2 of the in-progress SDK upgrade.",
            "Strictly Native Desktop only (Windows/macOS/Linux) — never available in Browser PWA or Android.",
            "Uses the user's own already-installed `agy` CLI & quota; never bundles or redistributes `agy`.",
        ]

    elif key == "roshi-bootstrap-ladder":
        files = [
            {
                "path": "modules/roshi-bootstrap-ui.js (Upcoming SDK Phase 3 Contract)",
                "language": "javascript",
                "content": f"""// NOTE: Targets upcoming Arcane OS SDK Phase 3 export:
//   - arcane-os/core/roshi-bootstrap (cross-host, uses getInstalledCoreClient())
// 4-step user-consented onboarding ladder — NEVER silently invokes an AI CLI.

import {{ inspectRoshiBootstrapState }} from 'arcane-os/core/roshi-bootstrap';

export async function renderBootstrapGuidance(container) {{
  const state = await inspectRoshiBootstrapState({{
    appId: '{slug}',
    modelsUrl: 'https://roshi.models.local',
    speechUrl: 'https://roshi.speech.local',
    envUrl: 'https://roshi.env.local',
  }});

  // Step 1: Already running -> offer direct connection
  // Step 2: Native Desktop with detected AI CLI (agy/claude/codex/hermes/openclaw) -> explicit user-clicked handoff installing roshi-environment-mcp first
  // Step 3: No AI CLI -> guide to free Google Antigravity (https://antigravity.google) or direct CLI snippet
  // Step 4: Browser PWA -> copyable setup prompt + live "Test Connection" probe
  container.textContent = JSON.stringify(state, null, 2);
  return state;
}}
""",
            }
        ]
        notes = [
            "UNPUBLISHED PREVIEW: Phase 3 of the in-progress SDK upgrade.",
            "Always install `roshi-environment-mcp` first so it deterministically sets up Server Manager, Model Manager, Speech, certs, and venvs.",
            "Use `twin-arcane`'s `inspect_ecosystem_readiness` tool today to test the exact same 4-step ladder live!",
        ]

    return {
        "ok": True,
        "recipe": key,
        "title": meta["title"],
        "category": meta["category"],
        "sdk_status": meta["sdk_status"],
        "description": meta["description"],
        "app_name": slug,
        "files": files,
        "notes": notes,
    }
