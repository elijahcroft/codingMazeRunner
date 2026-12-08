// Pixel Pals: ✏️ Make a thing. A student draws a snack, a toy, a home thing, a hat or a face
// thing on a little grid, then walks over to a friend and gives it to them. The friend gets
// a present card. The drawing fills the whole screen. A name is typed (the server checks it for
// rude words, and the teacher can rename or hide it) or tapped from a list of ideas. A home
// thing can have 💻 code: clicking it in a home runs its on_click.
"use strict";

let mkStep = null;            // null: my things; "draw": the grid
let mkKind = "snack", mkName = "", mkInk = 0, mkGrid = null;
// 🎨 The drawing tools, like the Art studio's easel: a tool, a brush size, mirror, undo.
const MK_TOOLS = [["brush", "✏️", "Brush"], ["eraser", "🧽", "Eraser"], ["fill", "🪣", "Fill"],
                  ["line", "📏", "Line"], ["box", "⬛", "Box"], ["pick", "💧", "Pick"]];
let mkTool = "brush", mkSize = 1, mkMirror = false, mkFrom = null, mkHover = null, mkDown = false, mkLastCell = null;
let mkUndo = [], mkRedo = [];
let mkSel = null;             // the thing picked in My things, to see what it can do
let mkGive = null;            // the thing being given: who gets it?
let mkDrawing = null;         // 🖼️ the kept drawing picked in My drawings, to make another
let mkBin = null;             // the thing a first 🗑 click armed
let mkGiftCard = null, mkGiftTimer = 0, mkGiveWatch = 0;
let mkSellPick = null;        // 🛒 the thing whose prices are showing, to put it on my stall
let mkMarket = null;          // 🛒 the Market's stalls, from the server: {stalls, here}
let mkBuy = null;             // 🛒 the sale id of the thing picked at someone's stall
let mkStallFocus = null;      // 🛒 a stall clicked in the world, to scroll to: one of its sale ids
let mkStallPick = false;      // 🏪 picking which of my things goes on my stall
let mkStallLook = false;
let mkSalesOpen = false;    // 📒 the sales book under 🏪 My stall is open      // 🎨 the "make my stall yours" part of 🏪 My stall is open
let mkSignText = null;        // 🪧 the sign being typed, kept while the pane is drawn again
let mkNewsShown = "", mkNewsBusy = false;

// The grid is 32 or 48 squares a side (S.hang.made_grids): its size comes from the drawing on it.
const mkGridSize = () => (mkGrid ? Math.round(Math.sqrt(mkGrid.length)) : S.hang.made_grid || 12);
const mkKinds = () => S.hang.made_kinds || {};
const mkAll = () => [...(S.hang.made || []), ...(S.hang.mywear || [])];
const mkKindOf = thing => thing.kind || thing.slot;
/** A thing a student has made or been given, by key: in the bag, worn, or out in their home. */
function madeThing(key) {
  if (!key || !/^m[ky]:/.test(key)) return null;
  return mkAll().find(t => t.key === key) || ((roomInfo && roomInfo.home && roomInfo.home.items) || []).find(i => i.key === key) || null;
}
function mkFresh() {
  const n = S.hang.made_grid || 12;
  mkGrid = Array(n * n).fill(".");
  mkUndo = []; mkRedo = []; mkFrom = null;
}
function mkTakeBag(out) {
  if (!out) return;
  for (const key of ["made", "mywear", "wear", "holding", "designs"]) if (out[key] !== undefined) S.hang[key] = out[key];
  if (out.coins !== undefined) { S.hang.coins = out.coins; coinsSeen = out.coins; paintCoins(); }
}
function mkPictureInto(cv, art, most = 40) {
  if (!art) return;
  const img = PalStage.madePicture(art, 1), zoom = Math.max(1, Math.floor(most / Math.max(img.width, img.height)));
  cv.width = img.width * zoom; cv.height = img.height * zoom;
  const g = cv.getContext("2d");
  g.imageSmoothingEnabled = false;
  g.drawImage(img, 0, 0, cv.width, cv.height);
}
const mkWho = t => (t.shop ? `🛒 from ${esc(t.shop)}'s stall · ✏️ ${esc(t.by)}` : t.from && t.from !== t.by ? `🎁 from ${esc(t.from)} · ✏️ ${esc(t.by)}` : t.from ? `🎁 from ${esc(t.from)}` : `✏️ you made it`);
const mkThe = t => `${/^[aeiou]/i.test(t.name) ? "an" : "a"} ${esc(t.name)}`;

// 🏠 In the Home pane: the home things this student drew or was given, to put out like furniture.
function madeHomeTiles(home) {
  const mine = (S.hang.made || []).filter(t => t.kind === "home");
  if (!mine.length) return "";
  return `<h4>✏️ Things you drew or got</h4>` + mine.map(t => {
    const out = home.items.some(i => i.key === t.key);
    return `<button data-furn="${esc(t.key)}" aria-pressed="${!!furnArmed && !furnArmed.piece && furnArmed.key === t.key}"><canvas data-furnpic="${esc(t.key)}"></canvas>${esc(t.name)}<small>${out ? "Out" : "Not out yet"}</small></button>`;
  }).join("");
}

// ---- The pane -----------------------------------------------------------------------------
function buildMakePane(box) {
  if (!S.hang.made_kinds) { box.innerHTML = `<p class="me-note">Reload the page to use ✏️ Make.</p>`; return; }
  if (mkSel && !madeThing(mkSel)) mkSel = null;
  if (mkGive && !madeThing(mkGive)) mkGive = null;
  mkSheet(mkStep === "draw");
  const pricing = document.activeElement && document.activeElement.id === "mkPriceBox", naming = document.activeElement && document.activeElement.id === "mkRenameBox";
  const signing = document.activeElement && document.activeElement.id === "mkSignBox";
  if (mkStep === "draw") box.innerHTML = `<p class="me-note">✏️ Drawing... <button class="mk-wipe" data-mk-cancel="1">✖ Stop</button></p>`;
  else if (mkStep === "market") box.innerHTML = mkMarketHtml();
  else if (mkGive) box.innerHTML = mkGiveHtml();
  else box.innerHTML = mkBagHtml();
  box.querySelectorAll("[data-mkpic]").forEach(cv => { const t = madeThing(cv.dataset.mkpic); if (t) mkPictureInto(cv, t.art, +(cv.dataset.big || 0) || 34); });
  box.querySelectorAll("[data-mkart]").forEach(cv => { const t = mkForSale(cv.dataset.mkart); if (t) mkPictureInto(cv, t.art, +(cv.dataset.big || 0) || 34); });
  box.querySelectorAll("[data-mkdraw]").forEach(cv => { const t = mkDesign(cv.dataset.mkdraw); if (t) mkPictureInto(cv, t.art, +(cv.dataset.big || 0) || 34); });
  mkPaintBoard();
  mkTryMount(box);
  const priceBox = $("mkPriceBox");
  if (pricing && priceBox) { priceBox.focus(); priceBox.setSelectionRange(priceBox.value.length, priceBox.value.length); }
  const signBox = $("mkSignBox");
  if (signing && signBox) { signBox.focus(); signBox.setSelectionRange(signBox.value.length, signBox.value.length); }
  const nameBox = $("mkRenameBox");
  if (naming && nameBox) { nameBox.focus(); nameBox.setSelectionRange(nameBox.value.length, nameBox.value.length); }
}

// ---- 👀 What a thing is for, and a little stage to try a coded one -----------------------------
const MK_FOR = {snack: "You can eat it. Yum!", toy: "Your pal holds it and plays with it.", home: "It goes in your home.",
                hat: "Your pal wears it.", face: "Your pal wears it."};
