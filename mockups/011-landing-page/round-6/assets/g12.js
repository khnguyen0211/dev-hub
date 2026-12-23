// G-12. The page scrolls like any page; the thread behind it grows with the reader.
(() => {
Motion.reveal("main h1, main h2", "main .tx, main .slip, main .contact");
const draw = Thread(document.querySelector(".thread"), [...document.querySelectorAll(".knot")], innerWidth < 860 ? 220 : 420); if (draw) Motion.run(({ time, dt }) => draw(scrollY, time, dt));
})();
