// H. Board. Discs with a dark and a coloured side. A new message flips only the discs that differ, once, in a wave from the left.
(() => {
const { live, clamp, once, reveal, run } = Motion;
// The classic 5 x 7 letters, one number for each column, lowest bit on top
const FONT = { A: "7E1111117E", B: "7F49494936", C: "3E41414122", D: "7F4141413E", E: "7F49494941", F: "7F09090901", H: "7F0808087F", I: "00417F4100", L: "7F40404040", N: "7F0408107F", O: "3E4141413E", R: "7F09192946", S: "2649494932", T: "01017F0101", U: "3F4040403F", V: "1F2040201F", 0: "3E5149453E", 1: "00427F4000", 2: "7249494946", 3: "2141494D33", ".": "0060600000", "<": "0814224100", " ": "0000000000" };
const COLORS = ["#1A1F23", "#45C7C3", "#FF8048", "#F1F2F0"], OFF = 0, TEAL = 1, ORANGE = 2, INK = 3;
const MESSAGES = { name: [["DEV", TEAL], ["HUB", ORANGE]], notes: [["NOTES", TEAL]], build: [["BUILD", INK]], failed: [["FAILED", ORANGE]], cause: [["2.0", TEAL], ["<", INK], ["3.1", ORANGE]], hello: [["HELLO", INK]] };
const capsule = (x, y, x1, y1, x2, y2, r) => { const t = clamp(((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / ((x2 - x1) ** 2 + (y2 - y1) ** 2)); return Math.hypot(x - x1 - t * (x2 - x1), y - y1 - t * (y2 - y1)) < r; };
/** The mark on a 32 unit square, as the colour of one point. */
const mark = (x, y) => capsule(x, y, 8.5, 19.5, 23.5, 12.5, 2.7) ? INK : capsule(x, y, 8.5, 19.5, 23.5, 12.5, 3.7) ? OFF : capsule(x, y, 8, 7, 8, 20, 4) ? TEAL : capsule(x, y, 24, 12, 24, 25, 4) ? ORANGE : OFF;

function layout(cols, rows, name) {
  const out = new Uint8Array(cols * rows), parts = MESSAGES[name], letters = parts.flatMap(([text, color]) => [...text].map((c) => [c, color])), wide = letters.length * 6 - 1;
  const withMark = name === "name", stacked = withMark && cols < 90, side = withMark ? Math.min(rows - 4, stacked ? Math.floor(rows * 0.56) : Math.floor(cols * 0.3)) : 0;
  const room = cols - 6 - (stacked ? 0 : side + (side ? 5 : 0)), scale = Math.max(1, Math.floor(Math.min(room / wide, (rows - 4 - (stacked ? side : 0)) / 7)));
  const total = wide * scale + (stacked || !side ? 0 : side + 5), left = Math.floor((cols - total) / 2), x0 = stacked || !side ? Math.floor((cols - wide * scale) / 2) : left + side + 5;
  const y0 = stacked ? side + 3 + Math.floor((rows - side - 3 - 7 * scale) / 2) : Math.floor((rows - 7 * scale) / 2), mx = stacked ? Math.floor((cols - side) / 2) : left, my = stacked ? 2 : Math.floor((rows - side) / 2);
  for (let y = 0; y < side; y++) for (let x = 0; x < side; x++) { const c = mark((x + 0.5) * 27 / side + 2.5, (y + 0.5) * 27 / side + 2.5); if (c && mx + x >= 0) out[(my + y) * cols + mx + x] = c; }
  letters.forEach(([c, color], i) => { for (let k = 0; k < 5; k++) { const bits = parseInt(FONT[c].substr(k * 2, 2), 16); for (let b = 0; b < 7; b++) if (bits >> b & 1) for (let a = 0; a < scale; a++) for (let d = 0; d < scale; d++) out[(y0 + b * scale + d) * cols + x0 + (i * 6 + k) * scale + a] = color; } });
  return out;
}

function board(canvas) {
  const pen = canvas.getContext("2d"); let cols = 0, rows = 0, cell = 0, ratio = 1, padX = 0, padY = 0, from, to, wait, started = 0, busy = false, name = null, box = "";
  const disc = (i, color, squeeze) => {
    const x = padX + (i % cols + 0.5) * cell, y = padY + (Math.floor(i / cols) + 0.5) * cell, r = cell * 0.41;
    pen.fillStyle = "#0E1113"; pen.fillRect(x - cell / 2, y - cell / 2, cell, cell); pen.fillStyle = COLORS[color]; pen.beginPath(); pen.ellipse(x, y, r * Math.max(0.08, squeeze), r, Math.PI / 4, 0, 7); pen.fill();
  };
  const fit = () => {
    const w = canvas.clientWidth, h = canvas.clientHeight, key = w + "x" + h; if (!w || key === box) return false; box = key;
    ratio = Math.min(devicePixelRatio || 1, 2); canvas.width = Math.round(w * ratio); canvas.height = Math.round(h * ratio); pen.setTransform(ratio, 0, 0, ratio, 0, 0);
    cell = w < 860 ? 6 : clamp(w / 124, 9, 16); cols = Math.floor(w / cell); rows = Math.floor(h / cell); padX = (w - cols * cell) / 2; padY = (h - rows * cell) / 2;
    from = new Uint8Array(cols * rows); to = name ? layout(cols, rows, name) : new Uint8Array(cols * rows); wait = Float32Array.from({ length: cols * rows }, (_, i) => (i % cols) / cols * 0.55 + Math.random() * 0.16);
    pen.fillStyle = "#0E1113"; pen.fillRect(0, 0, w, h); for (let i = 0; i < to.length; i++) disc(i, to[i], 1); busy = false; return true;
  };
  return {
    show(next, time) { if (next === name) return; fit(); name = next; if (!cols) return; from = to; to = layout(cols, rows, name); started = time; busy = true; if (!live) { box = ""; fit(); } },
    draw(time) { fit(); if (!busy) return; const t = time - started; for (let i = 0; i < to.length; i++) if (from[i] !== to[i]) { const p = clamp((t - wait[i]) / 0.3); if (p > 0) disc(i, p < 0.5 ? from[i] : to[i], Math.abs(Math.cos(p * Math.PI))); } if (t > 1.1) busy = false; },
  };
}
const [top, story, last] = [...document.querySelectorAll(".board canvas")].map(board), chapters = [...document.querySelectorAll("[data-show]")], pinned = document.querySelector(".story .board");
let now = 0, opened = false, closed = false; once(document.querySelector(".end .board"), () => { closed = true; });
reveal();
run(({ time }) => {
  now = time; if (!opened && (time > 0.35 || !live)) { opened = true; top.show("name", now); } top.draw(now);
  if (closed) last.show("hello", now); last.draw(now);
  const eye = innerHeight * 0.74; if (live && pinned.getBoundingClientRect().top < innerHeight * 0.75) story.show(chapters[Math.max(0, chapters.findLastIndex((c) => c.getBoundingClientRect().top < eye))].dataset.show, now); story.draw(now);
});
})();
