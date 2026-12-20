// Every story renders in the app's styles, with toolbar switches for light/dark and EN/VI.
import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/600.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-sans-condensed/600.css";
import "@fontsource/syne/800.css";
import "../src/styles/main.css";
import type { Preview } from "@storybook/react-vite";
import { useEffect } from "react";
import { I18nProvider, type Lang } from "../src/lib/i18n";

const preview: Preview = {
  globalTypes: {
    theme: { description: "Theme", toolbar: { title: "Theme", icon: "circlehollow", items: ["light", "dark"], dynamicTitle: true } },
    lang: { description: "Language", toolbar: { title: "Language", icon: "globe", items: ["en", "vi"], dynamicTitle: true } },
  },
  initialGlobals: { theme: "light", lang: "en" },
  decorators: [
    (Story, context) => {
      const theme = context.globals.theme as "light" | "dark";
      const lang = context.globals.lang as Lang;
      useEffect(() => { document.documentElement.dataset.theme = theme; }, [theme]);
      return (
        <I18nProvider key={lang} lang={lang}>
          <div style={{ padding: 16, background: "var(--bg)", color: "var(--ink)", minHeight: "100%" }}><Story /></div>
        </I18nProvider>
      );
    },
  ],
  parameters: { layout: "fullscreen", controls: { expanded: true } },
};

export default preview;
