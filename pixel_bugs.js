// 🫙 The Bug jar (pixel_bugs.py): a red message names its bug, and fixing it catches that bug.
// The jar sits by 🐢 Slow once the first bug is in it, and opens a picture book of every kind.
const Bugs = (() => {
  const jar = () => S && S.bugs || {};
  const kinds = () => Object.keys(jar()).length;
  const cardOf = key => (S && S.bug_cards || []).find(c => c.key === key);

  function paint() {
    const b = $("bugJar");
    if (!b || !S) return;
    b.hidden = !kinds();
    b.querySelector("b").textContent = kinds();
  }
  // Under a red message: the bug's name, so a mistake is something to catch, not a fail.
  function seen(out) {
    const c = out && out.bug;
    if (!c) return "";
    const have = jar()[c.key];
    return `<p class="bug-seen"><i class="bug-wiggle">${c.emoji}</i> A <b>${esc(c.name)}</b>! Fix it to catch it${have ? " again" : ""} for your 🫙 jar.</p>`;
  }
  // After the fix: the bug flies into the jar. Returns the line for the top of the box.
  function caught(c) {
    if (!c) return "";
    paint();
    fly(c.emoji);
    StageSFX.plink && StageSFX.plink(c.new ? 9 : 5);
    return `<p class="bug-caught">${c.emoji} ${c.new ? "<b>NEW!</b> " : ""}You caught a <b>${esc(c.name)}</b>! <button class="linkish" data-bug-jar="${esc(c.key)}">🫙 See your jar (${c.kinds})</button></p>`;
  }
  function fly(emoji) {
    const to = $("bugJar").getBoundingClientRect(), from = $("verdict").getBoundingClientRect();
    if (PalStage.calm || !to.width) return;
    const el = document.createElement("div");
    el.className = "bug-fly";
    el.textContent = emoji;
    el.style.left = `${from.left + 30}px`;
    el.style.top = `${from.top + 10}px`;
    el.style.setProperty("--dx", `${to.left + to.width / 2 - from.left - 30}px`);
    el.style.setProperty("--dy", `${to.top + to.height / 2 - from.top - 10}px`);
    document.body.appendChild(el);
    setTimeout(() => {
      el.remove();
      const b = $("bugJar");
      b.classList.remove("bump"); void b.offsetWidth; b.classList.add("bump");
    }, 1100);
  }
  function code(text) {
    return text ? `<pre>${esc(text)}</pre>` : "";
  }
  function open(focus) {
    const all = S.bug_cards || [], have = jar();
    $("bugCount").textContent = `${kinds()} of ${all.length} kinds`;
    $("bugBook").innerHTML = all.map(c => {
      const n = have[c.key] || 0;
      return `<div class="bug-card${n ? " got" : ""}${c.key === focus ? " focus" : ""}">
        <div class="bug-top"><i class="${n ? "bug-wiggle" : ""}">${c.emoji}</i><b>${esc(c.name)}</b>${n ? `<span>× ${n}</span>` : `<span class="bug-not">not caught yet</span>`}</div>
        <p>${esc(c.what)}</p>
        ${c.bad ? `<div class="bug-pair"><div><small>❌ Bug</small>${code(c.bad)}</div><div><small>✅ Fixed</small>${code(c.good)}</div></div>` : ""}
        <p class="bug-fix">🔧 ${esc(c.fix)}</p>
      </div>`;
    }).join("");
    $("bugSheet").hidden = false;
    const f = $("bugBook").querySelector(".focus");
    if (f) f.scrollIntoView({block: "center"});
  }
  $("bugJar").addEventListener("click", () => open());
  $("closeBugs").addEventListener("click", () => { $("bugSheet").hidden = true; });
  document.addEventListener("click", e => {
    const b = e.target.closest("[data-bug-jar]");
    if (b) open(b.dataset.bugJar);
  });
  return {paint, seen, caught, open};
})();
