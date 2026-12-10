"use strict";
// 🔋 Pal power: the Hang out runs on a battery that only coding charges. An empty one makes the pal
// sleepy: it can walk and talk, and the fun things wait until the student codes something.
// 🔧 Tinker tags: click a toy, then change its code. Everyone gets that version for a few minutes.
let power = null, tinkerToy = null, tinkerJob = null, tinkerDone = false, tinkerTimer = 0, tinkerOffered = -1e9, tinkerHere = null, tinkerOpening = 0, tinkerAway = 0;
const tinkerSkips = new Map();                       // how many times a toy's 🔧 was left alone
const TINKER_OFFER_GAP = 120000, TINKER_SHOWN = 8000;

function paintPower(now) {
  const was = power, b = $("palPower");
  power = now || null;
  b.hidden = !power;
  if (!power) { $("powerCard").hidden = true; return; }
  if (!was || was.bars !== power.bars) {
    b.classList.toggle("low", power.bars <= 1);
    b.innerHTML = (power.sleepy ? "😴" : "🔋") + [1, 2, 3, 4, 5].map(n => `<i class="${n <= power.bars ? "on" : ""}"></i>`).join("");
    b.setAttribute("aria-label", `Pal power: ${power.bars} of 5 bars`);
  }
  if (was && was.bars === 2 && power.bars === 1) tipFor("🥱 Your pal is getting sleepy. Code something soon!", 6000);
  if (was && !was.sleepy && power.sleepy) tipFor("😴 Your pal is sleepy. You can still walk and talk. Click 🔋 to wake it up.", 8000);
  if (!power.sleepy) { if (was && was.sleepy) $("powerCard").hidden = true; }
}
// A sleepy pal tried something fun: a short line on the picture, not a card over it. Tap 🔋 for the ways to wake it.
function powerSaw(out) {
  if (!out || !out.sleepy) return;
  banner("😴 Your pal is sleepy<small>Tap 🔋 to wake it up</small>", 2500);
  const b = $("palPower");
  b.classList.remove("bump"); void b.offsetWidth; b.classList.add("bump");
}
function powerCard() {
  if (roomPane === "tinker" || roomPane === "chest" || codePane()) return;
  const el = $("powerCard"), next = nextCoding(), sleepy = power && power.sleepy;
  el.innerHTML = `<h3>${sleepy ? "😴 Your pal is sleepy" : "🔋 Pal power"}</h3><p>${sleepy ? "Code something to wake it up!" : "Coding fills the battery."}</p><div class="power-row">
    <button type="button" data-power="toy">🔧 Change a toy's code</button>
    ${S.hang.bolt ? `<button type="button" data-power="bolt">🤖 ${S.hang.bolt.found ? "Code Bolt" : `Find Bolt (${esc(placeWord(S.hang.bolt.lost && S.hang.bolt.lost.place))})`}</button>` : ""}
    <button type="button" data-power="chest">🧰 Code a chest open</button>
    ${next && !next.free ? `<button type="button" data-power="mission">💻 ${next.fix ? "Fix it" : next.turn ? "Your turn" : "Mission"}: ${esc(next.name)} (fills it up)</button>` : ""}
    <button type="button" class="later" data-power="later">Not now</button></div>`;
  el.hidden = false;
}
$("palPower").addEventListener("click", () => { if ($("powerCard").hidden) powerCard(); else $("powerCard").hidden = true; });
$("roomHost").addEventListener("pointerdown", e => {      // a tap on the room outside the card puts it away
  if (!$("powerCard").hidden && !e.target.closest("#powerCard, #palPower")) $("powerCard").hidden = true;
}, true);
$("powerCard").addEventListener("click", async e => {
  const b = e.target.closest("[data-power]");
  if (!b) return;
  $("powerCard").hidden = true;
  const what = b.dataset.power;
  if (what === "mission") { goCode(); return; }
  if (what === "later") return;
  if (what === "bolt") { if (S.hang.bolt.found) openBot("bolt"); else findBolt(); return; }
  if (atHome()) {            // the toys and the chests are outside
    await goHome("out");
    for (let i = 0; i < 20 && atHome(); i++) await new Promise(r => setTimeout(r, 200));
    if (atHome()) return;
  }
  if (what === "chest") { goToChest(); return; }
  const mine = myMember();
  if (!mine) return;
  const toy = PalHang.toysOf(roomStage.state.places).filter(t => t.fx !== "hoop" && t.fx !== "fetch")
    .sort((a, b) => Math.abs(a.x - mine.x) - Math.abs(b.x - mine.x))[0];
  if (toy) openTinker(toy);
});

