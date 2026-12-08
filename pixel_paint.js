// Pixel Pals: 🎨 the Art studio. A student paints a picture on an easel, keeps it, hangs it
// on a wall at home, and (once the class has opened the 🏛️ Museum) puts it in the Museum
// with a price. Friends buy a copy for their own home, and the coins go to the painter.
// Like the Draw studio, it's made for touchpads: one click paints a square, Line and Box go
// click-then-click, and ✍️ Easy pen paints with nothing held down. A painter types a title
// (or taps 🎲 for an idea), and the server turns away rude words. They can rename it later.
"use strict";

const PAINT_TOOLS = [["brush", "✏️", "Brush"], ["eraser", "🧽", "Eraser"], ["fill", "🪣", "Fill"],
                     ["line", "📏", "Line"], ["box", "⬛", "Box"], ["pick", "💧", "Pick"]];
const PAINT_KEYS = {b: "brush", e: "eraser", f: "fill", l: "line", x: "box", i: "pick"};
const PAINT_UNDO = 60;
let studioTab = "paint";
let pt = null;                  // the painting on the easel
let paintTool = "brush", paintSize = 1, paintInk = 0, paintMirror = false, paintGrid = true;
let paintEasy = recall("pixelEasyPen") === "1";
let paintDown = false, paintEasyOn = false, paintLast = null, paintHover = null, paintFrom = null;
let paintClearArmed = false, paintBinArmed = null, paintBusy = false;
let mySel = null, musSel = null, musList = null, musSort = "new", musJustBought = null;
let paintHangPending = null, paintNewsBusy = false, paintNewsShown = "";

// A painting's size comes from how long its art is (32 x 24, 48 x 36 or 64 x 48).
const paintSizes = () => S.hang.paint.sizes || [[S.hang.paint.w, S.hang.paint.h]];
const paintDims = len => paintSizes().find(([w, h]) => w * h === len) || paintSizes()[0];
const paintKit = () => { const [w, h] = paintDims(pt ? pt.art.length : 0); return {...S.hang.paint, w, h}; };
const myPaintings = () => S.hang.paintings || [];
const paintingOf = key => myPaintings().find(t => t.key === key) || null;
const isPaintingKey = key => typeof key === "string" && key.startsWith("pa:");
const museumIsOpen = () => !!(roomInfo && (roomInfo.world || []).includes("museum"));
const paintSay = (text, good = false) => { const el = $("studioSay"); if (el) { el.textContent = text; el.className = good ? "good" : ""; } };
const quote = t => `“${esc(t)}”`;

