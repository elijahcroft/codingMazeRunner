// Prop Hunt: hiders draw a little disguise, walk somewhere and stand still as it, among
// look-alikes. The seeker draws a decoy, then walks up to props to check them.
// The server decides everything; this page draws, sends, and shows what it's told.
"use strict";

const PH_LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
const PH_N = 16, PH_MIN = 6, PH_CELL = 10;
const PH = {key: "", px: new Array(PH_N * PH_N).fill(null), colour: "#2fa84f", tool: "pen", undo: [], peek: false, more: false,
            here: [], peekPx: null, drawing: false, draftTimer: 0, sampledAt: null, squeakUntil: 0, pending: null, busy: false};
const isProp = g => g && g.kind === "prop";
const propPlace = x => (x < PalStage.W ? "park" : "wedding");

// ---- What's around your pal: its colours, and the patch of world behind where the prop will stand
function hexOf(r, g, b) { return "#" + [r, g, b].map(v => v.toString(16).padStart(2, "0")).join(""); }
function rgbOf(hex) { const n = parseInt(hex.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
function nearestPalette(r, g, b) {
  let best = PixelArt.PALETTE[0], far = Infinity;
  for (const hex of PixelArt.PALETTE) {
    const [R, G, B] = rgbOf(hex), d = (R - r) ** 2 + (G - g) ** 2 + (B - b) ** 2;
    if (d < far) { far = d; best = hex; }
  }
  return best;
}
function sampleHere() {
  const mine = myMember(), back = $("hangBack");
  if (!mine || !back.width) return;
  if (PH.sampledAt && Math.abs(PH.sampledAt[0] - mine.x) < 6 && Math.abs(PH.sampledAt[1] - mine.y) < .05) return;
  PH.sampledAt = [mine.x, mine.y];
  const st = roomStage.state, sx = back.width / PalStage.W, sy = back.height / PalStage.H;
  const base = PalStage.groundOf(mine), left = mine.x - PH_N - st.camX, top = base - 2 * PH_N;
  let data;
  try { data = back.getContext("2d").getImageData(0, 0, back.width, back.height).data; } catch (_) { return; }
  const at = (wx, wy) => {
    const cx = Math.max(0, Math.min(back.width - 1, Math.round(wx * sx))), cy = Math.max(0, Math.min(back.height - 1, Math.round(wy * sy)));
    const i = (cy * back.width + cx) * 4;
    return [data[i], data[i + 1], data[i + 2]];
  };
  // The 32 by 32 patch the prop will cover, one sample for each of its 16 by 16 squares.
  PH.peekPx = [];
  for (let y = 0; y < PH_N; y++) for (let x = 0; x < PH_N; x++) PH.peekPx.push(at(left + x * 2 + 1, top + y * 2 + 1));
  // The colours of a wider patch around it, most common first.
  const count = {};
  for (let y = top - 16; y < base + 8; y += 2) for (let x = left - 24; x < left + 2 * PH_N + 24; x += 2) {
    const hex = nearestPalette(...at(x, y));
    count[hex] = (count[hex] || 0) + 1;
  }
  const total = Object.values(count).reduce((a, b) => a + b, 0);
  PH.here = Object.entries(count).filter(([, n]) => n / total > .02).sort((a, b) => b[1] - a[1]).slice(0, 8).map(([hex]) => hex);
  if (!PH.here.includes(PH.colour) && PH.here.length && !PH.px.some(Boolean)) PH.colour = PH.here[0];
}

// ---- The little editor ------------------------------------------------------------------------
function phReset(key) {
  Object.assign(PH, {key, px: new Array(PH_N * PH_N).fill(null), undo: [], tool: "pen", peek: false, more: false, sampledAt: null});
}
const phSquares = () => PH.px.filter(Boolean).length;
function phCamo() {
  const drawn = PH.px.filter(Boolean);
  if (drawn.length < PH_MIN) return [0, `Draw at least ${PH_MIN} squares`];
  const match = drawn.filter(hex => PH.here.includes(hex)).length / drawn.length;
  return match >= .8 ? [3, "Super sneaky!"] : match >= .5 ? [2, "Pretty sneaky!"] : [1, "It stands out a bit. Try colours from here!"];
}
function phDrawing() {
  const palette = [...new Set(PH.px.filter(Boolean).map(h => h.toLowerCase()))];
  return {palette: palette.length ? palette : ["#2a2230"],
          frame: PH.px.map(hex => (hex ? PH_LETTERS[palette.indexOf(hex.toLowerCase())] : ".")).join("")};
}
function phPaintGrid() {
  const cv = $("phGrid");
  if (!cv) return;
  const g = cv.getContext("2d"), c = PH_CELL;
  g.clearRect(0, 0, cv.width, cv.height);
  for (let i = 0; i < PH.px.length; i++) {
    const x = i % PH_N, y = Math.floor(i / PH_N);
    if (PH.peek && PH.peekPx) { g.fillStyle = hexOf(...PH.peekPx[i]); g.fillRect(x * c, y * c, c, c); }
    else { g.fillStyle = (x + y) % 2 ? "#f4f1ea" : "#fffdf6"; g.fillRect(x * c, y * c, c, c); }
  }
  if (PH.peek) { g.fillStyle = "#fffdf6a0"; g.fillRect(0, 0, cv.width, cv.height); }
  PH.px.forEach((hex, i) => { if (hex) { g.fillStyle = hex; g.fillRect(i % PH_N * c, Math.floor(i / PH_N) * c, c, c); } });
  g.strokeStyle = "#2c535218"; g.lineWidth = 1;
  for (let i = 1; i < PH_N; i++) { g.beginPath(); g.moveTo(i * c + .5, 0); g.lineTo(i * c + .5, PH_N * c); g.moveTo(0, i * c + .5); g.lineTo(PH_N * c, i * c + .5); g.stroke(); }
  const meter = $("phCamo");
  if (meter) { const [n, word] = phCamo(); meter.innerHTML = `<span aria-label="Camouflage: ${n} of 3 leaves">${"🍃".repeat(n)}${"<i>🍃</i>".repeat(3 - n)}</span> ${esc(word)}`; }
  const go = $("phGo");
  if (go) go.disabled = phSquares() < PH_MIN;
}
function phChips() {
  const chip = hex => `<button class="ph-chip" data-ph-colour="${hex}" style="background:${hex}" aria-pressed="${hex === PH.colour}" aria-label="Colour ${hex}"></button>`;
  return `<div class="ph-row"><small>Colours from here</small>${PH.here.map(chip).join("") || "<small>Walk a little to look around</small>"}</div>` +
    (PH.more ? `<div class="ph-row ph-all">${PixelArt.PALETTE.map(chip).join("")}</div>` : "");
}
function phIdeasHere() {
  const mine = myMember();
  return (S.hang.prop_ideas || {})[propPlace(mine ? mine.x : 0)] || [];
}
function phIdeas() {
  return `<div class="ph-row"><small>Ideas for here</small>${phIdeasHere().map(i =>
    `<button class="ph-idea" data-ph-idea="${i.key}" title="Start from a ${esc(i.name)}"><canvas data-ph-pic="${i.key}" width="16" height="16"></canvas>${esc(i.name)}</button>`).join("")}</div>`;
}
function phPaintPal(cv, pal) {
  const g = cv.getContext("2d");
  cv.width = cv.height = pal.size;
  g.clearRect(0, 0, pal.size, pal.size);
  Array.from(pal.frames[0]).forEach((ch, i) => {
    if (ch === ".") return;
    g.fillStyle = pal.palette[PH_LETTERS.indexOf(ch)];
    g.fillRect(i % pal.size, Math.floor(i / pal.size), 1, 1);
  });
}
function phEditor(title, note, buttons) {
  const tool = (key, label) => `<button data-ph-tool="${key}" aria-pressed="${PH.tool === key}">${label}</button>`;
  return `<div class="ph-editor">
      <p class="me-note">${title}</p>
      <p class="ph-note">${note}</p>
      <canvas id="phGrid" width="${PH_N * PH_CELL}" height="${PH_N * PH_CELL}" aria-label="Your 16 by 16 drawing"></canvas>
      <p class="ph-camo" id="phCamo"></p>
      <div class="ph-tools">${tool("pen", "✏️ Pen")}${tool("fill", "🪣 Fill")}${tool("erase", "🧽 Rubber")}
        <button data-ph="undo">↩️ Undo</button><button data-ph="clear">🗑️ Clear</button>
        <button data-ph="peek" aria-pressed="${PH.peek}">👀 Peek</button><button data-ph="more" aria-pressed="${PH.more}">🎨 More colours</button></div>
      <div id="phChips">${phChips()}</div>
      ${phIdeas()}
      ${buttons}
    </div>`;
}
function phCell(e) {
  const cv = $("phGrid"), r = cv.getBoundingClientRect();
  const x = Math.floor((e.clientX - r.left) / r.width * PH_N), y = Math.floor((e.clientY - r.top) / r.height * PH_N);
  return x >= 0 && y >= 0 && x < PH_N && y < PH_N ? y * PH_N + x : -1;
}
function phChanged() {
  phPaintGrid();
  clearTimeout(PH.draftTimer);
  const g = currentGame();
  // A copy goes to the server now and then, so a hider who runs out of time keeps their drawing.
  if (isProp(g) && g.phase === "drawing" && g.it !== roomInfo.you && !g.mine) {
    PH.draftTimer = setTimeout(() => tap("game", {action: "draft", drawing: phDrawing()}), 1200);
  }
}
function phFill(at) {
  const from = PH.px[at], to = PH.colour;
  if (from === to) return;
  const todo = [at];
  while (todo.length) {
    const i = todo.pop();
    if (PH.px[i] !== from) continue;
    PH.px[i] = to;
    const x = i % PH_N;
    if (x > 0) todo.push(i - 1);
    if (x < PH_N - 1) todo.push(i + 1);
    if (i >= PH_N) todo.push(i - PH_N);
    if (i < PH_N * (PH_N - 1)) todo.push(i + PH_N);
  }
}
function phAt(at) {
  if (at < 0) return;
  if (PH.tool === "fill") phFill(at);
  else PH.px[at] = PH.tool === "erase" ? null : PH.colour;
}
$("roomButtons").addEventListener("pointerdown", e => {
  if (e.target.id !== "phGrid") return;
  e.preventDefault();
  PH.undo.push(PH.px.slice());
  if (PH.undo.length > 40) PH.undo.shift();
  PH.drawing = PH.tool !== "fill";
  e.target.setPointerCapture(e.pointerId);
  phAt(phCell(e));
  phChanged();
});
$("roomButtons").addEventListener("pointermove", e => {
  if (!PH.drawing || e.target.id !== "phGrid") return;
  const at = phCell(e);
  if (at >= 0 && PH.px[at] !== (PH.tool === "erase" ? null : PH.colour)) { phAt(at); phChanged(); }
});
addEventListener("pointerup", () => { PH.drawing = false; });

// ---- The Games pane, for each part of a round -------------------------------------------------
function propGameButton() {
  if (S.hang.squeak) return `<button data-game="create" data-kind="prop"><b>🫥 Prop Hunt</b><small>Draw a disguise · hide in plain sight</small></button>`;
  return `<button data-ph="learn"><b>🔒 Prop Hunt</b><small>Write your Squeak in 💻 Code first: 3 short lines!</small></button>`;
}
function propKeepButton() {
  return S.hang.prop_last ? `<button class="wide" data-ph="keep"><span>💾</span>Keep my last disguise in my drawings</button>` : "";
}
function propLobbyJoin() {
  return S.hang.squeak ? `<button data-game="join">Join game</button>` : `<button data-ph="learn">🔒 Write your Squeak first (3 lines)</button>`;
}
function buildPropPane(g, you) {
  const seeker = g.it === you, key = `${g.id}:${seeker ? "s" : "h"}`;
  if (g.phase === "drawing" && PH.key !== key) phReset(key);
  sampleHere();
  if (g.phase === "drawing" && seeker) {
    if (g.decoy_done) return `<p class="me-note">✅ Your decoy is ready! It goes out when the seeking starts.</p>
      <p class="me-note">${g.frozen_count} of ${g.hiders} friends are hidden. Get ready to look closely!</p>`;
    return phEditor("🔎 You're the seeker! Draw a decoy.",
      "Your decoy goes out among the props to keep everyone guessing. Next time, it can be a look-alike.",
      `<button class="wide main" id="phGo" data-ph="decoy"><span>📦</span>Put out my decoy</button>
       <button class="wide" data-ph="skip">I'm ready, no decoy</button>`);
  }
  if (g.phase === "drawing" && g.mine) {
    return `<p class="me-note">🫥 You're a prop! Stay still.</p>
      <p class="ph-note">The seeker can't see yet. If you walk, you turn back into you, so you can find a better spot. ${g.frozen_count} of ${g.hiders} hidden.</p>
      <button class="wide" data-ph="change"><span>✏️</span>Change my drawing</button>`;
  }
  if (g.phase === "drawing") {
    return phEditor("🫥 Draw your disguise!",
      "Walk to where you want to hide, then draw something that belongs there. Use colours from here, or 👀 Peek to trace what's behind you.",
      `<button class="wide main" id="phGo" data-ph="freeze"><span>🫥</span>Become it!</button>`);
  }
  if (seeker) {
    return `<p class="me-note">🔎 Which props are really friends?</p>
      <p class="ph-note">Tap a prop on the screen. Your pal walks over and checks it. Props you've checked go pale.</p>
      ${g.heat ? `<p class="ph-heat" data-heat="${esc(g.heat)}">${{"HOT!": "🔥", Warm: "☀️", Cold: "❄️", Freezing: "🧊"}[g.heat] || ""} ${esc(g.heat)}</p>
      <p class="ph-note">That's how close you are to the nearest hidden friend.</p>` : `<p class="ph-note">Halfway through, you'll get a warmer / colder meter.</p>`}
      <p class="me-note">${g.found.length} of ${g.hiders} found</p>`;
  }
  if (g.found.includes(you)) return `<p class="me-note">🔎 You were found! Walk around and cheer for your friends.</p>`;
  return `<p class="me-note">🫥 You're hidden! Stay still.</p>
    ${g.fallback ? `<p class="ph-note">Time ran out, so you got a look-alike disguise. You're still hidden!</p>` : ""}
    <button class="wide main" id="phSqueak" data-ph="squeak"><span>🔊</span>Squeak!</button>
    <p class="ph-note">Squeak runs your Squeak code, so everyone hears where you are. Brave! Your first 3 squeaks earn a 🪙 each. Squeaks: ${g.squeaks}</p>`;
}
function buildPropResults(g) {
  const rows = (g.reveal || []).map((r, i) => `<div class="ph-reveal"><canvas data-ph-reveal="${i}"></canvas><span><b>${esc(r.by)}</b>
      ${r.seeker ? "the seeker's decoy" : r.found ? "🔎 was found" : "🏆 was never found!"}${r.squeaks ? ` · 🔊 ${r.squeaks}` : ""}</span></div>`).join("");
  return rows ? `<p class="me-note">Everyone's disguises:</p><div class="ph-reveals">${rows}</div>` : "";
}
/** Canvases in the pane are new each time it's built, so they're painted after. */
function paintPropPictures() {
  phPaintGrid();
  const ideas = phIdeasHere();
  document.querySelectorAll("[data-ph-pic]").forEach(cv => { const idea = ideas.find(i => i.key === cv.dataset.phPic); if (idea) phPaintPal(cv, idea.pal); });
  const g = currentGame();
  document.querySelectorAll("[data-ph-reveal]").forEach(cv => { const r = g && (g.reveal || [])[+cv.dataset.phReveal]; if (r) phPaintPal(cv, r.pal); });
  propClockTick();
}

// ---- Buttons ------------------------------------------------------------------------------------
async function propDo(action, extra) {
  if (PH.busy) return null;
  PH.busy = true;
  const out = await tap("game", Object.assign({action}, extra));
  PH.busy = false;
  if (!out) tipFor("Couldn't reach the game. Please try again.");
  else if (out.error) tipFor(out.error);
  else if (out.message) tipFor(out.message);
  return out;
}
$("roomButtons").addEventListener("click", async e => {
  const colour = e.target.closest("[data-ph-colour]"), tool = e.target.closest("[data-ph-tool]"), idea = e.target.closest("[data-ph-idea]");
  const b = e.target.closest("[data-ph]");
  if (colour) {
    PH.colour = colour.dataset.phColour;
    if (PH.tool === "erase") PH.tool = "pen";
    buildRoomButtons();
  } else if (tool) {
    PH.tool = tool.dataset.phTool;
    buildRoomButtons();
  } else if (idea) {
    const pal = phIdeasHere().find(i => i.key === idea.dataset.phIdea)?.pal;
    if (!pal) return;
    PH.undo.push(PH.px.slice());
    PH.px = Array.from(pal.frames[0]).map(ch => (ch === "." ? null : pal.palette[PH_LETTERS.indexOf(ch)]));
    PH.tool = "fill";
    tipFor("Now colour it in! The 🪣 Fill tool fills a whole part at once.");
    buildRoomButtons();
    phChanged();
  } else if (b) {
    const what = b.dataset.ph;
    if (what === "learn") { await showView("stage"); await openMission("p1"); }
    else if (what === "undo" && PH.undo.length) { PH.px = PH.undo.pop(); phChanged(); }
    else if (what === "clear") { PH.undo.push(PH.px.slice()); PH.px.fill(null); phChanged(); }
    else if (what === "peek") { PH.peek = !PH.peek; buildRoomButtons(); }
    else if (what === "more") { PH.more = !PH.more; buildRoomButtons(); }
    else if (what === "freeze") { clearTimeout(PH.draftTimer); await propDo("freeze", {drawing: phDrawing()}); }
    else if (what === "decoy") await propDo("decoy", {drawing: phDrawing()});
    else if (what === "skip") await propDo("decoy", {skip: true});
    else if (what === "change") await propDo("unfreeze", {});
    else if (what === "squeak") {
      const out = await propDo("squeak", {});
      if (out && out.ok) { PH.squeakUntil = performance.now() + 8000; propClockTick(); }
    } else if (what === "keep") {
      const out = await tap("prop_keep");
      if (!out) tipFor("Couldn't reach the game. Please try again.");
      else if (out.error) tipFor(out.error);
      else { tipFor("💾 Saved! Find your disguise in 🎨 Draw."); await refreshState(); buildRoomButtons(); }
    }
  }
});

// ---- Checking a prop: tap it, walk there, and check once close ------------------------------------
function propAt(x, y) {
  const g = currentGame();
  return ((g && g.props) || []).filter(q => Math.abs(x - q.x) < 18 && y > PalStage.groundOf(q) - 38 && y < PalStage.groundOf(q) + 5)
    .sort((a, b) => b.y - a.y)[0];
}
/** A click on the Hang out during a round. True if Prop Hunt used it. */
function propClick(x, y) {
  const g = currentGame();
  if (!isProp(g) || g.phase !== "playing" || g.it !== roomInfo.you) return false;
  const q = propAt(x, y);
  if (!q) return false;
  PH.pending = {id: q.id, x: q.x, y: q.y, game: g.id};
  walkTo(q.x, q.y);
  tipFor("Walking over to check that prop…");
  return true;
}
function propTick(mine) {
  const p = PH.pending, g = currentGame();
  if (!p || PH.busy) return;
  if (!isProp(g) || g.id !== p.game || g.phase !== "playing") { PH.pending = null; return; }
  if (Math.hypot(mine.x - p.x, (mine.y - p.y) * 42) > 20) return;
  PH.pending = null;
  propDo("check", {piece: p.id}).then(out => { if (out && out.ok && !out.found) PalStage.SFX.play("boing"); });
}
function propClockText(g, seconds) {
  const you = roomInfo.you;
  if (g.phase === "drawing") return `${seconds}s to draw & hide · ${g.frozen_count}/${g.hiders} hidden · ${g.it === you ? "Draw a decoy!" : gamePerson(g.it) + " is the seeker"}`;
  return `${seconds}s left · ${g.found.length}/${g.hiders} found${g.it === you && g.heat ? " · " + g.heat : ""}`;
}
function propClockTick() {
  const button = $("phSqueak");
  if (!button) return;
  const wait = Math.ceil((PH.squeakUntil - performance.now()) / 1000);
  button.disabled = wait > 0;
  button.innerHTML = wait > 0 ? `<span>🤫</span>Shh… ${wait}` : `<span>🔊</span>Squeak!`;
}
/** Every poll: keep the squeak wait, and look around again if your pal has walked. */
function propState(g) {
  const mine = myMember(), place = mine ? propPlace(mine.x) : "";
  if (isProp(g) && g.phase === "drawing" && PH.wasMine && !g.mine) tipFor("You moved, so you're not a prop any more. Press Become it! when you're ready.");
  PH.wasMine = isProp(g) && g.phase === "drawing" && !!g.mine;
  if (isProp(g) && g.phase === "drawing" && roomPane === "games" && place !== PH.place) { PH.place = place; buildRoomButtons(); }
  if (isProp(g) && g.squeak_wait) PH.squeakUntil = Math.max(PH.squeakUntil, performance.now() + g.squeak_wait * 1000);
  if (isProp(g) && g.phase === "drawing" && roomPane === "games") {
    const before = PH.sampledAt;
    sampleHere();
    if (PH.sampledAt !== before) {
      const box = $("phChips");
      if (box) box.innerHTML = phChips();
      phPaintGrid();
    }
  }
}

// "Go play Prop Hunt!" after the Squeak mission opens the Hang out on the Games pane.
document.addEventListener("click", e => { const b = e.target.closest("[data-pane-go]"); if (b) roomPane = b.dataset.paneGo; }, true);
