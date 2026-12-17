/* dev-hub mockup round 2: shared chrome (rail, theme, icons, states, tabs, dialogs, relay strips). */
(function () {
  const P = {
    activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    monitor: '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
    map: '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14"/>',
    users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
    plug: '<path d="M12 22v-5M9 8V2M15 8V2M18 8v5a6 6 0 0 1-12 0V8z"/>',
    book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V2H6.5A2.5 2.5 0 0 0 4 4.5v15zM4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/>',
    fork: '<circle cx="6" cy="5" r="2"/><circle cx="18" cy="5" r="2"/><circle cx="12" cy="19" r="2"/><path d="M6 7v2a3 3 0 0 0 3 3h6a3 3 0 0 0 3-3V7M12 12v5"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    moon: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
    download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
    copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    key: '<circle cx="7.5" cy="15.5" r="4.5"/><path d="m10.7 12.3 9.8-9.8M17 6l3 3M15 8l2 2"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    alert: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0zM12 9v4M12 17h.01"/>',
    right: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    left: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    down: '<path d="m6 9 6 6 6-6"/>',
    up: '<path d="m18 15-6-6-6 6"/>',
    file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h6"/>',
    image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/>',
    terminal: '<path d="m4 17 6-6-6-6M12 19h8"/>',
    shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    bolt: '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
    link: '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
    refresh: '<path d="M21 12a9 9 0 0 1-15 6.7L3 16M3 12a9 9 0 0 1 15-6.7L21 8M21 3v5h-5M3 21v-5h5"/>',
    pin: '<path d="M12 17v5M9 10.8V4h6v6.8l3 3.2v2H6v-2z"/>',
    bot: '<rect x="4" y="8" width="16" height="12" rx="2"/><path d="M12 8V4M8 14h.01M16 14h.01M9 18h6"/>',
    send: '<path d="m22 2-7 20-4-9-9-4z"/>',
    filter: '<path d="M22 3H2l8 9.5V19l4 2v-8.5z"/>',
    lock: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    help: '<circle cx="12" cy="12" r="9"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>',
    more: '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
  };
  const sprite = '<svg width="0" height="0" style="position:absolute" aria-hidden="true">' +
    Object.entries(P).map(([k, v]) => `<symbol id="i-${k}" viewBox="0 0 24 24">${v}</symbol>`).join('') + '</svg>';
  document.body.insertAdjacentHTML('afterbegin', sprite);
  window.icon = (n, c = '') => `<svg class="icon ${c}" aria-hidden="true"><use href="#i-${n}"/></svg>`;

  /* Theme: saved choice, else the system setting. */
  const root = document.documentElement;
  const urlTheme = new URLSearchParams(location.search).get('theme');
  root.dataset.theme = urlTheme || localStorage.getItem('devhub-theme') ||
    (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  const paintToggles = () => document.querySelectorAll('[data-theme-toggle]').forEach(b => {
    const dark = root.dataset.theme === 'dark';
    b.innerHTML = icon(dark ? 'sun' : 'moon'); b.setAttribute('aria-label', dark ? 'Light theme' : 'Dark theme');
  });

  /* Brand glyph: two machines joined through the hub. */
  window.glyph = (s = 22) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" aria-hidden="true">
    <rect x="1.5" y="8" width="7" height="7" fill="var(--dev)"/><rect x="15.5" y="8" width="7" height="7" fill="var(--test)"/>
    <path d="M8.5 11.5h7" stroke="var(--ink)" stroke-width="1.6"/><circle cx="12" cy="11.5" r="2.2" fill="var(--ink)"/></svg>`;

  /* Rail: phase 1 is live, phases 2–5 are roadmap entries that open a blueprint preview. */
  const rail = document.querySelector('aside.rail');
  if (rail) {
    const active = rail.dataset.active || location.hash.slice(1);
    const item = (href, key, ic, label, n, alert) =>
      `<a class="item${active === key ? ' on' : ''}" href="${href}">${icon(ic)}<span>${label}</span>${n ? `<span class="n${alert ? ' alert' : ''}">${n}</span>` : ''}</a>`;
    const road = (key, ph, label, sub) =>
      `<a class="item${active === key ? ' on' : ''}" href="preview.html#${key}"><span class="ph">${ph}</span><span><b>${label}</b><small>${sub}</small></span></a>`;
    rail.innerHTML = `
      <a class="brand" href="index.html">${glyph()}<b>dev-hub</b><span class="ver">0.1 · MVP</span></a>
      <div class="ws" role="button" tabindex="0" aria-label="Switch workspace"><span class="mark">SP</span><span class="grow"><b>sample-project</b><span>3 machines · 1 person</span></span>${icon('down', 's')}</div>
      <div class="jump">${icon('search', 's')}<span class="ellip">Jump to…</span><kbd>Ctrl K</kbd></div>
      <nav class="nav-group nav" aria-label="MVP">
        <div class="head"><span class="lbl">Phase 1 · MVP</span><span class="live-tag" style="margin-left:auto">live</span></div>
        ${item('overview.html', 'overview', 'activity', 'Overview')}
        ${item('threads.html', 'threads', 'list', 'Threads', '7 open')}
        ${item('search.html', 'search', 'search', 'Log search')}
        ${item('machines.html', 'machines', 'monitor', 'Machines', '3')}
      </nav>
      <nav class="nav-group nav road" aria-label="Roadmap">
        <div class="head"><span class="lbl">Roadmap</span><a href="vision.html">Vision ${icon('right', 's')}</a></div>
        ${road('team', 2, 'Team & access', 'Members, roles, audit log')}
        ${road('apps', 3, 'Apps & API', 'API keys, webhooks, cad-app')}
        ${road('knowledge', 4, 'Knowledge', 'Harness knowledge, cross-project search')}
        ${road('harness', 5, 'Harness registry', 'Templates to fork into a project')}
      </nav>
      <div class="rail-foot">
        <div class="mcp-line">${icon('bot', 's')}<span><b>/mcp</b> · 2 agents connected</span></div>
        <div class="me"><span class="av">OW</span><span class="grow"><b>Owner</b><span>owner@example.com</span></span><button class="btn ghost icon-only" data-theme-toggle></button></div>
      </div>`;
    if (rail.dataset.active === undefined) addEventListener('hashchange', () => location.reload());
  }
  paintToggles();
  document.addEventListener('click', e => {
    const t = e.target.closest('[data-theme-toggle]');
    if (!t) return;
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    localStorage.setItem('devhub-theme', root.dataset.theme); paintToggles();
  });

  /* Mockup states: body[data-states]; elements with data-state="a,b" show only in those states. */
  const states = (document.body.dataset.states || '').split(',').map(s => s.trim()).filter(Boolean);
  if (states.length) {
    const bar = document.createElement('div'); bar.className = 'mockbar'; bar.innerHTML = '<span>Mockup state</span>';
    const set = s => {
      document.querySelectorAll('[data-state]').forEach(el => el.classList.toggle('hidden', !el.dataset.state.split(',').map(x => x.trim()).includes(s)));
      bar.querySelectorAll('button').forEach(b => b.classList.toggle('on', b.textContent === s));
    };
    states.forEach(s => { const b = document.createElement('button'); b.textContent = s; b.onclick = () => set(s); bar.appendChild(b); });
    document.body.appendChild(bar);
    set(new URLSearchParams(location.search).get('state') || states[0]);
  }

  /* Tabs: [data-tab] buttons switch [data-pane] blocks. */
  const tabs = document.querySelectorAll('[data-tab]');
  const showTab = k => { tabs.forEach(b => b.classList.toggle('on', b.dataset.tab === k)); document.querySelectorAll('[data-pane]').forEach(p => p.classList.toggle('hidden', p.dataset.pane !== k)); };
  tabs.forEach(b => b.addEventListener('click', () => showTab(b.dataset.tab)));
  if (tabs.length) showTab(new URLSearchParams(location.search).get('tab') || tabs[0].dataset.tab);

  /* Dialogs */
  document.addEventListener('click', e => {
    const o = e.target.closest('[data-open]'); if (o) document.getElementById(o.dataset.open).classList.remove('hidden');
    const c = e.target.closest('[data-close]'); if (c) c.closest('.overlay').classList.add('hidden');
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') document.querySelectorAll('.overlay').forEach(o => o.classList.add('hidden')); });

  /* Relay strip (signature): data-relay="d t d o t" = who wrote each entry, in order;
     data-last="pass|fail|q" colours the newest entry; data-next="d|t|o" draws whose move it is. */
  const Y = { d: 4, o: 11, t: 18 };
  document.querySelectorAll('[data-relay]').forEach(el => {
    const seq = el.dataset.relay.trim().split(/\s+/); const step = 13; const next = el.dataset.next;
    const n = seq.length + (next ? 1 : 0); const w = Math.max(n * step + 6, 40);
    const pts = seq.map((s, i) => [5 + i * step, Y[s]]);
    const col = s => s === 'd' ? 'var(--dev)' : s === 't' ? 'var(--test)' : 'var(--ink)';
    let g = `<line x1="0" y1="4" x2="${w}" y2="4" stroke="var(--dev-line)" stroke-width="1"/><line x1="0" y1="18" x2="${w}" y2="18" stroke="var(--test-line)" stroke-width="1"/>`;
    g += `<polyline points="${pts.map(p => p.join(',')).join(' ')}" fill="none" stroke="var(--ink-2)" stroke-width="1.2" opacity=".55"/>`;
    if (next) { const [x, y] = pts[pts.length - 1]; g += `<line x1="${x}" y1="${y}" x2="${x + step}" y2="${Y[next]}" stroke="var(--muted)" stroke-dasharray="2 2"/><circle cx="${x + step}" cy="${Y[next]}" r="3.2" fill="var(--surface)" stroke="${col(next)}" stroke-width="1.5"/>`; }
    pts.forEach(([x, y], i) => {
      const last = i === pts.length - 1; const s = seq[i];
      let fill = col(s);
      if (last && el.dataset.last === 'pass') fill = 'var(--pass)';
      if (last && el.dataset.last === 'fail') fill = 'var(--fail)';
      g += s === 'o' ? `<circle cx="${x}" cy="${y}" r="3" fill="var(--surface)" stroke="var(--ink)" stroke-width="1.5"/>`
        : `<rect x="${x - (last ? 3.5 : 2.5)}" y="${y - (last ? 3.5 : 2.5)}" width="${last ? 7 : 5}" height="${last ? 7 : 5}" fill="${fill}"/>`;
    });
    el.classList.add('relay');
    el.innerHTML = `<svg width="${w}" height="22" viewBox="0 0 ${w} 22" role="img" aria-label="${el.dataset.label || 'Hand-off history'}">${g}</svg>`;
  });
})();