/** `tryId` is "sale:<sale id>" for a thing at a stall, or "key:<key>" for one of your own. */
function mkWhatHtml(kind, coded, tryId) {
  const k = mkKinds()[kind] || {icon: "✏️", name: "Thing"};
  return `<p class="mk-what">${k.icon} <b>${esc(k.name)}</b> · ${MK_FOR[kind] || ""}</p>` + (coded
    ? `<div class="mk-try"><p class="me-note">💻 It has code! Click it to see what it does when someone clicks it in a home.</p>
       <div class="mk-try-slot" data-mk-try-at="${esc(tryId)}"></div>
       <button data-mk-try="${esc(tryId)}"><span>👆</span>Click it!</button></div>` : "");
}
// One stage, kept between rebuilds (a poll rebuilds the pane): it's moved into the card's slot.
let mkTryHost = null, mkTryStage = null, mkTryOn = "", mkTryClicks = 0;
function mkTryArt(id) {
  const at = id.indexOf(":"), kind = id.slice(0, at), ref = id.slice(at + 1);
  const t = kind === "sale" ? mkForSale(ref) : madeThing(ref);
  return t && t.art;
}
function mkTryMount(box) {
  const slot = box.querySelector("[data-mk-try-at]"), art = slot && mkTryArt(slot.dataset.mkTryAt);
  if (!art) { mkTryOn = ""; return; }
  if (!mkTryHost) {
    mkTryHost = document.createElement("div");
    mkTryHost.className = "screen mk-try-host";
    mkTryHost.innerHTML = `<canvas aria-label="Click it to try it"></canvas>`;
    mkTryHost.addEventListener("click", () => { if (mkTryOn) mkTry(mkTryOn); });
  }
  slot.appendChild(mkTryHost);
  if (!mkTryStage) mkTryStage = PalStage.create(mkTryHost.firstChild, mkTryHost);     // on the page first: it measures its box
  if (slot.dataset.mkTryAt !== mkTryOn) {
    mkTryOn = slot.dataset.mkTryAt;
    mkTryClicks = 0;
    mkTryStage.fresh();
    mkTryStage.setPal(PalStage.madePal(art));
  }
}
async function mkTry(id) {
  PalStage.SFX.wake();
  const at = id.indexOf(":"), kind = id.slice(0, at), ref = id.slice(at + 1), made = kind === "key" && madeThing(ref);
  mkTryClicks += 1;
  const out = await post(kind === "sale" ? "/pixel/market/try" : "/pixel/thing/try",
    kind === "sale" ? {id: me, sale: ref, clicks: mkTryClicks} : {id: me, key: ref, code: (made && made.code) || "", clicks: mkTryClicks}).catch(() => null);
  if (!out || out.error) {
    mkTryClicks -= 1;
    tipFor(out && out.error && out.error !== "bad" ? `🐞 Its code has a bug: ${out.error}` : "Couldn't try it. Try again.", 5000);
    return;
  }
  if (mkTryOn === id) mkTryStage.play(out.steps);
}
// ✏️ The drawing sheet covers the whole screen while a thing is being drawn.
function mkSheet(open) {
  const sheet = $("makeSheet");
  if (!open) { if (!sheet.hidden) { sheet.hidden = true; $("makeStudio").innerHTML = ""; } return; }
  const typing = document.activeElement && document.activeElement.id === "mkNameBox";
  $("makeStudio").innerHTML = mkDrawHtml();
  sheet.hidden = false;
  mkPaintBoard();
  if (typing) { const box = $("mkNameBox"); box.focus(); box.setSelectionRange(box.value.length, box.value.length); }
}
function mkBagHtml() {
  const things = mkAll(), kinds = mkKinds(), sel = mkSel && madeThing(mkSel);
  let html = "";
  if (sel) html += mkThingCard(sel);
  else if (mkDrawing && mkDesign(mkDrawing)) html += mkDrawingCard(mkDesign(mkDrawing));
  html += `<h4>✏️ Make a thing</h4>
    <p class="me-note">Draw a snack, a toy, a home thing or something to wear. Then walk over to a friend and give it to them! 🎁</p>
    <button class="wide" data-mk-new="1"><span>✏️</span>Draw something new<small>🪙 ${Math.min(...Object.values(kinds).map(k => k.price))} or more, once</small></button>
    <button class="wide" data-mk-market="1"><span>🛒</span>Market<small>Sell your things, buy friends' things</small></button>
    <h4>🎒 My things: ${things.length}</h4>`;
  if (!things.length) return html + `<p class="me-note">Nothing yet! Draw something, or a friend might give you something.</p>` + mkDrawingsHtml();
  return html + things.map(t => {
    const k = kinds[mkKindOf(t)] || {icon: "✏️", name: ""}, on = S.hang.holding === t.key || S.hang.wear[t.slot] === t.key;
    return `<button data-mk-sel="${esc(t.key)}" aria-pressed="${mkSel === t.key}"><canvas data-mkpic="${esc(t.key)}"></canvas>${esc(t.name)}<small>${k.icon} ${t.sale ? `🛒 On sale, 🪙 ${t.sale.price}` : on ? "Using it" : esc(k.name)}${t.from ? " · 🎁" : ""}</small></button>`;
  }).join("") + mkDrawingsHtml();
}
// 🖼️ My drawings: each one is kept, so another can be made without drawing it again.
const mkDesign = key => (S.hang.designs || []).find(d => d.key === key) || null;
function mkDrawingsHtml() {
  const kept = [...(S.hang.designs || [])].reverse();
  if (!kept.length) return "";
  return `<h4>🖼️ My drawings: ${kept.length}</h4><p class="me-note">You only draw it once! Click a drawing to make another one.</p>` + kept.map(d =>
    `<button data-mk-drawing="${esc(d.key)}" aria-pressed="${mkDrawing === d.key}"><canvas data-mkdraw="${esc(d.key)}"></canvas>${esc(d.name)}<small>🪙 ${S.hang.copy_price} for another</small></button>`).join("");
}
function mkAgainHtml(key) {
  const d = key && mkDesign(key), short = d ? S.hang.copy_price - S.hang.coins : 0;
  if (!d) return "";
  return short > 0 ? `<button disabled><span>✨</span>Make another<small>You need ${short} more 🪙 coin${short === 1 ? "" : "s"}</small></button>`
    : `<button data-mk-again="${esc(key)}"><span>✨</span>Make another<small>🪙 ${S.hang.copy_price}</small></button>`;
}
function mkDrawingCard(d) {
  const k = mkKinds()[d.kind] || {icon: "✏️", name: ""};
  return `<div class="mk-card"><canvas data-mkdraw="${esc(d.key)}" data-big="64"></canvas>
      <p><b>${esc(d.name)}</b> <small>${k.icon} ${esc(k.name)}<br>🖼️ your drawing</small></p></div>` + mkAgainHtml(d.key) + mkRenameHtml(d.key, d.name) +
    `<button data-mk-forget="${esc(d.key)}"><span>🗑</span>${mkBin === d.key ? "Click again to delete this drawing" : "Delete this drawing"}</button>` +
    `<button data-mk-drawing=""><span>✖</span>Close</button>`;
}
// What a picked thing can do.
function mkThingCard(t) {
  const kind = mkKindOf(t), k = mkKinds()[kind];
  if (t.sale || mkSellPick === t.key) return mkSellCard(t);
  const outAtHome = kind === "home" && roomInfo && roomInfo.home && roomInfo.home.mine && roomInfo.home.items.some(i => i.key === t.key);
  let use = "";
  if (kind === "snack") use = `<button data-mk-eat="${esc(t.key)}"><span>😋</span>Eat it</button>`;
  else if (kind === "toy" && S.hang.holding === t.key)
    use = `<button data-mk-toss="1"><span>🤹</span>Play with it</button><button data-mk-hold=""><span>📦</span>Put it away</button>`;
  else if (kind === "toy") use = `<button data-mk-hold="${esc(t.key)}"><span>✋</span>Hold it</button>`;
  else if (kind === "home") use = (outAtHome ? `<button disabled><span>🏠</span>It's in your home</button>` : `<button data-mk-home="${esc(t.key)}"><span>🏠</span>Put it in my home</button>`) +
    `<button data-mk-code="${esc(t.key)}"><span>💻</span>${t.code ? "Change its code" : "Code it"}<small>${t.code ? "✨ Has code" : "Make it move when it's clicked"}</small></button>`;
  else use = S.hang.wear[kind] === t.key ? `<button data-mk-wear="${esc(t.key)}"><span>${k.icon}</span>Take it off</button>` : `<button data-mk-wear="${esc(t.key)}"><span>${k.icon}</span>Put it on</button>`;
  return `<div class="mk-card"><canvas data-mkpic="${esc(t.key)}" data-big="64"></canvas>
      <p><b>${esc(t.name)}</b> <small>${mkWho(t)}</small></p></div>` + mkWhatHtml(kind, kind === "home" && !!t.code, `key:${t.key}`) + use + mkAgainHtml(t.draw) +
    `<button data-mk-sellhere="${esc(t.key)}"><span>🛒</span>Sell it at my stall</button>` +
    `<button data-mk-give="${esc(t.key)}"><span>🎁</span>Give it to a friend</button>` + mkRenameHtml(t.key, t.name) +
    `<button data-mk-bin="${esc(t.key)}"><span>🗑</span>${mkBin === t.key ? "Click again to throw it away" : "Throw it away"}</button>` +
    `<button data-mk-sel=""><span>✖</span>Close</button>`;
}
// 🎁 Who gets it: friends near enough to hand it to, and the rest, to walk over to first.
function mkFriends() {
  const mine = myMember(), near = S.hang.give_near || 200;
  if (!mine || !roomStage || !roomStage.state.room) return {near: [], far: []};
  const others = roomStage.state.room.filter(m => !m.me && !m.concealed && !m.placed && !m.buddy && !m.cover)
    // Where each pal is going, not where it is on the way: that's what the server goes by.
    .map(m => ({seat: m.seat, name: m.hid ? "Secret pal" : m.name, x: m.tx, y: m.ty, far: Math.abs(m.tx - mine.tx)}))
    .sort((a, b) => a.far - b.far);
  return {near: others.filter(m => m.far <= near), far: others.filter(m => m.far > near)};
}
function mkGiveHtml() {
  const t = madeThing(mkGive), {near, far} = mkFriends();
  let html = `<div class="mk-card"><canvas data-mkpic="${esc(t.key)}" data-big="48"></canvas><p><b>🎁 Who gets ${mkThe(t)}?</b>
    <small>Click a friend here, or click their pal.</small></p></div>`;
  html += near.length ? near.map(m => `<button data-mk-to="${m.seat}"><span>🎁</span>${esc(m.name)}</button>`).join("")
    : `<p class="me-note">Nobody is close enough. Walk next to a friend first!</p>`;
  if (far.length) html += `<h4>🏃 Too far away. Walk over first:</h4>` +
    far.slice(0, 12).map(m => `<button data-mk-walk="${m.seat}"><span>🏃</span>${esc(m.name)}</button>`).join("");
  if (!near.length && !far.length) html += `<p class="me-note">There's nobody else here right now. Try 🏞️ Go to → 👫 Go to a friend.</p>`;
  return html + `<button class="wide" data-mk-give=""><span>✖</span>Not now</button>`;
}
function mkDrawHtml() {
  const kinds = mkKinds(), names = S.hang.made_names[mkKind], k = kinds[mkKind];
  const ink = S.hang.made_colours, n = mkGridSize();
  const tools = MK_TOOLS.map(([key, icon, word]) => `<button data-mk-tool="${key}" aria-pressed="${mkTool === key}"><span>${icon}</span>${word}</button>`).join("");
  const sizes = [1, 2, 3].map(n => `<button data-mk-size="${n}" aria-pressed="${mkSize === n}" title="${["Small", "Medium", "Big"][n - 1]} brush" aria-label="${["Small", "Medium", "Big"][n - 1]} brush"><i style="width:${n * 5 + 1}px;height:${n * 5 + 1}px"></i></button>`).join("");
  const swatches = ink.slice(0, Math.max(0, ink.length - PixelArt.WHEEL)).map((c, i) => `<button data-mk-ink="${i}" style="--sw:${c}" aria-pressed="${mkTool !== "eraser" && mkInk === i}" aria-label="Colour ${i + 1}"></button>`).join("");
  return `<div class="mk-draw">
    <div class="mk-tools">
      <div class="mk-tool-grid">${tools}</div>
      <div class="mk-tool-row"><span>Size</span>${sizes}</div>
      <div class="mk-tool-row"><span>Grid</span>${(S.hang.made_grids || [n]).map(g => `<button data-mk-grid="${g}" aria-pressed="${g === n}" title="${g} x ${g} squares">${g === (S.hang.made_grids || [n])[0] ? "Small" : "Big"}</button>`).join("")}</div>
      <button class="mk-flip" data-mk-mirror="1" aria-pressed="${mkMirror}" title="Draw both sides at once, like a butterfly"><span>🦋</span>Mirror</button>
      <div class="mk-swatches">${swatches}</div>
      ${PixelArt.wheelHtml(ink, "mk-ink", mkTool === "eraser" ? -1 : mkInk)}
      <div class="mk-tool-row"><button data-mk-undo="1" id="mkUndo"><span>↶</span>Undo</button><button data-mk-redo="1" id="mkRedo"><span>↷</span>Redo</button></div>
    </div>
    <div class="mk-board-side"><h2>🎨 Draw your ${esc(k.name.toLowerCase())}</h2>
      <canvas id="makeBoard" class="draw-board mine" width="${n * 20}" height="${n * 20}" aria-label="Your drawing"></canvas>
      <p class="me-note" id="mkToolTip" aria-live="polite">${mkToolTip()}</p></div></div>
    <div class="mk-side"><h4>✏️ What will you make?</h4><div class="mk-chips mk-kinds">` +
    Object.entries(kinds).map(([key, kd]) => `<button data-mk-kind="${key}" aria-pressed="${key === mkKind}"><span>${kd.icon}</span>${esc(kd.name)}<small>🪙 ${kd.price}</small></button>`).join("") + `</div>
    <h4>🏷️ What is it called?</h4>
    <input id="mkNameBox" class="mk-name" maxlength="${S.hang.made_name_max || 20}" value="${esc(mkName)}" placeholder="Type a name" aria-label="Its name" autocomplete="off">
    <p class="me-note">Or tap an idea:</p><div class="mk-chips">` +
    names.map(nm => `<button data-mk-name="${esc(nm)}" aria-pressed="${nm === mkName}">${esc(nm)}</button>`).join("") + `</div>` +
    mkGoHtml() +
    `<button data-mk-wipe="1"><span>🗑</span>Start again</button>
    <button data-mk-cancel="1"><span>✖</span>Not now</button></div>`;
}
// The Make button: says what's missing, coins or a name.
function mkGoHtml() {
  const k = mkKinds()[mkKind], short = k.price - S.hang.coins, name = mkName.trim();
  const label = short > 0 ? `You need ${short} more 🪙 coins` : !name ? "Give it a name first" : `Make it! 🪙 ${k.price}`;
  return `<button class="mk-big mk-go" data-mk-make="1" ${short > 0 || !name ? "disabled" : ""}><span>✨</span>${esc(label)}</button>` +
    (short > 0 ? `<p class="me-note">A coding mission pays the most!</p>` : "");
}

