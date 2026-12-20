/* DevHub mockup, plan 003 round 1: the round 5 script with the rail of the user model (people hold roles, devices carry them). */
(function () {
  const P = {
    link: '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
    diff: '<path d="M6 3v12M18 9v12M3 6h6M15 18h6"/><circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="6" r="2.5"/>',
    filter: '<path d="M3 5h18l-7 8v6l-4 2v-8z"/>',
    list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    raw: '<path d="m8 8-4 4 4 4M16 8l4 4-4 4M14 5l-4 14"/>',
    dot: '<circle cx="12" cy="12" r="4"/>',
    home: '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    files: '<path d="M4 4h6l2 2h8v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z"/>',
    monitor: '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
    laptop: '<rect x="4" y="4" width="16" height="11" rx="1.5"/><path d="M2 19h20"/>',
    flask: '<path d="M9 3h6M10 3v6L4.5 18.5A1.5 1.5 0 0 0 5.8 21h12.4a1.5 1.5 0 0 0 1.3-2.5L14 9V3"/><path d="M7 15h10"/>',
    box: '<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="m3 8 9 5 9-5M12 13v8"/>',
    play: '<circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4z"/>',
    map: '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14"/>',
    book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V2H6.5A2.5 2.5 0 0 0 4 4.5v15zM4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/>',
    layers: '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 12 10 5 10-5M2 17l10 5 10-5"/>',
    terminal: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m6 9 3 3-3 3M12 15h5"/>',
    up: '<path d="M12 19V5M5 12l7-7 7 7"/>', down: '<path d="M12 5v14M19 12l-7 7-7-7"/>',
    eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
    plug: '<path d="M12 22v-5M9 8V2M15 8V2M18 8v5a6 6 0 0 1-12 0V8z"/>',
    fork: '<circle cx="6" cy="5" r="2"/><circle cx="18" cy="5" r="2"/><circle cx="12" cy="19" r="2"/><path d="M6 7v2a3 3 0 0 0 3 3h6a3 3 0 0 0 3-3V7M12 12v5"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    moon: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
    system: '<rect x="2" y="4" width="20" height="13" rx="2"/><path d="M8 21h8M12 17v4M12 4v13" /><path d="M12 7a3.5 3.5 0 0 1 0 7z" fill="currentColor"/>',
    help: '<circle cx="12" cy="12" r="9"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5h.01"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>', check: '<path d="M20 6 9 17l-5-5"/>', plus: '<path d="M12 5v14M5 12h14"/>',
    chev: '<path d="m6 9 6 6 6-6"/>', right: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    key: '<circle cx="7.5" cy="15.5" r="4.5"/><path d="m10.7 12.3 9.8-9.8M17 6l3 3M15 8l2 2"/>',
    alert: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0zM12 9v4M12 17h.01"/>',
    file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/>',
    folder: '<path d="M4 4h6l2 2h8v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z"/>',
    image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/>',
    bot: '<rect x="4" y="8" width="16" height="12" rx="2"/><path d="M12 8V4M8 14h.01M16 14h.01M9 18h6"/>',
    server: '<rect x="3" y="3" width="18" height="7" rx="1.5"/><rect x="3" y="14" width="18" height="7" rx="1.5"/><path d="M7 6.5h.01M7 17.5h.01"/>',
    download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
    history: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5M12 7v5l3 2"/>',
    swap: '<path d="M7 7h13l-3-3M17 17H4l3 3"/>', lock: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    sparkle: '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5 18 18M6 18l2.5-2.5M15.5 8.5 18 6"/>',
  };
  document.body.insertAdjacentHTML('afterbegin', '<svg width="0" height="0" style="position:absolute" aria-hidden="true">' +
    Object.entries(P).map(([k, v]) => `<symbol id="i-${k}" viewBox="0 0 24 24">${v}</symbol>`).join('') + '</svg>');
  const icon = (n, c = '') => `<svg class="icon ${c}" aria-hidden="true"><use href="#i-${n}"/></svg>`;
  const T = (en, vi) => `<span data-vi="${vi}">${en}</span>`;
  window.icon = icon; window.T = T;
  window.glyph = (s = 24) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" aria-hidden="true"><rect x="1" y="7" width="7" height="10" rx=".5" fill="var(--dev)"/><rect x="16" y="7" width="7" height="10" rx=".5" fill="var(--test)"/><rect x="9.5" y="4" width="5" height="16" rx=".5" fill="var(--ink)"/></svg>`;
  const root = document.documentElement; const q = new URLSearchParams(location.search);

  /* Theme: light | dark | system (follows the OS, live). */
  const mq = matchMedia('(prefers-color-scheme: dark)');
  let mode = q.get('theme') || localStorage.getItem('dh-theme') || 'system';
  const paintTheme = () => { root.dataset.theme = mode === 'system' ? (mq.matches ? 'dark' : 'light') : mode;
    document.querySelectorAll('[data-theme-set]').forEach(b => b.classList.toggle('on', b.dataset.themeSet === mode)); };
  mq.addEventListener('change', paintTheme);

  /* Language: EN | VI. Elements carry English as content and Vietnamese in data-vi. */
  let lang = q.get('lang') || localStorage.getItem('dh-lang') || 'en';
  const applyLang = (scope = document) => {
    root.lang = lang;
    scope.querySelectorAll('[data-vi]').forEach(el => { if (el.dataset.en === undefined) el.dataset.en = el.innerHTML; el.innerHTML = lang === 'vi' ? el.dataset.vi : el.dataset.en; });
    scope.querySelectorAll('[data-ph-vi]').forEach(el => { if (el.dataset.phEn === undefined) el.dataset.phEn = el.placeholder; el.placeholder = lang === 'vi' ? el.dataset.phVi : el.dataset.phEn; });
    document.querySelectorAll('[data-lang-set]').forEach(b => b.classList.toggle('on', b.dataset.langSet === lang));
  };
  window.applyLang = applyLang;

  /* Rail: the person signed in (data-me="Name|email|AB|role"), their invitations and devices. No Machines page. */
  window.who = (ini, name, dev, kind = 'dev') => `<span class="who"><span class="av">${ini}</span><b>${name}</b>${dev ? `<span class="at">@</span><span class="m ${kind}">${dev}</span>` : ''}</span>`;
  const rail = document.querySelector('aside.rail');
  if (rail) {
    const a = rail.dataset.active;
    const [meName, meMail, meIni, meRole] = (rail.dataset.me || 'An Tran|an@example.com|AT|owner').split('|');
    const inv = rail.dataset.invites ?? '1';
    const item = (href, key, ic, en, vi, n) => `<a href="${href}" class="item ${a === key ? 'on' : ''}">${icon(ic)}${T(en, vi)}${n ? `<span class="n">${n}</span>` : ''}</a>`;
    const later = (ph, en, vi, tip, tipVi) => `<a href="roadmap.html#p${ph}" class="item" data-tip="${tip}" data-tip-vi="${tipVi}"><span class="ph">${ph}</span>${T(en, vi)}</a>`;
    rail.innerHTML = `
      <a class="brand" href="index.html">${brandLockup(22)}<span class="ver">0.1</span></a>
      <button class="ws" data-pop="tpl-projects" data-tip="Project you are viewing. Agents follow their folder, not this." data-tip-vi="Project bạn đang xem. Agent theo thư mục của nó, không theo nút này.">
        ${rail.dataset.project === 'none' ? `<span class="mark" style="background:none;border:1px dashed var(--line-strong);color:var(--muted)">–</span><span class="grow"><b>${T('No project yet', 'Chưa có project')}</b><span>${T('accept an invitation', 'chấp nhận một lời mời')}</span></span>` : `<span class="mark">SP</span><span class="grow"><b>sample-project</b><span>${T(`${meRole} · 3 users`, `${meRole} · 3 người dùng`)}</span></span>`}${icon('chev', 's')}</button>
      <nav class="nav nav-group" aria-label="MVP">
        ${item('home.html', 'home', 'home', 'Overview', 'Tổng quan')}
        ${item('files.html', 'files', 'files', 'Files', 'Tệp', 'r14')}
        ${item('builds.html', 'builds', 'box', 'Builds', 'Build', '4')}
        ${item('runs.html', 'runs', 'terminal', 'Runs', 'Run', '12')}
        ${item('activity.html', 'activity', 'history', 'Activity', 'Hoạt động')}
        ${item('project-users.html', 'projects', 'layers', 'Projects', 'Dự án', '2')}
      </nav>
      <nav class="nav nav-group" aria-label="You">
        <div class="head"><span class="lbl">${T('You', 'Bạn')}</span></div>
        ${item('invitations.html', 'invitations', 'users', 'Invitations', 'Lời mời', inv === '0' ? '' : inv)}
        ${item('devices.html', 'devices', 'laptop', 'My devices', 'Thiết bị của tôi', '3')}
      </nav>
      <nav class="nav nav-group road" aria-label="Later">
        <div class="head"><span class="lbl">${T('Roadmap', 'Lộ trình')}</span><a href="roadmap.html" data-tip="The whole roadmap" data-tip-vi="Toàn bộ lộ trình">${icon('map', 's')}</a></div>
        ${later(2, 'Team', 'Nhóm', 'Phase 2: teammates, rights per project', 'Phase 2: đồng đội, quyền theo project')}
        ${later(3, 'Apps & API', 'Ứng dụng & API', 'Phase 3: API keys, webhooks', 'Phase 3: API key, webhook')}
        ${later(4, 'Knowledge search', 'Tìm tri thức', 'Phase 4: search across projects', 'Phase 4: tìm xuyên project')}
        ${later(5, 'Harness registry', 'Kho harness', 'Phase 5: harness templates to fork', 'Phase 5: mẫu harness để fork')}
      </nav>
      <div class="rail-foot">
        <div class="row">
          <div class="seg mini" role="group" aria-label="Theme">
            <button data-theme-set="light" data-tip="Light" data-tip-vi="Sáng">${icon('sun', 's')}</button>
            <button data-theme-set="dark" data-tip="Dark" data-tip-vi="Tối">${icon('moon', 's')}</button>
            <button data-theme-set="system" data-tip="Follow the system" data-tip-vi="Theo hệ thống">${icon('system', 's')}</button>
          </div><span class="grow"></span>
          <div class="seg mini" role="group" aria-label="Language"><button data-lang-set="en">EN</button><button data-lang-set="vi">VI</button></div>
        </div>
        <div class="me"><span class="av">${meIni}</span><span class="grow"><b>${meName}</b><span>${meMail}</span></span><a class="btn ghost sm icon-only" href="login.html" data-tip="Sign out" data-tip-vi="Đăng xuất">${icon('right', 's')}</a></div>
      </div>`;
  }
  document.body.insertAdjacentHTML('beforeend', `<template id="tpl-projects">
    <div class="lbl" style="margin-bottom:8px">${T('View project', 'Xem project')}</div>
    <a href="project-users.html" class="pick on"><span class="mark">SP</span><b class="grow">sample-project</b><span class="chip sq xs">owner</span>${icon('check', 's')}</a>
    <a href="project-users.html" class="pick"><span class="mark">FW</span><b class="grow">firmware-tools</b><span class="chip plain xs">member</span></a>
    <a href="project-users.html" class="pick muted">${icon('plus', 's')}${T('New project', 'Tạo project')}</a>
    <p class="xs muted" style="margin-top:10px">${T('Projects you are a member of, with your role in each.', 'Các project bạn là thành viên, kèm vai trò của bạn.')}</p></template>
  <template id="tpl-kinds">
    <b>${T('Where does a file go?', 'File vào mục nào?')}</b>
    <p class="xs muted" style="margin:6px 0 8px">${T('Decided by what the person means, not by the file type. The agent proposes, you confirm, the server checks.', 'Quyết định theo ý người nói, không theo đuôi file. Agent đề xuất, bạn xác nhận, server kiểm tra.')}</p>
    <table class="tbl mini"><tbody>
      <tr><td class="xs">${T('Clear intent', 'Ý rõ ràng')}</td><td class="xs muted">“${T('push the logs of this test', 'push log của lần test này')}”</td><td class="mono xs">push_run</td></tr>
      <tr><td class="xs">${T('Mixed folder', 'Thư mục lẫn lộn')}</td><td class="xs muted">${T('agent splits it and shows the plan', 'agent tách ra và hiện kế hoạch')}</td><td class="mono xs">dry_run</td></tr>
      <tr><td class="xs">${T('Unclear', 'Không rõ')}</td><td class="xs muted">${T('agent asks you; never guesses', 'agent hỏi bạn; không đoán')}</td><td class="mono xs">—</td></tr>
      <tr><td class="xs">${T('Wrong kind', 'Sai loại')}</td><td class="xs muted">${T('server refuses, says which tool fits', 'server từ chối, chỉ tool đúng')}</td><td class="mono xs">409</td></tr>
    </tbody></table></template>
  <template id="tpl-agents">
    <div class="lbl" style="margin-bottom:8px">${T('Connected agents', 'Agent đang kết nối')}</div>
    <table class="tbl mini"><tbody>
      <tr><td><span class="m dev">dev-pc</span></td><td class="xs"><code>D:\\src\\sample-project</code><br><span class="muted">→ sample-project · ${T('2 min ago', '2 phút trước')}</span></td><td><button class="btn ghost sm" data-tip="Revoke this agent's access" data-tip-vi="Thu hồi quyền của agent này">${T('Disconnect', 'Ngắt')}</button></td></tr>
      <tr><td><span class="m test">test-pc</span></td><td class="xs"><code>C:\\bench\\sample-project</code><br><span class="muted">→ sample-project · ${T('now', 'vừa xong')}</span></td><td><button class="btn ghost sm">${T('Disconnect', 'Ngắt')}</button></td></tr>
    </tbody></table>
    <div class="steps">
      <span><b>1</b><code>claude mcp add dev-hub https://hub.example.com/mcp</code></span>
      <span><b>2</b>${T('Run <code>/mcp</code>, sign in in the browser', 'Chạy <code>/mcp</code>, đăng nhập trên trình duyệt')}</span>
      <span><b>3</b>${T('In the folder: <code>/dev-hub:bind sample-project</code> writes <code>.dev-hub.json</code>', 'Trong thư mục: <code>/dev-hub:bind sample-project</code> tạo file <code>.dev-hub.json</code>')}</span>
    </div></template>`);

  document.addEventListener('click', e => {
    const th = e.target.closest('[data-theme-set]'); if (th) { mode = th.dataset.themeSet; localStorage.setItem('dh-theme', mode); paintTheme(); }
    const lg = e.target.closest('[data-lang-set]'); if (lg) { lang = lg.dataset.langSet; localStorage.setItem('dh-lang', lang); applyLang(); }
  });

  /* Tooltip: hover or keyboard focus; short text only. */
  const tip = document.createElement('div'); tip.className = 'tip'; tip.setAttribute('role', 'tooltip'); document.body.appendChild(tip);
  const showTip = el => {
    const txt = (lang === 'vi' && el.dataset.tipVi) || el.dataset.tip; if (!txt) return;
    tip.innerHTML = txt; tip.classList.add('show');
    const r = el.getBoundingClientRect(); const t = tip.getBoundingClientRect();
    let x = r.left + r.width / 2 - t.width / 2; x = Math.max(8, Math.min(x, innerWidth - t.width - 8));
    let y = r.top - t.height - 8; if (y < 8) y = r.bottom + 8;
    tip.style.left = x + 'px'; tip.style.top = y + 'px';
  };
  const hideTip = () => tip.classList.remove('show');
  document.addEventListener('mouseover', e => { const el = e.target.closest('[data-tip]'); el ? showTip(el) : hideTip(); });
  document.addEventListener('focusin', e => { const el = e.target.closest('[data-tip]'); el ? showTip(el) : hideTip(); });
  document.addEventListener('scroll', hideTip, true);

  /* Click details: [data-pop] opens a popover near the element; [data-drawer] opens a side drawer. */
  let pop = null, drawer = null;
  const closeAll = () => { pop && pop.remove(); pop = null; drawer && drawer.remove(); drawer = null; };
  window.openPop = (tplId, anchor) => {
    closeAll(); hideTip();
    const tpl = document.getElementById(tplId); if (!tpl) return;
    pop = document.createElement('div'); pop.className = 'pop'; pop.setAttribute('role', 'dialog');
    pop.innerHTML = `<button class="btn ghost sm icon-only x" aria-label="Close" data-close-pop>${icon('x', 's')}</button>`;
    pop.appendChild(tpl.content.cloneNode(true)); document.body.appendChild(pop); applyLang(pop);
    const r = anchor.getBoundingClientRect(); const p = pop.getBoundingClientRect();
    let x = r.left; x = Math.max(12, Math.min(x, innerWidth - p.width - 12));
    let y = r.bottom + 8; if (y + p.height > innerHeight - 12) y = Math.max(12, r.top - p.height - 8);
    pop.style.left = x + 'px'; pop.style.top = y + 'px';
  };
  window.openDrawer = tplId => {
    closeAll(); hideTip();
    const tpl = document.getElementById(tplId); if (!tpl) return;
    drawer = document.createElement('aside'); drawer.className = 'drawer'; drawer.setAttribute('role', 'dialog');
    drawer.appendChild(tpl.content.cloneNode(true)); document.body.appendChild(drawer); applyLang(drawer);
  };
  document.addEventListener('click', e => {
    if (e.target.closest('[data-close-pop]')) { closeAll(); return; }
    const p = e.target.closest('[data-pop]'); if (p) { e.preventDefault(); openPop(p.dataset.pop, p); return; }
    const d = e.target.closest('[data-drawer]'); if (d) { e.preventDefault(); openDrawer(d.dataset.drawer); return; }
    if ((pop && !pop.contains(e.target)) || (drawer && !drawer.contains(e.target))) closeAll();
    const o = e.target.closest('[data-open]'); if (o) document.getElementById(o.dataset.open).classList.remove('hidden');
    const c = e.target.closest('[data-close]'); if (c) c.closest('.overlay').classList.add('hidden');
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') { closeAll(); document.querySelectorAll('.overlay').forEach(o => o.classList.add('hidden')); } });

  /* Tabs: [data-tab] buttons switch [data-pane] blocks; ?tab= picks one. */
  const tabs = document.querySelectorAll('[data-tab]');
  const showTab = k => { tabs.forEach(b => b.classList.toggle('on', b.dataset.tab === k)); document.querySelectorAll('[data-pane]').forEach(p => p.classList.toggle('hidden', !p.dataset.pane.split(',').includes(k))); };
  tabs.forEach(b => b.addEventListener('click', () => showTab(b.dataset.tab)));
  if (tabs.length) showTab(q.get('tab') || tabs[0].dataset.tab);

  /* Mockup states (not product): body[data-states]; [data-state="a,b"] shows in those states. */
  const states = (document.body.dataset.states || '').split(',').map(s => s.trim()).filter(Boolean);
  if (states.length) {
    const bar = document.createElement('div'); bar.className = 'mockbar'; bar.innerHTML = '<span>Mockup state</span>';
    const set = s => { document.querySelectorAll('[data-state]').forEach(el => el.classList.toggle('hidden', !el.dataset.state.split(',').map(x => x.trim()).includes(s)));
      bar.querySelectorAll('button:not([data-brand])').forEach(b => b.classList.toggle('on', b.textContent === s)); };
    states.forEach(s => { const b = document.createElement('button'); b.textContent = s; b.onclick = () => set(s); bar.appendChild(b); });
    document.body.appendChild(bar); set(q.get('state') || states[0]);
  }
  paintTheme(); applyLang();
})();
