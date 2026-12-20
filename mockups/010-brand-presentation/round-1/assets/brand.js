/* Brand lab (mockup 010): the one place that draws the product name, so every page can flip between options.
   Pages call brandLockup(size) for the glyph + name, or carry <span data-brand-lockup="22">.
   The option lives in ?brand=now|a|b|c|d (kept in localStorage), the favicon in ?fav=bars|tile.
   Plain-text uses of the name ("Dev Hub" in titles, dialogs, footers) are fixed text in the pages. */
(function () {
  const OPTIONS = {
    now: { label: 'Now', note: 'dev-hub · mono, hyphen (what ships today)' },
    a:   { label: 'A', note: 'Dev Hub · sans, semibold' },
    b:   { label: 'B', note: 'Dev Hub · two tone (Dev = the dev side)' },
    c:   { label: 'C', note: 'DEV HUB · tracked capitals' },
    d:   { label: 'D', note: 'DEV / HUB · stacked' },
  };
  const q = new URLSearchParams(location.search);
  const pick = (param, store, allowed, fallback) => {
    const v = q.get(param) || localStorage.getItem(store);
    return allowed.includes(v) ? v : fallback;
  };
  const current = () => pick('brand', 'dh-brand', Object.keys(OPTIONS), 'a');
  const currentFav = () => pick('fav', 'dh-fav', ['bars', 'tile'], 'bars');
  if (q.get('brand')) localStorage.setItem('dh-brand', current());
  if (q.get('fav')) localStorage.setItem('dh-fav', currentFav());

  /* The same three blocks as the shipped glyph: dev (teal), hub (ink), test (orange). */
  const glyph = (s = 22) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" aria-hidden="true"><rect x="1" y="7" width="7" height="10" rx=".5" fill="var(--dev)"/><rect x="16" y="7" width="7" height="10" rx=".5" fill="var(--test)"/><rect x="9.5" y="4" width="5" height="16" rx=".5" fill="var(--ink)"/></svg>`;

  const name = (key) => ({
    now: '<b class="bn now">dev-hub</b>',
    a: '<b class="bn a">Dev Hub</b>',
    b: '<b class="bn b"><i>Dev</i> Hub</b>',
    c: '<b class="bn c">DEV HUB</b>',
    d: '<b class="bn d"><span>DEV</span><span>HUB</span></b>',
  }[key]);

  window.brandOptions = OPTIONS;
  window.brandLockup = (size = 22, key = current()) => glyph(size) + name(key);

  /* Favicons are fixed colours: a tab bar cannot read CSS variables. */
  const FAVICONS = {
    bars: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="1" y="7" width="7" height="10" fill="#0A7C83"/><rect x="9.5" y="4" width="5" height="16" fill="#16171A"/><rect x="16" y="7" width="7" height="10" fill="#C24A17"/></svg>',
    tile: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect width="24" height="24" rx="4.5" fill="#16171A"/><rect x="4" y="8.2" width="4.4" height="7.6" fill="#45C7C3"/><rect x="9.8" y="5.4" width="4.4" height="13.2" fill="#F4F2EC"/><rect x="15.6" y="8.2" width="4.4" height="7.6" fill="#FF8048"/></svg>',
  };
  window.brandFaviconSvg = (kind = currentFav()) => FAVICONS[kind];
  window.brandFaviconUri = (kind = currentFav()) => 'data:image/svg+xml,' + encodeURIComponent(FAVICONS[kind]);

  /* Tab: title keeps its page, the product name is the last part; the favicon follows ?fav=. */
  document.title = document.title.replace(/(Dev Hub|dev-hub)\s*$/, current() === 'now' ? 'dev-hub' : 'Dev Hub');
  const link = document.querySelector('link[rel~="icon"]') || document.head.appendChild(Object.assign(document.createElement('link'), { rel: 'icon' }));
  link.type = 'image/svg+xml';
  link.href = window.brandFaviconUri();

  document.querySelectorAll('[data-brand-lockup]').forEach((el) => {
    el.outerHTML = `<span class="bl">${window.brandLockup(Number(el.dataset.brandLockup) || 22)}</span>`;
  });

  /* Floating switcher: only in the mockup, never in the product. */
  if (!document.querySelector('.brand-switch') && !document.documentElement.hasAttribute('data-no-switch')) {
    const box = document.createElement('div');
    box.className = 'brand-switch';
    const group = (label, items, active, attr) => `<span class="bs-l">${label}</span>` +
      items.map(([k, text, tip]) => `<button type="button" class="${k === active ? 'on' : ''}" data-${attr}="${k}" title="${tip || ''}">${text}</button>`).join('');
    box.innerHTML =
      group('Name', Object.entries(OPTIONS).map(([k, o]) => [k, o.label, o.note]), current(), 'bset') +
      '<span class="bs-sep"></span>' +
      group('Icon', [['bars', 'Bars', 'The shipped glyph, transparent'], ['tile', 'Tile', 'The glyph on an ink tile']], currentFav(), 'fset');
    box.addEventListener('click', (e) => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.bset) localStorage.setItem('dh-brand', b.dataset.bset);
      if (b.dataset.fset) localStorage.setItem('dh-fav', b.dataset.fset);
      const url = new URL(location.href); url.searchParams.delete('brand'); url.searchParams.delete('fav');
      location.href = url.toString();
    });
    document.body.appendChild(box);
  }
})();
