"use strict";
// 🤖 Bolt, the lost robot: it hides somewhere new each day, follows whoever finds it, does what they
// code, and grows. 🤝 Secret handshakes: two friends each code a half, and their high-fives play both.
// The code box, its buttons and the chips are the Code race's (pixel_games.js). See pixel_bolt.py.
const codePane = () => ["bolt", "shake", "bell", "cave"].includes(roomPane);
let botJob = null, botDone = false, botAsk = 0, shakeSeat = 0, shakeTimer = 0, shakeAt = -1e9, shakeHere = null, boltWanted = false;
const shakeSkips = new Map();                        // how many times the offer with a friend was left alone
const SHAKE_OFFER_GAP = 120000, SHAKE_SHOWN = 9000;
const codePaneBusy = () => codePane() && !botDone && !!botJob && !botJob.stones;

// ---- 🤖 Bolt ----------------------------------------------------------------------------------------
function paintBolt(view) {
  if (view === undefined) return;
  S.hang.bolt = view;             // null: the teacher has it off
  if (roomStage) roomStage.state.lostBolt = view && view.lost ? Object.assign({boltLost: true, stage: view.stage}, view.lost) : null;
}
function boltPictureInto(cv, stage, zoom = 3) {
  const img = PalItems.bolt(stage);
  cv.width = img.width * zoom; cv.height = img.height * zoom;
  const g = cv.getContext("2d");
  g.imageSmoothingEnabled = false;
  g.drawImage(img, 0, 0, cv.width, cv.height);
}
const nearBot = (b, x, y) => { const k = PalStage.scaleAt(b.y), base = PalStage.groundOf(b) - (b.hop || 0); return Math.abs(x - b.x) < 16 * k && y > base - 38 * k && y < base + 4; };
/** A click on a Bolt: yours opens its code, a friend's does its code, and the lost one is found. */
function clickBolt(x, y, hit) {
  const lost = !atHome() && roomStage.state.lostBolt;
  if (lost && nearBot(lost, x, y)) { findBolt(); return true; }
  boltWanted = false;
  const bot = roomStage.state.room.map(m => m.bolt).filter(Boolean).reverse().find(b => nearBot(b, x, y));
  if (!bot || (hit && hit.y > bot.y)) return false;
  if (bot.boltOf.me && hit && !hit.me) return false;      // your own Bolt walks beside you: a click on a friend is for the friend
  if (bot.boltOf.me) openBot("bolt"); else tap("bolt", {do: "poke", seat: bot.boltOf.seat});
  return true;
}
async function findBolt() {
  if (atHome()) {
    await goHome("out");
    for (let i = 0; i < 20 && atHome(); i++) await new Promise(r => setTimeout(r, 200));
    if (atHome()) return;
  }
  const lost = roomStage.state.lostBolt;
  if (!lost) return;
  boltWanted = true;
  walkTo(lost.x - 24, lost.y);
  tipFor("🤖 Walking to Bolt...", 2500);
}
// Got to the lost Bolt? Then it's found.
setInterval(async () => {
  const mine = boltWanted && roomStage && roomStage.state && myMember(), lost = mine && roomStage.state.lostBolt;
  if (!lost || atHome() || Math.abs(mine.x - lost.x) > 40) return;
  boltWanted = false;
  const out = await tap("bolt", {do: "find"});
  if (!out || out.error) { if (out && out.error.length > 4) tipFor(out.error, 4000); return; }
  paintBolt(out.view);
  Joy.party(60);
  PalStage.SFX.play("fanfare");
  openBot("bolt");
}, 400);
/** The card in 🐾 Pets. */
function boltCardHtml() {
  const b = S.hang.bolt;
  if (!b) return "";
  const n = b.next ? Math.round(100 * (b.xp - b.from) / (b.next[0] - b.from)) : 100;
  return `<div class="mk-card"><canvas data-botpic="${b.stage}"></canvas><p><b>🤖 ${esc(b.name)}</b><br><small>${b.found ? (b.next ? `${b.xp} of ${b.next[0]} new things coded. Next: ${esc(b.next[1])}` : "It's as big as it gets!") : `Bolt is lost! It's in the ${esc(placeWord(b.lost && b.lost.place))}.`}</small></p></div>` +
    (b.next ? `<i class="goal-bar wide-bar"><i style="width:${n}%"></i></i>` : "") +
    `<button class="wide" data-bolt="${b.found ? "code" : "find"}"><span>🤖</span>${b.found ? "Code Bolt" : "Find Bolt"}</button>`;
}
const placeWord = key => (PLACE_NAMES[key] || ["", "Hang out"])[1];
function paintBotPictures(box) { box.querySelectorAll("[data-botpic]").forEach(cv => boltPictureInto(cv, +cv.dataset.botpic)); }
$("roomButtons").addEventListener("click", e => {
  const b = e.target.closest("[data-bolt]");
  if (b) { if (b.dataset.bolt === "code") openBot("bolt"); else findBolt(); }
  else if (e.target.closest("[data-botleave]")) leaveBot();
});

