/* DevHub brand lab (mockup 010, round 5): the Baton mark with every lettering of round 4, switched from the mock bar (bottom right).
   Keys: now (what ships), f1..f8 (eight typefaces, plain lockup), t1..t8 (eight treatments). The default is T2, the owner's approved pick (2026-12-21).
   brandLockup(size) draws mark + name; a lockup re-draws in place when the choice changes (no reload, so the page keeps its state).
   The mark draws with the page's own tokens (--dev teal, --ink, --test orange), so it follows light and dark. */
(function () {
  const BATON = '<rect x="4" y="3" width="8" height="21" rx="4" fill="var(--dev)"/><rect x="20" y="8" width="8" height="21" rx="4" fill="var(--test)"/>' +
    '<path d="M8.5 19.5L23.5 12.5" stroke="var(--ink)" stroke-width="5.4" stroke-linecap="round"/>';
  /* The Baton drawn as a capital H for use inside a word: the legs a letter's width apart, less offset and a flatter baton than the icon, so the word still reads "DevHub". */
  const BATON_H = '<rect x="2" y="3" width="10" height="23" rx="5" fill="var(--dev)"/><rect x="28" y="6" width="10" height="23" rx="5" fill="var(--test)"/>' +
    '<path d="M8 19.5L32 14" stroke="var(--ink)" stroke-width="6" stroke-linecap="round"/>';
  const NOW = '<rect x="1" y="7" width="7" height="10" fill="var(--dev)"/><rect x="16" y="7" width="7" height="10" fill="var(--test)"/><rect x="9.5" y="4" width="5" height="16" fill="var(--ink)"/>';

  const META = {
    now: { label: 'Now', name: 'Shipped today', note: 'Three bars, dev-hub in mono.' },
    f1: { label: 'F1', name: 'Syne ExtraBold', note: 'Wide, a little odd, heavy.' },
    f2: { label: 'F2', name: 'Anybody Black, extended', note: 'The widest and heaviest.' },
    f3: { label: 'F3', name: 'Unbounded Black', note: 'Round, wide, friendly; lowercase.' },
    f4: { label: 'F4', name: 'Archivo Black, expanded', note: 'Sturdy capitals, a test-bench label.' },
    f5: { label: 'F5', name: 'Dela Gothic One', note: 'Very heavy, sharp counters: a poster face.' },
    f6: { label: 'F6', name: 'Krona One', note: 'Wide and calm.' },
    f7: { label: 'F7', name: 'Bricolage Grotesque, condensed', note: 'Narrow, with ink traps.' },
    f8: { label: 'F8', name: 'Fraunces Black, soft', note: 'A heavy, soft serif.' },
    t1: { label: 'T1', name: 'The H is the mark', note: 'Syne; the H of the name is the Baton, no separate icon.' },
    t2: { label: 'T2', name: 'Offset words', note: 'Syne; "Dev" high in teal, "Hub" low in orange. APPROVED.' },
    t3: { label: 'T3', name: 'Stacked, extended', note: 'Anybody; two lines, the second pushed right.' },
    t4: { label: 'T4', name: 'Stacked and offset', note: 'Syne; two lines, the second pushed right.' },
    t5: { label: 'T5', name: 'The baton between', note: 'Syne; a baton-shaped slash between the words.' },
    t6: { label: 'T6', name: 'H is the mark, extended', note: 'Anybody; the Baton is the H.' },
    t7: { label: 'T7', name: 'Stacked, serif', note: 'New: T4 in the soft serif of F8.' },
    t8: { label: 'T8', name: 'H is the mark, serif', note: 'New: T1 in the soft serif of F8.' },
  };
  const KEYS = Object.keys(META);
  const OWN = new Set(['t1', 't6', 't8']); // the word carries the mark: no separate icon
  const FACE_WORD = { f1: 'DevHub', f2: 'DevHub', f3: 'devhub', f4: 'DEVHUB', f5: 'DevHub', f6: 'DevHub', f7: 'DevHub', f8: 'DevHub' };

  const q = new URLSearchParams(location.search);
  const STORE = 'dh-brand-5b'; // 5b: the earlier default (F8) saved under dh-brand-5 must not override the approved T2
  let key = (() => { const v = q.get('brand') || localStorage.getItem(STORE); return KEYS.includes(v) ? v : 't2'; })();
  const BASE_TITLE = document.title;

  const svg = (cls, size, shapes, view = '0 0 32 32') => `<svg class="${cls}" width="${size}" height="${size}" viewBox="${view}" aria-hidden="true">${shapes}</svg>`;
  const mark = (k, size) => k === 'now' ? svg('mk', size, NOW, '0 0 24 24') : svg('mk', size, BATON);
  const hmark = () => svg('hmark', 22, BATON_H, '0 0 40 32');
  const word = (k) => {
    if (k === 'now') return '<b class="bn now">dev-hub</b>';
    if (FACE_WORD[k]) return `<b class="bn ff ${k}">${FACE_WORD[k]}</b>`;
    return ({
      t1: `<b class="bn tt t1">Dev${hmark()}ub</b>`,
      t2: '<b class="bn tt t2"><span class="o1">Dev</span><span class="o2">Hub</span></b>',
      t3: '<b class="bn tt t4 t3"><span>Dev</span><span>Hub</span></b>',
      t4: '<b class="bn tt t4"><span>Dev</span><span>Hub</span></b>',
      t5: '<b class="bn tt t5"><span class="o1">Dev</span><i class="baton"></i><span class="o2">Hub</span></b>',
      t6: `<b class="bn tt t1 t6">Dev${hmark()}ub</b>`,
      t7: '<b class="bn tt t4 t7"><span>Dev</span><span>Hub</span></b>',
      t8: `<b class="bn tt t1 t8">Dev${hmark()}ub</b>`,
    })[k];
  };
  const lockup = (size = 22, k = key) => `<span class="bl" data-lockup="${size}">${OWN.has(k) ? word(k) : mark(k, size) + word(k)}</span>`;
  window.brandLockup = (size = 22) => lockup(size);

  /* A favicon is read outside the page, so it carries its own colours and follows the browser's theme. */
  const favicon = (k) => {
    const isNow = k === 'now';
    const svgText = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${isNow ? '0 0 24 24' : '0 0 32 32'}"><style>:root{--dev:#0A7C83;--ink:#16171A;--test:#C24A17}@media (prefers-color-scheme:dark){:root{--dev:#45C7C3;--ink:#ECEAE3;--test:#FF8048}}</style>${isNow ? NOW : BATON}</svg>`;
    return 'data:image/svg+xml,' + encodeURIComponent(svgText);
  };
  const link = document.querySelector('link[rel~="icon"]') || document.head.appendChild(Object.assign(document.createElement('link'), { rel: 'icon' }));
  link.type = 'image/svg+xml';

  function apply() {
    document.title = key === 'now' ? 'dev-hub' : BASE_TITLE;
    link.href = favicon(key);
    [...document.querySelectorAll('[data-lockup], [data-brand-lockup]')].forEach((el) => {
      el.outerHTML = lockup(Number(el.dataset.lockup || el.dataset.brandLockup) || 22);
    });
    document.querySelectorAll('.mockbar button[data-brand]').forEach((b) => b.classList.toggle('on', b.dataset.brand === key));
  }

  /* The switcher lives in the mock bar (bottom right), as two more rows: faces F, treatments T. A page without that bar gets one. */
  function mountBar() {
    let bar = document.querySelector('.mockbar');
    if (!bar) { bar = document.createElement('div'); bar.className = 'mockbar'; document.body.appendChild(bar); }
    const row = (label, keys) => {
      if (bar.childElementCount) bar.appendChild(Object.assign(document.createElement('span'), { className: 'mb-break' }));
      bar.appendChild(Object.assign(document.createElement('span'), { className: 'mb-l', textContent: label }));
      keys.forEach((k) => {
        const b = document.createElement('button');
        b.type = 'button'; b.dataset.brand = k; b.textContent = META[k].label; b.title = `${META[k].name}: ${META[k].note}`;
        b.onclick = () => { key = k; localStorage.setItem(STORE, k); apply(); };
        bar.appendChild(b);
      });
    };
    row('Face', ['now', 'f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'f8']);
    row('Treatment', ['t1', 't2', 't3', 't4', 't5', 't6', 't7', 't8']);
    apply();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mountBar); else mountBar();
  apply(); // the placeholders and the title, before the bar exists
})();
