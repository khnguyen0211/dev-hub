// Browser entry: fonts (self-hosted, D10.9), styles, the app.
import "./styles/fonts.css";
import "./styles/main.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./app";
import { applyStoredTheme } from "./lib/theme";

applyStoredTheme(); // before the first render: the default is the system theme

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
