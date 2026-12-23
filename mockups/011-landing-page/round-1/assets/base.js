// Shared by the three landing pages: copy buttons and one-of-few switches. The pages read whole without it.

// <button class="copy" data-copy="id-of-a-pre">
for (const button of document.querySelectorAll("[data-copy]")) {
  const label = button.querySelector("span");
  const rest = label.textContent;
  button.addEventListener("click", async () => {
    const source = document.getElementById(button.dataset.copy);
    try {
      await navigator.clipboard.writeText(source.textContent.trim());
      label.textContent = "Copied";
    } catch {
      // No clipboard (plain http, an old browser): select the text so Ctrl+C works.
      getSelection().selectAllChildren(source);
      label.textContent = "Press Ctrl+C";
    }
    setTimeout(() => { label.textContent = rest; }, 2000);
  });
}

// <div data-switch="name"><button data-value="a" aria-pressed="true">…  shows every [data-when-name="a"], hides the others.
for (const group of document.querySelectorAll("[data-switch]")) {
  const name = group.dataset.switch;
  const buttons = [...group.querySelectorAll("button[data-value]")];
  const show = (value) => {
    for (const b of buttons) b.setAttribute("aria-pressed", String(b.dataset.value === value));
    for (const el of document.querySelectorAll(`[data-when-${name}]`)) {
      el.hidden = el.getAttribute(`data-when-${name}`) !== value;
    }
    document.dispatchEvent(new CustomEvent(`switch:${name}`, { detail: value }));
  };
  group.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-value]");
    if (button) show(button.dataset.value);
  });
}
