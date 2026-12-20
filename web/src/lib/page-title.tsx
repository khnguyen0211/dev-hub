// The browser tab reads "DevHub - <page>" in the viewer's language; the project is not part of it (owner, 2026-12-21).
// A route renders <PageTitle> once, next to its page.
import { useEffect } from "react";
import { useT } from "./i18n";
import { PRODUCT_NAME } from "./product-name";

export function pageTitle(page: string): string {
  return `${PRODUCT_NAME} - ${page}`;
}

export function PageTitle({ en, vi }: { en: string; vi: string }) {
  const page = useT()(en, vi);
  useEffect(() => { document.title = pageTitle(page); }, [page]);
  return null;
}