// ---- The code box, for Bolt or for a handshake --------------------------------------------------------
// `seat` is the friend's seat for a handshake, and which stone at the cave (or null for all three).
async function openBot(pane, seat = 0) {
  const ask = ++botAsk;
  fishing = null; chestWanted = null;
  const out = await tap(pane, botAbout(pane, seat));
  if (ask !== botAsk) return;
  if (!out || out.error) { tipFor(out && out.error.length > 4 ? out.error : "Couldn't open the code. Please try again.", 4000); return; }
  shakeSeat = seat;
  botJob = {loops: out.loops, moves: out.chips, code: out.code, answer: null, name: out.name, theirs: out.theirs, stones: out.stones, wait: out.wait, icons: out.icons};
  botDone = false;
  raceFor = pane + ":" + seat; raceCode = (out.code || "").trimEnd(); raceMsg = ""; raceGood = false; raceHelp = 0; raceOut = 0;
  roomPane = pane; artArmed = furnArmed = buyArmed = null;
  $("shakeTag").hidden = $("tinkerTag").hidden = true;
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
  PalStage.SFX.play("ding");
}
const botAbout = (pane, seat) => pane === "shake" ? {seat} : pane === "cave" && seat !== null ? {stone: seat} : {};
function leaveBot() {
  botAsk++;
  roomPane = "do";
  buildRoomButtons();
}
function buildBotPane(box) {
  box.classList.add("games-pane");
  if (!botJob || (roomPane === "bolt" && !S.hang.bolt)) { box.innerHTML = ""; return; }
  const b = S.hang.bolt, shake = roomPane === "shake";
  if (roomPane === "cave" && botJob.stones) { buildCavePane(box); return; }
  const head = roomPane === "bell" ? `<span class="chest-icon" aria-hidden="true">🔔</span><div><h4>Your doorbell</h4></div>`
    : roomPane === "cave" ? `<span class="chest-icon" aria-hidden="true">🪨</span><div><h4>Stone ${shakeSeat + 1}</h4></div>`
    : shake ? `<span class="chest-icon" aria-hidden="true">🤝</span><div><h4>Handshake with ${esc(botJob.name)}</h4><small>You code a part. ${esc(botJob.name)} codes a part.</small></div>`
    : `<canvas class="chest-icon" data-botpic="${b.stage}"></canvas><div><h4>${esc(b.name)}</h4></div>`;
  box.innerHTML = `<div class="chest-head">${head}<button data-botleave>← Leave</button></div>
    <div class="chest-want">${roomPane === "cave" ? `<b>${esc(botJob.name)}</b><small>${esc(botJob.icons)}</small>` : ""}<small>${roomPane === "cave" ? "Tap the green buttons to add code." : botJob.loops ? "Try it: change the number in range( ), or add a line." : "Try it: tap a green button to add a line."}</small>` +
    (roomPane !== "bolt" ? "" : `<small>🌟 ${b.next ? `${b.xp} of ${b.next[0]} to grow. Then it can ${esc(b.next[2])}()!` : "It's as big as it gets!"}</small>`) +
    (shake && botJob.theirs ? `<small>${esc(botJob.name)}'s part:</small><pre class="race-reveal">${esc(botJob.theirs.trimEnd())}</pre>` : "") + `</div>` +
    raceEditor(botJob, false, true) +
    (botJob.answer ? `<p class="me-note">💡 Try this. Type it, or tap the buttons:</p><pre class="race-reveal bot-answer">${esc(botJob.answer)}</pre>` : "");
  paintBotPictures(box);
}
async function botRun(code) {
  const pane = roomPane, seat = shakeSeat, ask = botAsk;
  const out = await tap(pane, Object.assign(botAbout(pane, seat), {code}));
  if (ask !== botAsk || roomPane !== pane) return;
  if (!out) raceSay("Couldn't reach the Hang out. Please try again.", false);
  else if (out.error) raceSay(out.error, false);
  else {
    raceCode = code;
    raceSay(out.message, !!out.charged);
    botJob.answer = out.answer || null;
    if (out.charged) {
      botDone = true;
      PalStage.SFX.play(out.grew ? "levelup" : "fanfare");
      if (out.bars) paintPower({bars: out.bars, sleepy: false});
      if (out.chips) botJob.moves = out.chips;
      paintBolt(out.view);
      if (out.grew) boltGrew(out);
      if (out.done) Joy.party(90);
      if (pane === "cave") { roomPane = "do"; tipFor(out.message, 6000); }
    } else if (!out.ran) PalStage.SFX.play("boing");
    buildRoomButtons();
  }
  const show = botJob.answer ? document.querySelector("#roomButtons .bot-answer") : $("raceMsg");
  if (show) show.scrollIntoView({block: "nearest"});
}
/** 🎉 Bolt grew: what it is now, and the command that came with it. */
function boltGrew(out) {
  const el = $("giftCard");
  el.innerHTML = `<h3>🤖 Bolt grew!</h3><canvas id="botGrewPic"></canvas><p>It's a <b>${esc(out.view.name)}</b> now!</p>
    <p>New command: <code>${esc(out.power)}()</code></p><div class="gift-row"><button data-botcard="1">Yay! 🎉</button></div>`;
  boltPictureInto($("botGrewPic"), out.view.stage, 5);
  el.hidden = false;
  Joy.party(150);
}
$("giftCard").addEventListener("click", e => {
  if (!e.target.closest("[data-botcard]")) return;
  e.stopPropagation();
  $("giftCard").hidden = true;
  PalStage.SFX.play("click");
});

