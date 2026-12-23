// The large clock beside the day: four digits that roll, each carried on by the one after it.
import { clamp, smooth } from "./motion";

export type Roll = { value: number; part: number; size: number };

/** What each of the four digits shows at `minutes`: its value, how far it has rolled to the next one, and how many values it has. */
export function digitsAt(minutes: number): [Roll, Roll, Roll, Roll] {
  const m = minutes % 1440, h = Math.floor(m / 60), minute = m % 60;
  const one = minute % 10, carry = clamp(one - 9), ten = Math.floor(minute / 10), full = ten === 5 ? carry : 0;
  const tail: [Roll, Roll] = [{ value: ten, part: smooth(carry), size: 6 }, { value: Math.floor(one), part: smooth(one % 1), size: 10 }];
  if (h === 23) return [{ value: 2, part: 0, size: 3 }, { value: 3, part: 0, size: 10 }, ...tail];
  return [{ value: Math.floor(h / 10), part: h % 10 === 9 ? smooth(full) : 0, size: 3 }, { value: h % 10, part: smooth(full), size: 10 }, ...tail];
}

/** Fills the empty digit boxes and returns what sets the clock. */
export function clock(boxes: Iterable<Element>): (minutes: number) => void {
  const digits = [...boxes].map((box) => {
    const now = document.createElement("span"), next = document.createElement("span");
    box.append(now, next);
    return { now, next };
  });
  const write = (el: HTMLElement, text: string, up: number) => {
    if (el.textContent !== text) el.textContent = text;
    el.style.transform = `translateY(${up}%)`;
  };
  return (minutes) => digitsAt(minutes).forEach(({ value, part, size }, i) => {
    const digit = digits[i];
    if (!digit) return;
    write(digit.now, String(value % size), -part * 100);
    write(digit.next, String((value + 1) % size), 100 - part * 100);
  });
}
