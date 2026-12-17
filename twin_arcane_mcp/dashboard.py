"""Cosmic Arcane Studio web dashboard for TWiN Arcane OS SDK MCP (`https://twin.arcane.local/`).

Implements:
  - Arcane OS cosmic celestial theme (`#020610` space, `#081126` starlight glass panels,
    `#95b8ff` periwinkle blue, `#b794ff` arcane violet, `#f2c782` celestial gold, `#6ddeff` cyan)
  - Multi-column studio layout with draggable resizable splitters + `localStorage` persistence
  - Independent collapsible/minimizable left & right rails
  - Theater Mode (`T`) and Browser Fullscreen Immersive Mode (`F`) with `Esc` exit
  - Animated Zen Mokugyo & Mallet loader during indexing/validation operations
  - Origin-guarded PWA Install App popup modal (`https://twin.arcane.local/` ONLY)
  - Local-Only vs. Intranet (LAN) toggle + offline SVG QR pairing modal
"""

from __future__ import annotations

from . import CANONICAL_HOSTNAME, CANONICAL_URL, DISPLAY_NAME, GITHUB_URL, __version__
from .config import TwinArcaneConfig


def render_dashboard_html(cfg: TwinArcaneConfig) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="theme-color" content="#020610" />
  <title>{DISPLAY_NAME} — Cosmic Studio</title>
  <link rel="icon" type="image/png" href="/assets/logo.png" />
  <link rel="manifest" href="/manifest.webmanifest" />
  <style>
    :root {{
      color-scheme: dark;
      --space: #020610;
      --space-soft: #060d1e;
      --panel: rgba(8, 17, 38, 0.84);
      --panel-strong: rgba(10, 20, 44, 0.96);
      --line: rgba(155, 181, 255, 0.2);
      --line-strong: rgba(174, 196, 255, 0.42);
      --text: #eff4ff;
      --muted: #adbcdc;
      --blue: #95b8ff;
      --violet: #b794ff;
      --gold: #f2c782;
      --cyan: #6ddeff;
      --success: #6becbe;
      --danger: #ffb793;
      --left-w: 270px;
      --right-w: 320px;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      height: 100%;
      overflow: hidden;
      background:
        radial-gradient(circle at 18% 10%, rgba(58, 77, 157, 0.18), transparent 34rem),
        radial-gradient(circle at 86% 20%, rgba(121, 73, 191, 0.16), transparent 36rem),
        linear-gradient(180deg, #030712, var(--space) 65%, #030812);
      color: var(--text);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
    code, pre {{
      font-family: "Cascadia Code", "SFMono-Regular", Consolas, monospace;
    }}
    .app-shell {{
      display: grid;
      grid-template-rows: 58px 1fr;
      height: 100vh;
    }}
    .topbar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 0 16px;
      background: rgba(3, 8, 20, 0.9);
      border-bottom: 1px solid var(--line);
      backdrop-filter: blur(18px);
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 10px;
      text-decoration: none;
      color: var(--text);
    }}
    .brand img {{
      width: 34px;
      height: 34px;
      object-fit: contain;
      filter: drop-shadow(0 0 10px rgba(149, 184, 255, 0.45));
    }}
    .brand-title {{
      font-family: Georgia, "Times New Roman", serif;
      font-size: 1.05rem;
      letter-spacing: 0.03em;
    }}
    .brand-sub {{
      display: block;
      font-size: 0.65rem;
      letter-spacing: 0.22em;
      text-transform: uppercase;
      color: var(--gold);
    }}
    .toolbar {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 5px 10px;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 600;
      border: 1px solid var(--line);
      background: rgba(15, 28, 60, 0.72);
      color: var(--text);
      cursor: pointer;
    }}
    .pill:hover {{ border-color: var(--gold); color: var(--gold); }}
    .pill.badge-local {{ border-color: rgba(107, 236, 190, 0.45); color: var(--success); }}
    .pill.badge-lan {{ border-color: rgba(242, 199, 130, 0.65); color: var(--gold); }}
    .pill.active {{ background: rgba(183, 148, 255, 0.2); border-color: var(--violet); color: #fff; }}

    .studio-grid {{
      display: flex;
      height: calc(100vh - 58px);
      overflow: hidden;
      position: relative;
    }}
    .rail {{
      display: flex;
      flex-direction: column;
      background: var(--panel);
      border-right: 1px solid var(--line);
      overflow-y: auto;
      padding: 14px;
      flex-shrink: 0;
      transition: width 160ms ease, padding 160ms ease, opacity 160ms ease;
    }}
    .rail.left {{ width: var(--left-w); }}
    .rail.right {{
      width: var(--right-w);
      border-right: none;
      border-left: 1px solid var(--line);
    }}
    .rail.collapsed {{
      width: 0 !important;
      padding: 0 !important;
      overflow: hidden;
      border: none;
      opacity: 0;
    }}
    .splitter {{
      width: 6px;
      cursor: col-resize;
      background: transparent;
      flex-shrink: 0;
      transition: background 140ms ease;
    }}
    .splitter:hover, .splitter.dragging {{
      background: rgba(242, 199, 130, 0.35);
    }}
    .splitter.hidden {{ display: none; }}

    .center-pane {{
      flex: 1;
      min-width: 0;
      overflow-y: auto;
      padding: 18px 22px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }}
    .nav-btn {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      width: 100%;
      text-align: left;
      padding: 9px 11px;
      margin-bottom: 6px;
      border-radius: 11px;
      border: 1px solid transparent;
      background: transparent;
      color: var(--muted);
      cursor: pointer;
      font-size: 0.88rem;
      font-weight: 600;
    }}
    .nav-btn:hover {{ background: rgba(149, 184, 255, 0.08); color: var(--text); }}
    .nav-btn.active {{
      background: linear-gradient(135deg, rgba(149, 184, 255, 0.16), rgba(183, 148, 255, 0.16));
      border-color: rgba(183, 148, 255, 0.45);
      color: var(--text);
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 16px;
    }}
    .card h2, .card h3 {{
      margin: 0 0 8px;
      font-family: Georgia, "Times New Roman", serif;
      font-weight: 500;
    }}
    .muted {{ color: var(--muted); font-size: 0.86rem; }}
    .row {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; }}
    input, select, textarea {{
      background: rgba(4, 10, 24, 0.92);
      border: 1px solid var(--line);
      color: var(--text);
      border-radius: 10px;
      padding: 8px 11px;
      font-size: 0.88rem;
    }}
    input:focus, select:focus {{ outline: 2px solid var(--gold); border-color: var(--gold); }}
    .btn {{
      padding: 8px 14px;
      border-radius: 10px;
      border: 1px solid var(--line-strong);
      background: rgba(18, 34, 72, 0.85);
      color: var(--text);
      font-weight: 600;
      cursor: pointer;
      font-size: 0.85rem;
    }}
    .btn:hover {{ border-color: var(--gold); color: var(--gold); }}
    .btn-primary {{
      background: linear-gradient(135deg, rgba(149, 184, 255, 0.25), rgba(183, 148, 255, 0.3));
      border-color: var(--blue);
    }}
    pre {{
      background: rgba(2, 6, 16, 0.9);
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 12px;
      overflow-x: auto;
      font-size: 0.8rem;
      line-height: 1.5;
      color: #d8e4ff;
      white-space: pre-wrap;
    }}
    .tag {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.72rem;
      font-weight: 700;
      border: 1px solid var(--line);
      color: var(--cyan);
    }}
    .tag.ok {{ color: var(--success); border-color: rgba(107, 236, 190, 0.45); }}
    .tag.warn {{ color: var(--gold); border-color: rgba(242, 199, 130, 0.5); }}
    .tag.err {{ color: var(--danger); border-color: rgba(255, 183, 147, 0.5); }}
    .result-item {{
      padding: 10px 12px;
      border-radius: 12px;
      border: 1px solid var(--line);
      background: rgba(6, 13, 30, 0.72);
      cursor: pointer;
      margin-bottom: 8px;
    }}
    .result-item:hover {{ border-color: var(--gold); }}

    /* Zen Mokugyo & Mallet Loader */
    .mokugyo-loader {{
      display: none;
      align-items: center;
      gap: 14px;
      padding: 12px 16px;
      border-radius: 14px;
      border: 1px solid rgba(242, 199, 130, 0.42);
      background: rgba(6, 13, 30, 0.92);
    }}
    .mokugyo-loader.visible {{ display: flex; }}
    .mokugyo-stage {{ position: relative; width: 54px; height: 46px; flex-shrink: 0; }}
    .mokugyo-stage img.m-drum {{
      position: absolute; bottom: 0; left: 4px; width: 42px; height: auto;
      animation: drumPulse 1.1s ease-in-out infinite;
    }}
    .mokugyo-stage img.m-mallet {{
      position: absolute; top: 0; right: 0; width: 32px; height: auto;
      transform-origin: 85% 80%;
      animation: malletTap 1.1s ease-in-out infinite;
    }}
    @keyframes malletTap {{
      0%, 100% {{ transform: rotate(18deg); }}
      45% {{ transform: rotate(-16deg); }}
    }}
    @keyframes drumPulse {{
      0%, 100% {{ filter: drop-shadow(0 0 4px rgba(242, 199, 130, 0.35)); }}
      45% {{ filter: drop-shadow(0 0 12px rgba(109, 222, 255, 0.8)); }}
    }}

    /* Modals */
    .modal-backdrop {{
      display: none;
      position: fixed;
      inset: 0;
      z-index: 200;
      background: rgba(2, 6, 16, 0.78);
      backdrop-filter: blur(8px);
      align-items: center;
      justify-content: center;
      padding: 20px;
    }}
    .modal-backdrop.open {{ display: flex; }}
    .modal-box {{
      width: min(520px, 100%);
      background: var(--panel-strong);
      border: 1px solid var(--line-strong);
      border-radius: 18px;
      padding: 20px;
    }}
    .exit-immersive {{
      display: none;
      position: fixed;
      top: 12px;
      right: 16px;
      z-index: 300;
    }}
    body.fullscreen-active .exit-immersive {{ display: inline-flex; }}
    .view {{ display: none; }}
    .view.active {{ display: flex; flex-direction: column; gap: 14px; }}
  </style>
