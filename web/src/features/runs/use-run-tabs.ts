// The tabs of the run on screen: state per run (switching runs keeps each run's tabs), the commands of the tab bar,
// and the file in the URL (`?file=`) as the active tab. A file in the URL that is not open yet opens (a link works).
import { useState } from "react";
import {
  afterClosing, closeAll, closeOthers, closeTab, closeToTheRight, emptyTabs, order, togglePin, withTab, type TabsState,
} from "./run-tabs-model";

export function useRunTabs(run: number | undefined, files: string[], active: string | undefined, setActive: (name: string | undefined) => void) {
  const [byRun, setByRun] = useState<Record<number, TabsState>>({});
  const stored = run === undefined ? emptyTabs : byRun[run] ?? emptyTabs;
  const current = active && files.includes(active) ? withTab(stored, active) : stored;
  const bar = order(current, files);
  const update = (next: TabsState) => run !== undefined && setByRun((all) => ({ ...all, [run]: next }));
  /** Opens a tab of another run (a click on its file in the tree) so it is there when that run is on screen. */
  const remember = (target: number, name: string) => setByRun((all) => ({ ...all, [target]: withTab(all[target] ?? emptyTabs, name) }));
  // The active tab after a command: the same one when it stays, else the one `pick` names (or the first left).
  const settle = (next: TabsState, pick?: () => string | undefined) => {
    update(next);
    const left = order(next, files);
    if (active && left.includes(active)) return;
    setActive(pick ? pick() : left[0]);
  };
  return {
    bar, pinned: current.pinned.filter((n) => files.includes(n)),
    remember,
    open: (name: string) => { update(withTab(current, name)); setActive(name); },
    close: (name: string) => settle(closeTab(current, name), () => afterClosing(bar, name)),
    closeOthers: (name: string) => { update(closeOthers(current, name)); setActive(name); },
    closeRight: (name: string) => settle(closeToTheRight(current, name, bar), () => name),
    closeAll: () => settle(closeAll(current)),
    togglePin: (name: string) => update(togglePin(current, name)),
  };
}
