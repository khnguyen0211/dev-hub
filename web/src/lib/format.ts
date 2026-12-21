// Display helpers: human sizes, relative and absolute times in the viewer's time zone.

const UNITS = ["B", "KB", "MB", "GB", "TB"];

export function formatSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return "–";
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < UNITS.length - 1) {
    value /= 1024;
    unit += 1;
  }
  const digits = unit === 0 || value >= 100 ? 0 : value >= 10 ? 1 : 1;
  return `${value.toFixed(digits).replace(/\.0$/, "")} ${UNITS[unit]}`;
}

export function absoluteTime(iso: string, lang: "en" | "vi" = "en"): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString(lang === "vi" ? "vi-VN" : "en-GB", {
    year: "numeric", month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit",
  });
}

/** "Dec 17 09:10" style, short and stable; the absolute value goes in the title attribute. */
export function shortTime(iso: string, lang: "en" | "vi" = "en"): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  const day = date.toLocaleDateString(lang === "vi" ? "vi-VN" : "en-US", { month: "short", day: "2-digit" });
  const time = date.toLocaleTimeString(lang === "vi" ? "vi-VN" : "en-GB", { hour: "2-digit", minute: "2-digit" });
  return `${day} ${time}`;
}

/** "Dec 17": day only, for dense lists. */
export function shortDate(iso: string, lang: "en" | "vi" = "en"): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString(lang === "vi" ? "vi-VN" : "en-US", { month: "short", day: "2-digit" });
}

export function relativeTime(iso: string, now: Date = new Date(), lang: "en" | "vi" = "en"): string {
  const seconds = Math.round((now.getTime() - new Date(iso).getTime()) / 1000);
  if (Number.isNaN(seconds)) return iso;
  const rtf = new Intl.RelativeTimeFormat(lang, { numeric: "auto" });
  const steps: [number, Intl.RelativeTimeFormatUnit][] = [[60, "second"], [60, "minute"], [24, "hour"], [30, "day"],
    [12, "month"], [Number.POSITIVE_INFINITY, "year"]];
  let value = seconds;
  for (const [size, unit] of steps) {
    if (Math.abs(value) < size) return rtf.format(-Math.round(value), unit);
    value /= size;
  }
  return iso;
}

/** True when the moment is at most `withinMs` ahead, or past. */
export function isDue(iso: string, withinMs = 0): boolean {
  return new Date(iso).getTime() - Date.now() <= withinMs;
}

/** "1 file", "3 files": the count with the singular or plural word (Vietnamese passes the same word twice). */
export function countOf(n: number, one: string, many: string): string {
  return `${n} ${n === 1 ? one : many}`;
}

/** A git commit as people read it: the first 7 hex digits, like `git log --oneline` (the full id goes in a title).
 *  The server keeps what the publisher sent, 4 to 64 hex digits, so a full 40-digit SHA is common. */
export function shortCommit(commit: string): string {
  return commit.slice(0, 7);
}

export function initials(name: string): string {
  const parts = name.split(/[-\s_]+/).filter(Boolean);
  return ((parts[0]?.[0] ?? "") + (parts[1]?.[0] ?? parts[0]?.[1] ?? "")).toUpperCase();
}
