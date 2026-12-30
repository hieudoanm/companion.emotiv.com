"""Mobile companion — a zero-install web session viewer for phones and tablets.

Emotiv PRO Mobile pairs through a cloud account; the open answer is direct LAN
pairing: the desktop serves a self-contained page over the local network, the
phone opens one URL, and a bearer token guards every data endpoint. Nothing
leaves the LAN — there is no account, no relay, and no cloud in the path.

The page is deliberately dependency-free vanilla HTML/JS so it works on any
mobile browser without a build step or app-store distribution.
"""

from __future__ import annotations

import socket

MOBILE_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0b0d12">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Emotiv Companion">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="icon" href="/icon.png">
<link rel="apple-touch-icon" href="/icon.png">
<title>Emotiv Companion Mobile</title>
<style>
  :root {
    --bg: #0b0d12; --surface: #12151c; --line: #232833;
    --text: #e8eaf0; --muted: #7a8296; --accent: #8b9cf9;
    --good: #4cc38a; --warn: #e5c07b; --bad: #e06c75;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    background: var(--bg); color: var(--text);
    font-family: -apple-system, system-ui, sans-serif;
    padding: env(safe-area-inset-top) 14px calc(env(safe-area-inset-bottom) + 20px);
    max-width: 640px; margin: 0 auto;
  }
  header { display: flex; align-items: center; gap: 8px; padding: 18px 0 6px; }
  header h1 { font-size: 17px; font-weight: 600; flex: 1; }
  .dot { width: 8px; height: 8px; border-radius: 4px; background: var(--muted); }
  .dot.live { background: var(--good); }
  .dot.dead { background: var(--bad); }
  .sub { color: var(--muted); font-size: 12px; margin-bottom: 14px; }
  .card {
    background: var(--surface); border: 1px solid var(--line);
    border-radius: 14px; padding: 14px; margin-bottom: 12px;
  }
  .metrics { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .metric .name { font-size: 11px; color: var(--muted); margin-bottom: 4px; }
  .metric .val {
    font-size: 26px; font-weight: 650; font-variant-numeric: tabular-nums;
  }
  .bar {
    height: 4px; background: var(--line); border-radius: 2px;
    margin-top: 6px; overflow: hidden;
  }
  .bar > div {
    height: 100%; background: var(--accent); border-radius: 2px; transition: width .4s;
  }
  .row { display: flex; justify-content: space-between; font-size: 12.5px; padding: 5px 0; }
  .row .k { color: var(--muted); }
  .row .v { font-variant-numeric: tabular-nums; }
.bands {
    display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px;
    align-items: end; height: 76px;
  }
  .bandcol {
    display: flex; flex-direction: column; align-items: center; gap: 4px;
    height: 100%; justify-content: flex-end;
  }
  .bandcol .fill {
    width: 100%; background: var(--accent); border-radius: 4px 4px 0 0;
    min-height: 2px; transition: height .4s;
  }
  .bandcol .lab { font-size: 10px; color: var(--muted); }
  h2 { font-size: 12px; color: var(--muted); font-weight: 600; text-transform: uppercase;
       letter-spacing: .06em; margin-bottom: 8px; }
  .ctlrow { display: flex; gap: 10px; }
  .ctl { flex: 1; padding: 12px; border-radius: 12px; border: 1px solid var(--line);
         font-size: 15px; font-weight: 600; cursor: pointer; }
  .ctl.start { background: #2f9e6e22; color: #4ade80; border-color: #2f9e6e55; }
  .ctl.stop { background: #e05d5d18; color: #f87171; border-color: #e05d5d44; }
  .ctl:disabled { opacity: 0.35; cursor: default; }
  .ctlhint { color: var(--muted); font-size: 11px; margin-top: 8px; }
  #events { max-height: 180px; overflow-y: auto; font-size: 12px; }
  #events .ev { padding: 4px 0; border-bottom: 1px solid var(--line); display: flex; gap: 8px; }
  #events .t { color: var(--muted); font-variant-numeric: tabular-nums; flex-shrink: 0; }
  button {
    width: 100%; padding: 13px; border: 0; border-radius: 12px; font-size: 15px;
    font-weight: 600; background: var(--accent); color: #0b0d12; margin-top: 4px;
  }
  button:active { opacity: .8; }
  input {
    width: 100%; padding: 12px; border-radius: 12px; border: 1px solid var(--line);
    background: var(--bg); color: var(--text); font-size: 15px; margin-bottom: 8px;
  }
  #pair { display: none; }
  #pair.show { display: block; }
  #main { display: none; }
  #main.show { display: block; }
  .err { color: var(--bad); font-size: 12px; margin-top: 6px; display: none; }
  .phase { font-size: 13px; color: var(--accent); font-weight: 600; }
</style>
</head>
<body>
<header>
  <div class="dot" id="dot"></div>
  <h1>Emotiv Companion Mobile</h1>
  <div class="phase" id="phase"></div>
</header>

<div id="pair">
  <div class="card">
    <h2>Pair with desktop</h2>
    <div class="sub">Paste the pairing URL or token — from the desktop app's
    Settings, or a member token for your team's self-hosted hub.</div>
    <input id="tokenInput" placeholder="pairing token" autocapitalize="off" autocomplete="off">
    <button onclick="pair()">Connect</button>
    <div class="err" id="pairErr">Could not connect — check the token and that
    both devices share the network.</div>
  </div>
</div>

<div id="main">
  <div class="sub" id="statusline">connecting…</div>
  <div class="card metrics">
    <div class="metric"><div class="name">Attention</div><div class="val" id="m-att">–</div>
      <div class="bar"><div id="b-att"></div></div></div>
    <div class="metric"><div class="name">Flow</div><div class="val" id="m-flow">–</div>
      <div class="bar"><div id="b-flow"></div></div></div>
    <div class="metric"><div class="name">Cognitive load</div><div class="val" id="m-load">–</div>
      <div class="bar"><div id="b-load"></div></div></div>
    <div class="metric"><div class="name">Relaxation</div><div class="val" id="m-relax">–</div>
      <div class="bar"><div id="b-relax"></div></div></div>
  </div>

  <div class="card">
    <h2>Literature indices</h2>
    <div id="indices"></div>
  </div>

  <div class="card">
    <h2>Band power</h2>
    <div class="bands" id="bands"></div>
  </div>

  <div class="card">
    <h2>Events</h2>
    <div id="events"></div>
  </div>

  <div class="card">
    <h2>Session control</h2>
    <div class="ctlrow">
      <button id="btnStart" class="ctl start" onclick="sessionCmd('start')">Start</button>
      <button id="btnStop" class="ctl stop" onclick="sessionCmd('stop')">Stop</button>
    </div>
    <div class="ctlhint" id="ctlhint">control the acquisition on the paired desktop</div>
  </div>

  <div class="card">
    <h2>Drop marker</h2>
    <input id="markerLabel" placeholder="label the moment — artifact, event, observation">
    <button onclick="dropMarker()">Drop marker</button>
  </div>
</div>

<script>
let token = sessionStorage.getItem('oe_token') || '';
const $ = id => document.getElementById(id);

// Pairing URLs carry the token in the fragment (#token=...) so it never
// appears in server logs or browser history server-side.
const frag = new URLSearchParams(location.hash.slice(1));
if (frag.get('token')) {
  token = frag.get('token');
  sessionStorage.setItem('oe_token', token);
}
// On a multi-member hub the publisher is chosen with #token=…&pub=member;
// the LAN desktop ignores the extra query parameter entirely.
let pub = frag.get('pub') || sessionStorage.getItem('oe_pub') || '';
if (frag.get('pub')) sessionStorage.setItem('oe_pub', pub);
if (frag.get('token') || frag.get('pub')) {
  history.replaceState(null, '', location.pathname);
}
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/sw.js').catch(() => {});
}

function authHeaders() {
  return token ? { 'Authorization': 'Bearer ' + token } : {};
}

async function api(path, opts) {
  const sep = path.indexOf('?') === -1 ? '?' : '&';
  const url = pub ? path + sep + 'pub=' + encodeURIComponent(pub) : path;
  const res = await fetch(url, Object.assign({ headers: authHeaders() }, opts || {}));
  if (!res.ok) throw new Error('http ' + res.status);
  return res.json();
}

function pair() {
  const raw = $('tokenInput').value.trim();
  const m = raw.match(/token=([^&\\s]+)/);
  token = m ? m[1] : raw;
  sessionStorage.setItem('oe_token', token);
  poll(true);
}

async function dropMarker() {
  const label = $('markerLabel').value.trim() || 'mobile marker';
  try {
    await api('/v1/markers', { method: 'POST',
      headers: Object.assign(authHeaders(), { 'Content-Type': 'application/json' }),
      body: JSON.stringify({ label }) });
    $('markerLabel').value = '';
  } catch (e) { /* surface on next poll */ }
}

async function sessionCmd(action) {
  const buttons = [$('btnStart'), $('btnStop')];
  buttons.forEach(b => b.disabled = true);
  try {
    await api('/v1/session/' + action, { method: 'POST',
      headers: Object.assign(authHeaders(), { 'Content-Type': 'application/json' }),
      body: '{}' });
    $('ctlhint').textContent = action === 'start'
      ? 'start requested — the session spools up on the desktop'
      : 'stop requested — the session completes and exports on the desktop';
  } catch (e) {
    $('ctlhint').textContent = 'command failed — check pairing and connection';
  }
  setTimeout(() => poll(false), 700);
}

const INDEX_LABELS = { engagement: 'Engagement', workload: 'Workload', fatigue: 'Fatigue',
  faa: 'Approach (FAA)', arousal: 'Arousal' };
const BANDS = ['delta', 'theta', 'alpha', 'beta', 'gamma'];

function fmt(x) { return x == null ? '–' : Math.round(x); }

async function poll(first) {
  try {
    const [st, mt] = await Promise.all([
      api('/v1/status'), api('/v1/metrics/latest'),
    ]);
    $('pair').classList.remove('show');
    $('main').classList.add('show');
    $('pairErr').style.display = 'none';
    const m = mt.metrics || {};
    $('dot').className = 'dot ' + (st.status && st.status.running ? 'live' : '');
    const running = !!(st.status && st.status.running);
    $('btnStart').disabled = running;
    $('btnStop').disabled = !running;
    $('phase').textContent = st.status && st.status.phase ? st.status.phase : '';
    const elapsed = st.status ? st.status.elapsed : 0;
    $('statusline').textContent = (st.status ? st.status.status : '') +
      ' · ' + Math.floor(elapsed / 60) + ':' + String(Math.floor(elapsed % 60)).padStart(2, '0') +
      ' · quality ' + fmt(m.signal_quality) + '%';
    for (const [key, id] of [['attention', 'att'], ['flow', 'flow'],
        ['cognitive_load', 'load'], ['relaxation', 'relax']]) {
      $('m-' + id).textContent = fmt(m[key]) + (m[key] == null ? '' : '%');
      $('b-' + id).style.width = (m[key] || 0) + '%';
    }
    const idx = m.indices || {};
    $('indices').innerHTML = Object.keys(INDEX_LABELS).map(k => {
      const v = idx[k];
      const val = v && typeof v === 'object' ? v.value : v;
      return '<div class="row"><span class="k">' + INDEX_LABELS[k] +
        '</span><span class="v">' + (val == null ? '–' : Math.round(val)) + '</span></div>';
    }).join('');
    const bp = m.band_power || {};
    const total = BANDS.reduce((s, b) => s + (bp[b] || 0), 0) || 1;
    $('bands').innerHTML = BANDS.map(b => {
      const pct = 100 * (bp[b] || 0) / total;
      return '<div class="bandcol"><div class="fill" style="height:' + Math.max(2, pct * .62) +
        'px"></div><div class="lab">' + b + '</div></div>';
    }).join('');
    const ev = await api('/v1/events?limit=12');
    $('events').innerHTML = (ev.events || []).slice().reverse().map(e =>
      '<div class="ev"><span class="t">' + (e.time != null ? e.time.toFixed(1) + 's' : '') +
      '</span><span>' + (e.label || e.type || e.kind || '').replace(/_/g, ' ') +
      '</span></div>').join('');
  } catch (e) {
    $('dot').className = 'dot dead';
    if (first || !$('main').classList.contains('show')) {
      $('main').classList.remove('show');
      $('pair').classList.add('show');
      if (!first) $('pairErr').style.display = 'block';
    }
  }
}

if (!token) {
  $('pair').classList.add('show');
} else {
  poll(true);
}
setInterval(poll, 1000);
</script>
</body>
</html>
"""

MANIFEST_JSON = """{
  "name": "Emotiv Companion Mobile",
  "short_name": "Companion",
  "description": "Live session viewer and control companion for the Emotiv Companion desktop",
  "start_url": "/",
  "scope": "/",
  "display": "standalone",
  "orientation": "portrait",
  "background_color": "#0b0d12",
  "theme_color": "#0b0d12",
  "icons": [
    { "src": "/icon.png", "sizes": "420x420", "type": "image/png", "purpose": "any" }
  ]
}
"""

SERVICE_WORKER_JS = """// Emotiv Companion mobile service worker — an installable offline shell.
// Live data endpoints are never cached: staleness is worse than absence.
const CACHE = 'openemotiv-companion-v1';

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(['/icon.png'])));
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);
  if (url.pathname.startsWith('/v1/') || event.request.method !== 'GET') return;
  event.respondWith(
    fetch(event.request).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(event.request, copy));
      return res;
    }).catch(() => caches.match(event.request))
  );
});
"""


def lan_ip() -> str:
    """Best-effort primary LAN address — no traffic is actually sent."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("192.0.2.1", 80))  # TEST-NET-1: routing decision only
            return str(probe.getsockname()[0])
    except OSError:
        return "127.0.0.1"
