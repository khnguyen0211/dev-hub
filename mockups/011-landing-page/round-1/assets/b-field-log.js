// The trail in the header marks the step being read, like the highlighter on the page.
const links = new Map([...document.querySelectorAll(".trail a")].map((a) => [a.hash.slice(1), a]));
const seen = new IntersectionObserver((entries) => {
  for (const e of entries) {
    const link = links.get(e.target.id);
    if (e.isIntersecting) link.setAttribute("aria-current", "step");
    else link.removeAttribute("aria-current");
  }
}, { rootMargin: "-45% 0px -54% 0px" });
for (const id of links.keys()) seen.observe(document.getElementById(id));
