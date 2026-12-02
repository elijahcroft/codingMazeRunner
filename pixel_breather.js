// 🫧 Breather: a calm minute for a student who has missed a few times in a row.
// Their own pal breathes in (grows) and out (shrinks) three times, while a real for loop
// lights up beside it, line by line, with what `breath` holds each time round.
// No sound, no flashing, and it never opens by itself: the student picks it.
const Breather = (() => {
  const IN_MS = 4000, OUT_MS = 5000, ROUNDS = 3;
  const LINES = ["for breath in range(3):", "    breathe_in()", "    breathe_out()", 'say("Ready!")'];
  const sheet = document.createElement("section");
  sheet.id = "breather";
  sheet.setAttribute("role", "dialog");
  sheet.setAttribute("aria-modal", "true");
  sheet.setAttribute("aria-label", "Take a breather");
  sheet.hidden = true;
  document.body.appendChild(sheet);
  let ticket = 0;

  function pal() {
    const cv = document.createElement("canvas");
    try {
      const d = (S.drawings || []).find(x => x.key === S.pal) || S.pip, f = PixelArt.decode(d.frames[0]);
      cv.width = cv.height = d.size;
      const g = cv.getContext("2d");
      f.forEach((n, i) => { if (n >= 0) { g.fillStyle = d.palette[n]; g.fillRect(i % d.size, Math.floor(i / d.size), 1, 1); } });
    } catch (_) { cv.width = cv.height = 1; }
    cv.className = "br-pal";
    return cv;
  }
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  function light(n, breath) {
    sheet.querySelectorAll(".br-code div").forEach((row, i) => row.classList.toggle("on", i === n));
    sheet.querySelector(".br-var").innerHTML = breath === null ? "&nbsp;" : `breath is <b>${breath}</b>`;
  }
  async function count(word, ms, my) {
    const el = sheet.querySelector(".br-say");
    const secs = Math.round(ms / 1000);
    for (let s = 1; s <= secs; s++) {
      if (my !== ticket) return false;
      el.innerHTML = `${word}… <b>${s}</b>`;
      await sleep(1000);
    }
    return my === ticket;
  }
  async function open(everyone) {
    const my = ++ticket;
    sheet.innerHTML = `<div class="br-card">
      <button class="btn br-x" data-br="close">✕ Stop</button>
      <h2>🫧 ${everyone ? "Class breather: everyone together" : "Breather"}</h2>
      <div class="br-body">
        <div class="br-left"><div class="br-code">${LINES.map(l => `<div>${esc(l)}</div>`).join("")}</div><p class="br-var">&nbsp;</p></div>
        <div class="br-right"><div class="br-ring"></div></div>
      </div>
      <p class="br-say">Get comfy. We'll start in a moment.</p>
      <p class="br-end" hidden><button class="btn main" data-br="close">💻 Back to my code</button> <button class="btn" data-br="again">🫧 Once more</button></p>
    </div>`;
    const ring = sheet.querySelector(".br-ring");
    ring.appendChild(pal());
    sheet.hidden = false;
    await sleep(1500);
    for (let breath = 0; breath < ROUNDS; breath++) {
      if (my !== ticket) return;
      light(0, breath);
      await sleep(900);
      light(1, breath);
      ring.style.transitionDuration = `${IN_MS}ms`;
      ring.classList.add("in");
      if (!await count("Breathe in", IN_MS, my)) return;
      light(2, breath);
      ring.style.transitionDuration = `${OUT_MS}ms`;
      ring.classList.remove("in");
      if (!await count("Breathe out", OUT_MS, my)) return;
    }
    if (my !== ticket) return;
    light(3, null);
    sheet.querySelector(".br-say").innerHTML = "<b>Ready!</b> The loop went round 3 times: breath was 0, then 1, then 2.";
    sheet.querySelector(".br-end").hidden = false;
  }
  function close() {
    ticket++;
    sheet.hidden = true;
  }
  sheet.addEventListener("click", e => {
    const b = e.target.closest("[data-br]");
    if (!b) return;
    if (b.dataset.br === "again") open(sheet.querySelector("h2").textContent.includes("together"));
    else close();
  });
  addEventListener("keydown", e => { if (e.key === "Escape" && !sheet.hidden) close(); });
  document.addEventListener("click", e => { if (e.target.closest("[data-breather]")) open(); });
  // The button that offers it, for the stuck message and anywhere else.
  const button = () => `<button class="btn" data-breather="1">🫧 Take a breather</button>`;
  // 🫧 The teacher's Class breather: each press opens it once on every screen.
  function together(at) {
    let seen = 0;
    try { seen = Number(sessionStorage.getItem("pixelBreather")) || 0; } catch (_) {}
    if (at <= seen) return;
    try { sessionStorage.setItem("pixelBreather", at); } catch (_) {}
    open(true);
  }
  return {open, close, button, together};
})();