// ---- 🔧 A toy that was clicked --------------------------------------------------------------------
const tinkerKey = t => t.place + t.fx;
function playToyHere(toy) {
  if (!atHome()) toy = Object.assign({}, toy, {place: roomStage.state.places[Math.floor(toy.x / PalStage.W)]});
  if (power && power.sleepy && !atHome() && !inRound()) { openTinker(toy); return; }      // a sleepy pal's way to wake up
  tap("toy", {name: toy.fx, x: toy.x, y: toy.y});
  if (atHome() || inRound() || !extraOn("toy")) return;      // ✨ toy code is an extra
  const low = power && power.bars <= 2, now = performance.now();
  if (!low && (now - tinkerOffered < TINKER_OFFER_GAP || (tinkerSkips.get(tinkerKey(toy)) || 0) >= 2)) return;
  tinkerOffered = now;
  tinkerHere = toy;
  tinkerSkips.set(tinkerKey(toy), (tinkerSkips.get(tinkerKey(toy)) || 0) + 1);
  $("tinkerTag").textContent = "🔧 See its code";
  $("tinkerTag").hidden = false;
  clearTimeout(tinkerTimer);
  tinkerTimer = setTimeout(() => { $("tinkerTag").hidden = true; }, TINKER_SHOWN);
}
$("tinkerTag").addEventListener("click", () => {
  $("tinkerTag").hidden = true;
  if (!tinkerHere) return;
  tinkerSkips.delete(tinkerKey(tinkerHere));
  openTinker(tinkerHere);
});
async function openTinker(toy) {
  const ask = ++tinkerOpening;
  fishing = null; chestWanted = null;
  const out = await tap("tinker", {toy: toy.fx, place: toy.place});
  if (ask !== tinkerOpening) return;
  if (!out || out.error) { tipFor(out && out.error.length > 4 ? out.error : "Couldn't open the toy. Please try again.", 4000); return; }
  walkTo(toy.x, toy.y);
  tinkerToy = toy;
  tinkerJob = {loops: out.loops, moves: out.chips, code: out.code, answer: null, powers: out.powers || []};
  tinkerDone = false;
  raceFor = "tinker:" + tinkerKey(toy); raceCode = out.code.trimEnd(); raceMsg = ""; raceGood = false; raceHelp = 0; raceOut = 0;
  roomPane = "tinker"; artArmed = furnArmed = buyArmed = null;
  buildRoomButtons();
  PalStage.SFX.play("ding");
}
function leaveTinker() {
  tinkerOpening++;
  tinkerToy = null;
  roomPane = "do";
  buildRoomButtons();
}
function buildTinkerPane(box) {
  box.classList.add("games-pane");
  if (!tinkerToy) { box.innerHTML = ""; return; }
  box.innerHTML = `<div class="chest-head"><span class="chest-icon" aria-hidden="true">🔧</span>
      <div><h4>This toy runs on code</h4><small>Everyone gets your version!</small></div>
      <button data-tinkerleave>← Leave</button></div>
    <div class="chest-want"><small>${tinkerJob.loops ? "Try it: change the number in range( ), or add a line." : "Try it: tap a green button to add a line."}</small></div>` +
    raceEditor(tinkerJob, false, true) + powersNote(tinkerJob.powers) +
    (tinkerJob.answer ? `<p class="me-note">💡 Try this. Type it, or tap the buttons:</p><pre class="race-reveal">${esc(tinkerJob.answer)}</pre>` : "");
}
/** ⚡ Chapter powers: what each finished chapter lets a toy do, and which ones they've used. */
function powersNote(powers) {
  if (!powers || !powers.length) return `<p class="me-note">⚡ Finish a chapter in 💻 Code to get a power for the toys.</p>`;
  return `<div class="chest-want"><small><b>⚡ Your powers</b> (+10 🪙 the first time each one works in a toy)</small>${powers.map(x =>
    `<p class="me-note">${x.done ? "✅" : x.icon} <b>${esc(x.name)}</b>: ${esc(x.ask)}</p>`).join("")}</div>`;
}
async function tinkerRun(code) {
  const toy = tinkerToy;
  if (!toy) return;
  const out = await tap("tinker", {toy: toy.fx, place: toy.place, code});
  if (toy !== tinkerToy) return;
  if (!out) raceSay("Couldn't reach the Hang out. Please try again.", false);
  else if (out.error) raceSay(out.error, false);
  else {
    raceCode = code;
    if (out.powers) tinkerJob.powers = out.powers;
    if (out.power) PalStage.SFX.play("fanfare");
    raceSay(out.message, !!out.charged || !!out.power);
    tinkerJob.answer = out.answer || null;
    if (out.charged) {
      tinkerDone = true;
      PalStage.SFX.play("fanfare");
      if (out.bars) paintPower({bars: out.bars, sleepy: false});
    } else if (!out.ran) PalStage.SFX.play("boing");
    buildRoomButtons();
  }
  const show = document.querySelector("#roomButtons .race-reveal") || $("raceMsg");
  if (show) show.scrollIntoView({block: "nearest"});
}
// Walked away from the toy, or went home? The usual buttons come back.
setInterval(() => {
  if (roomPane !== "tinker" || !tinkerToy || !roomStage) return;
  const mine = myMember();
  if (!mine) return;
  // Twice in a row, so a pal that is just about to set off isn't taken for one that walked away.
  tinkerAway = atHome() || (Math.abs(mine.x - mine.tx) <= 1 && Math.abs(mine.x - tinkerToy.x) > 50) ? tinkerAway + 1 : 0;
  if (tinkerAway >= 2) leaveTinker();
}, 600);
