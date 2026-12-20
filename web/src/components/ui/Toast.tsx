// Toast: one short message after an action whose side effect needs a word (plan 008: the invitation e-mail went, or it
// did not). Text only. Success closes by itself after 6 s; a failure stays 10 s and has a close button; three at most.
// The region is a live region on purpose: an open dialog hides the rest of the page from screen readers, but not live
// regions, so a failure still reaches them. The close button stops its click: removing the toast detaches it before a
// dialog's "press outside" handler runs, which would then close the dialog (and lose a link shown only once).
// `useToast()` outside a provider does nothing (a component tests alone).
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { useT } from "../../lib/i18n";
import { Icon } from "./Icon";
import { IconButton } from "./IconButton";

export type ToastKind = "ok" | "fail";
type Item = { id: number; kind: ToastKind; message: string };
type Show = (kind: ToastKind, message: string) => void;

const MOST = 3;
const OK_MS = 6000;
const FAIL_MS = 10000;
const ToastContext = createContext<Show>(() => {});

export function useToast(): Show {
  return useContext(ToastContext);
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const t = useT();
  const [items, setItems] = useState<Item[]>([]);
  const last = useRef(0);
  const timers = useRef(new Map<number, ReturnType<typeof setTimeout>>());

  const dismiss = useCallback((id: number) => {
    clearTimeout(timers.current.get(id));
    timers.current.delete(id);
    setItems((list) => list.filter((item) => item.id !== id));
  }, []);
  const show = useCallback<Show>((kind, message) => {
    const id = ++last.current;
    setItems((list) => [...list, { id, kind, message }].slice(-MOST));
    timers.current.set(id, setTimeout(() => dismiss(id), kind === "ok" ? OK_MS : FAIL_MS));
  }, [dismiss]);
  useEffect(() => {
    const open = timers.current;
    return () => open.forEach((timer) => clearTimeout(timer));
  }, []);

  return (
    <ToastContext.Provider value={show}>
      {children}
      <div className="toasts" role="region" aria-live="polite" aria-label={t("Notifications", "Thông báo")}>
        {items.map((item) => (
          <div key={item.id} className={item.kind === "fail" ? "toast fail" : "toast"} role={item.kind === "fail" ? "alert" : "status"}>
            <Icon name={item.kind === "fail" ? "alert" : "check"} small />
            <span>{item.message}</span>
            {item.kind === "fail" && <IconButton icon="x" label={t("Close", "Đóng")} variant="ghost" className="sm x" onClick={(event) => { event.stopPropagation(); dismiss(item.id); }} />}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}
