// A boolean kept in localStorage (a panel collapsed or open), so the choice survives a reload and a new page.
// Storage that throws (private mode, quota) only means the choice is not kept.
import { useCallback, useState } from "react";

export function usePersistentFlag(key: string, initial: boolean): [boolean, (next: boolean) => void] {
  const [value, setValue] = useState<boolean>(() => {
    try {
      const saved = localStorage.getItem(key);
      return saved === null ? initial : saved === "1";
    } catch {
      return initial;
    }
  });
  const set = useCallback((next: boolean) => {
    setValue(next);
    try { localStorage.setItem(key, next ? "1" : "0"); } catch { /* not kept */ }
  }, [key]);
  return [value, set];
}
