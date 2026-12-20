/* Brand lab (mockup 010, round 4): the Baton mark is chosen; this round explores the LETTERING of "DevHub".
   Keys: now, r3 (round 3's lettering), f1..f8 (eight typefaces, same plain lockup), t1..t6 (six treatments built on Syne).
   Pages call brandLockup(size) for mark + name (a treatment may carry the mark inside the word), or carry <span data-brand-lockup="22">.
   The mark draws with the page's own tokens (--dev teal, --ink, --test orange), so it follows light and dark. */
(function () {
  /* Baton: an H whose legs run offset, like two runners at a handoff; the ink baton is passed between them. */
  const BATON = '<rect x="4" y="3" width="8" height="21" rx="4" fill="var(--dev)"/><rect x="20" y="8" width="8" height="21" rx="4" fill="var(--test)"/>' +
    '<path d="M8.5 19.5L23.5 12.5" stroke="var(--ink)" stroke-width="5.4" stroke-linecap="round"/>';
  /* The same Baton drawn as a capital H for use inside a word: the legs are a letter's width apart, less offset and a flatter baton than the icon so the word still reads "DevHub". */
  const BATON_H = '<rect x="2" y="3" width="10" height="23" rx="5" fill="var(--dev)"/><rect x="28" y="6" width="10" height="23" rx="5" fill="var(--test)"/>' +
    '<path d="M8 19.5L32 14" stroke="var(--ink)" stroke-width="6" stroke-linecap="round"/>';
  const NOW = '<rect x="1" y="7" width="7" height="10" fill="var(--dev)"/><rect x="16" y="7" width="7" height="10" fill="var(--test)"/><rect x="9.5" y="4" width="5" height="16" fill="var(--ink)"/>';

  const META = {
    now: { label: 'Now', name: 'Shipped today', note: 'Three bars, `dev-hub` in mono.' },
    r3:  { label: 'R3',  name: 'Round 3 (Syne)', note: 'The Baton lockup of round 3: Syne ExtraBold, one ink.' },
    f1: { label: 'F1', name: 'Syne ExtraBold',          note: 'Wide, a little odd, heavy: the round 3 face.' },
    f2: { label: 'F2', name: 'Anybody Black, extended',  note: 'The widest and heaviest: the letters stretch like a track.' },
    f3: { label: 'F3', name: 'Unbounded Black',          note: 'Round, wide, friendly; lowercase.' },
    f4: { label: 'F4', name: 'Archivo Black, expanded',  note: 'A sports-number face: sturdy capitals, a test-bench label.' },
    f5: { label: 'F5', name: 'Dela Gothic One',          note: 'Very heavy with sharp counters: a poster face.' },
    f6: { label: 'F6', name: 'Krona One',                note: 'Wide and calm, a little 1960s space programme.' },
    f7: { label: 'F7', name: 'Bricolage Grotesque, condensed', note: 'Narrow with ink traps: the most characterful grotesque.' },
    f8: { label: 'F8', name: 'Fraunces Black, soft',     note: 'A heavy, soft serif: the one that surprises next to a dev tool.' },
    t1: { label: 'T1', name: 'The H is the mark',        note: 'The H of the name is the Baton itself: no separate icon, the word carries it.' },
    t2: { label: 'T2', name: 'Offset words',             note: '"Dev" sits high and "Hub" low, like the two legs; teal and orange.' },
    t3: { label: 'T3', name: 'Stacked, extended',        note: 'T4 in the widest face (Anybody): two heavy extended lines, the second pushed right.' },
    t4: { label: 'T4', name: 'Stacked and offset',       note: '"Dev" over "Hub", the second line pushed right like the second leg; the mark beside it.' },
    t5: { label: 'T5', name: 'The baton between',        note: 'A baton-shaped slash passes between "Dev" and "Hub" inside the word.' },
    t6: { label: 'T6', name: 'H is the mark, extended',  note: 'T1 in the widest face (Anybody): the word stretches, the Baton is its H.' },
  };
  const KEYS = Object.keys(META);

  const q = new URLSearchParams(location.search);
  const current = () => { const v = q.get('brand') || localStorage.getItem('dh-brand-4'); return KEYS.includes(v) ? v : 't1'; };
  if (q.get('brand')) localStorage.setItem('dh-brand-4', current());

  const svg = (cls, size, shapes, view = '0 0 32 32') => `<svg class="${cls}" width="${size}" height="${size}" viewBox="${view}" aria-hidden="true">${shapes}</svg>`;
  const mark = (key, size = 22) => key === 'now' ? svg('mk', size, NOW, '0 0 24 24') : svg('mk', size, BATON);

  const FACE_WORD = { f1: 'DevHub', f2: 'DevHub', f3: 'devhub', f4: 'DEVHUB', f5: 'DevHub', f6: 'DevHub', f7: 'DevHub', f8: 'DevHub' };
  const word = (key) => {
    if (key === 'now') return '<b class="bn now">dev-hub</b>';
    if (key === 'r3') return '<b class="bn ff f1">DevHub</b>';
    if (FACE_WORD[key]) return `<b class="bn ff ${key}">${FACE_WORD[key]}</b>`;
    return ({
      t1: `<b class="bn tt t1">Dev${svg('hmark', 22, BATON_H, '0 0 40 32')}ub</b>`,
      t2: '<b class="bn tt t2"><span class="o1">Dev</span><span class="o2">Hub</span></b>',
      t3: '<b class="bn tt t4 t3"><span>Dev</span><span>Hub</span></b>',
      t4: '<b class="bn tt t4"><span>Dev</span><span>Hub</span></b>',
      t5: '<b class="bn tt t5"><span class="o1">Dev</span><i class="baton"></i><span class="o2">Hub</span></b>',
      t6: `<b class="bn tt t1 t6">Dev${svg('hmark', 22, BATON_H, '0 0 40 32')}ub</b>`,
    })[key];
  };
  /* The T1 word carries the mark as its H, so its lockup is the word alone. */
  const lockup = (size = 22, key = current()) => (key === 't1' || key === 't6') ? word(key) : mark(key, size) + word(key);

  /* A favicon is read outside the page, so it carries its own colours; it follows the browser's theme. */
  const PALETTE = { light: '--dev:#0A7C83;--ink:#16171A;--test:#C24A17', dark: '--dev:#45C7C3;--ink:#ECEAE3;--test:#FF8048' };
  const favSvg = (key, mode = 'auto') => {
    const style = mode === 'auto' ? `<style>:root{${PALETTE.light}}@media (prefers-color-scheme:dark){:root{${PALETTE.dark}}}</style>` : `<style>:root{${PALETTE[mode]}}</style>`;
    const isNow = key === 'now';
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${isNow ? '0 0 24 24' : '0 0 32 32'}">${style}${isNow ? NOW : BATON}</svg>`;
  };

  window.brandMeta = META; window.brandKeys = KEYS; window.brandCurrent = current;
  window.brandMark = mark; window.brandWord = word; window.brandLockup = lockup;
  window.brandFaviconUri = (key = current(), mode = 'auto') => 'data:image/svg+xml,' + encodeURIComponent(favSvg(key, mode));

  if (current() === 'now') document.title = 'dev-hub';
  const link = document.querySelector('link[rel~="icon"]') || document.head.appendChild(Object.assign(document.createElement('link'), { rel: 'icon' }));
  link.type = 'image/svg+xml'; link.href = window.brandFaviconUri();

  document.querySelectorAll('[data-brand-lockup]').forEach((el) => {
    el.outerHTML = `<span class="bl">${lockup(Number(el.dataset.brandLockup) || 22)}</span>`;
  });

  if (!document.querySelector('.brand-switch') && !document.documentElement.hasAttribute('data-no-switch')) {
    const box = document.createElement('div');
    box.className = 'brand-switch';
    box.innerHTML = '<span class="bs-l">Lettering</span><select aria-label="Lettering">' + KEYS.map((k) =>
      `<option value="${k}" ${k === current() ? 'selected' : ''}>${META[k].label} · ${META[k].name}</option>`).join('') + '</select>';
    box.querySelector('select').addEventListener('change', (e) => {
      localStorage.setItem('dh-brand-4', e.target.value);
      const url = new URL(location.href); url.searchParams.delete('brand'); location.href = url.toString();
    });
    document.body.appendChild(box);
  }
})();
