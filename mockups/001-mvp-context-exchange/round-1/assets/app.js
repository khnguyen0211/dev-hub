// dev-hub mockup helpers: icon sprite, shared sidebar, theme switch, mockup state bar, dialogs.
(function () {
  const ICONS = {
    threads: '<path d="M4 6h16M4 12h10M4 18h7"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    machines: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
    file: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6"/>',
    image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/>',
    log: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M8 13h8M8 17h5"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    moon: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
    chevron: '<path d="m6 9 6 6 6-6"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    alert: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
    copy: '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    reply: '<path d="m9 17-5-5 5-5"/><path d="M20 18v-2a4 4 0 0 0-4-4H4"/>',
    key: '<circle cx="7.5" cy="15.5" r="4.5"/><path d="m21 2-9.6 9.6M15.5 7.5l3 3L22 7l-3-3"/>',
    up: '<path d="m18 15-6-6-6 6"/>',
    down: '<path d="m6 9 6 6 6-6"/>',
    bot: '<rect x="4" y="8" width="16" height="12" rx="2"/><path d="M12 4v4M8 14h.01M16 14h.01"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    inbox: '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.5 5.1 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.5-6.9A2 2 0 0 0 16.8 4H7.2a2 2 0 0 0-1.7 1.1z"/>',
    refresh: '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
    paperclip: '<path d="m21.4 11-9.2 9.2a6 6 0 0 1-8.5-8.5l9.2-9.2a4 4 0 0 1 5.7 5.7l-9.2 9.2a2 2 0 0 1-2.8-2.8l8.5-8.5"/>',
    external: '<path d="M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>'
  };
  const sprite = '<svg width="0" height="0" style="position:absolute" aria-hidden="true">' +
    Object.entries(ICONS).map(([k, v]) => `<symbol id="i-${k}" viewBox="0 0 24 24">${v}</symbol>`).join('') + '</svg>';
  document.body.insertAdjacentHTML('afterbegin', sprite);
  window.icon = (name) => `<svg class="icon"><use href="#i-${name}"/></svg>`;

  // Shared sidebar: <aside class="sidebar" data-active="threads"></aside>
  const side = document.querySelector('aside.sidebar[data-active]');
  if (side) {
    const a = side.dataset.active;
    const link = (id, href, label, count) =>
      `<a href="${href}" class="${a === id ? 'active' : ''}"${a === id ? ' aria-current="page"' : ''}>${icon(id)}<span>${label}</span>${count ? `<span class="count">${count}</span>` : ''}</a>`;
    side.innerHTML = `
      <div class="brand"><div class="logo">dh</div>dev-hub</div>
      <div class="ws-switch" title="Switch workspace"><div class="ws-icon">SP</div><div class="grow"><div style="font-weight:600;font-size:13px">sample-project</div><div class="muted small">3 machines</div></div>${icon('chevron')}</div>
      <nav class="nav">
        ${link('threads', 'threads.html', 'Threads', '12')}
        ${link('search', 'search.html', 'Log search')}
        ${link('machines', 'machines.html', 'Machines', '3')}
      </nav>
      <div class="nav-label">Workspace</div>
      <nav class="nav">${link('settings', '#', 'Settings')}</nav>
      <div class="spacer"></div>
      <div class="me"><div class="avatar">OW</div><div class="grow"><div style="font-size:13px;font-weight:550">Owner</div><div class="muted small truncate">owner@example.com</div></div></div>`;
  }

  // Theme switch: any [data-theme-toggle] button.
  const root = document.documentElement;
  const saved = localStorage.getItem('devhub-theme');
  if (saved) root.dataset.theme = saved;
  const paint = () => document.querySelectorAll('[data-theme-toggle]').forEach((b) => {
    b.innerHTML = icon(root.dataset.theme === 'dark' ? 'sun' : 'moon');
    b.setAttribute('aria-label', root.dataset.theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
  });
  document.addEventListener('click', (e) => {
    const t = e.target.closest('[data-theme-toggle]');
    if (!t) return;
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    localStorage.setItem('devhub-theme', root.dataset.theme);
    paint();
  });
  paint();

  // Mockup state bar: <body data-states="normal,empty,loading,error">; elements carry data-state="...".
  const states = (document.body.dataset.states || '').split(',').filter(Boolean);
  if (states.length > 1) {
    const params = new URLSearchParams(location.search);
    const show = (s) => {
      document.querySelectorAll('[data-state]').forEach((el) => {
        el.classList.toggle('hidden', !el.dataset.state.split(' ').includes(s));
      });
      document.querySelectorAll('.mock-bar button').forEach((b) => b.classList.toggle('on', b.dataset.s === s));
    };
    document.body.insertAdjacentHTML('beforeend', '<div class="mock-bar" role="group" aria-label="Mockup state"><span>Mockup state</span>' +
      states.map((s) => `<button data-s="${s}">${s}</button>`).join('') + '</div>');
    document.querySelector('.mock-bar').addEventListener('click', (e) => { if (e.target.dataset.s) show(e.target.dataset.s); });
    show(params.get('state') || states[0]);
  }

  // Dialogs and simple toggles.
  document.addEventListener('click', (e) => {
    const open = e.target.closest('[data-open]');
    if (open) document.getElementById(open.dataset.open).classList.remove('hidden');
    const close = e.target.closest('[data-close]');
    if (close) close.closest('.overlay').classList.add('hidden');
    const chip = e.target.closest('.chip[data-toggle]');
    if (chip) chip.classList.toggle('on');
    const seg = e.target.closest('.seg button');
    if (seg) { seg.parentElement.querySelectorAll('button').forEach((b) => b.classList.remove('on')); seg.classList.add('on'); }
  });
})();
