// What is printed on the pages of G-9: notes, logs, builds and runs, painted once into one picture of 4 by 4 pages.
const Pages = (() => {
const INK = "#0B0D0F", DIM = "#59636A", TEAL = "#45C7C3", ORANGE = "#FF8048", PAPER = "#EEF0EC", W = 512, H = 640;
const mono = (g, n, weight = 500) => { g.font = `${weight} ${n}px "Chivo Mono", monospace`; }, sans = (g, n, weight = 600) => { g.font = `${weight} ${n}px Chivo, sans-serif`; };
const bars = (g, y, n, gap, color, seed) => { g.fillStyle = color; for (let i = 0; i < n; i++) g.fillRect(40, y + i * gap, 150 + ((i * 97 + seed * 61) % 280), 11); };
function head(g, color, kind, name) { g.fillStyle = PAPER; g.fillRect(0, 0, W, H); g.fillStyle = color; g.fillRect(0, 0, W, 86); g.fillStyle = INK; sans(g, 40); g.fillText(kind, 40, 58); mono(g, 27, 600); g.fillText(name, 40, 142); }
function lines(g, rows, hot, color) { mono(g, 25); rows.forEach((s, i) => { const y = 200 + i * 46; if (i === hot || i === hot + 1) { g.fillStyle = color; g.fillRect(28, y - 31, W - 56, 46); } g.fillStyle = i === hot || i === hot + 1 ? INK : DIM; g.fillText(s, 40, y); }); }
const PAINT = [
  (g) => { head(g, TEAL, "Note", "update-flow.md"); lines(g, ["The controller restarts", "during an update.", "The updater waits 2 s", "for it to come back.", "Then it restores the", "lock state."], 2, TEAL); bars(g, 490, 3, 40, "#C9CFCB", 1); },
  (g) => { head(g, ORANGE, "Log", "smoke-update.log"); lines(g, ["21:40:07 restarting", "21:40:09 WARN", "no answer after 2 s", "21:40:09 lock state", "not restored", "21:40:10 online again"], 1, ORANGE); bars(g, 490, 3, 40, "#C9CFCB", 4); },
  (g) => { g.fillStyle = TEAL; g.fillRect(0, 0, W, H); g.fillStyle = INK; sans(g, 40); g.fillText("Build", 40, 62); sans(g, 96); g.fillText("1.4.2", 36, 300); g.fillText("rc4", 36, 400); mono(g, 25, 600); g.fillText("made from 12 notes", 40, 580); },
  (g) => { g.fillStyle = ORANGE; g.fillRect(0, 0, W, H); g.fillStyle = INK; sans(g, 40); g.fillText("Run", 40, 62); sans(g, 96); g.fillText("failed", 36, 340); mono(g, 25, 600); g.fillText("test-rig-1, 21:40", 40, 580); },
];
const NAMES = ["lock-states.md", "door-1.log", "api-limits.md", "night-run.log", "release-plan.md", "bus-trace.log", "wiring.md", "panel-2.log", "setup.md", "sensor-4.log", "known-issues.md", "boot.log"];
return { W, H, canvas() {
  const c = document.createElement("canvas"); c.width = W * 4; c.height = H * 4; const g = c.getContext("2d");
  for (let i = 0; i < 16; i++) { g.save(); g.translate((i % 4) * W, Math.floor(i / 4) * H); g.beginPath(); g.rect(0, 0, W, H); g.clip(); if (i < 4) PAINT[i](g); else { const note = i % 2 === 0; head(g, note ? TEAL : ORANGE, note ? "Note" : "Log", NAMES[i - 4]); bars(g, 186, 10, 42, note ? "#B4BDB9" : "#C2C7C4", i); g.fillStyle = note ? TEAL : ORANGE; g.fillRect(40, 186 + (i % 7) * 42, 300, 11); } g.restore(); }
  return c;
} };
})();