// ---- 🛒 The Market -------------------------------------------------------------------------------
// A thing goes on my stall with a price picked from a few. Whoever buys it gets the thing
// itself, and the coins come to me. Buying happens at the Market, at a friend's stall.
const mkPrices = () => S.hang.market_prices || [5, 10, 15, 20, 30];
// Quick picks, or a price of your own typed in the box (MARKET_MIN to MARKET_MAX, whole coins).
let mkOwnPrice = "";
let mkRenameText = null;       // 🏷️ what's typed in the rename box, kept while the pane is built again
/** 🏷️ A box to give a thing, or a kept drawing, a new name. */
function mkRenameHtml(key, name) {
  return `<div class="mk-own-price"><label for="mkRenameBox">🏷️ Give it a new name:</label>` +
    `<input id="mkRenameBox" maxlength="${S.hang.made_name_max || 20}" autocomplete="off" placeholder="Type a name" value="${esc(mkRenameText !== null ? mkRenameText : name)}">` +
    `<button data-mk-rename="${esc(key)}">Rename</button></div>`;
}
const mkPriceRange = () => [S.hang.market_min || 1, S.hang.market_max || 100];
function mkPriceChips(key, now) {
  const [lo, hi] = mkPriceRange(), own = now && !mkPrices().includes(now);
  return `<div class="mk-chips">` + mkPrices().map(n =>
    `<button data-mk-sell="${esc(key)}" data-mk-price="${n}" aria-pressed="${n === now}">🪙 ${n}</button>`).join("") + `</div>` +
    `<div class="mk-own-price"><label for="mkPriceBox">✏️ Or type your own:</label>` +
    `<input id="mkPriceBox" type="text" inputmode="numeric" pattern="[0-9]*" maxlength="${String(hi).length}" autocomplete="off" placeholder="${lo} to ${hi}" value="${esc(mkOwnPrice || (own ? String(now) : ""))}">` +
    `<button data-mk-sell="${esc(key)}" data-mk-own="1" aria-pressed="${!!own}">🪙 Sell for this</button></div>`;
}
/** `stall`: shown in the Market's 🏪 My stall, where ✖ goes back to the stall. */
function mkSellCard(t, stall) {
  const kind = mkKindOf(t);
  const card = `<div class="mk-card"><canvas data-mkpic="${esc(t.key)}" data-big="64"></canvas>
      <p><b>${esc(t.name)}</b> <small>${mkWho(t)}</small></p></div>` + mkWhatHtml(kind, kind === "home" && !!t.code, `key:${t.key}`);
  if (!t.sale) {
    const onStall = mkAll().filter(x => x.sale).length, each = S.hang.market_each || 3;
    if (onStall >= each) return card + `<p class="me-note">🛒 Your stall has ${each} things on it already! Wait for one to sell, or take one back first.</p>` +
      `<button data-mk-sellpick=""><span>✖</span>Not now</button>`;
    return card + `<p class="me-note">🪙 <b>How many coins?</b> Click a price, and it goes on your stall.</p>` +
      mkPriceChips(t.key, null) + `<button data-mk-sellpick=""><span>✖</span>${stall ? "Pick a different thing" : "Not now"}</button>`;
  }
  if (stall) return card + `<p class="me-note">🏪 It's on your stall for <b>🪙 ${t.sale.price}</b>. Click a new price to change it:</p>` +
    mkPriceChips(t.key, t.sale.price) +
    `<button data-mk-unsell="${esc(t.key)}"><span>📦</span>Take it off my stall</button>` +
    `<button data-mk-sellpick=""><span>✔</span>Done</button>`;
  return card + `<p class="me-note">🛒 It's on your stall for <b>🪙 ${t.sale.price}</b>. When a friend buys it, it's theirs, and the coins come to you. Pick a new price any time:</p>` +
    mkPriceChips(t.key, t.sale.price) +
    mkAgainHtml(t.draw) +
    `<button data-mk-unsell="${esc(t.key)}"><span>📦</span>Take it back</button>` +
    `<button data-mk-market="1"><span>🛍️</span>See Market Street</button>` +
    `<button data-mk-sel=""><span>✖</span>Close</button>`;
}
/** A thing at someone's stall, by its sale id, with whose stall it's on. */
function mkForSale(id) {
  for (const s of (mkMarket && mkMarket.stalls) || []) {
    const t = s.things.find(x => x.id === id);
    if (t) return Object.assign({stall: s.by, mine: s.mine}, t);
  }
  return null;
}
function inMarket() {
  const m = myMember(), places = roomStage && roomStage.state.places;
  return !!(m && !atHome() && places && ["market", "street"].includes(places[Math.floor(m.x / PalStage.W)]));
}
const marketTip = () => (inMarket() ? "🛍️ Market Street! Click a Free stall to make it yours and sell your things. Click a friend's stall to buy." : "");
// 🏪 My stall, at the top of the Market: three spots, each a thing for sale or ➕ to put one there.
// Picking a thing and its price happen right here, so selling is never more than three clicks.
function mkMyStallHtml() {
  const each = S.hang.market_each || 3, onSale = mkAll().filter(t => t.sale), pick = mkSellPick && madeThing(mkSellPick);
  let html = `<h4>🏪 My stall</h4>`;
  if (mkMarket.stall == null && !onSale.length && !pick && !mkStallPick)
    return html + `<div class="mk-how"><b>You don't have a stall yet!</b><ol><li>Walk to 🛍️ Market Street.</li>` +
      `<li>Click a stall that says <b>Free stall</b>.</li><li>It's yours! Put your things on it.</li></ol></div>` +
      (inMarket() ? "" : `<button class="wide mk-go" data-mk-gomarket="1"><span>🏃</span>Go to Market Street</button>`);
  const now = pick ? 2 : mkStallPick ? 1 : onSale.length < each ? 1 : 3;
  html += `<div class="mk-steps">` + ["Pick a thing", "Pick a price", "A friend buys it. You get the 🪙!"].map((w, i) =>
    `<span class="${i + 1 === now ? "on" : ""}"><b>${i + 1}</b>${w}</span>`).join("") + `</div>`;
  if (pick) return html + mkSellCard(pick, true);
  if (mkStallPick) {
    const things = mkAll().filter(t => !t.sale);
    return html + `<p class="me-note">👇 <b>Which thing do you want to sell?</b> Click it.</p>` +
      (things.length ? things.map(t => `<button data-mk-sellpick="${esc(t.key)}"><canvas data-mkpic="${esc(t.key)}"></canvas>${esc(t.name)}<small>${(mkKinds()[mkKindOf(t)] || {icon: "✏️"}).icon} ${esc((mkKinds()[mkKindOf(t)] || {name: ""}).name)}</small></button>`).join("")
        : `<p class="me-note">You don't have anything to sell yet. Draw something in ✏️ Make first!</p>`) +
      `<button class="wide" data-mk-stallpick=""><span>✖</span>Not now</button>`;
  }
  return html + onSale.map(t => `<button data-mk-sellpick="${esc(t.key)}"><canvas data-mkpic="${esc(t.key)}"></canvas>${esc(t.name)}<small>🪙 ${t.sale.price} · click to change</small></button>`).join("") +
    Array.from({length: Math.max(0, each - onSale.length)}, () =>
      `<button class="mk-empty" data-mk-stallpick="1"><span>➕</span>Put a thing here<small>to sell it</small></button>`).join("") +
    mkStallLookHtml() + mkSalesHtml();
}
// 📒 My sales book: what sold, for how much, to whom — written as Python, a list of dicts.
function mkSalesHtml() {
  const sales = S.hang.sales || [], n = S.hang.sales_n || 0;
  if (!n) return "";
  if (!mkSalesOpen) return `<button class="wide" data-mk-sales="1"><span>📒</span>My sales book<small>${n} sold · 🪙 ${S.hang.sales_coins}</small></button>`;
  const q = s => JSON.stringify(String(s));
  const lines = sales.map(s => `    {"what": ${q(s.what)}, "coins": ${s.coins}, "to": ${q(s.to)}},`);
  return `<div class="mk-look"><h5>📒 My sales book</h5>
    <p class="me-note">Your sales, as Python: a list of dicts.${n > sales.length ? ` These are the newest ${sales.length} of ${n}.` : ""}</p>
    <pre class="race-reveal">sales = [\n${esc(lines.join("\n"))}\n]\nsay(len(sales))       # ${sales.length}\ntotal = 0\nfor sale in sales:\n    total += sale["coins"]\nsay(total)            # ${sales.reduce((a, s) => a + s.coins, 0)} coins</pre>
    <button class="wide" data-mk-sales=""><span>✔</span>Close the book</button></div>`;
}
// 🎨 Make my stall yours: the awning's colours, something pretty on it, and a sign with your own words.
// Every change shows on the stall in the Hang out straight away, for everyone.
function mkStallLookHtml() {
  if (!S.hang.stall_awnings) return "";
  if (!mkStallLook) return `<button class="wide mk-look-open" data-mk-look="1"><span>🎨</span>Make my stall yours<small>colours, a sign, decorations</small></button>`;
  const look = (mkMarket && mkMarket.look) || {awning: null, deco: "none", sign: ""};
  const sign = mkSignText !== null ? mkSignText : look.sign;
  return `<div class="mk-look"><h5>🎨 Make my stall yours</h5>
    <p>☂️ <b>Roof colours</b></p><div class="mk-awnings">${S.hang.stall_awnings.map(([name, a, b], i) =>
      `<button data-mk-awning="${i}" aria-pressed="${look.awning === i}" title="${esc(name)}" aria-label="${esc(name)}" style="--a:${a};--b:${b}"></button>`).join("")}</div>
    <p>✨ <b>Decorations</b></p><div class="mk-decos">${Object.entries(S.hang.stall_decos).map(([key, words]) => {
      const need = (S.hang.stall_deco_doors || {})[key] || 0, doors = (S.hang.winter && S.hang.winter.doors) || 0;
      return need > doors ? `<button disabled title="Open ${need} doors of the ❄️ winter calendar to get it">🔒 ${esc(words)} <small>${doors}/${need} 📅</small></button>`
        : `<button data-mk-deco="${esc(key)}" aria-pressed="${look.deco === key}">${esc(words)}</button>`;
    }).join("")}</div>
    <p>🪧 <b>Your sign</b> <small>like "Mia's Cookies". Everyone sees it!</small></p>
    <div class="mk-sign"><input id="mkSignBox" type="text" maxlength="${S.hang.stall_sign_max || 16}" autocomplete="off" placeholder="Your name's stall" value="${esc(sign)}">
      <button data-mk-sign="1">💾 Put it up</button></div>
    <button class="wide" data-mk-look=""><span>✔</span>Done</button></div>`;
}
function mkMarketHtml() {
  const back = `<button class="wide" data-mk-market-close="1"><span>✖</span>Back to my things</button>`;
  if (!mkMarket) return `<h4>🛍️ Market Street</h4><p class="me-note">Opening Market Street...</p>` + back;
  const here = inMarket(), others = mkMarket.stalls.filter(s => !s.mine);
  const buy = mkBuy && mkForSale(mkBuy);
  let html = "";
  if (buy && !buy.mine) {
    const short = buy.price - S.hang.coins;
    html += `<div class="mk-card"><canvas data-mkart="${esc(buy.id)}" data-big="64"></canvas>
      <p><b>${esc(buy.name)}</b> <small>🏪 ${esc(buy.stall)}'s stall<br>✏️ ${esc(buy.drew)} drew it</small></p></div>` +
      mkWhatHtml(buy.kind, !!buy.coded, `sale:${buy.id}`) +
      (!here ? `<button class="wide mk-go" data-mk-gomarket="1"><span>🏃</span>Go to Market Street to buy it</button>`
        : short > 0 ? `<button class="wide mk-go" disabled><span>🪙</span>You need ${short} more coins</button><p class="me-note">A coding mission pays the most!</p>`
        : `<button class="wide mk-go" data-mk-buyit="${esc(buy.id)}"><span>🛒</span>Buy it for 🪙 ${buy.price}</button>`) +
      `<button data-mk-buy=""><span>✖</span>Not now</button>`;
  }
  html += mkMyStallHtml();
  html += `<h4>🛍️ Buy from friends</h4>` + (here ? `<p class="me-note">Click a thing to buy it. It's yours, and the coins go to the friend who sells it.</p>`
    : `<p class="me-note">See what friends are selling! To buy something, go to Market Street.</p><button class="wide" data-mk-gomarket="1"><span>🏃</span>Go to Market Street</button>`);
  for (const s of others) {
    html += `<h4 data-mk-stall="${esc(s.things.map(t => t.id).join(" "))}">🏪 ${esc(s.by)}'s stall</h4>` +
      s.things.map(t => `<button data-mk-buy="${esc(t.id)}" aria-pressed="${mkBuy === t.id}"><canvas data-mkart="${esc(t.id)}"></canvas>${esc(t.name)}<small>🪙 ${t.price}${t.coded ? " · 💻" : ""}</small></button>`).join("");
  }
  if (!others.length) html += `<p class="me-note">Nobody else is selling anything yet. Be the first!</p>`;
  return html + back;
}
async function mkStyle(change, said, after) {
  const out = await tap("market", Object.assign({action: "style"}, change));
  if (!out || !out.ok) { tipFor(out && out.error && out.error !== "bad" ? out.error : "Couldn't do that right now. Try again.", 5000); PalStage.SFX.play("nope"); return; }
  if (after) after();
  mkTakeMarket(Object.assign({}, mkMarket, {look: out.look, stalls: out.stalls, stall: out.stall}));
  PalStage.SFX.play("ding");
  tipFor(said, 4000);
  if (roomPane === "make" && mkStep === "market") buildRoomButtons();
}
/** The Market's list from the server, and which stall is mine. */
function mkTakeMarket(out) {
  mkMarket = out;
  if (roomStage) roomStage.state.myStall = out.stall;
}
async function mkLoadMarket() {
  const out = await tap("market", {action: "list"});
  if (!out || !out.ok) return;
  mkTakeMarket(out);
  if (mkBuy && !mkForSale(mkBuy)) mkBuy = null;
  if (roomPane !== "make" || mkStep !== "market") return;
  buildRoomButtons();
  if (mkStallFocus) {
    const id = mkStallFocus, el = [...$("roomButtons").querySelectorAll("[data-mk-stall]")].find(h => h.dataset.mkStall.split(" ").includes(id));
    mkStallFocus = null;
    if (el) el.scrollIntoView({block: "start"});
  }
}
/** Opens the Market in ✏️ Make. `slot` is a stall clicked in the world: a free one becomes mine,
 * and a friend's is scrolled to. `sell` is a thing of mine to put on my stall. */
