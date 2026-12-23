// G-11. Four scenes with the same two sheets: they meet, they lie apart, one old build brings its own sheet back, and they meet again.
(() => {
const { clamp, smooth, mix, live } = Motion, $ = (s) => document.querySelector(s), out = (t, p = 3) => 1 - (1 - clamp(t)) ** p;
Motion.reveal("main h1, main h2", "main .tx, main .contact, main .turns > li, main .own dl > div");
/** Two sheets come from both sides; first the place fits, last the angle, and only then the words are there. */
const meet = (t, long, tilt) => { const far = 1 - out(t / (long * 0.62)), turn = (1 - clamp(t / long)) ** 3, rel = turn * 1.5; return { a: { x: -0.12 * far, y: 1.7 * far, z: 1.3 * far, rz: rel * 0.5, ry: tilt.ry + 0.7 * far, rx: tilt.rx }, b: { x: 0.5 * far, y: -1.6 * far, z: -1.5 * far, rz: -rel * 0.5, ry: tilt.ry - 0.7 * far, rx: tilt.rx }, fit: smooth(1 - (rel + far) / 0.03), power: smooth(t / 0.5) }; };
Sheets($(".open canvas"), $(".open .spot"), [96, 96], [["WAITED", "2 S", "NEEDED", "3.1 S"]], 5.6, (t) => meet(t, 4.9, { ry: -0.2, rx: 0.06 }));
// apart: each shows its own noise and nothing else
const left = $(".apart .left"), right = $(".apart .right"); Sheets($(".apart canvas"), left, [156, 72], [["?"]], 3, (t) => { const e = out(t / 2.8), L = left.getBoundingClientRect(), R = right.getBoundingClientRect(), k = Math.min(L.height, (L.width * 72) / 156) / 2, dx = (R.left - L.left) / k, dy = (R.top - L.top) / k; return { a: { ry: mix(1.1, 0.24, e), rz: mix(-0.3, 0, e), rx: 0.05 }, b: { x: dx, y: -dy, ry: mix(-1.1, -0.24, e), rz: mix(0.3, 0, e), rx: 0.05 }, power: smooth(t / 0.6) }; });
// the sheet of the notes of today gives way to the sheet of the build that failed
const tags = [$(".then .now"), $(".then .old")], swap = 3.6;
Sheets($(".then canvas"), $(".then .spot"), [96, 72], [["5 S"], ["2 S"]], 8, (t) => { const tilt = { ry: 0.2, rx: 0.05 }, first = t < swap, inn = first ? 1 - out(t / 1.7, 4) : 1 - out((t - swap) / 3.4, 4), go = first ? clamp((t - 2.7) / 0.9) ** 2 : 0, off = inn + go; tags[0].classList.toggle("on", first); tags[1].classList.toggle("on", !first); return { a: tilt, b: { ...tilt, x: -0.45 * off, y: (go ? -2.4 : 2.4) * off, z: -1.6 * off, rz: off * (go ? 0.5 : -0.6), rx: tilt.rx + off * 0.6 }, fit: smooth(1 - off / 0.012), pick: first ? 0 : 1 }; });
Sheets($(".close canvas"), $(".close .spot"), [168, 48], [["ASK WHY"]], 4.8, (t) => meet(t, 4.2, { ry: 0, rx: -0.12 }));
if (live) new IntersectionObserver((seen) => { for (const e of seen) if (e.isIntersecting) e.target.classList.add("in"); else if (e.boundingClientRect.top > 0) e.target.classList.remove("in"); }, { threshold: 0.35 }).observe($(".app")); else $(".app").classList.add("in");
Motion.run(() => {});
})();
