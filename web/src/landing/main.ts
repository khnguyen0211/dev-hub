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
// Tab goes around the controls of the thank-you (Login, Close), instead of to a button behind the backdrop.
const thanks = document.getElementById("thanks");
thanks?.addEventListener("keydown", (e) => {
  if (e.key !== "Tab") return;
  e.preventDefault();
  const controls = [...thanks.querySelectorAll<HTMLElement>("a, button")], at = controls.indexOf(document.activeElement as HTMLElement);
  controls.at((at + (e.shiftKey ? -1 : 1)) % controls.length)?.focus();
});
try {
  startDay();
  startNight();
  root.dataset.scenes = "on"; // landing-live.js waits for this
} catch (error) {
  root.classList.remove("live");
  console.error(error);
}