function mkOpenMarket(slot, sell) {
  const st = slot !== undefined ? ((roomStage && roomStage.state.market) || [])[slot] : null;
  const mine = slot !== undefined && roomStage && roomStage.state.myStall === slot;
  roomPane = "make"; mkStep = "market"; mkSel = mkGive = mkBuy = null; mkSellPick = sell || null; mkStallPick = false; mkOwnPrice = "";
  artArmed = furnArmed = buyArmed = null;
  mkStallFocus = st && !mine && st.things.length ? st.things[0].id : null;
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
  if (slot !== undefined && !mine && !mkStallFocus) mkClaim(slot);     // nothing for sale on it: try to make it mine
  else mkLoadMarket();
}
async function mkClaim(slot) {
  const out = await tap("market", {action: "claim", slot});
  if (!out || !out.ok) {
    if (out && out.error && out.error !== "bad") tipFor(`🏪 ${out.error}`, 5000);
    mkLoadMarket();
    return;
  }
  mkTakeMarket(out);
  PalStage.SFX.play("ding");
  tipFor("🎉 This stall is yours now! Click ➕ Put a thing here to sell something.", 7000);
  if (roomPane === "make" && mkStep === "market") buildRoomButtons();
}
function mkMarketChanged() {
  if (roomPane === "make" && mkStep === "market") mkLoadMarket();
}
async function mkGoMarket() {
  const out = await tap("go", {name: "market"});
  if (out && out.error) { tipFor(out.error); return; }
  tipFor("🛍️ Off to Market Street!", 3000);
  setTimeout(() => { if (roomPane === "make" && mkStep === "market") buildRoomButtons(); }, 900);
}
/** Called by roomState: news of things sold from my stall. */
function mkAfterState(data) {
  if (data.sales_n !== undefined) Object.assign(S.hang, {sales: data.sales, sales_n: data.sales_n, sales_coins: data.sales_coins});     // 📒
  const fresh = data.market_news && data.market_news.length && JSON.stringify(data.market_news);
  if (!fresh || mkNewsBusy || fresh === mkNewsShown) return;
  mkNewsBusy = true; mkNewsShown = fresh;
  const news = data.market_news, coins = news.reduce((n, x) => n + x.coins, 0), last = news[news.length - 1];
  banner(news.length === 1 ? `🎉 ${esc(last.who)} bought your ${esc(last.name.toLowerCase())}!<small>+${last.coins} 🪙 for you!</small>`
    : `🎉 Friends bought ${news.length} things from your stall!<small>+${coins} 🪙 for you!</small>`, 6000, true);
  PalStage.SFX.play("fanfare");
  tap("market", {action: "seen"}).then(out => {
    mkNewsBusy = false;
    mkTakeBag(out);
    if (roomPane === "make") { if (mkStep === "market") mkLoadMarket(); else buildRoomButtons(); }
  });
}

