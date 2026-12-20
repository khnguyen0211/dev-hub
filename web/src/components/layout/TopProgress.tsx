// A thin bar along the top while the app waits for the server. It appears only after 250 ms, so a fast answer shows
// nothing (no flicker), and a slow one (a big project) never looks frozen.
import { useIsFetching, useIsMutating } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useT } from "../../lib/i18n";

export function TopProgress() {
  const t = useT();
  const busy = useIsFetching() + useIsMutating() > 0;
  const [late, setLate] = useState(false);
  useEffect(() => {
    if (!busy) return;
    const id = window.setTimeout(() => setLate(true), 250);
    return () => { window.clearTimeout(id); setLate(false); };
  }, [busy]);
  if (!busy || !late) return null;
  return <div className="top-progress" role="progressbar" aria-label={t("Loading", "Đang tải")}><span /></div>;
}