// ---- 🤝 The offer, after a high-five --------------------------------------------------------------------
function offerShake(seat, name, theirs) {
  const now = performance.now(), key = name;
  if (inRound() || codePane() || ["tinker", "chest"].includes(roomPane)) return;
  if (!theirs && (now - shakeAt < SHAKE_OFFER_GAP || (shakeSkips.get(key) || 0) >= 2)) return;
  shakeAt = now;
  shakeHere = {seat, name};
  shakeSkips.set(key, (shakeSkips.get(key) || 0) + 1);
  $("shakeTag").textContent = theirs ? `🤝 ${name} made a handshake! Add your part` : `🤝 Make a secret handshake with ${name}?`;
  $("shakeTag").hidden = false;
  $("tinkerTag").hidden = true;
  clearTimeout(shakeTimer);
  shakeTimer = setTimeout(() => { $("shakeTag").hidden = true; }, SHAKE_SHOWN);
}
$("shakeTag").addEventListener("click", () => {
  $("shakeTag").hidden = true;
  if (!shakeHere) return;
  shakeSkips.delete(shakeHere.name);
  openBot("shake", shakeHere.seat);
});
/** 🔔 A friend's doorbell, once this screen has come in through the door. */
async function bellHere(bell) {
  for (let i = 0; i < 20 && !atHome(); i++) await new Promise(r => setTimeout(r, 150));
  if (atHome()) roomStage.roomApply(Object.assign({kind: "bell"}, bell), true);
}