// ---- The drawing grid ------------------------------------------------------------------------
const mkInks = () => S.hang.made_inks || "0123456789";
const mkChar = () => (mkTool === "eraser" ? "." : mkInks()[mkInk]);
const mkOffsets = () => (mkSize === 1 ? [0] : mkSize === 2 ? [0, 1] : [-1, 0, 1]);
function mkToolTip() {
  if (mkFrom) return mkTool === "line" ? "📏 Now click where the line ends." : "⬛ Now click the other corner of the box.";
  return {brush: "✏️ Click or drag on the squares to colour them.", eraser: "🧽 Click or drag to make squares blank again.",
          fill: "🪣 Click a space to fill it all with your colour.", line: "📏 Click where a line starts, then where it ends.",
          box: "⬛ Click one corner of a box, then the other.", pick: "💧 Click a colour in your drawing to draw with it again."}[mkTool];
}
function mkSet(x, y, ch) {
  const n = mkGridSize();
  if (x < 0 || y < 0 || x >= n || y >= n) return;
  mkGrid[y * n + x] = ch;
  if (mkMirror) mkGrid[y * n + (n - 1 - x)] = ch;
}
function mkStamp(c) { const ch = mkChar(); for (const dy of mkOffsets()) for (const dx of mkOffsets()) mkSet(c.x + dx, c.y + dy, ch); }
function mkSnap() { mkUndo.push(mkGrid.join("")); if (mkUndo.length > 60) mkUndo.shift(); mkRedo = []; }
function mkFill(c) {
  const n = mkGridSize(), ch = mkChar();
  const from = start => {
    const was = mkGrid[start];
    if (was === ch) return;
    const todo = [start];
    while (todo.length) {
      const i = todo.pop();
      if (mkGrid[i] !== was) continue;
      mkGrid[i] = ch;
      const x = i % n;
      if (x > 0) todo.push(i - 1);
      if (x < n - 1) todo.push(i + 1);
      if (i >= n) todo.push(i - n);
      if (i < n * (n - 1)) todo.push(i + n);
    }
  };
  from(c.y * n + c.x);
  if (mkMirror) from(c.y * n + (n - 1 - c.x));
}
function mkCellAt(e, clamp = false) {
  const n = mkGridSize(), r = $("makeBoard").getBoundingClientRect();
  let x = Math.floor((e.clientX - r.left) / r.width * n), y = Math.floor((e.clientY - r.top) / r.height * n);
  if (clamp) { x = Math.max(0, Math.min(n - 1, x)); y = Math.max(0, Math.min(n - 1, y)); }
  return x >= 0 && y >= 0 && x < n && y < n ? {x, y} : null;
}
function mkPaintBoard() {
  const cv = $("makeBoard");
  if (!cv) return;
  if (!mkGrid) mkFresh();
  const n = mkGridSize(), c = cv.getContext("2d"), size = cv.width / n, ink = S.hang.made_colours, inks = mkInks();
  c.fillStyle = "#fffdf6"; c.fillRect(0, 0, cv.width, cv.height);
  mkGrid.forEach((ch, i) => {
    if (ch === ".") return;
    c.fillStyle = ink[inks.indexOf(ch)] || "#1b1530";
    c.fillRect(i % n * size, Math.floor(i / n) * size, size, size);
  });
  // What a click would do: the shape from its first corner, or the brush under the pointer.
  const ghost = [], add = (x, y) => { if (x >= 0 && y >= 0 && x < n && y < n) { ghost.push([x, y]); if (mkMirror) ghost.push([n - 1 - x, y]); } };
  if (mkHover && mkFrom && (mkTool === "line" || mkTool === "box")) {
    if (mkTool === "line") lineCells(mkFrom, mkHover).forEach(p => mkOffsets().forEach(dy => mkOffsets().forEach(dx => add(p.x + dx, p.y + dy))));
    else boxCells(mkFrom, mkHover).forEach(p => add(p.x, p.y));
  } else if (mkFrom) add(mkFrom.x, mkFrom.y);
  else if (mkHover && ["brush", "eraser", "line"].includes(mkTool)) mkOffsets().forEach(dy => mkOffsets().forEach(dx => add(mkHover.x + dx, mkHover.y + dy)));
  else if (mkHover) add(mkHover.x, mkHover.y);
  c.globalAlpha = .55;
  c.fillStyle = mkTool === "eraser" || mkTool === "pick" ? "#ffffff" : ink[mkInk];
  ghost.forEach(([x, y]) => c.fillRect(x * size, y * size, size, size));
  c.globalAlpha = 1;
  c.strokeStyle = "#1b153018"; c.lineWidth = 1;
  for (let k = 1; k < n; k++) {
    c.beginPath(); c.moveTo(k * size + .5, 0); c.lineTo(k * size + .5, cv.height); c.stroke();
    c.beginPath(); c.moveTo(0, k * size + .5); c.lineTo(cv.width, k * size + .5); c.stroke();
  }
  const undo = $("mkUndo"), redo = $("mkRedo"), tip = $("mkToolTip");
  if (undo) undo.disabled = !mkUndo.length;
  if (redo) redo.disabled = !mkRedo.length;
  if (tip) tip.textContent = mkToolTip();
}
function mkBoardDown(e) {
  if (e.button > 0) return;
  e.preventDefault();
  PalStage.SFX.wake();
  const c = mkCellAt(e);
  if (!c) return;
  if (mkTool === "pick") {
    const at = mkInks().indexOf(mkGrid[c.y * mkGridSize() + c.x]);
    if (at < 0) { tipFor("💧 That square is blank. Click a square with colour on it.", 4000); return; }
    mkInk = at; mkTool = "brush"; PalStage.SFX.play("click"); mkSheet(true);
    return;
  }
  if (mkTool === "fill") { mkSnap(); mkFill(c); PalStage.SFX.play("pop"); mkPaintBoard(); return; }
  if (mkTool === "line" || mkTool === "box") {
    if (!mkFrom) { mkFrom = c; PalStage.SFX.play("click"); mkPaintBoard(); return; }
    mkSnap();
    if (mkTool === "line") lineCells(mkFrom, c).forEach(mkStamp);
    else { const ch = mkChar(); boxCells(mkFrom, c).forEach(p => mkSet(p.x, p.y, ch)); }
    mkFrom = null;
    PalStage.SFX.play("pop");
    mkPaintBoard();
    return;
  }
  mkSnap();
  mkDown = true; mkLastCell = c;
  try { e.target.setPointerCapture(e.pointerId); } catch (_) {}
  mkStamp(c);
  mkPaintBoard();
}
function mkBoardMove(e) {
  const c = mkCellAt(e, mkDown);
  mkHover = c;
  if (mkDown && c && mkLastCell) { lineCells(mkLastCell, c).forEach(mkStamp); mkLastCell = c; }
  mkPaintBoard();
}
function mkUndoRedo(back) {
  const from = back ? mkUndo : mkRedo, to = back ? mkRedo : mkUndo;
  if (!from.length) return;
  const was = mkGrid.length;
  to.push(mkGrid.join("")); mkGrid = from.pop().split(""); mkFrom = null;
  PalStage.SFX.play("pop");
  if (mkGrid.length !== was) mkSheet(true); else mkPaintBoard();
}
$("makeSheet").addEventListener("pointerdown", e => { if (e.target.id === "makeBoard") mkBoardDown(e); });
$("makeSheet").addEventListener("pointermove", e => { if (e.target.id === "makeBoard") mkBoardMove(e); });
$("makeSheet").addEventListener("pointerup", () => { mkDown = false; });
$("makeSheet").addEventListener("pointercancel", () => { mkDown = false; });
$("makeSheet").addEventListener("pointerout", e => { if (e.target.id === "makeBoard" && !mkDown) { mkHover = null; mkPaintBoard(); } });
$("makeSheet").addEventListener("contextmenu", e => { if (e.target.id === "makeBoard") e.preventDefault(); });
// Typing a name only changes the Make button, so the box keeps what's typed and where.
$("makeSheet").addEventListener("input", e => {
  if (e.target.id !== "mkNameBox") return;
  mkName = e.target.value;
  const go = $("makeStudio").querySelector(".mk-go");
  if (go) { if (go.nextElementSibling && go.nextElementSibling.matches(".me-note")) go.nextElementSibling.remove(); go.outerHTML = mkGoHtml(); }
  $("makeStudio").querySelectorAll("[data-mk-name]").forEach(b => b.setAttribute("aria-pressed", b.dataset.mkName === mkName));
});
$("makeSheet").addEventListener("keydown", e => {
  if (e.key === "Enter" && e.target.id === "mkNameBox") { e.preventDefault(); const go = $("makeStudio").querySelector(".mk-go"); if (go && !go.disabled) mkMake(); }
  if (e.key === "Escape") { mkStep = null; buildRoomButtons(); }
});

