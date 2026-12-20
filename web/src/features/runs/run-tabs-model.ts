// The open tabs of one run, as plain data (no React): which files are open, which are pinned, and what each
// command (close, close others, close to the right, close all, pin) leaves. A pinned tab stays until it is unpinned:
// the close commands never take it. Names are the run's file names.

export type TabsState = { open: string[]; pinned: string[] };
export const emptyTabs: TabsState = { open: [], pinned: [] };

/** The tab bar order: pinned tabs first (in the order they were pinned), then the others in the order opened.
 * Only files the run still has. */
export function order(state: TabsState, files: string[]): string[] {
  const exists = new Set(files);
  const pinned = state.pinned.filter((n) => exists.has(n));
  return [...pinned, ...state.open.filter((n) => exists.has(n) && !pinned.includes(n))];
}

export function withTab(state: TabsState, name: string): TabsState {
  return state.open.includes(name) || state.pinned.includes(name) ? state : { ...state, open: [...state.open, name] };
}

export function closeTab(state: TabsState, name: string): TabsState {
  return state.pinned.includes(name) ? state : { ...state, open: state.open.filter((n) => n !== name) };
}

export function closeOthers(state: TabsState, keep: string): TabsState {
  return { ...state, open: state.open.filter((n) => n === keep) };
}

/** Closes the unpinned tabs after `name` in the bar order. */
export function closeToTheRight(state: TabsState, name: string, bar: string[]): TabsState {
  const after = new Set(bar.slice(bar.indexOf(name) + 1));
  return { ...state, open: state.open.filter((n) => !after.has(n) || state.pinned.includes(n)) };
}

export function closeAll(state: TabsState): TabsState {
  return { ...state, open: [] };
}

export function togglePin(state: TabsState, name: string): TabsState {
  if (state.pinned.includes(name)) return { open: [...state.open, name], pinned: state.pinned.filter((n) => n !== name) };
  return { open: state.open.filter((n) => n !== name), pinned: [...state.pinned, name] };
}

/** The tab to show when `name` closes: its right neighbour, else the left one, else none. */
export function afterClosing(bar: string[], name: string): string | undefined {
  const at = bar.indexOf(name);
  return bar[at + 1] ?? bar[at - 1];
}
