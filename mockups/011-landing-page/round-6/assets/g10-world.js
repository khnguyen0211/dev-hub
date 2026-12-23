// What stands in the model world of G-10: the dev desk, the archive that is DevHub, the test lab, and the railway between them.
const World = (() => {
const hex = (s) => [1, 3, 5].map((i) => (parseInt(s.slice(i, i + 2), 16) / 255) ** 1.0), C = Object.fromEntries(Object.entries({ teal: "#45C7C3", deep: "#1F8F8C", orange: "#FF8048", rust: "#D9572A", white: "#F8F6F0", bone: "#DDD8CB", ink: "#1B2024", slate: "#4B555C", wood: "#D8A878", leaf: "#5E9E6E", moss: "#467E58", skin: "#F1C7A3", red: "#FF3B1F", glow: "#FFE2A6" }).map(([k, v]) => [k, hex(v)]));
const lists = [[], [], []], BOX = 0, TUBE = 1, BALL = 2;
/** Adds a piece standing on y; returns where its numbers are, so that it can move later. */
function put(shape, x, y, z, w, h, d, color, { ry = 0, rx = 0, glow = 0 } = {}) { const at = lists[shape].length; lists[shape].push(x, y + h / 2, z, ry, w, h, d, rx, ...color, glow); return { shape, at, x, y: y + h / 2, z, ry, color, w, h, d }; }
const box = (...a) => put(BOX, ...a), tube = (...a) => put(TUBE, ...a), ball = (...a) => put(BALL, ...a), T = 0.6;
const group = (...pieces) => pieces;
let data = null; const set = (p, x, y, z, ry = p.ry, k = 1) => { data[p.shape].set([x, y, z, ry, p.w * k, p.h * k, p.d * k], p.at); };
/** Moves pieces that were built around the origin to a place, turned and scaled. */
const move = (pieces, x, y, z, ry = 0, k = 1) => { const c = Math.cos(ry), s = Math.sin(ry); for (const p of pieces) set(p, x + (p.x * c + p.z * s) * k, y + p.y * k, z + (-p.x * s + p.z * c) * k, p.ry + ry, k); };
const light = (p, color, glow) => data[p.shape].set([...color, glow], p.at + 8);

function person(x, z, color, ry = 0) { const s = Math.sin(ry), c = Math.cos(ry); tube(x, T, z, 0.5, 0.95, 0.5, color); ball(x, T + 0.7, z, 0.5, 0.5, 0.5, color); ball(x, T + 1.02, z, 0.5, 0.5, 0.5, C.skin); ball(x - s * 0.05, T + 1.14, z - c * 0.05, 0.53, 0.42, 0.53, C.ink); }
function tree(x, z, k = 1) { tube(x, T, z, 0.14 * k, 0.7 * k, 0.14 * k, C.wood); ball(x, T + 0.5 * k, z, 1.05 * k, 1.15 * k, 1.05 * k, C.leaf); ball(x + 0.2 * k, T + 1.0 * k, z + 0.1 * k, 0.75 * k, 0.8 * k, 0.75 * k, C.moss); }
const sheet = (color) => group(box(0, 0, 0, 0.62, 0.05, 0.8, C.white), box(0, 0.05, -0.29, 0.62, 0.02, 0.2, color), ...[0, 1, 2].map((i) => box(-0.06, 0.05, -0.08 + i * 0.15, 0.4 - i * 0.07, 0.012, 0.05, i === 1 ? color : C.bone)));

// the ground each place stands on
box(-10, 0, 0, 8, T, 7.2, C.teal); box(0, 0, 0, 7.6, T, 7.2, C.white); box(10, 0, 0, 8, T, 7.2, C.orange);
// the railway
for (const z of [2.15, 2.65]) box(0, T + 0.1, z, 27.4, 0.07, 0.07, C.slate); for (let x = -13.5; x <= 13.5; x += 0.45) box(x, T + 0.02, 2.4, 0.16, 0.08, 0.86, C.wood);
for (const x of [-4.9, 4.9]) { box(x, T - 0.14, 2.4, 2.4, 0.16, 1, C.bone); box(x, 0, 2.4, 0.3, T - 0.1, 0.8, C.bone); } for (const x of [-13.75, 13.75]) { box(x, T, 2.4, 0.16, 0.5, 0.95, C.ink); box(x, T + 0.2, 2.4, 0.18, 0.12, 0.97, C.white); }

// the dev desk
const DESK = T + 1.05; box(-10.2, DESK, -0.7, 3.5, 0.12, 1.6, C.wood); for (const [x, z] of [[-11.8, -1.35], [-8.6, -1.35], [-11.8, -0.05], [-8.6, -0.05]]) box(x, T, z, 0.12, 1.05, 0.12, C.ink);
box(-10.4, DESK + 0.12, -0.55, 1.25, 0.06, 0.8, C.slate); box(-10.4, DESK + 0.1, -1.08, 1.25, 0.86, 0.06, C.ink, { rx: -0.22 }); const screen = box(-10.4, DESK + 0.155, -1.04, 1.13, 0.75, 0.03, C.deep, { rx: -0.22, glow: 1 }); for (let i = 0; i < 4; i++) box(-10.62 + (i % 2) * 0.1, DESK + 0.3 + i * 0.13, -1.05 - i * 0.027, 0.5 - (i % 3) * 0.12, 0.05, 0.03, i === 1 ? C.orange : C.white, { rx: -0.22, glow: 1 });
tube(-11.55, DESK + 0.12, -0.35, 0.22, 0.26, 0.22, C.orange); tube(-8.8, DESK + 0.12, -1.1, 0.34, 0.05, 0.34, C.ink); box(-8.8, DESK + 0.12, -1.1, 0.06, 1.0, 0.06, C.ink); const lamp = tube(-8.95, DESK + 1.02, -1.0, 0.5, 0.26, 0.5, C.white); const bulb = ball(-8.95, DESK + 0.9, -1.0, 0.3, 0.3, 0.3, C.glow);
box(-10.3, T + 0.55, 0.75, 0.75, 0.1, 0.7, C.ink); tube(-10.3, T, 0.75, 0.12, 0.6, 0.12, C.slate); person(-10.3, 0.72, C.white, Math.PI);
box(-12.8, T, -2.6, 1.7, 2.7, 0.6, C.white); for (let r = 0; r < 4; r++) for (let i = 0; i < 6; i++) box(-13.42 + i * 0.25, T + 0.16 + r * 0.64, -2.5, 0.18, 0.4 + ((i * 7 + r * 3) % 4) * 0.035, 0.52, [C.teal, C.ink, C.orange, C.bone, C.deep][(i * 3 + r) % 5]);
box(-9.6, T + 1.1, -3.1, 3.2, 1.7, 0.1, C.white); for (const [x, y, w, c] of [[-10.6, 2.2, 0.8, C.teal], [-9.6, 2.45, 0.6, C.orange], [-8.7, 2.1, 0.7, C.ink], [-10.3, 1.55, 1.1, C.bone], [-8.9, 1.5, 0.8, C.bone]]) box(x, T + y - 0.05, -3.04, w, 0.16, 0.06, c); for (const x of [-11, -8.2]) box(x, T, -3.1, 0.1, 1.2, 0.1, C.ink); tree(-7, -2.4, 1.15); tree(-6.9, 0.6, 0.8);

// the archive: open shelves, notes and logs in order, the mark on the roof
box(0, T, -1.6, 5.6, 0.25, 2.5, C.ink); box(0, T + 0.25, -2.72, 5.6, 3.5, 0.2, C.ink); for (const x of [-2.72, -0.91, 0.91, 2.72]) box(x, T + 0.25, -1.75, 0.16, 3.5, 2.0, C.ink); for (const y of [1.36, 2.5]) box(0, T + y, -1.75, 5.6, 0.12, 2.0, C.ink); box(0, T + 3.75, -1.7, 6.1, 0.22, 2.6, C.ink);
const shelf = []; for (let r = 0; r < 3; r++) for (let b = 0; b < 3; b++) for (let i = 0; i < 7; i++) { if (r === 1 && b === 1 && i > 1 && i < 6) continue; shelf.push(box(-2.52 + b * 1.82 + i * 0.225, T + [0.25, 1.48, 2.62][r], -1.35 - ((i * 5 + b) % 3) * 0.05, 0.17, 0.78 + ((i * 3 + r + b) % 4) * 0.05, 1.05, [C.teal, C.orange, C.white, C.teal, C.white, C.orange][(i * 5 + r * 2 + b) % 6])); }
const mark = (x, y, w, color) => { tube(x, y + 0.3, -1.4, w, 0.34, w, color, { rx: Math.PI / 2 }); }; for (const [x, y, c] of [[-0.62, 4.6, C.teal], [0.62, 4.35, C.orange]]) { box(x, y, -1.4, 0.56, 1.1, 0.34, c); mark(x, y - 0.17 - 0.3, 0.56, c); mark(x, y + 0.93 - 0.3, 0.56, c); } const bar = 0.42; box(0, 4.98, -1.18, 1.36, 0.4, 0.2, C.white, { ry: 0 }); for (const x of [-0.68, 0.68]) tube(x, 5.08, -1.18, bar, 0.2, bar, C.white, { rx: Math.PI / 2 }); tree(-3.1, 0.4, 0.75); tree(3.1, 0.2, 0.9); person(2.1, 0.55, C.ink, 2.6);

// the lab: a door with a lock, a bench with the controller, a tower of lights
box(8.2, T, -2.3, 0.3, 3.1, 0.4, C.ink); box(10.1, T, -2.3, 0.3, 3.1, 0.4, C.ink); box(9.15, T + 3.1, -2.3, 2.2, 0.3, 0.4, C.ink); const door = box(9.15, T, -2.3, 1.6, 3.05, 0.14, C.white); const lock = group(box(9.68, T + 1.35, -2.17, 0.2, 0.42, 0.14, C.ink)); const eye = ball(9.68, T + 1.82, -2.16, 0.16, 0.16, 0.12, C.leaf);
box(12, DESK, -1.0, 2.5, 0.12, 1.5, C.white); for (const [x, z] of [[10.9, -1.6], [13.1, -1.6], [10.9, -0.4], [13.1, -0.4]]) box(x, T, z, 0.12, 1.05, 0.12, C.ink); box(12.3, DESK + 0.12, -1.25, 1.2, 0.5, 0.7, C.ink); const leds = [0, 1, 2].map((i) => box(11.95 + i * 0.3, DESK + 0.34, -0.88, 0.14, 0.1, 0.04, C.leaf, { glow: 1 })); for (let i = 0; i < 3; i++) box(12.9, DESK + 0.62 + i * 0.14, -1.35, 0.5, 0.11, 0.5, i % 2 ? C.slate : C.bone);
box(10.55, T + 0.03, -1.7, 0.08, 0.05, 1.3, C.ink); box(11.2, T + 0.03, -1.05, 1.3, 0.05, 0.08, C.ink); tube(7.0, T, -1.9, 0.14, 2.3, 0.14, C.ink); const alarm = tube(7.0, T + 2.3, -1.9, 0.44, 0.5, 0.44, C.bone); tube(7.0, T + 2.8, -1.9, 0.5, 0.1, 0.5, C.ink); person(10.6, 0.75, C.white, 2.7); person(7.9, 0.9, C.ink, 0.5); tree(13.2, -2.8, 0.9);
for (const [x, z, k] of [[6.7, 0.7, 0.5], [7.25, 0.2, 0.4]]) box(x, T, z, k, k, k, C.wood, { ry: 0.3 });

// what moves
const engine = group(box(0, 0.24, 0, 1.25, 0.42, 0.66, C.ink), box(-0.32, 0.66, 0, 0.55, 0.52, 0.64, C.ink), box(-0.32, 1.18, 0, 0.7, 0.09, 0.78, C.orange), tube(0.36, 0.66, 0, 0.22, 0.42, 0.22, C.orange), box(-0.32, 0.8, 0.325, 0.32, 0.24, 0.02, C.glow, { glow: 1 }), ...[-0.4, 0, 0.4].flatMap((x) => [-0.33, 0.33].map((z) => tube(x, 0.02, z, 0.3, 0.1, 0.3, C.slate, { rx: Math.PI / 2 }))));
const wagon = () => group(box(0, 0.24, 0, 1.2, 0.14, 0.7, C.bone), box(0, 0.38, -0.33, 1.2, 0.14, 0.05, C.bone), box(0, 0.38, 0.33, 1.2, 0.14, 0.05, C.bone), ...[-0.38, 0.38].flatMap((x) => [-0.33, 0.33].map((z) => tube(x, 0.02, z, 0.28, 0.1, 0.28, C.slate, { rx: Math.PI / 2 })))), wagons = [wagon(), wagon()];
const note = sheet(C.teal), log = sheet(C.orange), copy = sheet(C.orange), crate = group(box(0, 0, 0, 0.62, 0.55, 0.6, C.white), box(0, 0, 0, 0.64, 0.56, 0.16, C.teal), box(0, 0.55, 0, 0.16, 0.015, 0.62, C.teal));
data = lists.map((l) => new Float32Array(l));
return { data, move, set, light, C, T, DESK, engine, wagons, note, log, copy, crate, lamp, bulb, screen, alarm, leds, door, lock, eye };
})();