// ---- Doing things --------------------------------------------------------------------------
async function mkMake() {
  const n = mkGridSize(), rows = Array.from({length: n}, (_, y) => mkGrid.slice(y * n, y * n + n).join(""));
  const out = await tap("make", {kind: mkKind, name: mkName.trim(), rows});
  if (!out || !out.ok) { tipFor((out && out.error) || "Couldn't reach the Hang out. Please try again.", 5000); return; }
  mkTakeBag(out);
  PalStage.SFX.play("gift");
  tipFor(`✨ You made ${mkThe(out.item)}! Give it to a friend, or keep it.`, 6000);
  mkStep = null; mkSel = out.item.key; mkName = ""; mkFresh();
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
}
async function mkDo(what, more, done) {
  PalStage.SFX.wake();
  const out = await tap(what, more);
  if (!out || out.error) {
    tipFor(out && out.error === "wait" ? "One moment! Let that finish." : (out && out.error && out.error !== "bad" ? out.error : "Couldn't do that right now. Try again."), 4500);
    return null;
  }
  mkTakeBag(out);
  if (done) done(out);
  if (roomPane === "make" || roomPane === "me") buildRoomButtons();
  return out;
}
function mkGiveTo(seat) {
  const t = madeThing(mkGive), friend = roomStage.state.room.find(m => m.seat === seat);
  if (!t || !friend) return;
  mkDo("give", {item: t.key, seat}, () => {
    tipFor(`🎁 You gave ${friend.hid ? "Secret pal" : friend.name} ${mkThe(t)}!`, 5000);
    mkGive = mkSel = null;
  });
}
// Giving is armed: a click on a friend's pal in the picture gives it to them.
const mkGiveArmed = () => roomPane === "make" && !!mkGive && !!madeThing(mkGive);
function mkClickPal(seat) {
  const {near} = mkFriends();
  if (near.some(m => m.seat === seat)) mkGiveTo(seat);
  else tipFor("Walk closer to them first! Then click their pal.", 4000);
}
// Walking over to a friend who's too far: the list changes once they're close enough.
function mkWalkTo(seat) {
  const friend = roomStage.state.room.find(m => m.seat === seat), mine = myMember();
  if (!friend || !mine) return;
  walkTo(Math.max(8, Math.min(worldEnd(), friend.tx + (mine.tx < friend.tx ? -30 : 30))), friend.ty);
  clearInterval(mkGiveWatch);
  let seen = "";
  mkGiveWatch = setInterval(() => {
    if (!mkGiveArmed()) { clearInterval(mkGiveWatch); return; }
    const now = mkFriends().near.map(m => m.seat).join();
    if (now !== seen) { seen = now; buildRoomButtons(); }
  }, 500);
  setTimeout(() => clearInterval(mkGiveWatch), 20000);
}
async function mkPutInHome(key) {
  if (!myHome()) {
    const out = await tap("home", {});
    if (!out || !out.ok) { tipFor((out && out.error) || "Couldn't go home. Try again."); return; }
    // Walking in clears whatever was picked up, so pick it up once the home is on screen.
    for (let i = 0; i < 25 && !myHome(); i++) await new Promise(r => setTimeout(r, 200));
  }
  roomPane = "home"; moving = false;
  furnArmed = {key};
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
  tipFor(`👉 Click the floor to put your ${madeThing(key).name.toLowerCase()} there!`, 6000);
}
function mkClick(e) {
  const el = e.target.closest("button");
  if (!el || el.disabled) return;
  const d = el.dataset;
  if (d.mkNew !== undefined) { mkStep = "draw"; mkSel = mkGive = null; if (!mkGrid) mkFresh(); buildRoomButtons(); $("roomButtons").scrollTop = 0; }
  else if (d.mkCancel !== undefined) { mkStep = null; buildRoomButtons(); }
  else if (d.mkMarket !== undefined) mkOpenMarket();
  else if (d.mkTry) mkTry(d.mkTry);
  else if (d.mkMarketClose !== undefined) { mkStep = null; mkBuy = mkSellPick = null; mkStallPick = false; buildRoomButtons(); $("roomButtons").scrollTop = 0; }
  else if (d.mkGomarket !== undefined) mkGoMarket();
  else if (d.mkBuy !== undefined) { mkBuy = d.mkBuy || null; PalStage.SFX.play("click"); buildRoomButtons(); if (mkBuy) $("roomButtons").scrollTop = 0; }
  else if (d.mkBuyit !== undefined) {
    const t = mkForSale(d.mkBuyit);
    mkDo("market", {action: "buy", sale: d.mkBuyit}, () => {
      mkBuy = null;
      PalStage.SFX.play("gift");
      tipFor(`🛒 You bought ${t ? mkThe(t) : "it"}! It's in 🎒 My things.`, 6000);
    }).then(() => mkLoadMarket());
  }
  else if (d.mkSellhere !== undefined) mkOpenMarket(undefined, d.mkSellhere);     // from 🎒 My things: sell it at the Market's 🏪 My stall
  else if (d.mkSales !== undefined) { mkSalesOpen = !!d.mkSales; PalStage.SFX.play("click"); buildRoomButtons(); }
  else if (d.mkLook !== undefined) { mkStallLook = !!d.mkLook; mkSignText = null; PalStage.SFX.play("click"); buildRoomButtons(); }
  else if (d.mkAwning !== undefined) mkStyle({awning: +d.mkAwning}, "☂️ New roof colours! Look at your stall.");
  else if (d.mkDeco !== undefined) mkStyle({deco: d.mkDeco}, d.mkDeco === "none" ? "✨ Plain and simple." : "✨ So pretty! Look at your stall.");
  else if (d.mkSign !== undefined) mkStyle({sign: ($("mkSignBox") || {value: ""}).value}, "🪧 Your sign is up!", () => { mkSignText = null; });
  else if (d.mkStallpick !== undefined) { mkStallPick = !!d.mkStallpick; mkSellPick = null; PalStage.SFX.play("click"); buildRoomButtons(); }
  else if (d.mkSellpick !== undefined) { mkSellPick = d.mkSellpick || null; mkBin = null; mkOwnPrice = ""; buildRoomButtons(); }
  else if (d.mkSell !== undefined) {
    const was = madeThing(d.mkSell), first = !(was && was.sale), [lo, hi] = mkPriceRange();
    const typed = String(mkOwnPrice).trim(), price = d.mkOwn ? Number(typed) : +d.mkPrice;
    if (d.mkOwn && !(/^\d+$/.test(typed) && price >= lo && price <= hi)) {
      tipFor(`🪙 Type a price from ${lo} to ${hi} coins, like 12.`, 5000);
      PalStage.SFX.play("nope");
      const box = $("mkPriceBox");
      if (box) box.focus();
      return;
    }
    mkDo("market", {action: "sell", item: d.mkSell, price}, out => {
      mkSellPick = null; mkStallPick = false;
      if (mkMarket && "stall" in out) mkTakeMarket(Object.assign({}, mkMarket, {stall: out.stall}));
      mkOwnPrice = "";
      PalStage.SFX.play("ding");
      tipFor(first ? `🛒 It's on your stall for 🪙 ${price}! You get the coins when a friend buys it.` : `🛒 New price: 🪙 ${price}.`, 6000);
    });
  }
  else if (d.mkUnsell !== undefined) mkDo("market", {action: "unsell", item: d.mkUnsell}, () => tipFor("📦 You took it back. It's in 🎒 My things.", 4000));
  else if (d.mkKind !== undefined) { mkKind = d.mkKind; PalStage.SFX.play("click"); buildRoomButtons(); }
  else if (d.mkName !== undefined) { mkName = d.mkName; PalStage.SFX.play("click"); buildRoomButtons(); }
  else if (d.mkInk !== undefined) { mkInk = +d.mkInk; if (!["brush", "fill", "line", "box"].includes(mkTool)) mkTool = "brush"; PalStage.SFX.play("click"); mkSheet(true); }
  else if (d.mkTool !== undefined) { mkTool = d.mkTool; mkFrom = null; PalStage.SFX.play("click"); mkSheet(true); }
  else if (d.mkSize !== undefined) { mkSize = +d.mkSize; if (!["brush", "eraser", "line"].includes(mkTool)) mkTool = "brush"; PalStage.SFX.play("click"); mkSheet(true); }
  else if (d.mkGrid !== undefined) {     // a bigger or smaller grid: what's drawn stays put in the top-left corner
    const g = +d.mkGrid, n = mkGridSize();
    if (g !== n) {
      mkSnap(); const was = mkGrid;
      mkGrid = Array.from({length: g * g}, (_, i) => { const x = i % g, y = Math.floor(i / g); return x < n && y < n ? was[y * n + x] : "."; });
      mkFrom = null; PalStage.SFX.play("whoosh"); mkSheet(true);
    }
  }
  else if (d.mkMirror !== undefined) { mkMirror = !mkMirror; PalStage.SFX.play("whoosh"); mkSheet(true); }
  else if (d.mkUndo !== undefined) mkUndoRedo(true);
  else if (d.mkRedo !== undefined) mkUndoRedo(false);
  else if (d.mkWipe !== undefined) { mkSnap(); mkGrid.fill("."); mkFrom = null; mkPaintBoard(); PalStage.SFX.play("whoosh"); }
  else if (d.mkMake !== undefined) mkMake();
  else if (d.mkDrawing !== undefined) { mkRenameText = null; mkDrawing = d.mkDrawing && d.mkDrawing !== mkDrawing ? d.mkDrawing : null; mkSel = mkBin = mkSellPick = null; buildRoomButtons(); if (mkDrawing) $("roomButtons").scrollTop = 0; }
  else if (d.mkAgain !== undefined) {
    el.disabled = true;          // a double click makes (and pays for) only one
    mkDo("make_again", {design: d.mkAgain}, out => {
      mkDrawing = mkSellPick = null; mkSel = out.item.key;
      PalStage.SFX.play("gift");
      tipFor(`✨ You made another ${esc(out.item.name)}! Sell it, give it to a friend, or keep it.`, 6000);
      $("roomButtons").scrollTop = 0;
    }).then(out => { if (!out) buildRoomButtons(); });
  }
  else if (d.mkForget !== undefined) {
    if (mkBin !== d.mkForget) { mkBin = d.mkForget; buildRoomButtons(); return; }
    mkBin = null;
    mkDo("design_forget", {design: d.mkForget}, () => { mkDrawing = null; PalStage.SFX.play("whoosh"); });
  }
  else if (d.mkRename !== undefined) {
    const name = ($("mkRenameBox") ? $("mkRenameBox").value : "").trim();
    if (!name) { tipFor("Type a name first!", 3000); return; }
    mkDo("rename", {item: d.mkRename, name}, () => { mkRenameText = null; PalStage.SFX.play("ding"); tipFor(`🏷️ It's called “${name}” now!`, 3500); });
  }
  else if (d.mkSel !== undefined) { mkRenameText = null; mkDrawing = null; mkSel = d.mkSel && d.mkSel !== mkSel ? d.mkSel : null; mkBin = mkSellPick = null; buildRoomButtons(); if (mkSel) $("roomButtons").scrollTop = 0; }
  else if (d.mkGive !== undefined) { mkGive = d.mkGive || null; mkBin = null; buildRoomButtons(); $("roomButtons").scrollTop = 0; }
  else if (d.mkTo !== undefined) mkGiveTo(+d.mkTo);
  else if (d.mkWalk !== undefined) mkWalkTo(+d.mkWalk);
  else if (d.mkEat !== undefined) mkDo("eat", {item: d.mkEat}, () => { mkSel = null; });
  else if (d.mkHold !== undefined) mkDo("hold", {item: d.mkHold || null});
  else if (d.mkToss !== undefined) mkDo("toss", {});
  else if (d.mkHome !== undefined) mkPutInHome(d.mkHome);
  else if (d.mkCode !== undefined) openThing(d.mkCode);
  else if (d.mkWear !== undefined) {
    const t = madeThing(d.mkWear), on = S.hang.wear[t.slot] === t.key;
    mkDo("wear", {slot: t.slot, item: on ? null : t.key}, () => { if (on) delete S.hang.wear[t.slot]; else S.hang.wear[t.slot] = t.key; });
  } else if (d.mkBin !== undefined) {
    if (mkBin !== d.mkBin) { mkBin = d.mkBin; buildRoomButtons(); return; }
    mkBin = null;
    mkDo("unmake", {item: d.mkBin}, () => { mkSel = null; PalStage.SFX.play("whoosh"); });
  }
}
$("roomButtons").addEventListener("click", mkClick);
$("roomButtons").addEventListener("input", e => {
  if (e.target.id === "mkPriceBox") mkOwnPrice = e.target.value;
  if (e.target.id === "mkRenameBox") mkRenameText = e.target.value;
  if (e.target.id === "mkSignBox") mkSignText = e.target.value;
});
$("roomButtons").addEventListener("keydown", e => {     // Enter in the price box sells it; in the name box, renames it
  if (!["mkPriceBox", "mkRenameBox", "mkSignBox"].includes(e.target.id) || e.key !== "Enter") return;
  e.preventDefault();
  const b = e.target.parentElement.querySelector("[data-mk-own], [data-mk-rename], [data-mk-sign]");
  if (b) b.click();
});
$("makeSheet").addEventListener("click", mkClick);

