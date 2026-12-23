// Entry of the landing page (landing.html): its styles, then its scenes. All words are in the HTML; when a scene cannot start the page stays plain.
import "../styles/fonts.css";
import "@fontsource/ibm-plex-sans/300.css"; // the large clock only
import "../styles/tokens.css";
import "../styles/wordmark.css";
import "./landing.css";
import "./night.css";
import "./sections.css";
import { startDay } from "./day";
import { startNight } from "./night";

const root = document.documentElement;
// Close is the only control of the thank-you: Tab stays on it, instead of going to a button behind the backdrop.
document.getElementById("thanks")?.addEventListener("keydown", (e) => { if (e.key === "Tab") e.preventDefault(); });
try {
  startDay();
  startNight();
  root.dataset.scenes = "on"; // landing-live.js waits for this
} catch (error) {
  root.classList.remove("live");
  console.error(error);
}
