// ⌨️ Symbol warm-up: one minute of the keys kids hunt for, ( ) : " [ ] { } = _ ,
// Each symbol floats across; type it before it reaches the side. It floats faster as their best grows.
// Reads e.key, so it works on any keyboard layout. The class's slow symbols go to the teacher.
const Symbols = (() => {
  const SECONDS = 60;
  const HINTS = {"(": "Shift + 9", ")": "Shift + 0", ":": "Shift + ;", '"': "Shift + 2, or Shift + '", "[": "the [ key", "]": "the ] key",
                 "{": "Shift + [", "}": "Shift + ]", "=": "the = key", "_": "Shift + -", ",": "the , key"};
  const KEYS = Object.keys(HINTS);
  const SAY = {"[": "open square bracket", "]": "close square bracket", ";": "semicolon", "-": "minus", "=": "equals", ",": "comma", "'": "quote"};   // 🔈
  const sheet = document.createElement("section");
  sheet.id = "symbolsSheet";
  sheet.className = "sym-sheet";
  sheet.setAttribute("role", "dialog");
  sheet.setAttribute("aria-modal", "true");
  sheet.setAttribute("aria-label", "Symbol warm-up");
  sheet.hidden = true;
  document.body.appendChild(sheet);
  let on = false, hits = 0, ms = {}, misses = {}, cur = "", shownAt = 0, endAt = 0, clock = 0, length = SECONDS * 1000;
  let race = null, raced = new Set(), raceClock = 0;      // ⌨️ the teacher's Symbol race: {rid, typed since the last send}
  let focus = "", focusEnd = 0;                            // 🎯 a race starts with only the class's slowest key
  const focusing = () => focus && performance.now() < focusEnd;

  const best = () => (S && S.symbol_best) || 0;
  const crossSeconds = () => Math.max(2.5, 7 - best() * 0.1);
  function pick() {
    if (focusing()) return focus;
    // A symbol missed more comes round more often, never the same one twice in a row.
    const pool = KEYS.filter(k => k !== cur).flatMap(k => Array(1 + Math.min(3, misses[k] || 0)).fill(k));
    return pool[Math.floor(Math.random() * pool.length)];
  }
  function next() {
    cur = pick();
    shownAt = performance.now();
    const fly = sheet.querySelector(".sym-fly");
    fly.querySelector("b").textContent = cur;
    fly.querySelector("small").textContent = HINTS[cur];
    if (typeof easyReadCard === "function") easyReadCard(HINTS[cur].replace(/ \+ /g, " and ").replace(/, /g, " ").replace(/[\[\]{}()";:,=_'-]/g, ch => SAY[ch] || ch));
    fly.style.animation = "none";
    void fly.offsetWidth;                      // start the float again from the right
    fly.style.animation = `sym-float ${crossSeconds()}s linear forwards`;
  }
  function paintClock() {
    const left = Math.max(0, endAt - performance.now());
    sheet.querySelector(".sym-time i").style.width = `${100 * left / length}%`;
    sheet.querySelector(".sym-score").textContent = `⭐ ${hits}`;
    const head = sheet.querySelector(".sym-race");
    if (head) head.textContent = focusing() ? `🎯 First, everyone: only ${focus}` : "⌨️ Symbol race! The whole class together";
    if (!left) finish();
  }
  function open() {
    if (document.activeElement) document.activeElement.blur();      // keys come here, not into the code
    sheet.innerHTML = `<div class="panel sym-card"><h2>⌨️ Symbol warm-up</h2>
      <p>Symbols float by. Type each one before it reaches the side! These are the keys that slow coding down most.</p>
      <p class="sym-keys">${KEYS.map(k => `<code>${esc(k)}</code>`).join(" ")}</p>
      <p>${best() ? `Your best: <b>${best()}</b>. ` : ""}One minute.</p>
      <p><button class="btn main" data-sym-go="1">▶ Start</button> <button class="btn" data-sym-close="1">Close</button></p></div>`;
    sheet.hidden = false;
    sheet.querySelector("[data-sym-go]").focus();
  }
  function start(raceId = "", raceMs = 0, raceFocus = "", focusMs = 0) {
    hits = 0; ms = {}; misses = {}; cur = "";
    focus = KEYS.includes(raceFocus) ? raceFocus : "";
    focusEnd = performance.now() + focusMs;
    race = raceId ? {rid: raceId, typed: []} : null;
    length = raceId ? raceMs : SECONDS * 1000;
    sheet.innerHTML = `<div class="panel sym-card sym-play">${race ? `<h2 class="sym-race">⌨️ Symbol race! The whole class together</h2>` : ""}<div class="sym-top"><span class="sym-score"></span><span class="sym-time"><i></i></span>
      <button class="btn" data-sym-close="1">Stop</button></div>
      <div class="sym-lane"><div class="sym-fly"><b></b><small></small></div></div>
      <p class="sym-tip">Type the symbol. Hold <b>Shift</b> for the ones on top of a key.</p></div>`;
    sheet.querySelector(".sym-fly").addEventListener("animationend", () => {      // too slow: it counts as a miss
      if (!on) return;
      misses[cur] = (misses[cur] || 0) + 1;
      next();
    });
    on = true;
    endAt = performance.now() + length;
    clock = setInterval(paintClock, 200);
    clearInterval(raceClock);
    if (race) raceClock = setInterval(sendRace, 3000);
    paintClock();
    next();
  }
  function sendRace() {
    if (!race) return Promise.resolve(null);
    const typed = race.typed;
    race.typed = [];
    return post("/pixel/symbol_race", {id: me, rid: race.rid, hits, typed}).catch(() => null);
  }
  async function finish() {
    if (!on) return;
    on = false;
    clearInterval(clock);
    clearInterval(raceClock);
    const raceOut = race ? await sendRace() : null;
    race = null;
    const slow = Object.entries(ms).map(([k, t]) => [k, t.reduce((a, b) => a + b, 0) / t.length])
      .concat(Object.keys(misses).filter(k => !ms[k]).map(k => [k, 99999])).sort((a, b) => b[1] - a[1])[0];
    sheet.innerHTML = `<div class="panel sym-card"><h2>⌨️ ${hits} symbol${hits === 1 ? "" : "s"}!</h2><p class="sym-result">…</p>
      ${slow ? `<p>Your slowest: <code>${esc(slow[0])}</code> is ${esc(HINTS[slow[0]])}.</p>` : ""}
      <p><button class="btn main" data-sym-go="1">↻ Again</button> <button class="btn" data-sym-close="1">Done</button></p></div>`;
    const out = await post("/pixel/symbols", {id: me, hits, ms, misses}).catch(() => null);
    const box = sheet.querySelector(".sym-result");
    if (!box) return;
    if (!out || out.error) { box.textContent = "That didn't save, but well done!"; return; }
    if (S) S.symbol_best = out.best;
    box.textContent = (raceOut && raceOut.total ? `🏁 The whole class typed ${raceOut.total} together! ` : "")
      + (out.new_best ? `🎉 New best! ` : `Your best: ${out.best}. `) + (out.coins ? `+${out.coins} 🪙 for today's warm-up.` : "");
  }
  function close() {
    on = false;
    clearInterval(clock);
    clearInterval(raceClock);
    race = null;
    sheet.hidden = true;
  }
  document.addEventListener("keydown", e => {
    if (sheet.hidden) return;
    if (e.key === "Escape") { e.preventDefault(); close(); return; }
    if (!on || e.key.length !== 1 || e.ctrlKey || e.metaKey || e.altKey) return;
    e.preventDefault();
    const fly = sheet.querySelector(".sym-fly");
    if (e.key === cur) {
      hits++;
      (ms[cur] = ms[cur] || []).push(Math.round(performance.now() - shownAt));
      if (race) race.typed.push(cur);
      fly.classList.remove("sym-miss");
      next();
      paintClock();
    } else {
      misses[cur] = (misses[cur] || 0) + 1;
      fly.classList.remove("sym-miss");
      void fly.offsetWidth;
      fly.classList.add("sym-miss");
    }
  }, true);
  sheet.addEventListener("click", e => {
    if (e.target.closest("[data-sym-go]")) start();
    else if (e.target.closest("[data-sym-close]")) close();
  });
  /** ⌨️ The teacher started a Symbol race: join it once, straight into the game, ending when it ends. */
  function raceNow(rid, msLeft, raceFocus = "", focusMs = 0) {
    if (on || raced.has(rid) || msLeft < 5000) return;
    raced.add(rid);
    if (document.activeElement) document.activeElement.blur();
    sheet.hidden = false;
    start(rid, msLeft, raceFocus, focusMs);
  }
  return {open, close, race: raceNow, get playing() { return on; }};
})();
