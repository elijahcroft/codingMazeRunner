"use strict";
// 🔮 Pip's check: every few missions, the next one opens after three short questions about
// code the student has already made. Nothing here can be failed: a wrong pick gets a hint
// and another go, and the ✖ always closes it. It uses pixel_page.js's S, post, esc, fmt,
// paintCode, readAloud and openMission.
let check = null;
async function openCheck() {
  const out = await post("/pixel/check", {id: me}).catch(() => null);
  if (!out || !out.check) {
    if (out && out.state) { S = out.state; showStars(); }
    return;
  }
  check = {data: out.check, at: Math.max(0, out.check.questions.findIndex(q => !q.done)), coins: 0, busy: false, just: false};
  document.querySelector(".quiz-sheet")?.remove();
  const sheet = document.createElement("div");
  sheet.className = "quiz-sheet check-sheet";
  sheet.innerHTML = `<div class="quiz-card" role="dialog" aria-label="Pip's check"></div>`;
  document.body.appendChild(sheet);
  sheet.addEventListener("click", checkClick);
  PalStage.SFX.play("pop");
  paintCheck();
}
function closeCheck() {
  if (speechSynthesis && speechSynthesis.speaking) speechSynthesis.cancel();
  document.querySelector(".check-sheet")?.remove();
  check = null;
}
function checkLines(q) {
  return q.code.split("\n").map((line, i) => {
    const mark = q.kind !== "bug" ? "" : q.done && q.answer.includes(i) ? " bug-yes" : q.picks.includes(i) ? " bug-no" : (q.glow || []).includes(i) ? " bug-glow" : "";
    const body = `<b>${i + 1}</b><span>${paintCode(line).slice(0, -1) || " "}</span>`;
    return q.kind === "bug" ? `<button type="button" class="${mark}" data-cline="${i}"${q.done || q.picks.includes(i) ? " disabled" : ""}>${body}</button>` : `<div>${body}</div>`;
  }).join("");
}
function checkWords(q) {
  return q.kind === "bug" ? `${q.ask} The job was: ${q.job} Tap the line with the bug.` : `${q.ask} Read the code, then pick.`;
}
function paintCheck() {
  const card = document.querySelector(".check-sheet .quiz-card");
  if (!card || !check) return;
  const d = check.data, qs = d.questions, n = qs.length;
  const dots = `<div class="quiz-dots">${qs.map((q, i) => `<i class="${q.done ? "yes" : i === check.at ? "now" : ""}">${q.done ? "✓" : ""}</i>`).join("")}</div>`;
  const x = `<button class="quiz-x" type="button" data-cdo="close" aria-label="Close">✖</button>`;
  if (check.at >= n) {
    card.innerHTML = `${x}<h3>🔮 Pip's check</h3>${dots}
      <p class="quiz-end">🌟 You did it! 🌟</p>
      <p class="quiz-ask" style="text-align:center">You read code like a real coder!${check.coins ? ` +${check.coins} 🪙` : ""}</p>
      <button class="quiz-go" type="button" data-cdo="go">▶ Next mission: ${esc(d.name)}</button>`;
    return;
  }
  const q = qs[check.at];
  const head = q.kind === "bug" ? `🐞 ${esc(q.ask)}` : `🔮 ${esc(q.ask)}`;
  const from = q.review ? `🔁 Remember this one? From ${esc(q.name)}.` : `From ${esc(q.name)}.`;
  const picks = q.kind === "guess" ? `<div class="quiz-picks">${q.choices.map((c, i) => {
    const cls = q.done && i === q.answer ? "yes" : q.picks.includes(i) ? "no" : "";
    return `<button type="button" data-cpick="${i}" class="${cls}"${q.done || q.picks.includes(i) ? " disabled" : ""}>${esc(c)}</button>`;
  }).join("")}</div>` : "";
  const said = q.done
    ? `<p class="quiz-said yes">✅ ${check.just ? (q.picks.length === 1 ? `Right! +${d.coins} 🪙` : "You found it!") : "Found it!"}<small>${fmt(q.why)}</small></p>
       <button class="quiz-go" type="button" data-cdo="next">${check.at + 1 < n ? "Next question →" : "Done →"}</button>`
    : q.hint ? `<p class="quiz-said soft" role="status">💡 ${fmt(q.hint)}${q.glow ? "<small>Look at the glowing line.</small>" : ""}</p>` : "";
  card.innerHTML = `${x}<h3>🔮 Pip's check · ${check.at + 1} of ${n}</h3>${dots}
    ${check.at === 0 && !q.done && !q.picks.length ? `<p class="quiz-job">Answer ${n} questions to open <b>${esc(d.name)}</b>. You can try again if you miss!</p>` : ""}
    <p class="quiz-ask">${head} <button class="hear" type="button" data-cdo="hear" title="Read this to me" aria-label="Read this to me">🔈</button></p>
    <p class="quiz-job">${q.kind === "bug" ? `The job was: ${fmt(q.job)} ${q.done ? "" : "<b>Tap the line with the bug.</b>"}` : `${from} Read the code, then pick.`}</p>
    <div class="quiz-code">${checkLines(q)}</div>${picks}${said}`;
}
async function checkAnswer(choice) {
  if (!check || check.busy) return;
  const at = check.at, q = check.data.questions[at];
  if (q.done || q.picks.includes(choice)) return;
  check.busy = true;
  const out = await post("/pixel/check", {id: me, n: at, choice}).catch(() => null);
  if (!check) return;
  check.busy = false;
  if (!out || !out.check) return;
  check.data = out.check;
  check.coins += out.coins || 0;
  check.just = !!out.right;
  if (out.right) { PalStage.SFX.climb(out.check.questions.filter(x => x.done).length * 3); PalStage.SFX.play("ding"); }
  else PalStage.SFX.play("boing");
  if (typeof out.total === "number") { S.hang.coins = out.total; showStars(); }
  if (out.lv) S.lv = out.lv;
  if (out.state) { S = out.state; showStars(); }
  paintCheck();
}
function checkClick(e) {
  const t = e.target.closest("[data-cpick], [data-cline], [data-cdo]");
  if (!t) { if (e.target.classList.contains("check-sheet")) closeCheck(); return; }
  if (t.dataset.cpick) checkAnswer(+t.dataset.cpick);
  else if (t.dataset.cline) checkAnswer(+t.dataset.cline);
  else if (t.dataset.cdo === "hear") { const q = check.data.questions[check.at]; if (q) readAloud(checkWords(q)); }
  else if (t.dataset.cdo === "next") {
    check.just = false;
    check.at = check.data.questions.findIndex(q => !q.done);
    if (check.at < 0) { check.at = check.data.questions.length; PalStage.SFX.play("jackpot"); Joy.party(140); }
    paintCheck();
  }
  else if (t.dataset.cdo === "go") { const key = check.data.unlocks; closeCheck(); openMission(key); }
  else closeCheck();
}
