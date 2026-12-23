// G-10. The page scrolls like any page; the model behind it follows the chapter the reader is in: the camera, the train and its load.
(() => {
const { clamp, mix, smooth, run, live } = Motion, W = World, canvas = document.querySelector(".model"), draw = Render(canvas); Motion.reveal("main h1, main h2", "main .tell p, main .tell .paper, main .tell dl > div, main .tell .contact"); if (!draw) return;
const chapters = [...document.querySelectorAll("main > section")], phone = () => innerWidth < 860;
// where the camera looks, how much it sees, from which side, and where the model stands in the window
const VIEW = [[[0, 0.9, 0], 16.6, -0.17, 0.47, 0, -0.235], [[-10, 1.4, -0.3], 8.6, -0.5, 0.42, 0.21, -0.02], [[0, 2, 0], 10.4, 0.42, 0.36, -0.21, -0.02], [[9.8, 1.5, -0.4], 9.0, -0.42, 0.4, 0.21, -0.02], [[4.4, 1.2, 0.6], 12.5, 0.5, 0.52, -0.2, -0.02], [[-10, 1.5, -0.3], 7.6, 0.42, 0.44, 0.21, -0.02], [[0, 2.5, -0.6], 8.6, -0.3, 0.3, -0.21, -0.02], [[0, 0.9, 0], 16.6, 0.17, 0.47, 0, -0.225]];
const STOP = [-3.2, -9.2, 0.9, 9.4, 0.9, -9.2, -9.2, 1.5], DAY = [0.914, 0.902, 0.867], DARK = [0.043, 0.051, 0.059];
const along = (list, k) => { const i = Math.min(list.length - 2, Math.floor(k)), f = k - i, go = (a, b) => (Array.isArray(a) ? a.map((v, n) => go(v, b[n])) : mix(a, b, f)); return go(list[i], list[i + 1]); };
/** A load jumps from one place to another in a small arc. */
const hop = (pieces, from, to, t, big = 1) => { const k = smooth(t); W.move(pieces, mix(from[0], to[0], k), mix(from[1], to[1], k) + Math.sin(k * Math.PI) * 1.5, mix(from[2], to[2], k), mix(from[3] ?? 0, to[3] ?? 0, k), big); };
let was = "";
run(({ y, time }) => {
  let i = chapters.length - 1; while (i > 0 && y < chapters[i].offsetTop) i--; const p = Math.min(chapters.length - 1, i + clamp((y - chapters[i].offsetTop) / chapters[i].offsetHeight)), f = p - i, ride = i + smooth((f - 0.38) / 0.58), night = smooth((p - 6.42) / 0.12), part = (a, b) => clamp((p - a) / (b - a));
  document.documentElement.classList.toggle("dark", p > 6.478);
  // the words of a chapter leave before the header would cross them
  if (live) chapters.forEach((el, n) => { const o = n === chapters.length - 1 ? 1 : 1 - clamp((p - n - 0.29) / 0.11); el.firstElementChild.style.opacity = o; el.firstElementChild.style.visibility = o ? "" : "hidden"; });
  const x = along(STOP, ride), rail = W.T + 0.17, z = 2.4, first = [x - 1.45, rail + 0.4, z, Math.PI / 2], second = [x - 2.85, rail + 0.4, z, Math.PI / 2], gone = [0, -9, 0];
  W.move(W.engine, x, rail, z); W.wagons.forEach((w, n) => W.move(w, x - 1.45 - n * 1.4, rail, z));
  const desk = [-9.3, W.DESK + 0.13, -0.35, 0.25], slot = [-0.05, W.T + 1.5, -1.05, 0], bench = [11.45, W.DESK + 0.13, -0.62, 0.2];
  if (p < 1.6) hop(W.note, desk, first, part(1.08, 1.34)); else hop(W.note, first, [-0.32, W.T + 1.5, -1.0, 0], part(1.98, 2.16), 0.92);
  if (p < 2.6) hop(W.crate, [0.38, W.T + 1.5, -1.05], second, part(2.16, 2.38)); else hop(W.crate, second, bench, part(2.96, 3.1));
  const failed = p > 3.14; if (p < 3.16) W.move(W.log, ...gone); else if (p < 3.6) hop(W.log, [12.3, W.DESK + 0.66, -1.2, 0], first, part(3.18, 3.38)); else hop(W.log, first, [-9.15, W.DESK + 0.16, -0.3, -0.2], part(4.98, 5.16));
  if (p < 3.96) W.move(W.copy, ...gone); else hop(W.copy, first, [0.4, W.T + 2.08, -1.0, 0], part(3.98, 4.18), 0.92);
  const blink = failed && p < 4.9 ? (live ? 0.6 + 0.4 * Math.sin(time * 5) : 1) : 0, knows = smooth(part(5.16, 5.3));
  W.light(W.alarm, failed ? W.C.red : W.C.bone, blink); W.leds.forEach((l, n) => W.light(l, failed && n > 0 ? W.C.red : W.C.leaf, 1)); W.light(W.eye, failed ? W.C.red : W.C.leaf, 1); W.light(W.bulb, W.C.glow, Math.max(knows, night)); W.light(W.lamp, knows > 0.5 ? W.C.glow : W.C.white, knows * 0.6);
  const open = failed ? smooth(part(3.14, 3.24)) : 0; W.set(W.door, 9.15 - 0.8 + Math.cos(open * 0.9) * 0.8, W.door.y, W.door.z + Math.sin(open * 0.9) * 0.8, -open * 0.9); W.move(W.lock, open * -9, 0, 0); W.set(W.eye, 9.68, W.eye.y - open * 9, W.eye.z);
  const [to, size, yaw, pitch, sx, sy] = along(VIEW, ride), aspect = innerWidth / innerHeight, ends = 1 - clamp(Math.min(ride, 7 - ride)), wide = phone() ? mix(1.32, 1.05, 1 - ends) : 1, fit = Math.max(1, mix(0.95, 1.9, ends) / aspect);
  // where words stand the model fades into the plain ground: a whole side of a wide window, the top of a narrow one
  const n = f > 0.5 && i < chapters.length - 1 ? i + 1 : i, told = chapters[n].firstElementChild, t = told.getBoundingClientRect(), far = 9999, ending = n === 0 || n === chapters.length - 1, came = n === i ? 1 : clamp((innerHeight - t.top - innerHeight * 0.1) / (innerHeight * 0.4)), hush = ending ? 0 : smooth(came) * (n === i ? 1 - clamp((f - 0.4) / 0.1) : 1);
  const low = told.lastElementChild.getBoundingClientRect().bottom, box = phone() ? [-far, -far, far, low - 60] : chapters[n].classList.contains("right") ? [t.left + 60, -far, far, far] : [-far, -far, t.right - 60, far];
  const view = { to, size: size * wide * (phone() ? mix(1, 1.72, ends) : fit), box, hush, yaw: yaw - (phone() ? ends * 0.62 : 0) + (live ? Math.sin(time * 0.25) * 0.012 : 0), pitch, x: phone() ? 0 : sx, y: phone() ? -0.24 : sy, ground: DAY.map((v, n) => mix(v, DARK[n], night)), night };
  const key = `${p.toFixed(4)} ${innerWidth} ${innerHeight}`; if (!live && key === was) return; was = key; draw(W.data, view);
});
})();
