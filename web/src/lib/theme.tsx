// Light, dark or system theme, kept in localStorage `dh-theme`; applied as data-theme on <html>.
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

export type ThemeChoice = "light" | "dark" | "system";
const KEY = "dh-theme";

type Theme = { choice: ThemeChoice; resolved: "light" | "dark"; setChoice: (c: ThemeChoice) => void };
const Ctx = createContext<Theme | null>(null);

function systemDark(): boolean {
  return typeof matchMedia !== "undefined" && matchMedia("(prefers-color-scheme: dark)").matches;
}

/** The saved choice; "system" (follow the OS) unless the user picked light or dark. */
export function storedTheme(): ThemeChoice {
  const saved = typeof localStorage !== "undefined" ? localStorage.getItem(KEY) : null;
  return saved === "light" || saved === "dark" ? saved : "system";
}

/** The theme to paint for a choice: "system" follows the OS. */
export function resolveTheme(choice: ThemeChoice, dark: boolean): "light" | "dark" {
  return choice === "system" ? (dark ? "dark" : "light") : choice;
}

/** Paints the stored theme on <html> before the first render (the page before it: app.css `Canvas` fallback). */
export function applyStoredTheme(): void {
  document.documentElement.dataset.theme = resolveTheme(storedTheme(), systemDark());
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [choice, setChoiceState] = useState<ThemeChoice>(storedTheme);
  const [dark, setDark] = useState(systemDark);
  useEffect(() => {
    const media = matchMedia("(prefers-color-scheme: dark)");
    const update = () => setDark(media.matches);
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);
  const resolved = resolveTheme(choice, dark);
  useEffect(() => {
    document.documentElement.dataset.theme = resolved;
  }, [resolved]);
  const value = useMemo<Theme>(
    () => ({
      choice,
      resolved,
      setChoice: (next) => {
        localStorage.setItem(KEY, next);
        setChoiceState(next);
      },
    }),
    [choice, resolved],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useTheme(): Theme {
  const value = useContext(Ctx);
  if (!value) throw new Error("useTheme outside ThemeProvider");
  return value;
}
