// The lineage map: choosing a run lights its build and its revision, and fills the three cells under the map. Run 13 is in the HTML.
const flow = "notes/update-flow.md:14";
const runs = {
  9: { rev: "r4", build: "rc2", path: flow, note: "After a reboot the updater restores the lock state at once.", why: "First build with the new updater.", status: "pass", who: "smoke-update, test-rig-1", log: "38804 INFO controller online after 870 ms\n38805 INFO lock state restored" },
  10: { rev: "r6", build: "rc3", path: "notes/power.md:8", note: "On a power cut every door unlocks.", why: "Unlocks the doors on a power cut.", status: "pass", who: "smoke-update, test-rig-1", log: "39120 INFO controller online after 910 ms\n39121 INFO lock state restored" },
  11: { rev: "r6", build: "rc3", path: "notes/power.md:8", note: "On a power cut every door unlocks.", why: "Unlocks the doors on a power cut.", status: "fail", who: "power-cut, test-rig-2", log: "1207 WARN power lost\n1211 ERROR door 1 still locked after 5000 ms" },
  12: { rev: "r9", build: "rc4", path: "notes/power.md:8", note: "On a power cut every door unlocks within 1 s.", why: "Restores the lock state after an update.", status: "pass", who: "power-cut, test-rig-2", log: "1198 WARN power lost\n1199 INFO all doors unlocked after 640 ms" },
  13: { rev: "r9", build: "rc4", path: flow, note: "After a reboot the updater waits 2 s for the controller, then restores the lock state.", why: "Restores the lock state after an update.", status: "fail", who: "smoke-update, test-rig-1", log: "41209 WARN no answer after 2000 ms, restore skipped\n41210 INFO controller online after 3140 ms" },
};
const put = (name, text) => { document.querySelector(`[data-f="${name}"]`).textContent = text; };

function light(number) {
  const { rev, build } = runs[number];
  const on = [rev, build, String(number)];
  for (const node of document.querySelectorAll("[data-n]")) node.classList.toggle("on", on.includes(node.dataset.n));
  for (const wire of document.querySelectorAll("[data-w]")) wire.classList.toggle("on", wire.dataset.w.split(" ").every((n) => on.includes(n)));
}

document.addEventListener("switch:run", ({ detail }) => {
  const r = runs[detail];
  light(detail);
  put("rev", `Files ${r.rev}`); put("path", r.path); put("note", r.note);
  put("build", `Build 1.4.2-${r.build}`); put("from", `made from ${r.rev}`); put("why", r.why);
  put("run", `Run #${detail}`); put("status", r.status); put("who", r.who); put("log", r.log);
  document.querySelector('[data-f="status"]').className = r.status;
});
light(13);
