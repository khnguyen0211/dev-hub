// Open/closed state of the navigation drawer on narrow screens (the rail is a drawer under 760 px). The top bar of
// every page holds the button; the shell holds the state, so a page never has to know about it.
import { createContext, useContext } from "react";

export type ShellNav = { open: boolean; setOpen: (open: boolean) => void };

export const ShellNavContext = createContext<ShellNav>({ open: false, setOpen: () => {} });
export const useShellNav = () => useContext(ShellNavContext);
