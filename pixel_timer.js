// ⏱️ The class timer (server.py pixel_timer): the teacher picks how long, and what comes next.
// Every screen shows a small ring that empties, a gentle word at 2 minutes and at 30 seconds,
// then a friendly note with one button to go. Nothing is closed or moved by force: changing
// what you're doing is easier when you can see it coming.
const ClassTimer = (() => {
  const THEN = {hang: ["🎉", "Hang out time", "🎉 Go hang out", "hang"], code: ["💻", "Coding time", "💻 Go to Code", "stage"],
                stop: ["🧹", "Time to pack up", "", ""]};
  let t = null, endsAt = 0, said = {}, tick = 0;
  const chip = $("timerChip");
  const note = document.createElement("div");
  note.id = "timerNote";
  note.hidden = true;
  document.body.appendChild(note);
  function paint() {
    if (!t) { chip.hidden = true; return; }
    const left = Math.max(0, Math.ceil((endsAt - Date.now()) / 1000)), [icon] = THEN[t.then] || ["⏱️"];
    chip.hidden = false;
    const part = t.of ? left / t.of : 0;
    chip.style.setProperty("--part", `${Math.round(part * 360)}deg`);
    chip.querySelector("b").textContent = left ? `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}` : "0:00";
    chip.querySelector("i").textContent = icon;
    chip.classList.toggle("soon", left > 0 && left <= 120);
    const [, words] = THEN[t.then] || ["", ""];
    chip.title = left ? `${words} in ${Math.ceil(left / 60)} minute${left > 60 ? "s" : ""}` : `${words}!`;
    if (left <= 120 && left > 30 && !said[120]) { said[120] = true; if (t.of > 150) gentle(`⏱️ 2 minutes left<small>Then: ${words}</small>`); }
    else if (left <= 30 && left > 0 && !said[30]) { said[30] = true; gentle(`⏱️ 30 seconds<small>Finish what you're doing. Then: ${words}</small>`); }
    else if (!left && !said[0]) { said[0] = true; timeUp(); }
  }
  function gentle(html) {
    if (typeof banner === "function") banner(html, 4000, true);
    if (typeof StageSFX !== "undefined" && StageSFX.plink) StageSFX.plink(4);
  }
  function timeUp() {
    const [icon, words, button, view] = THEN[t.then] || THEN.stop;
    note.innerHTML = `<b>${icon} ${words}!</b>${t.then === "stop" ? "<small>Great work today! 🌟</small>" : ""}` +
      (button ? `<button class="btn main" data-timer-go="${view}">${button}</button>` : "") + `<button class="btn" data-timer-ok="1">OK</button>`;
    note.hidden = false;
    if (typeof StageSFX !== "undefined" && StageSFX.plink) { StageSFX.plink(5); setTimeout(() => StageSFX.plink(8), 250); }
  }
  note.addEventListener("click", e => {
    const go = e.target.closest("[data-timer-go]");
    if (go && typeof showView === "function") showView(go.dataset.timerGo);
    if (go || e.target.closest("[data-timer-ok]")) note.hidden = true;
  });
  function update(view) {
    if (!view) {
      if (t) { t = null; paint(); }
      return;
    }
    if (!t || t.n !== view.n) { said = {}; note.hidden = true; if (view.left > 120) said = {}; else if (view.left > 30) said = {120: true}; else if (view.left > 0) said = {120: true, 30: true}; }
    t = view;
    endsAt = Date.now() + view.left * 1000;
    paint();
    if (!tick) tick = setInterval(() => { if (t) paint(); }, 1000);
  }
  return {update};
})();
