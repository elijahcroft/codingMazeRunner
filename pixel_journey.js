// 🎞️ My journey: the student's own pal walks along every chapter in order, stopping at each one
// they finished, where that chapter's Magic goes off. Ends with what they've done. Calm mode: no
// walking, everything shows at once.
const Journey = (() => {
  const STEP_MS = 1100;
  const sheet = document.createElement("section");
  sheet.id = "journey";
  sheet.className = "sheet";
  sheet.setAttribute("role", "dialog");
  sheet.setAttribute("aria-modal", "true");
  sheet.setAttribute("aria-label", "My journey");
  sheet.hidden = true;
  document.body.appendChild(sheet);
  let ticket = 0;

  function palCanvas() {
    const cv = document.createElement("canvas");
    cv.className = "jy-pal";
    try {
      const d = (S.drawings || []).find(x => x.key === S.pal) || S.pip, f = PixelArt.decode(d.frames[0]);
      cv.width = cv.height = d.size;
      const g = cv.getContext("2d");
      f.forEach((n, i) => { if (n >= 0) { g.fillStyle = d.palette[n]; g.fillRect(i % d.size, Math.floor(i / d.size), 1, 1); } });
    } catch (_) { cv.width = cv.height = 1; }
    return cv;
  }
  const finished = ch => ch.levels.length && ch.levels.every(l => l.stars && l.stars[0]);
  const sleep = ms => new Promise(r => setTimeout(r, ms));

  function moveTo(pal, stop) {
    const box = sheet.querySelector(".jy-path").getBoundingClientRect(), at = stop.getBoundingClientRect();
    pal.style.transform = `translate(${at.left - box.left + at.width / 2 - 20}px, ${at.top - box.top - 30}px)`;
  }
  async function play() {
    const mine = ++ticket, chapters = S.chapters || [], spells = (S.magic && S.magic.spells) || {};
    const done = chapters.filter(finished), missions = chapters.reduce((n, ch) => n + ch.levels.filter(l => l.stars && l.stars[0]).length, 0);
    const lines = (S.hang && S.hang.progress && S.hang.progress.lines) || 0;
    sheet.innerHTML = `<div class="panel sheet-card jy-card">
      <div class="shelf-head"><h2>🎞️ My journey</h2><button class="btn" data-jy-close="1">Close</button></div>
      <p class="jy-say" aria-live="polite">${done.length ? "Here we go!" : "Finish your first chapter to start your journey!"}</p>
      <p class="jy-end" hidden></p>
      <div class="jy-path">${chapters.map(ch => `<div class="jy-stop" data-ch="${esc(ch.key)}"><b>${esc(ch.icon)}</b><small>${esc(ch.name)}</small></div>`).join("")}</div></div>`;
    sheet.hidden = false;
    const pal = palCanvas(), path = sheet.querySelector(".jy-path"), say = sheet.querySelector(".jy-say");
    path.appendChild(pal);
    const stops = [...path.querySelectorAll(".jy-stop")];
    if (stops.length) moveTo(pal, stops[0]);
    const calm = typeof PalStage !== "undefined" && PalStage.calm;
    pal.classList.toggle("jy-still", calm);
    await sleep(calm ? 0 : 500);
    for (const ch of chapters) {
      if (mine !== ticket || sheet.hidden) return;
      if (!finished(ch)) continue;
      const stop = stops[chapters.indexOf(ch)], spell = spells[ch.key];
      moveTo(pal, stop);
      if (!calm) await sleep(STEP_MS * .6);
      stop.classList.add("jy-done");
      if (spell) say.textContent = `${ch.icon} ${ch.name}: ${spell.icon} ${spell.name} magic! ${spell.say}`;
      if (!calm) await sleep(STEP_MS);
    }
    if (mine !== ticket) return;
    const end = sheet.querySelector(".jy-end");
    end.innerHTML = `⭐ <b>${done.length}</b> chapter${done.length === 1 ? "" : "s"} · <b>${missions}</b> mission${missions === 1 ? "" : "s"}${lines ? ` · 💻 <b>${lines}</b> lines of Python` : ""}
      <br><button class="btn main" data-jy-again="1">↻ Watch again</button>`;
    end.hidden = false;
    if (done.length) say.textContent = `What a journey, ${S.you ? S.you.name : "friend"}!`;
  }
  sheet.addEventListener("click", e => {
    if (e.target.closest("[data-jy-close]")) { ticket++; sheet.hidden = true; }
    else if (e.target.closest("[data-jy-again]")) play();
  });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && !sheet.hidden) { ticket++; sheet.hidden = true; } });
  return {open: play};
})();
