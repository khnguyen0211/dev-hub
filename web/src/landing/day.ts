// Everything below the opening. The page scrolls like any page; when the reader reaches an entry the clock turns to its hour, once, and the sky follows.
import { clock } from "./clock";
import { find, live, mix, phone, reveal, run, smooth } from "./motion";
import { ring } from "./points";
import { painter } from "./sky";

const TURNING = 1.3, DAWN = 1985; // seconds for one turn of the clock; the minute the page ends at
const TEXTS = ["h3", "p", "dt", "dd", ".sheet", ".half", ".turn", ".two"].map((t) => `main section:not(.hero) ${t}`).join(", ");

/** Is any of `el` in the window, at least `part` of the window's height above its bottom edge? */
function inView(el: Element, part = 0) {
  const box = el.getBoundingClientRect();
  return box.top < innerHeight * (1 - part) && box.bottom > 0;
}

export function startDay() {
  const hero = find(".hero"), circle = find(".ring"), end = find(".end"), pane = find(".window"), where = find(".where");
  const entries = [...document.querySelectorAll<HTMLElement>(".entries li")];
  const gathering = ring(find<HTMLCanvasElement>("canvas", circle));
  const drawDay = painter(find<HTMLCanvasElement>("canvas", pane)), drawDawn = painter(find<HTMLCanvasElement>("canvas", end));
  const setClock = clock(document.querySelectorAll(".dg"));
  reveal("main h1, main h2", TEXTS);

  const minuteOf = (i: number) => Number(entries[i]?.dataset.minute);
  let at = -1, from = minuteOf(0), to = from, turn = 1, minutes = from, drift = 10, gathered = false;
  run(({ time, dt }) => {
    if (live) hero.classList.toggle("go", inView(hero)); // the words of the opening are CSS and play while this class is on
    gathered = inView(circle) && (gathered || inView(circle, 0.35) || !live); // it starts once a good part of it is in view
    if (gathered) gathering.draw(time, dt);
    else if (!inView(circle)) gathering.reset();
    if (inView(end)) drawDawn(DAWN, 14);
    if (!live || !inView(pane)) return;
    // the entry under the reader's eye decides the hour; the turn itself runs on time, not on the scroll
    const eye = innerHeight * (phone() ? 0.72 : 0.55), i = Math.max(0, entries.findLastIndex((el) => el.getBoundingClientRect().top < eye));
    if (i !== at) { at = i; from = minutes; to = minuteOf(i); turn = 0; where.textContent = entries[i]?.dataset.where ?? ""; }
    if (turn < 1) { turn = Math.min(1, turn + dt / TURNING); drift += dt * (1 - turn) * 2; }
    minutes = turn === 1 ? to : mix(from, to, smooth(turn));
    setClock(minutes);
    drawDay(minutes, drift);
  });
}
