/* Brand lab (mockup 010, round 3): six new marks with their own lettering, drawn from the product's own story.
   Pages call brandLockup(size) for mark + name, or carry <span data-brand-lockup="22">.
   The option lives in ?brand=now|prev|c1..c6 (kept in localStorage). The mark draws with the page's own tokens
   (--dev teal, --ink, --test orange), so it follows light and dark with no second file. */
(function () {
  /* The story every mark tells: the dev side (teal) hands to the hub (ink), the hub hands to the test side (orange). */
  const SHAPES = {
    /* c1 Baton: an H whose two legs run offset, like two runners at the handoff; the ink baton is passed between them. */
    c1: '<rect x="4" y="3" width="8" height="21" rx="4" fill="var(--dev)"/><rect x="20" y="8" width="8" height="21" rx="4" fill="var(--test)"/>' +
        '<path d="M8.5 19.5L23.5 12.5" stroke="var(--ink)" stroke-width="5.4" stroke-linecap="round"/>',
    /* c2 Loop: dev to test and back to dev; the hub sits where the loop crosses. */
    c2: '<path d="M16 16C21 9.4 28.5 9.4 28.5 16C28.5 22.6 21 22.6 16 16" fill="none" stroke="var(--test)" stroke-width="4.2" stroke-linecap="round"/>' +
        '<path d="M16 16C11 9.4 3.5 9.4 3.5 16C3.5 22.6 11 22.6 16 16" fill="none" stroke="var(--dev)" stroke-width="4.2" stroke-linecap="round"/>' +
        '<circle cx="16" cy="16" r="3.5" fill="var(--ink)"/>',
    /* c3 Strata: revision, build, run: the lineage as three steps going down. */
    c3: '<rect x="2" y="4" width="17" height="7" fill="var(--dev)"/><rect x="7.5" y="12.5" width="17" height="7" fill="var(--ink)"/><rect x="13" y="21" width="17" height="7" fill="var(--test)"/>',
    /* c4 Cursor: brackets around the cursor an agent types into the shared memory. */
    c4: '<path d="M11.5 5H6.5V27H11.5" fill="none" stroke="var(--dev)" stroke-width="3.6"/><path d="M20.5 5H25.5V27H20.5" fill="none" stroke="var(--test)" stroke-width="3.6"/>' +
        '<rect class="mk-cursor" x="13.4" y="9.5" width="5.2" height="13" fill="var(--ink)"/>',
    /* c5 Seal: the stamp of a logbook; a disc split dev | test around one ink point. */
    c5: '<circle cx="16" cy="16" r="14.6" fill="none" stroke="var(--ink)" stroke-width="1.5"/>' +
        '<g transform="rotate(-35 16 16)"><path d="M16 5.5a10.5 10.5 0 0 0 0 21z" fill="var(--dev)"/><path d="M16 5.5a10.5 10.5 0 0 1 0 21z" fill="var(--test)"/></g>' +
        '<rect x="12.4" y="12.4" width="7.2" height="7.2" transform="rotate(45 16 16)" fill="var(--ink)"/>',
    /* c6 Port: the hex head of a bolt on a test rig, and a node of a network; a port on each side, the hub as its core. */
    c6: '<path d="M16 3L5 9.5V22.5L16 29" fill="none" stroke="var(--dev)" stroke-width="3.8"/><path d="M16 3L27 9.5V22.5L16 29" fill="none" stroke="var(--test)" stroke-width="3.8"/>' +
        '<circle cx="16" cy="16" r="3.8" fill="var(--ink)"/>',
    /* the marks of the earlier rounds, for comparison */
    now: '<rect x="1" y="7" width="7" height="10" fill="var(--dev)"/><rect x="16" y="7" width="7" height="10" fill="var(--test)"/><rect x="9.5" y="4" width="5" height="16" fill="var(--ink)"/>',
  };
  SHAPES.prev = SHAPES.now;
  /* Marks that need a simpler drawing as a favicon (16 px): the seal loses its ring and the disc grows. */
  const FAV_SHAPES = {
    c5: '<g transform="rotate(-35 16 16)"><path d="M16 2a14 14 0 0 0 0 28z" fill="var(--dev)"/><path d="M16 2a14 14 0 0 1 0 28z" fill="var(--test)"/></g><rect x="12" y="12" width="8" height="8" transform="rotate(45 16 16)" fill="var(--ink)"/>',
  };
  const VIEW = { now: '0 0 24 24', prev: '0 0 24 24' };

  const META = {
    now:  { label: 'Now',  name: 'Shipped today', idea: 'Three bars, `dev-hub` in mono.' },
    prev: { label: 'B4',   name: 'Round 2, B4', idea: 'The three bars, `DevHub` with the teal to orange gradient.' },
    c1: { label: '1', name: 'Baton',  fonts: 'Syne ExtraBold', idea: 'An H whose legs run offset, like two runners at a relay handoff; the ink baton is the thing being passed. Dev hands over, test receives: the hub is the handoff.' },
    c2: { label: '2', name: 'Loop',   fonts: 'Unbounded SemiBold', idea: 'Dev to test and back to dev: the loop the product exists for (push a build, read the run, fix, push again). The hub is the point where the loop crosses itself.' },
    c3: { label: '3', name: 'Strata', fonts: 'Big Shoulders Display ExtraBold', idea: 'Revision, build, run: the lineage as three steps going down. Square, industrial, like a label on a test bench.' },
    c4: { label: '4', name: 'Cursor', fonts: 'Space Mono Bold', idea: 'Two brackets around a cursor: what an agent types into the shared memory. The cursor may blink on screen; at rest it is a block.' },
    c5: { label: '5', name: 'Seal',   fonts: 'Instrument Serif, with an italic Hub', idea: 'The stamp of a logbook: a disc split dev | test around one ink point. The serif keeps the quiet of a field notebook next to the code.' },
    c6: { label: '6', name: 'Port',   fonts: 'Chakra Petch Bold', idea: 'The hex head of a bolt on a test rig, and a node of a network. A port on each side, the hub as its core.' },
  };

  const q = new URLSearchParams(location.search);
  const KEYS = Object.keys(META);
  const current = () => { const v = q.get('brand') || localStorage.getItem('dh-brand-3'); return KEYS.includes(v) ? v : 'c1'; };
  if (q.get('brand')) localStorage.setItem('dh-brand-3', current());

  const mark = (key, size = 22) => `<svg class="mk" width="${size}" height="${size}" viewBox="${VIEW[key] || '0 0 32 32'}" aria-hidden="true">${SHAPES[key]}</svg>`;

  const word = (key) => ({
    now:  '<b class="bn now">dev-hub</b>',
    prev: '<b class="bn b b4"><i>Dev</i><span>Hub</span></b>',
    c1: '<b class="bn c1">DevHub</b>',
    c2: '<b class="bn c2"><i>dev</i><span>hub</span></b>',
    c3: '<b class="bn c3">DEVHUB</b>',
    c4: '<b class="bn c4">devhub</b>',
    c5: '<b class="bn c5">Dev<em>Hub</em></b>',
    c6: '<b class="bn c6">DEVHUB</b>',
  }[key]);

  /* A favicon is read outside the page, so it carries its own colours. mode: light or dark (fixed, for a drawn tab),
     auto (follows the browser's theme with a media query: what the real file does). */
  const PALETTE = { light: '--dev:#0A7C83;--ink:#16171A;--test:#C24A17', dark: '--dev:#45C7C3;--ink:#ECEAE3;--test:#FF8048' };
  const favSvg = (key, mode = 'auto') => {
    const style = mode === 'auto'
      ? `<style>:root{${PALETTE.light}}@media (prefers-color-scheme:dark){:root{${PALETTE.dark}}}</style>`
      : `<style>:root{${PALETTE[mode]}}</style>`;
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${VIEW[key] || '0 0 32 32'}">${style}${FAV_SHAPES[key] || SHAPES[key]}</svg>`;
  };

  window.brandMeta = META;
  window.brandKeys = KEYS;
  window.brandCurrent = current;
  window.brandMark = mark;
  window.brandWord = word;
  window.brandLockup = (size = 22, key = current()) => mark(key, size) + word(key);
  window.brandFaviconSvg = favSvg;
  window.brandFaviconUri = (key = current(), mode = 'auto') => 'data:image/svg+xml,' + encodeURIComponent(favSvg(key, mode));

  /* Tab: "DevHub - <page>" is written in each page; "Now" shows what ships (the bare old name). */
  if (current() === 'now') document.title = 'dev-hub';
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
    box.innerHTML = '<span class="bs-l">Mark</span>' + KEYS.map((k) =>
      `<button type="button" class="${k === current() ? 'on' : ''}" data-bset="${k}" title="${META[k].name}">${META[k].label}</button>`).join('');
    box.addEventListener('click', (e) => {
      const b = e.target.closest('button'); if (!b) return;
      localStorage.setItem('dh-brand-3', b.dataset.bset);
      const url = new URL(location.href); url.searchParams.delete('brand'); location.href = url.toString();
    });
    document.body.appendChild(box);
  }
})();