</head>
<body>
  <button id="btnExitFs" class="pill exit-immersive" type="button">Exit Fullscreen (Esc)</button>

  <div class="app-shell">
    <header class="topbar">
      <a class="brand" href="/">
        <img src="/assets/logo.png" alt="TWiN Arcane Logo" />
        <div>
          <span class="brand-title">TWiN Arcane</span>
          <span class="brand-sub">Arcane OS SDK MCP · v{__version__}</span>
        </div>
      </a>
      <div class="toolbar">
        <button id="toggleLeft" class="pill" type="button" title="Toggle Navigation Rail">Nav Rail</button>
        <button id="toggleRight" class="pill" type="button" title="Toggle Inspector Rail">Inspector</button>
        <button id="btnTheater" class="pill" type="button" title="Theater Mode (T)">Theater (T)</button>
        <button id="btnFullscreen" class="pill" type="button" title="Immersive Fullscreen (F)">Fullscreen (F)</button>
        <button id="btnHostingBadge" class="pill badge-local" type="button">LOCAL ONLY</button>
        <button id="btnInstallApp" class="pill" type="button" style="display:none;">Install App</button>
        <a class="pill" href="{GITHUB_URL}" target="_blank" rel="noopener">GitHub ↗</a>
      </div>
    </header>

    <div class="studio-grid">
      <aside id="leftRail" class="rail left">
        <div class="muted" style="text-transform:uppercase;letter-spacing:.16em;font-size:.7rem;margin-bottom:8px;">Studio Views</div>
        <button class="nav-btn active" data-view="search">SDK Reference Search <span class="tag" id="badgeTotal">FTS5</span></button>
        <button class="nav-btn" data-view="validate">Workspace Validator</button>
        <button class="nav-btn" data-view="recipes">Recipe Forge <span class="tag">12</span></button>
        <button class="nav-btn" data-view="readiness">Ecosystem &amp; 1.1+ Readiness</button>
        <button class="nav-btn" data-view="hosting">Hosting &amp; LAN Share</button>

        <hr style="border:none;border-top:1px solid var(--line);margin:14px 0;" />
        <div class="muted" style="text-transform:uppercase;letter-spacing:.16em;font-size:.7rem;margin-bottom:8px;">SDK Status</div>
        <div id="leftSdkMeta" class="muted" style="font-size:.8rem;line-height:1.5;">Loading SDK status...</div>
        <button id="btnReindex" class="btn" style="margin-top:10px;width:100%;" type="button">Re-index Installed SDK</button>
      </aside>

      <div id="splitLeft" class="splitter" title="Drag to resize · Double-click to reset"></div>

      <main class="center-pane">
        <div id="loaderBar" class="mokugyo-loader">
          <div class="mokugyo-stage">
            <img class="m-drum" src="/assets/mokugyo.png" alt="" />
            <img class="m-mallet" src="/assets/mokugyo-mallet.png" alt="" />
          </div>
          <div>
            <strong id="loaderTitle">Indexing Arcane OS SDK...</strong>
            <div class="muted" id="loaderSub">Scanning exports, inventories, schemas, and docs into local SQLite FTS5.</div>
          </div>
        </div>

        <!-- VIEW: SDK SEARCH -->
        <section id="view-search" class="view active">
          <div class="card">
            <h2>Arcane OS SDK FTS5 Reference Explorer</h2>
            <p class="muted">Search live exports, 334+ API members, 95+ runtime modules, 41+ HTML components, 14+ entities, JSON schemas, docs, and upcoming 1.1+ capabilities.</p>
            <div class="row">
              <input id="searchInput" type="search" placeholder="Search e.g. ThemeBootstrap, DBOPFS, roshi-models, mcp/stdio, SpeechPlayback..." style="flex:1;min-width:220px;" />
              <select id="searchKind">
                <option value="all">All kinds</option>
                <option value="api">API Members</option>
                <option value="module">Runtime Modules</option>
                <option value="component">HTML Components</option>
                <option value="entity">Entities</option>
                <option value="export">Package Exports</option>
                <option value="schema">JSON Schemas</option>
                <option value="doc">Docs</option>
                <option value="upcoming">Upcoming 1.1+</option>
              </select>
              <button id="btnSearch" class="btn btn-primary" type="button">Search</button>
            </div>
          </div>
          <div id="searchResults"></div>
        </section>

        <!-- VIEW: VALIDATOR -->
        <section id="view-validate" class="view">
          <div class="card">
            <h2>Arcane Workspace &amp; Schema-2 Auditor</h2>
            <p class="muted">Zero-mutation audit for <code>arcane-app.json</code>, direct <code>/node_modules/arcane-os/*</code> routes, retired <code>legacyAppPaths</code>, plain-JS &amp; <code>ThemeBootstrap.js</code> compliance, and <code>arcane-os/mcp/stdio</code> resources.</p>
            <div class="row">
              <input id="valPath" type="text" placeholder="Path to Arcane OS app repo or arcane-os-sdk checkout..." style="flex:1;min-width:240px;" />
              <button id="btnValidate" class="btn btn-primary" type="button">Validate Workspace</button>
            </div>
          </div>
          <div id="valOutput" class="card" style="display:none;"></div>
        </section>

        <!-- VIEW: RECIPES -->
        <section id="view-recipes" class="view">
          <div class="card">
            <h2>Canonical Plain-JS Recipe Forge</h2>
            <p class="muted">Generate contract-accurate Arcane OS SDK snippets (including clearly labeled previews for upcoming Phase 1–3 Roshi AI, <code>agy acp</code>, and Bootstrap integrations).</p>
            <div class="row">
              <input id="recipeAppName" type="text" value="my-arcane-app" placeholder="App slug" />
              <select id="recipeSelect" style="flex:1;min-width:220px;"></select>
              <button id="btnGenRecipe" class="btn btn-primary" type="button">Generate</button>
            </div>
          </div>
          <div id="recipeOutput" class="card" style="display:none;"></div>
        </section>

        <!-- VIEW: ECOSYSTEM READINESS -->
        <section id="view-readiness" class="view">
          <div class="card">
            <div class="row" style="justify-content:space-between;">
              <div>
                <h2>Roshi AI Plane, <code>agy acp</code> &amp; 4-Step Bootstrap Readiness</h2>
                <p class="muted">Live probe of local Roshi daemons, Browser PWA CORS readiness, read-only user AI CLI presence, and installed vs. planned SDK 1.1+ exports.</p>
              </div>
              <button id="btnRefreshReadiness" class="btn btn-primary" type="button">Re-Probe</button>
            </div>
          </div>
          <div id="readinessBody" class="grid-2"></div>
        </section>

        <!-- VIEW: HOSTING -->
        <section id="view-hosting" class="view">
          <div class="card">
            <h2>Hosting &amp; Opt-In Intranet (LAN) Sharing</h2>
            <p class="muted">Canonical HTTPS URL: <a href="{CANONICAL_URL}/" style="color:var(--gold);">{CANONICAL_URL}/</a> (on-demand via Roshi Server Manager, <code>auto_start=False</code>).</p>
            <div class="row" style="margin-top:10px;">
              <button id="btnToggleIntranet" class="btn btn-primary" type="button">Enable Intranet (LAN)</button>
              <button id="btnRotateToken" class="btn" type="button">Rotate Bearer Token</button>
              <button id="btnShowQr" class="btn" type="button">Show Offline LAN QR</button>
            </div>
            <pre id="hostingStatusPre" style="margin-top:12px;">Loading hosting config...</pre>
          </div>
          <div id="qrPanel" class="card" style="display:none;"></div>
        </section>
      </main>

      <div id="splitRight" class="splitter" title="Drag to resize · Double-click to reset"></div>

      <aside id="rightRail" class="rail right">
        <div class="muted" style="text-transform:uppercase;letter-spacing:.16em;font-size:.7rem;margin-bottom:8px;">Symbol &amp; Detail Inspector</div>
        <div id="inspectorBody" class="muted">Select any search result or symbol to view its complete, un-truncated contract here.</div>
      </aside>
    </div>
  </div>

  <!-- Origin-guarded Install Desktop App Modal -->
  <div id="installModal" class="modal-backdrop">
    <div class="modal-box">
      <h3 style="margin-top:0;font-family:Georgia,serif;color:var(--gold);">Install TWiN Arcane Studio as a Local Desktop App</h3>
      <p class="muted">Launch <code>https://{CANONICAL_HOSTNAME}/</code> in a dedicated chromeless window with instant access to SDK search, validation, and Roshi readiness.</p>
      <div class="row" style="justify-content:flex-end;margin-top:16px;">
        <button id="btnDismissInstall" class="btn" type="button">Not now</button>
        <button id="btnConfirmInstall" class="btn btn-primary" type="button">Install App</button>
      </div>
    </div>
  </div>

  <script>
    const CANONICAL_HOST = "{CANONICAL_HOSTNAME}";
    const leftRail = document.getElementById('leftRail');
    const rightRail = document.getElementById('rightRail');
    const splitLeft = document.getElementById('splitLeft');
    const splitRight = document.getElementById('splitRight');
    const loaderBar = document.getElementById('loaderBar');
    let savedRailState = {{ left: false, right: false }};
    let theaterOn = false;
    let deferredPrompt = null;

    function setLoading(on, title, sub) {{
      loaderBar.classList.toggle('visible', !!on);
      if (title) document.getElementById('loaderTitle').textContent = title;
      if (sub) document.getElementById('loaderSub').textContent = sub;
    }}

    // Persisted panel widths & collapsed state
    function applySavedLayout() {{
      const lw = localStorage.getItem('twinArcane.leftW');
      const rw = localStorage.getItem('twinArcane.rightW');
      if (lw) document.documentElement.style.setProperty('--left-w', lw + 'px');
      if (rw) document.documentElement.style.setProperty('--right-w', rw + 'px');
      if (localStorage.getItem('twinArcane.leftCollapsed') === '1') toggleRail('left', true);
      if (localStorage.getItem('twinArcane.rightCollapsed') === '1') toggleRail('right', true);
    }}

    function toggleRail(side, forceCollapse) {{
      const rail = side === 'left' ? leftRail : rightRail;
      const split = side === 'left' ? splitLeft : splitRight;
      const collapsed = forceCollapse !== undefined ? forceCollapse : !rail.classList.contains('collapsed');
      rail.classList.toggle('collapsed', collapsed);
      split.classList.toggle('hidden', collapsed);
      localStorage.setItem(side === 'left' ? 'twinArcane.leftCollapsed' : 'twinArcane.rightCollapsed', collapsed ? '1' : '0');
    }}

    function wireSplitter(splitter, side, defaultW) {{
      let dragging = false;
      splitter.addEventListener('mousedown', () => {{ dragging = true; splitter.classList.add('dragging'); }});
      splitter.addEventListener('dblclick', () => {{
        document.documentElement.style.setProperty(side === 'left' ? '--left-w' : '--right-w', defaultW + 'px');
        localStorage.setItem(side === 'left' ? 'twinArcane.leftW' : 'twinArcane.rightW', String(defaultW));
      }});
      window.addEventListener('mousemove', (e) => {{
        if (!dragging) return;
        const w = side === 'left'
          ? Math.max(190, Math.min(440, e.clientX))
          : Math.max(220, Math.min(540, window.innerWidth - e.clientX));
        document.documentElement.style.setProperty(side === 'left' ? '--left-w' : '--right-w', w + 'px');
        localStorage.setItem(side === 'left' ? 'twinArcane.leftW' : 'twinArcane.rightW', String(Math.round(w)));
      }});
      window.addEventListener('mouseup', () => {{
        if (dragging) {{ dragging = false; splitter.classList.remove('dragging'); }}
      }});
    }}
    wireSplitter(splitLeft, 'left', 270);
    wireSplitter(splitRight, 'right', 320);

    document.getElementById('toggleLeft').addEventListener('click', () => toggleRail('left'));
    document.getElementById('toggleRight').addEventListener('click', () => toggleRail('right'));

    function setTheater(on) {{
      if (on && !theaterOn) {{
        savedRailState = {{
          left: leftRail.classList.contains('collapsed'),
          right: rightRail.classList.contains('collapsed'),
        }};
        toggleRail('left', true);
        toggleRail('right', true);
      }} else if (!on && theaterOn) {{
        toggleRail('left', savedRailState.left);
        toggleRail('right', savedRailState.right);
      }}
      theaterOn = on;
      document.getElementById('btnTheater').classList.toggle('active', theaterOn);
    }}
    document.getElementById('btnTheater').addEventListener('click', () => setTheater(!theaterOn));

    async function toggleFullscreen() {{
      if (!document.fullscreenElement) {{
        await document.documentElement.requestFullscreen();
      }} else {{
        await document.exitFullscreen();
      }}
    }}
    document.getElementById('btnFullscreen').addEventListener('click', toggleFullscreen);
    document.getElementById('btnExitFs').addEventListener('click', () => document.exitFullscreen());
    document.addEventListener('fullscreenchange', () => {{
      const isFs = !!document.fullscreenElement;
      document.body.classList.toggle('fullscreen-active', isFs);
      setTheater(isFs);
    }});

    document.addEventListener('keydown', (e) => {{
      const tag = (e.target && e.target.tagName || '').toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select' || e.target?.isContentEditable) return;
      if (e.key === 't' || e.key === 'T') setTheater(!theaterOn);
      if (e.key === 'f' || e.key === 'F') toggleFullscreen();
    }});

    // Navigation switching
    document.querySelectorAll('.nav-btn').forEach((btn) => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('.nav-btn').forEach((b) => b.classList.remove('active'));
        document.querySelectorAll('.view').forEach((v) => v.classList.remove('active'));
        btn.classList.add('active');
        const id = btn.dataset.view;
        document.getElementById('view-' + id).classList.add('active');
        if (id === 'readiness') loadReadiness();
        if (id === 'hosting') loadHosting();
      }});
    }});

    async function api(path, opts) {{
      const r = await fetch(path, opts);
      return await r.json();
    }}

    function esc(s) {{
      return String(s ?? '').replace(/[&<>"]/g, (c) => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]));
    }}

    async function loadDoctor() {{
      const d = await api('/api/v1/doctor');
      const sdk = d.sdk || {{}};
      const idx = d.index || {{}};
      document.getElementById('badgeTotal').textContent = idx.total_entries ? String(idx.total_entries) : 'FTS5';
      document.getElementById('leftSdkMeta').innerHTML = `
        <div><strong>SDK:</strong> ${{sdk.found ? esc(sdk.version) : 'Not detected'}}</div>
        <div><strong>Exports:</strong> ${{esc(sdk.export_count || 0)}}</div>
        <div><strong>Node:</strong> ${{esc(d.node?.version || 'missing')}}</div>
        <div><strong>Indexed:</strong> ${{esc(idx.total_entries || 0)}} items</div>
      `;
      const isLan = d.hosting?.hosting_mode === 'intranet';
      const badge = document.getElementById('btnHostingBadge');
      badge.textContent = isLan ? 'INTRANET (LAN)' : 'LOCAL ONLY';
      badge.className = 'pill ' + (isLan ? 'badge-lan' : 'badge-local');
      if (d.hosting?.default_workspace_path && !document.getElementById('valPath').value) {{
        document.getElementById('valPath').value = d.hosting.default_workspace_path;
      }}
    }}

    async function runSearch() {{
      const q = document.getElementById('searchInput').value.trim();
      const kind = document.getElementById('searchKind').value;
      const res = await api(`/api/v1/search?q=${{encodeURIComponent(q)}}&kind=${{encodeURIComponent(kind)}}&limit=30`);
      const box = document.getElementById('searchResults');
      if (!res.results || !res.results.length) {{
        box.innerHTML = '<div class="card muted">No matching entries found. Click <strong>Re-index Installed SDK</strong> if the vault is empty.</div>';
        return;
      }}
      box.innerHTML = res.results.map((r) => `
        <div class="result-item" data-id="${{esc(r.id)}}">
          <div class="row" style="justify-content:space-between;">
            <strong>${{esc(r.title || r.name)}}</strong>
            <span class="tag">${{esc(r.kind)}}</span>
          </div>
          <div class="muted" style="font-size:.78rem;margin:4px 0;"><code>${{esc(r.import_path || r.source_file)}}</code> · ${{esc(r.group_name)}}</div>
          <div class="muted">${{esc(r.summary)}}</div>
        </div>
      `).join('');
      box.querySelectorAll('.result-item').forEach((el) => {{
        el.addEventListener('click', () => inspectSymbol(el.dataset.id));
      }});
    }}

    async function inspectSymbol(id) {{
      const res = await api(`/api/v1/symbol?name=${{encodeURIComponent(id)}}`);
      const body = document.getElementById('inspectorBody');
      if (!res.found) {{
        body.innerHTML = '<div class="muted">Symbol not found.</div>';
        return;
      }}
      const e = res.entry;
      body.innerHTML = `
        <h3 style="margin:0 0 6px;color:var(--gold);">${{esc(e.title || e.name)}}</h3>
        <div style="margin-bottom:8px;"><span class="tag">${{esc(e.kind)}}</span> <span class="tag">${{esc(e.availability || 'sdk')}}</span></div>
        <div class="muted" style="margin-bottom:8px;"><strong>Import / Path:</strong><br/><code>${{esc(e.import_path || e.source_file)}}</code></div>
        <pre>${{esc(e.body)}}</pre>
      `;
    }}

    document.getElementById('btnSearch').addEventListener('click', runSearch);
    document.getElementById('searchInput').addEventListener('keydown', (e) => {{ if (e.key === 'Enter') runSearch(); }});
    document.getElementById('btnReindex').addEventListener('click', async () => {{
      setLoading(true, 'Indexing Arcane OS SDK...', 'Rebuilding SQLite FTS5 reference vault.');
      try {{
        await api('/api/v1/index', {{ method: 'POST', headers: {{'Content-Type':'application/json'}}, body: JSON.stringify({{ force: true }}) }});
        await loadDoctor();
        await runSearch();
      }} finally {{ setLoading(false); }}
    }});

    document.getElementById('btnValidate').addEventListener('click', async () => {{
      const wp = document.getElementById('valPath').value.trim();
      if (!wp) return;
      setLoading(true, 'Validating Arcane Workspace...', wp);
      try {{
        const res = await api('/api/v1/validate', {{ method: 'POST', headers: {{'Content-Type':'application/json'}}, body: JSON.stringify({{ workspace_path: wp }}) }});
        const out = document.getElementById('valOutput');
        out.style.display = 'block';
        out.innerHTML = `
          <div class="row" style="justify-content:space-between;">
            <h3>Validation Result: ${{res.ok ? '<span class="tag ok">PASS</span>' : '<span class="tag err">ERRORS</span>'}}</h3>
            <span class="muted">Profile: <code>${{esc(res.workspace?.profile)}}</code> · SDK: <code>${{esc(res.workspace?.installed_arcane_os_version || 'none')}}</code></span>
          </div>
          <pre>${{esc(JSON.stringify(res, null, 2))}}</pre>
        `;
      }} finally {{ setLoading(false); }}
    }});

    async function loadRecipes() {{
      const res = await api('/api/v1/recipes');
      const sel = document.getElementById('recipeSelect');
      sel.innerHTML = (res.recipes || []).map((r) => `<option value="${{esc(r.id)}}">[${{esc(r.category)}}] ${{esc(r.title)}}</option>`).join('');
    }}

    document.getElementById('btnGenRecipe').addEventListener('click', async () => {{
      const recipe = document.getElementById('recipeSelect').value;
      const app_name = document.getElementById('recipeAppName').value.trim() || 'my-arcane-app';
      const res = await api('/api/v1/recipe', {{ method: 'POST', headers: {{'Content-Type':'application/json'}}, body: JSON.stringify({{ recipe, app_name }}) }});
      const out = document.getElementById('recipeOutput');
      out.style.display = 'block';
      out.innerHTML = `
        <h3>${{esc(res.title)}} <span class="tag">${{esc(res.sdk_status)}}</span></h3>
        <p class="muted">${{esc(res.description)}}</p>
        ${{(res.files || []).map((f) => `<h4><code>${{esc(f.path)}}</code></h4><pre>${{esc(f.content)}}</pre>`).join('')}}
        <ul>${{(res.notes || []).map((n) => `<li class="muted">${{esc(n)}}</li>`).join('')}}</ul>
      `;
    }});

    async function loadReadiness() {{
      setLoading(true, 'Probing Roshi Ecosystem & SDK 1.1+ Readiness...', 'Checking local daemons, CORS preflight, and user AI CLIs.');
      try {{
        const r = await api('/api/v1/readiness');
        const grid = document.getElementById('readinessBody');
        const svcRows = Object.entries(r.services || {{}}).map(([k, v]) => `
          <div class="row" style="justify-content:space-between;padding:5px 0;border-bottom:1px solid var(--line);">
            <span><strong>${{esc(k)}}</strong> <span class="muted">${{esc(v.url)}}</span></span>
            <span class="tag ${{v.online ? 'ok' : 'warn'}}">${{v.online ? 'ONLINE' : 'OFFLINE'}}</span>
          </div>
        `).join('');
        const cliRows = (r.user_ai_clis || []).map((c) => `
          <div class="row" style="justify-content:space-between;padding:4px 0;">
            <span><code>${{esc(c.cli)}}</code></span>
            <span class="tag ${{c.installed ? 'ok' : ''}}">${{c.installed ? 'INSTALLED' : 'not found'}}</span>
          </div>
        `).join('');
        const upRows = (r.sdk?.upcoming_capabilities || []).map((u) => `
          <div style="padding:7px 0;border-bottom:1px solid var(--line);">
            <div class="row" style="justify-content:space-between;">
              <strong>${{esc(u.title)}}</strong>
              <span class="tag ${{u.status === 'available' ? 'ok' : 'warn'}}">${{esc(u.status)}}</span>
            </div>
            <div class="muted" style="font-size:.78rem;">${{esc(u.phase)}} · <code>${{esc((u.expected_exports || []).join(', '))}}</code></div>
          </div>
        `).join('');
        grid.innerHTML = `
          <div class="card"><h3>Roshi Local Services</h3>${{svcRows}}</div>
          <div class="card">
            <h3>4-Step Bootstrap Ladder (Step ${{esc(r.bootstrap_ladder?.current_step)}})</h3>
            <p class="muted">${{esc(r.bootstrap_ladder?.recommended_action)}}</p>
            <h4>User AI CLIs (Read-Only Detection)</h4>
            ${{cliRows}}
          </div>
          <div class="card" style="grid-column:1 / -1;">
            <h3>Arcane OS SDK Exports &amp; Upcoming 1.1+ Readiness</h3>
            ${{upRows}}
          </div>
        `;
      }} finally {{ setLoading(false); }}
    }}
    document.getElementById('btnRefreshReadiness').addEventListener('click', loadReadiness);

    async function loadHosting() {{
      const h = await api('/api/v1/hosting');
      document.getElementById('hostingStatusPre').textContent = JSON.stringify(h, null, 2);
      const isLan = h.hosting?.hosting_mode === 'intranet';
      document.getElementById('btnToggleIntranet').textContent = isLan ? 'Switch to Local Only' : 'Enable Intranet (LAN)';
    }}
    document.getElementById('btnHostingBadge').addEventListener('click', () => {{
      document.querySelector('[data-view="hosting"]').click();
    }});
    document.getElementById('btnToggleIntranet').addEventListener('click', async () => {{
      const h = await api('/api/v1/hosting');
      const action = h.hosting?.hosting_mode === 'intranet' ? 'disable_intranet' : 'enable_intranet';
      await api('/api/v1/hosting', {{ method: 'POST', headers: {{'Content-Type':'application/json'}}, body: JSON.stringify({{ action }}) }});
      await loadDoctor();
      await loadHosting();
    }});
    document.getElementById('btnRotateToken').addEventListener('click', async () => {{
      await api('/api/v1/hosting', {{ method: 'POST', headers: {{'Content-Type':'application/json'}}, body: JSON.stringify({{ action: 'rotate_token' }}) }});
      await loadHosting();
    }});
    document.getElementById('btnShowQr').addEventListener('click', async () => {{
      const s = await api('/api/v1/hosting/share');
      const p = document.getElementById('qrPanel');
      p.style.display = 'block';
      p.innerHTML = `<h3>Offline LAN Pairing QR</h3><p class="muted">Scan on a phone/tablet on your private LAN:</p>${{s.qr_svg || ''}}<pre>${{esc(JSON.stringify({{ mdns_url: s.mdns_url, ip_urls: s.ip_urls, hosting_mode: s.hosting_mode }}, null, 2))}}</pre>`;
    }});

    // Origin-guarded PWA Install App popup (ONLY on https://twin.arcane.local/)
    const isCanonicalOrigin = (
      window.location.protocol === 'https:' &&
      window.location.hostname.toLowerCase() === CANONICAL_HOST
    );
    if ('serviceWorker' in navigator && isCanonicalOrigin) {{
      navigator.serviceWorker.register('/sw.js').catch(() => {{}});
    }}
    window.addEventListener('beforeinstallprompt', (e) => {{
      if (!isCanonicalOrigin) return;
      e.preventDefault();
      deferredPrompt = e;
      document.getElementById('btnInstallApp').style.display = 'inline-flex';
    }});
    async function checkAppInstallModal() {{
      if (!isCanonicalOrigin) return;
      const st = await api('/api/v1/app/status');
      if (!st.installed) {{
        document.getElementById('btnInstallApp').style.display = 'inline-flex';
        if (!st.dismissed) document.getElementById('installModal').classList.add('open');
      }}
    }}
    document.getElementById('btnInstallApp').addEventListener('click', () => {{
      if (isCanonicalOrigin) document.getElementById('installModal').classList.add('open');
    }});
    document.getElementById('btnDismissInstall').addEventListener('click', async () => {{
      document.getElementById('installModal').classList.remove('open');
      await api('/api/v1/app/dismiss-install', {{ method: 'POST', headers: {{'Content-Type':'application/json'}}, body: '{{}}' }});
    }});
    document.getElementById('btnConfirmInstall').addEventListener('click', async () => {{
      if (deferredPrompt) {{ deferredPrompt.prompt(); await deferredPrompt.userChoice; deferredPrompt = null; }}
      await api('/api/v1/app/install', {{ method: 'POST', headers: {{'Content-Type':'application/json'}}, body: '{{}}' }});
      document.getElementById('installModal').classList.remove('open');
      document.getElementById('btnInstallApp').style.display = 'none';
    }});

    // Boot
    applySavedLayout();
    loadDoctor();
    loadRecipes();
    runSearch();
    checkAppInstallModal();
  </script>
</body>
</html>
"""
