// J. The missing second. CSS draws; this only says when.
(() => {
const { once, reveal, run } = Motion, chart = document.querySelector(".chart"), bars = document.querySelector(".bars");
bars.dataset.still = ""; once(chart, () => chart.classList.add("drawn"), 0.2); once(bars, () => bars.classList.add("grown"), 0.3); reveal(); run(() => {});
})();
