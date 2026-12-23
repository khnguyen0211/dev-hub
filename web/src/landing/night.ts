// The opening: the lab on the left shore fails a test, the log crosses the water on a wire, the sun rises where the developer works.
import { clamp, find, mix, phone, play, smooth } from "./motion";
import { NIGHT } from "./night-shader";
import { SCREEN, stage } from "./stage";

const LENGTH = 7.2, FAILED = 21 + 40 / 60, MORNING = 32.334; // seconds; hours, counted on past midnight
const two = (n: number) => String(n).padStart(2, "0");

/** The box of a text in pixels of the canvas, so that the scene stays quiet behind it. */
function quiet(hero: Element, el: Element): number[] {
  const a = hero.getBoundingClientRect(), b = el.getBoundingClientRect();
  return [b.left - a.left, b.top - a.top, b.right - a.left, b.bottom - a.top];
}

export function startNight() {
  const hero = find(".hero"), canvas = find<HTMLCanvasElement>("canvas", hero);
  const clock = find(".hour"), words = find(".words", hero), foot = find(".hours", hero);
  const view = stage(canvas, SCREEN, NIGHT, 1.25);
  if (!view) return;
  const { gl } = view;
  play(canvas, LENGTH, (t, dt) => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w) return;
    view.fit(dt, w, h);
    const k = view.ratio();
    // 21:40 stands still for a moment, the log leaves at 21:48, then the night goes by
    const hour = t < 1.2 ? FAILED : mix(FAILED, MORNING, smooth((t - 1.2) / (LENGTH - 1.6)));
    clock.textContent = `${two(Math.floor(hour) % 24)}:${two(Math.floor((hour % 1) * 60 + 0.01))}`;
    const box = quiet(hero, words), low = quiet(hero, foot);
    view.set("res", canvas.width, canvas.height);
    view.set("box", ...box.map((v) => v * k));
    view.set("low", ...low.map((v) => v * k));
    view.set("cell", Math.max(2, Math.round((phone() ? 2 : 2.6) * k)));
    view.set("hour", hour);
    view.set("sent", smooth((t - 1.4) / 2.6));
    view.set("run", t);
    view.set("sea", clamp((h - (low[1] ?? h)) / h + 0.035, 0.12, 0.5));
    view.set("rise", phone() ? 0.33 : 0.45);
    view.set("big", phone() ? 0.36 : Math.min(1, w / h / 1.9));
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  });
}