// ---- 🪨 The cave door, and the Crystal cave ----------------------------------------------------------------
function clickCave(spot, mine) {
  PalStage.SFX.wake();
  if (spot.what === "door") {
    if (roomStage.state.cave.open) { tap("cave", {do: "go"}).then(out => { if (out && out.error) tipFor(out.error, 4000); }); return; }
    walkTo(spot.x + (mine.x < spot.x ? -26 : 26), spot.y);
    openBot("cave", null);
  } else if (spot.what === "note") tap("cave", {do: "note", n: spot.n});
  else {
    walkTo(spot.x + (mine.x < spot.x ? -26 : 26), spot.y);
    tap("cave", {do: "crystal"}).then(out => {
      if (!out) return;
      tipFor(out.error || out.message, 5000);
      if (out.coins) Joy.party(80);
    });
  }
}
function buildCavePane(box) {
  box.innerHTML = `<div class="chest-head"><span class="chest-icon" aria-hidden="true">🪨</span><div><h4>The cave door</h4></div><button data-botleave>← Leave</button></div>
    <div class="chest-want"><b>${esc(botJob.wait || "Pick a stone and light it with code!")}</b><small>3 friends light 1 stone each. Then the cave opens!</small></div>` +
    botJob.stones.map((s, i) => s.by ? `<button class="wide" disabled><span>${["💚", "💛", "💗"][i]}</span>Lit by ${esc(s.by)}</button>`
      : `<button class="wide" data-stone="${i}" ${botJob.wait ? "disabled" : ""}><span>🪨</span>Stone ${i + 1}<small>${esc(s.icons)}</small></button>`).join("");
}
$("roomButtons").addEventListener("click", e => {
  const stone = e.target.closest("[data-stone]");
  if (stone) openBot("cave", +stone.dataset.stone);
  else if (e.target.closest("[data-bell]")) openBot("bell");
});
/** A friend lit a stone, or the door opened. */
function caveEvent(e, you) {
  if (roomPane === "cave" && botJob && botJob.stones) openBot("cave", null);       // the stones have changed
  if (!e.by) return;
  if (e.open) { banner("💎 The Crystal cave is open!<small>Go to 🌙 Night and click the cave. Or 🏞️ Go to → 💎</small>", 7000, true); PalStage.SFX.play("fanfare"); }
  else if (e.by && roomInfo && !(myMember() && myMember().name === e.by)) tipFor(`🪨 ${e.by} lit a cave stone! ${3 - e.lit} to go. It's at 🌙 Night.`, 5000);
}
/** What the room says about handshakes, doorbells and the cave (from roomEvent). */
function shakeEvent(e, you) {
  if (e.kind === "cave") { caveEvent(e, you); return; }
  if (e.kind === "rang") {
    if (e.seat !== you) return;
    tipFor(e.coded ? `🔔 ${e.by} rang your doorbell!` : `🔔 ${e.by} is visiting your home! Code a doorbell in 🏠 Home → 🚪 Rooms.`, 6000);
    PalStage.SFX.play("bells");
    return;
  }
  if (!you || (e.seat !== you && e.other !== you)) return;
  const seat = e.seat === you ? e.other : e.seat, friend = roomStage && roomStage.state.room.find(m => m.seat === seat);
  if (!friend) return;
  if (e.kind === "five" && e.parts && !e.shake && !e.parts.includes(you))      // after the high-five itself
    setTimeout(() => offerShake(seat, friend.name, e.parts.includes(seat)), 1800);
  else if (e.kind === "shake" && e.other === you) {
    offerShake(seat, friend.name, true);
    PalStage.SFX.play("ding");
  } else if (e.kind === "shakedone")
    setTimeout(() => banner(`🤝 You and ${esc(friend.name)} have a secret handshake!<small>+${e.coins} 🪙 each · High-five to do it again</small>`, 5000, true, true), 4500);     // once they've done it
}