// ---- Getting a present -------------------------------------------------------------------------
function makeEvent(e, you) {
  if (e.kind !== "give") return;
  if (e.other === you) {
    tap("bag").then(out => {
      mkTakeBag(out);
      if (roomPane === "make" || roomPane === "me") buildRoomButtons();
      mkShowGift(e);
    });
  }
}
function mkShowGift(e) {
  const el = $("giftCard"), giver = roomStage.state.room.find(m => m.seat === e.seat);
  const from = giver ? (giver.hid ? "Secret pal" : giver.name) : "A friend", k = mkKinds()[e.sort] || {icon: "🎁", do: "Use it"};
  const thing = {name: e.name};
  mkGiftCard = e;
  el.innerHTML = `<h3>🎁 A present from ${esc(from)}!</h3><canvas id="giftPic"></canvas>
    <p>${e.by === from ? `${esc(from)} drew you ${mkThe(thing)}!` : `${esc(from)} gave you ${mkThe(thing)}. ${e.by === (myMember() || {}).name ? "You" : esc(e.by)} drew it!`}</p>
    <div class="gift-row"><button class="gift-use" data-gift="use"><span>${k.icon}</span> ${esc(k.do)}</button>
    <button data-gift="thanks"><span>💕</span> Say thank you</button>
    <button data-gift="keep">Keep it for later</button></div>`;
  mkPictureInto($("giftPic"), e.art, 72);
  el.hidden = false;
  clearTimeout(mkGiftTimer);
  mkGiftTimer = setTimeout(mkCloseGift, 30000);      // it's in 🎒 My things either way
}
function mkCloseGift() {
  clearTimeout(mkGiftTimer);
  mkGiftCard = null;
  $("giftCard").hidden = true;
}
$("giftCard").addEventListener("click", e => {
  const b = e.target.closest("[data-gift]"), g = mkGiftCard;
  if (!b || !g) return;
  PalStage.SFX.wake();
  if (b.dataset.gift === "thanks") {
    tap("say", {text: "Thank you!"});
    tap("fx", {name: "hearts"});
    b.disabled = true;
    return;
  }
  mkCloseGift();
  if (b.dataset.gift === "keep") { tipFor("🎒 It's in ✏️ Make → My things.", 4000); return; }
  if (g.sort === "snack") mkDo("eat", {item: g.key});
  else if (g.sort === "toy") mkDo("hold", {item: g.key});
  else if (g.sort === "home") mkPutInHome(g.key);
  else mkDo("wear", {slot: g.sort, item: g.key}, () => { S.hang.wear[g.sort] = g.key; });
});