// ---- The easel --------------------------------------------------------------------------
function paintFresh(from = null) {
  const kit = paintKit(), titles = kit.titles;
  pt = from ? {art: from.art.split(""), title: from.title, frame: from.frame, key: from.key}
    : {art: Array(paintSizes()[0][0] * paintSizes()[0][1]).fill("."), title: titles[Math.floor(Math.random() * titles.length)], frame: 0, key: null};
  pt.undo = []; pt.redo = [];
  paintFrom = null; paintEasyOn = false; paintClearArmed = false;
}
const paintDraftKey = () => "pixelPaintDraft:" + me;
// The painting on the easel is kept in this browser as it grows, so closing the studio loses nothing.
function paintSaveDraft() {
  if (pt) store(paintDraftKey(), JSON.stringify({art: pt.art.join(""), title: pt.title, frame: pt.frame, key: pt.key}));
}
function paintLoadDraft() {
  try {
    const d = JSON.parse(recall(paintDraftKey()) || "null"), kit = paintKit();
    if (d && typeof d.art === "string" && paintSizes().some(([w, h]) => w * h === d.art.length) && typeof d.title === "string") {
      paintFresh({art: d.art, title: d.title, frame: Math.max(0, Math.min(kit.frames.length - 1, d.frame | 0)), key: d.key && paintingOf(d.key) ? d.key : null});
      return true;
    }
  } catch (_) {}
  return false;
}
function paintDropDraft() { try { localStorage.removeItem(paintDraftKey()); } catch (_) {} }
const paintedCount = () => pt.art.filter(c => c !== ".").length;
function paintSnap() {
  pt.undo.push(pt.art.join(""));
  if (pt.undo.length > PAINT_UNDO) pt.undo.shift();
  pt.redo = [];
}
function paintSet(x, y, ch) {
  const {w, h} = paintKit();
  if (x < 0 || y < 0 || x >= w || y >= h) return;
  pt.art[y * w + x] = ch;
  if (paintMirror) pt.art[y * w + (w - 1 - x)] = ch;
}
const inkChar = () => (paintTool === "eraser" ? "." : paintKit().inks[paintInk]);
const brushOffsets = () => (paintSize === 1 ? [0] : paintSize === 2 ? [0, 1] : [-1, 0, 1]);
function paintStamp(c) {
  const ch = inkChar();
  for (const dy of brushOffsets()) for (const dx of brushOffsets()) paintSet(c.x + dx, c.y + dy, ch);
}
function lineCells(a, b) {
  const out = [];
  let x = a.x, y = a.y;
  const dx = Math.abs(b.x - x), dy = -Math.abs(b.y - y), sx = x < b.x ? 1 : -1, sy = y < b.y ? 1 : -1;
  let err = dx + dy;
  for (;;) {
    out.push({x, y});
    if (x === b.x && y === b.y) break;
    const e2 = 2 * err;
    if (e2 >= dy) { err += dy; x += sx; }
    if (e2 <= dx) { err += dx; y += sy; }
  }
  return out;
}
function boxCells(a, b) {
  const out = [];
  for (let y = Math.min(a.y, b.y); y <= Math.max(a.y, b.y); y++) for (let x = Math.min(a.x, b.x); x <= Math.max(a.x, b.x); x++) out.push({x, y});
  return out;
}
function paintFill(c) {
  const {w, h} = paintKit(), ch = inkChar();
  const fillFrom = start => {
    const from = pt.art[start];
    if (from === ch) return;
    const todo = [start];
    while (todo.length) {
      const i = todo.pop();
      if (pt.art[i] !== from) continue;
      pt.art[i] = ch;
      const x = i % w;
      if (x > 0) todo.push(i - 1);
      if (x < w - 1) todo.push(i + 1);
      if (i >= w) todo.push(i - w);
      if (i < w * (h - 1)) todo.push(i + w);
    }
  };
  fillFrom(c.y * w + c.x);
  if (paintMirror) fillFrom(c.y * w + (w - 1 - c.x));
}
function paintCellAt(e, clamp = false) {
  const r = $("paintBoard").getBoundingClientRect(), {w, h} = paintKit();
  let x = Math.floor((e.clientX - r.left) / r.width * w), y = Math.floor((e.clientY - r.top) / r.height * h);
  if (clamp) { x = Math.max(0, Math.min(w - 1, x)); y = Math.max(0, Math.min(h - 1, y)); }
  return x >= 0 && y >= 0 && x < w && y < h ? {x, y} : null;
}
const hexRgb = hex => [parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16), parseInt(hex.slice(5, 7), 16)];
function paintRender() {
  const cv = $("paintBoard");
  if (!cv || !pt) return;
  const {w, h, colours, inks, paper} = paintKit(), g = cv.getContext("2d");
  if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; cv.parentNode.style.setProperty("--pw", w); cv.parentNode.style.setProperty("--ph", h); }
  const img = g.createImageData(w, h), d = img.data, ghost = new Set();
  const add = (x, y) => { if (x >= 0 && y >= 0 && x < w && y < h) { ghost.add(y * w + x); if (paintMirror) ghost.add(y * w + (w - 1 - x)); } };
  // What a click would do: the shape from its first corner, or the brush under the pointer.
  if (paintHover && paintFrom && (paintTool === "line" || paintTool === "box")) {
    if (paintTool === "line") lineCells(paintFrom, paintHover).forEach(c => brushOffsets().forEach(dy => brushOffsets().forEach(dx => add(c.x + dx, c.y + dy))));
    else boxCells(paintFrom, paintHover).forEach(c => add(c.x, c.y));
  } else if (paintFrom) add(paintFrom.x, paintFrom.y);
  else if (paintHover && ["brush", "eraser", "line"].includes(paintTool)) brushOffsets().forEach(dy => brushOffsets().forEach(dx => add(paintHover.x + dx, paintHover.y + dy)));
  else if (paintHover) add(paintHover.x, paintHover.y);
  const ink = hexRgb(paintTool === "eraser" || paintTool === "pick" ? paper : colours[paintInk]);
  for (let i = 0; i < w * h; i++) {
    const at = inks.indexOf(pt.art[i]);
    let c = hexRgb(at >= 0 ? colours[at] : paper);
    if (ghost.has(i)) c = paintTool === "pick" ? c.map(v => Math.round(v * .7 + 70)) : c.map((v, k) => Math.round(v * .4 + ink[k] * .6));
    d[i * 4] = c[0]; d[i * 4 + 1] = c[1]; d[i * 4 + 2] = c[2]; d[i * 4 + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const count = $("paintCount"), need = paintKit().min - paintedCount();
  if (count) count.textContent = need > 0 ? `Paint ${need} more square${need === 1 ? "" : "s"}, then you can keep it.` : `🎨 ${paintedCount()} squares painted.`;
  const undo = $("paintUndo"), redo = $("paintRedo");
  if (undo) undo.disabled = !pt.undo.length;
  if (redo) redo.disabled = !pt.redo.length;
}
function paintToolTip() {
  if (paintFrom) return paintTool === "line" ? "📏 Now click where the line ends." : "⬛ Now click the other corner of the box.";
  if (paintEasyOn) return "✍️ Painting! Slide to paint. Click again to stop.";
  return {brush: paintEasy ? "✍️ Easy pen: click, slide, then click again to stop." : "✏️ Click a square to paint it. Hold the click and slide to paint lots.",
          eraser: paintEasy ? "🧽 Easy pen: click, slide, then click again to stop." : "🧽 Click squares to make them blank again.",
          fill: "🪣 Click a space to fill it all with your colour.",
          line: "📏 Click where a line starts, then where it ends.", box: "⬛ Click one corner of a box, then the other.",
          pick: "💧 Click a colour in your painting to paint with it again."}[paintTool];
}
function paintPaintTip() { const el = $("paintTip"); if (el) el.textContent = paintToolTip(); }
function paintChanged() { paintRender(); paintSaveDraft(); paintPaintTip(); }
function paintUndo() { if (!pt.undo.length) return; pt.redo.push(pt.art.join("")); const was = pt.art.length; pt.art = pt.undo.pop().split(""); paintFrom = null; PalStage.SFX.play("pop"); paintChanged(); if (pt.art.length !== was) buildStudio(); }
function paintRedo() { if (!pt.redo.length) return; pt.undo.push(pt.art.join("")); const was = pt.art.length; pt.art = pt.redo.pop().split(""); paintFrom = null; PalStage.SFX.play("pop"); paintChanged(); if (pt.art.length !== was) buildStudio(); }

function paintBoardDown(e) {
  if (e.button > 0) return;
  e.preventDefault();
  PalStage.SFX.wake();
  const c = paintCellAt(e);
  if (!c) return;
  paintClearArmed = false;
  if (paintTool === "pick") {
    const at = paintKit().inks.indexOf(pt.art[c.y * paintKit().w + c.x]);
    if (at < 0) { paintSay("That square is blank. Click a square with paint on it."); return; }
    paintInk = at; paintTool = "brush"; PalStage.SFX.play("click"); buildStudio();
    return;
  }
  if (paintTool === "fill") { paintSnap(); paintFill(c); PalStage.SFX.play("pop"); paintChanged(); return; }
  if (paintTool === "line" || paintTool === "box") {
    if (!paintFrom) { paintFrom = c; PalStage.SFX.play("click"); paintChanged(); return; }
    paintSnap();
    if (paintTool === "line") lineCells(paintFrom, c).forEach(paintStamp);
    else { const ch = inkChar(); boxCells(paintFrom, c).forEach(p => paintSet(p.x, p.y, ch)); }
    paintFrom = null;
    PalStage.SFX.play("pop");
    paintChanged();
    return;
  }
  if (paintEasy) {
    if (paintEasyOn) { paintEasyOn = false; paintChanged(); return; }
    paintSnap(); paintEasyOn = true; paintLast = c; paintStamp(c); PalStage.SFX.play("click"); paintChanged();
    return;
  }
  paintSnap();
  paintDown = true; paintLast = c;
  try { e.target.setPointerCapture(e.pointerId); } catch (_) {}
  paintStamp(c);
  PalStage.SFX.play("click");
  paintRender();
}
function paintBoardMove(e) {
  const c = paintCellAt(e, paintDown);
  paintHover = c;
  if ((paintDown || paintEasyOn) && c && paintLast) { lineCells(paintLast, c).forEach(paintStamp); paintLast = c; }
  paintRender();
}
function paintBoardUp() {
  if (!paintDown) return;
  paintDown = false;
  paintChanged();
}

// ---- The studio window -------------------------------------------------------------------
function openStudio(tab = "paint", sel = null) {
  if (!S.hang.paint) { tipFor("Reload the page to use 🎨 Paint.", 5000); return; }
  studioTab = tab;
  if (tab === "museum") { musSel = sel; musJustBought = null; studioLoadMuseum(); }
  if (tab === "mine") mySel = sel;
  if (!pt && !paintLoadDraft()) paintFresh();
  paintBinArmed = null;
  $("artStudio").hidden = false;
  PalStage.SFX.wake(); PalStage.SFX.play("click");
  buildStudio();
  const first = $("artStudio").querySelector(".studio-tabs [aria-selected=true]");
  if (first) first.focus();
}
function closeStudio() {
  if ($("artStudio").hidden) return;
  paintDown = paintEasyOn = false; paintFrom = null;
  paintSaveDraft();
  $("artStudio").hidden = true;
  if (roomPane === "art") buildRoomButtons();
}
const studioIsOpen = () => !$("artStudio").hidden;
async function studioLoadMuseum() {
  if (!museumIsOpen()) { musList = null; return; }
  const out = await tap("paint", {action: "list"});
  if (out && out.ok) { musList = out.works; if (studioIsOpen() && studioTab === "museum") buildStudio(); }
}
/** A painting in its frame, drawn into a canvas on the page. */
function paintingInto(cv, pic, cell) {
  const img = PalHang.paintingPicture(pic, cell);
  cv.width = img.width; cv.height = img.height;
  cv.getContext("2d").drawImage(img, 0, 0);
}
function buildStudio() {
  const box = $("studioBody"), kit = paintKit();
  $("studioCoins").textContent = S.hang.coins;
  $("artStudio").querySelectorAll(".studio-tabs [data-studio-tab]").forEach(b => b.setAttribute("aria-selected", b.dataset.studioTab === studioTab));
  const mine = myPaintings().length;
  $("studioMineCount").textContent = mine ? ` ${mine}` : "";
  $("studioMuseumLock").textContent = museumIsOpen() ? "" : " 🔒";
  box.className = "studio-body studio-" + studioTab;
  paintSay("");
  if (studioTab === "paint") box.innerHTML = studioPaintHtml(kit);
  else if (studioTab === "mine") box.innerHTML = studioMineHtml();
  else box.innerHTML = studioMuseumHtml();
  box.querySelectorAll("canvas[data-pic]").forEach(cv => {
    const key = cv.dataset.pic, t = paintingOf(key) || (musList || []).find(w => w.key === key);
    if (t) paintingInto(cv, t, +cv.dataset.cell || 3);
  });
  if (studioTab === "paint") {
    const cv = $("paintBoard");
    cv.width = kit.w; cv.height = kit.h;
    cv.addEventListener("pointerdown", paintBoardDown);
    cv.addEventListener("pointermove", paintBoardMove);
    cv.addEventListener("pointerup", paintBoardUp);
    cv.addEventListener("pointercancel", paintBoardUp);
    cv.addEventListener("pointerleave", () => { paintHover = null; paintRender(); });
    cv.addEventListener("contextmenu", e => e.preventDefault());
    paintRender();
    paintPaintTip();
  }
}
function studioPaintHtml(kit) {
  const tools = PAINT_TOOLS.map(([key, icon, word]) => `<button data-ptool="${key}" aria-pressed="${paintTool === key}"><span>${icon}</span>${word}</button>`).join("");
  const big = paintSizes().map(([w, h], i) => `<button data-pbig="${i}" aria-pressed="${w === kit.w}" title="${w} x ${h} squares">${["Small", "Big", "Huge"][i] || w}</button>`).join("");
  const sizes = [1, 2, 3].map(n => `<button data-psize="${n}" aria-pressed="${paintSize === n}" title="${["Small", "Medium", "Big"][n - 1]} brush" aria-label="${["Small", "Medium", "Big"][n - 1]} brush"><i style="width:${n * 5 + 1}px;height:${n * 5 + 1}px"></i></button>`).join("");
  const swatches = kit.colours.slice(0, Math.max(0, kit.colours.length - PixelArt.WHEEL)).map((c, i) => `<button data-pink="${i}" style="--sw:${c}" aria-pressed="${paintTool !== "eraser" && paintInk === i}" aria-label="Colour ${i + 1}"></button>`).join("");
  const frames = kit.frames.map((f, i) => `<button data-pframe="${i}" aria-pressed="${pt.frame === i}"><i class="frame-chip frame-${i}"></i>${esc(f)}</button>`).join("");
  return `<div class="easel">
      <div class="paint-frame frame-${pt.frame}"><div class="paint-hold${paintGrid ? " grid" : ""}" style="--pw:${kit.w};--ph:${kit.h}"><canvas id="paintBoard" aria-label="Your painting. Click squares to paint."></canvas></div></div>
      <div class="easel-foot"><p class="paint-tip" id="paintTip" aria-live="polite"></p>
        <button class="studio-go" data-psave="1"><span>💾</span>${pt.key ? "Keep my changes" : "Keep my painting"}</button></div>
    </div>
    <div class="paint-side">
      <div class="paint-tools">${tools}</div>
      <div class="paint-row"><span class="paint-label">Size</span>${sizes}
        <button class="paint-flip" data-pmirror="1" aria-pressed="${paintMirror}" title="Paint both sides at once, like a butterfly"><span>🦋</span>Mirror</button></div>
      <div class="paint-row"><span class="paint-label">Canvas</span>${big}</div>
      <div class="paint-swatches">${swatches}</div>
      ${PixelArt.wheelHtml(kit.colours, "pink", paintTool === "eraser" ? -1 : paintInk)}
      <div class="paint-row">
        <button data-pundo="1" id="paintUndo"><span>↶</span>Undo</button><button data-predo="1" id="paintRedo"><span>↷</span>Redo</button>
        <button data-pclear="1" class="${paintClearArmed ? "armed" : ""}"><span>🗑</span>${paintClearArmed ? "Sure? Click again" : "Start over"}</button>
      </div>
      <div class="paint-row">
        <button class="paint-flip" data-peasy="1" aria-pressed="${paintEasy}" title="Click once to start painting, slide, and click again to stop"><span>✍️</span>Easy pen</button>
        <button class="paint-flip" data-pgrid="1" aria-pressed="${paintGrid}" title="Show lines between the squares"><span>#️⃣</span>Lines</button>
      </div>
      <label class="paint-name"><span>🏷️ Name</span><input id="paintTitle" maxlength="${S.hang.made_name_max || 20}" value="${esc(pt.title)}" placeholder="Type a name" autocomplete="off"><button type="button" data-pdice="1" title="Pick a name for me" aria-label="Pick a name for me">🎲</button></label>
      <div class="paint-frames" role="group" aria-label="Frame">${frames}</div>
      <p class="paint-count" id="paintCount"></p>
      ${pt.key ? `<button class="studio-soft" data-pnew="1"><span>✨</span>Start a new painting</button>` : ""}
    </div>`;
}
function studioTileHtml(t, sel, small) {
  return `<button class="art-tile" data-${sel}="${esc(t.key)}"><canvas data-pic="${esc(t.key)}" data-cell="3"></canvas>
    <b>${quote(t.title)}</b><small>${small}</small></button>`;
}
function myStatus(t) {
  if (t.copy) return `🛒 by ${esc(t.by)}`;
  if (t.show) return `🏛️ In the Museum · 🪙 ${t.price}${t.sold ? ` · sold ${t.sold}` : ""}`;
  return t.sold ? `🎨 Yours · sold ${t.sold}` : "🎨 Yours";
}
const onMyWall = key => !!(roomInfo && roomInfo.home && roomInfo.home.mine && roomInfo.home.items.some(i => i.key === key));
function studioMineHtml() {
  const list = myPaintings(), kit = paintKit(), own = list.filter(t => !t.copy), bought = list.filter(t => t.copy);
  if (mySel && !paintingOf(mySel)) mySel = null;
  if (!list.length) return `<div class="studio-empty"><p class="big-emoji">🖼️</p><p>You haven't kept a painting yet.</p>
    <button class="studio-go" data-studio-tab="paint"><span>🎨</span>Paint one now</button></div>`;
  let html = "";
  const t = mySel && paintingOf(mySel);
  if (t) {
    const shown = own.filter(x => x.show).length;
    let acts = "";
    if (!t.copy) {
      acts += `<button data-pedit="${esc(t.key)}"><span>✏️</span>Paint more on it</button>`;
      acts += `<form class="paint-name" data-prename="${esc(t.key)}"><span>🏷️</span><input id="paintRename" maxlength="${S.hang.made_name_max || 20}" value="${esc(t.title)}" placeholder="Type a new name" aria-label="A new name" autocomplete="off"><button type="submit">Rename</button></form>`;
      if (!museumIsOpen()) acts += `<p class="art-note">🏛️ The Museum opens at the next 🎉 class party. Then you can sell copies of this painting!</p>`;
      else {
        acts += `<p class="art-note">${t.show ? `🏛️ It's in the Museum! Friends can buy a copy for <b>🪙 ${t.price}</b>. You keep this one. Pick a new price any time:`
          : shown >= kit.each ? `🏛️ You have ${kit.each} paintings in the Museum. Take one out to put this one in.`
          : "🏛️ Put it in the Museum! Pick a price. When a friend buys a copy, the coins come to you."}</p>`;
        if (t.show || shown < kit.each) acts += `<div class="price-row" role="group" aria-label="Price">` + kit.prices.map(p =>
          `<button data-pprice="${p}" aria-pressed="${!!t.show && t.price === p}">🪙 ${p}</button>`).join("") + `</div>`;
        if (t.show && kit.theme) acts += `<button data-ptheme="${esc(t.key)}" aria-pressed="${!!t.theme}"><span>🌟</span>${t.theme ? `It's for “${esc(kit.theme)}”! Click to take it off` : `This one is for this week's theme: “${esc(kit.theme)}”`}</button>`;
        if (t.show) acts += `<button data-punshow="${esc(t.key)}"><span>📦</span>Take it out of the Museum</button>`;
      }
    } else acts += `<p class="art-note">🛒 You bought this copy from ${esc(t.by)} for 🪙 ${t.paid}.</p>`;
    acts += onMyWall(t.key) ? `<p class="art-note">🏠 It's on your wall at home. To move it, press ✋ Move in 🏠 Home.</p>`
      : `<button data-phang="${esc(t.key)}"><span>🏠</span>Hang it in my home</button>`;
    acts += `<button data-pbin="${esc(t.key)}" class="${paintBinArmed === t.key ? "armed" : ""}"><span>🗑</span>${paintBinArmed === t.key ? "Sure? Click again to throw it away" : "Throw it away"}</button>`;
    html += `<div class="art-detail"><canvas data-pic="${esc(t.key)}" data-cell="6"></canvas>
      <div class="art-acts"><h3>${quote(t.title)}</h3><p class="art-by">${t.copy ? `🎨 by ${esc(t.by)}` : "🎨 by you"}${!t.copy && t.sold ? ` · 🛒 ${t.sold} sold` : ""}</p>${acts}
      <button class="studio-soft" data-pmine=""><span>✖</span>Close</button></div></div>`;
  }
  html += `<h4>🎨 Painted by me: ${own.length} of ${kit.max}</h4><div class="art-grid">` +
    (own.length ? own.map(x => studioTileHtml(x, "pmine", myStatus(x))).join("") : `<p class="art-note">None yet. <button class="link" data-studio-tab="paint">🎨 Paint one!</button></p>`) + `</div>`;
  if (bought.length) html += `<h4>🛒 From the Museum: ${bought.length} of ${kit.bought_max}</h4><div class="art-grid">` + bought.map(x => studioTileHtml(x, "pmine", myStatus(x))).join("") + `</div>`;
  return html;
}
function studioMuseumHtml() {
  if (!museumIsOpen()) {
    const m = roomInfo && roomInfo.meter;
    return `<div class="studio-empty"><p class="big-emoji">🏛️</p><p><b>🔒 The Museum opens at the next 🎉 class party!</b></p>
      <p>Fill the party meter together: do missions, play games and find gems.${m ? ` It's at <b>${m.points} of ${m.goal}</b>.` : ""}</p>
      <p>Paint now, so your paintings are ready to go in on the first day!</p>
      <button class="studio-go" data-studio-tab="paint"><span>🎨</span>Paint now</button></div>`;
  }
  if (!musList) return `<p class="art-note">🏛️ Opening the Museum doors...</p>`;
  const painters = new Set(musList.map(w => w.by)).size;
  if (musSel && !musList.some(w => w.key === musSel)) musSel = null;
  let html = "";
  const w = musSel && musList.find(x => x.key === musSel);
  if (w) {
    const short = w.price - S.hang.coins;
    let act;
    if (w.mine) act = `<p class="art-note">🎨 This is yours! ${w.sold ? `Friends bought ${w.sold} cop${w.sold === 1 ? "y" : "ies"}.` : "Nobody has bought a copy yet."}</p>`;
    else if (w.have || musJustBought) act = `<p class="art-note good">✅ You have a copy of this painting!</p>` +
      (musJustBought ? `<button class="studio-go" data-phang="${esc(musJustBought)}"><span>🏠</span>Hang it in my home now</button>` : "");
    else if (short > 0) act = `<button class="studio-go" disabled><span>🛒</span>Buy a copy: 🪙 ${w.price}</button><p class="art-note">You need ${short} more coin${short === 1 ? "" : "s"}. A coding mission pays the most!</p>`;
    else act = `<button class="studio-go" data-pbuy="${esc(w.key)}"><span>🛒</span>Buy a copy for my home: 🪙 ${w.price}</button>
      <p class="art-note">The coins go to ${esc(w.by)}. They keep the painting, and you get a copy.</p>`;
    html += `<div class="art-detail"><canvas data-pic="${esc(w.key)}" data-cell="6"></canvas>
      <div class="art-acts"><h3>${quote(w.title)}</h3><p class="art-by">🎨 by ${esc(w.by)} · 🪙 ${w.price}${w.sold ? ` · 🛒 ${w.sold} sold` : ""}</p>${act}
      <button class="studio-soft" data-pmus=""><span>✖</span>Close</button></div></div>`;
  }
  const sorted = musList.slice();
  if (musSort === "loved") sorted.sort((a, b) => b.sold - a.sold);
  const list = musSort === "mine" ? sorted.filter(x => x.mine) : sorted;
  html += `<div class="mus-head"><p><b>🏛️ ${musList.length} painting${musList.length === 1 ? "" : "s"}</b> by ${painters} painter${painters === 1 ? "" : "s"}</p>` +
    [["new", "✨ Newest"], ["loved", "⭐ Most bought"], ["mine", "🙋 Mine"]].map(([k, word]) => `<button data-psort="${k}" aria-pressed="${musSort === k}">${word}</button>`).join("") +
    (inMuseum() ? "" : `<button data-pgo="1"><span>🏃</span>Go to the Museum</button>`) + `</div>`;
  if (!list.length) html += `<p class="art-note">${musSort === "mine" ? "None of your paintings are in the Museum yet. Pick one in 🖼️ My paintings!" : "The Museum is empty! Be the first: paint something and put it in."}</p>`;
  return html + `<div class="art-grid">` + list.map(x => studioTileHtml(x, "pmus",
    `🎨 ${esc(x.by)} · 🪙 ${x.price}${x.mine ? " · 🙋 Yours" : x.have ? " · ✅ Got it" : ""}`)).join("") + `</div>`;
}
function inMuseum() {
  const m = myMember(), places = roomStage && roomStage.state.places;
  return !!(m && !atHome() && places && places[Math.floor(m.x / PalStage.W)] === "museum");
}
function inArtPark() {
  const m = myMember(), places = roomStage && roomStage.state.places;
  return !!(m && !atHome() && places && places[Math.floor(m.x / PalStage.W)] === "artpark");
}
const artParkTip = () => (inArtPark() ? "🎨 Art Park! Click an easel to paint. Give your painting a name, then hang it at home." : "");
const museumTip = () => (inMuseum() ? "🏛️ The Museum! Click a painting to look closer, and buy a copy for your home. Click the easel to paint." : "");

// ---- Doing things -------------------------------------------------------------------------
async function paintKeep() {
  if (paintBusy) return;
  const need = paintKit().min - paintedCount();
  if (need > 0) { paintSay(`Paint a bit more first! Colour in ${need} more square${need === 1 ? "" : "s"}.`); PalStage.SFX.play("nope"); return; }
  paintBusy = true;
  const out = await tap("paint", Object.assign({action: "save", art: pt.art.join(""), title: pt.title, frame: pt.frame}, pt.key ? {key: pt.key} : {}));
  paintBusy = false;
  if (!out || !out.ok) { paintSay(out && out.error && out.error !== "bad" ? out.error : "That didn't work. Try again!"); return; }
  S.hang.paintings = out.paintings;
  paintDropDraft();
  paintFresh();
  studioTab = "mine"; mySel = out.key; paintBinArmed = null;
  PalStage.SFX.play("tada");
  buildStudio();
  paintSay(museumIsOpen() ? "🎉 Kept! Now hang it at home, or put it in the Museum." : "🎉 Kept! Now hang it on a wall at home.", true);
}
async function paintAct(action, more) {
  if (paintBusy) return null;
  paintBusy = true;
  const out = await tap("paint", Object.assign({action}, more));
  paintBusy = false;
  if (!out || !out.ok) { paintSay(out && out.error && out.error !== "bad" ? out.error : "That didn't work. Try again!"); PalStage.SFX.play("nope"); return null; }
  if (out.paintings) S.hang.paintings = out.paintings;
  if (out.coins !== undefined) paintCoins({coins: out.coins});
  return out;
}
async function hangPainting(key) {
  if (!paintingOf(key)) return;
  closeStudio();
  furnArmed = artArmed = null; moving = false;
  if (myHome()) { paintArmHang(key); return; }
  paintHangPending = key;     // armed once the home has arrived (see paintAfterState)
  await goHome("mine");
}
function paintArmHang(key) {
  const t = paintingOf(key);
  if (!t) return;
  roomPane = "home"; furnArmed = {key}; moving = false;
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
  tipFor(`👉 Click your wall where you want “${t.title}”!`, 9000);
}
/** Called by roomState: a hang that waited for the trip home, and news of paintings sold. */
function paintAfterState(data) {
  if (paintHangPending && myHome()) { const key = paintHangPending; paintHangPending = null; paintArmHang(key); }
  const fresh = data.paint_news && data.paint_news.length && JSON.stringify(data.paint_news);
  if (fresh && !paintNewsBusy && fresh !== paintNewsShown) {     // the same news is never shown twice, even from a poll that crossed "seen"
    paintNewsBusy = true; paintNewsShown = fresh;
    const news = data.paint_news, coins = news.reduce((n, x) => n + x.coins, 0), last = news[news.length - 1];
    banner(news.length === 1 ? `🎉 ${esc(last.who)} bought a copy of your ${quote(last.title)}!<small>+${last.coins} 🪙 for you, painter!</small>`
      : `🎉 Friends bought ${news.length} copies of your paintings!<small>+${coins} 🪙 for you, painter!</small>`, 6000, true);
    PalStage.SFX.play("fanfare");
    const said = news.length === 1 ? `🎉 ${last.who} bought a copy of your “${last.title}”! +${last.coins} 🪙` : `🎉 Friends bought ${news.length} copies of your paintings! +${coins} 🪙`;
    tap("paint", {action: "seen"}).then(out => {
      paintNewsBusy = false;
      if (out && out.paintings) S.hang.paintings = out.paintings;
      if (studioIsOpen() && studioTab !== "paint") buildStudio();
      if (studioIsOpen()) paintSay(said, true);      // the banner is behind the studio
    });
  }
}
function paintMuseumChanged() {
  if (studioIsOpen() && studioTab === "museum") studioLoadMuseum();
}

$("artStudio").addEventListener("click", async e => {
  const pick = name => { const el = e.target.closest(`[data-${name}]`); return el && !el.disabled ? el.dataset[name.replace(/-(\w)/g, (_, c) => c.toUpperCase())] : null; };
  if (e.target === $("artStudio") || pick("studio-close") !== null) { closeStudio(); return; }
  const tab = pick("studio-tab");
  if (tab) {
    studioTab = tab; paintBinArmed = null;
    if (tab === "museum") { musJustBought = null; studioLoadMuseum(); }
    PalStage.SFX.play("click");
    buildStudio();
    return;
  }
  if (pick("ptool")) { paintTool = pick("ptool"); paintFrom = null; paintEasyOn = false; PalStage.SFX.play("click"); buildStudio(); return; }
  if (pick("psize")) { paintSize = +pick("psize"); if (!["brush", "eraser", "line"].includes(paintTool)) paintTool = "brush"; PalStage.SFX.play("click"); buildStudio(); return; }
  if (pick("pink")) { paintInk = +pick("pink"); if (!["brush", "fill", "line", "box"].includes(paintTool)) paintTool = "brush"; PalStage.SFX.play("click"); buildStudio(); return; }
  if (pick("pmirror")) { paintMirror = !paintMirror; PalStage.SFX.play("whoosh"); buildStudio(); return; }
  if (pick("peasy")) { paintEasy = !paintEasy; paintEasyOn = false; store("pixelEasyPen", paintEasy ? "1" : "0"); PalStage.SFX.play("click"); buildStudio(); return; }
  if (pick("pgrid")) { paintGrid = !paintGrid; buildStudio(); return; }
  if (pick("pbig") !== null) {     // a bigger or smaller canvas: what's painted stays put in the top-left corner
    const [nw, nh] = paintSizes()[+pick("pbig")], {w, h} = paintKit();
    if (nw === w) return;
    paintSnap();
    pt.art = Array.from({length: nw * nh}, (_, i) => { const x = i % nw, y = Math.floor(i / nw); return x < w && y < h ? pt.art[y * w + x] : "."; });
    paintFrom = null; PalStage.SFX.play("whoosh"); paintSaveDraft(); buildStudio(); return;
  }
  if (pick("pundo")) { paintUndo(); return; }
  if (pick("predo")) { paintRedo(); return; }
  if (pick("pclear")) {
    if (!paintClearArmed) { paintClearArmed = true; buildStudio(); return; }
    paintSnap(); pt.art.fill("."); paintClearArmed = false; PalStage.SFX.play("whoosh"); paintSaveDraft(); buildStudio();
    return;
  }
  if (pick("pdice")) { const titles = paintKit().titles; pt.title = titles[Math.floor(Math.random() * titles.length)]; PalStage.SFX.play("boing"); paintSaveDraft(); buildStudio(); return; }
  if (pick("pframe")) { pt.frame = +pick("pframe"); PalStage.SFX.play("click"); paintSaveDraft(); buildStudio(); return; }
  if (pick("psave")) { paintKeep(); return; }
  if (pick("pnew")) { paintDropDraft(); paintFresh(); buildStudio(); return; }
  if (pick("pmine") !== null) { mySel = pick("pmine") || null; paintBinArmed = null; PalStage.SFX.play("click"); buildStudio(); $("studioBody").scrollTop = 0; return; }
  if (pick("pmus") !== null) { musSel = pick("pmus") || null; musJustBought = null; PalStage.SFX.play("click"); buildStudio(); $("studioBody").scrollTop = 0; return; }
  if (pick("psort")) { musSort = pick("psort"); buildStudio(); return; }
  if (pick("pedit")) { const t = paintingOf(pick("pedit")); if (t) { paintFresh(t); studioTab = "paint"; buildStudio(); } return; }
  if (pick("pprice")) {
    const out = await paintAct("show", {key: mySel, price: +pick("pprice")});
    if (out) { PalStage.SFX.play("ding"); buildStudio(); paintSay("🏛️ It's in the Museum! You get coins when a friend buys a copy.", true); }
    return;
  }
  if (pick("ptheme")) { if (await paintAct("theme", {key: pick("ptheme")})) { PalStage.SFX.play("ding"); buildStudio(); } return; }
  if (pick("punshow")) { if (await paintAct("unshow", {key: pick("punshow")})) buildStudio(); return; }
  if (pick("pbin")) {
    const key = pick("pbin");
    if (paintBinArmed !== key) { paintBinArmed = key; buildStudio(); return; }
    paintBinArmed = null;
    if (await paintAct("bin", {key})) { mySel = null; PalStage.SFX.play("whoosh"); buildStudio(); }
    return;
  }
  if (pick("phang")) { hangPainting(pick("phang")); return; }
  if (pick("pbuy")) {
    const out = await paintAct("buy", {key: pick("pbuy")});
    if (!out) { studioLoadMuseum(); return; }
    musJustBought = out.key;
    PalStage.SFX.play("gift");
    const w = (musList || []).find(x => x.key === musSel);
    if (w) { w.have = true; w.sold += 1; }
    buildStudio();
    paintSay("🎉 It's yours! Hang it on your wall at home.", true);
    return;
  }
  if (pick("pgo")) {
    const out = await tap("go", {name: "museum"});
    if (out && out.error) paintSay(out.error);
    else closeStudio();
  }
});
$("artStudio").addEventListener("input", e => {
  if (e.target.id === "paintTitle") { pt.title = e.target.value; paintSaveDraft(); }
});
$("artStudio").addEventListener("submit", async e => {      // 🏷️ a new name for one of my paintings
  const form = e.target.closest("[data-prename]");
  if (!form) return;
  e.preventDefault();
  const title = form.querySelector("input").value.trim();
  if (!title) { paintSay("Type a name first!"); return; }
  if (await paintAct("rename", {key: form.dataset.prename, title})) { PalStage.SFX.play("ding"); buildStudio(); paintSay("🏷️ Renamed!", true); }
});
addEventListener("keydown", e => {
  if (!studioIsOpen()) return;
  if (e.key === "Escape") { e.preventDefault(); closeStudio(); return; }
  if (e.key.startsWith("Arrow") && !e.target.matches("select")) e.stopPropagation();     // the pal stays put while the studio is open
  if (studioTab !== "paint" || e.target.matches("input, select, textarea")) return;
  const k = e.key.toLowerCase();
  if ((e.ctrlKey || e.metaKey) && k === "z") { e.preventDefault(); if (e.shiftKey) paintRedo(); else paintUndo(); return; }
  if ((e.ctrlKey || e.metaKey) && k === "y") { e.preventDefault(); paintRedo(); return; }
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (PAINT_KEYS[k]) { paintTool = PAINT_KEYS[k]; paintFrom = null; paintEasyOn = false; buildStudio(); }
  else if (["1", "2", "3"].includes(k)) { paintSize = +k; buildStudio(); }
  else if (k === "m") { paintMirror = !paintMirror; buildStudio(); }
}, true);
// Buttons elsewhere that open the studio: data-studio="paint", "mine" or "museum".
document.addEventListener("click", e => {
  const b = e.target.closest("[data-studio]");
  if (b && !b.disabled && !b.closest("#artStudio")) openStudio(b.dataset.studio);
});

// ---- 🏠 Paintings in the Home pane, to hang like furniture --------------------------------
function paintingHomeTiles(home) {
  const list = myPaintings();
  if (!list.length) return "";
  return `<h4>🎨 Paintings for your walls</h4>` + list.map(t => {
    const out = home.items.some(i => i.key === t.key);
    return `<button data-furn="${esc(t.key)}" aria-pressed="${!!furnArmed && !furnArmed.piece && furnArmed.key === t.key}"><canvas data-homepaint="${esc(t.key)}"></canvas>${esc(t.title)}<small>${out ? "On the wall" : "Not up yet"}</small></button>`;
  }).join("");
}
function paintHomePictures(box) {
  box.querySelectorAll("[data-homepaint]").forEach(cv => { const t = paintingOf(cv.dataset.homepaint); if (t) paintingInto(cv, t, 1); });
}
