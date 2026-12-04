"use strict";
// 💡 Understanding, not just typing. Three small things in the guide about what code means:
//   👀 Try it first   before a new idea: tap one part of some code, and watch what changes
//   🤔 Which line?    before one line of a kind they know: pick it by what it does
//   labels            under the keys, what each piece of the line is for
// Nothing here can be failed, nothing is timed, and each one has a way past it.
// It uses pixel_page.js's view, stage and guide.

// ---- 👀 Try it first ------------------------------------------------------------------------
let tryDone = false, tryTapped = new Set(), tryOn = -1, tryWatched = false, tryTicket = 0, tryOops = "";
function graspReset() {
  tryDone = false; tryTapped = new Set(); tryOn = -1; tryWatched = false; tryTicket++; tryOops = "";
  pickDone = false; pickWrong = -1; pickEarly = false;
}
function tryShowing() {
  return !!view && !!view.try_first && !tryDone && !view.best[0] && coachMode() === "type" && !$("code").value;
}
function paintTry(box) {
  const t = view.try_first, slot = tryOn < 0 ? "?" : t.choices[tryOn].slot;
  // The whole code from the start, with the one part that changes in yellow.
  const code = [...`${t.before}${"\u0001"}${slot}${"\u0002"}${t.after}`.trimEnd().split("\n")];
  let inSlot = false;
  const paintLine = line => {
    let out = "";
    for (const part of line.split(/([\u0001\u0002])/)) {
      if (part === "\u0001") inSlot = true;
      else if (part === "\u0002") inSlot = false;
      else if (part) out += inSlot ? `<mark>${esc(part)}</mark>` : paintCode(part).replace(/\n$/, "");
    }
    return out || " ";
  };
  box.innerHTML = stepList(["👀 Try it", "Type it", "▶ Show time!"], 0) +
    `<p class="coach-say">${tryWatched ? `💡 ${fmt(t.found)}` : tryTapped.size ? "👆 Now tap another one." : "👆 First, tap a choice. 👀 Watch what your pal does."} <button class="hear" data-coach="hear" title="Read this to me" aria-label="Read this to me">🔈</button></p>
     <div class="try-row">${t.choices.map((c, i) => `<button class="btn${i === tryOn ? " on" : ""}" data-coach="try" data-n="${i}" aria-pressed="${i === tryOn}">${tryTapped.has(i) ? "✓ " : ""}${esc(c.label)}</button>`).join("")}</div>` +
    `<div class="try-code">${code.map((l, i) => `<div data-try-line="${i + 1}">${paintLine(l)}</div>`).join("")}</div>` +
    (tryOops ? `<p class="coach-oops soft" role="status">${fmt(tryOops)}</p>` : "") +
    `<div class="coach-row"><button class="btn${tryWatched ? " main" : ""}" data-coach="tryDone">${tryWatched ? "⌨️ Type it" : "Skip"}</button></div>`;
}
async function tryTap(n) {
  if (!tryShowing()) return;
  const card = view.try_first, level = mode, ticket = ++tryTicket;
  dropRun();
  tryOn = n;
  tryOops = "";
  paintCoach();
  StageSFX.wake();
  const out = await post("/pixel/try", {id: me, level, n}).catch(() => null);
  if (ticket !== tryTicket || view.try_first !== card || !tryShowing()) return;
  if (!out || out.error || !out.steps) {           // never stuck: they can always go on to typing
    tryOops = "That didn't work. Press Skip.";
    paintCoach();
    return;
  }
  resetStage();
  const all = await stage.play(out.steps, {onStep(s) {
    if (ticket !== tryTicket) return;
    document.querySelectorAll("[data-try-line]").forEach(el => el.classList.toggle("now", Number(el.dataset.tryLine) === s.line));
    const text = captionFor(s);
    if (text) $("caption").innerHTML = text;
  }});
  if (!all || ticket !== tryTicket) return;
  tryTapped.add(n);                                 // watched to the end, so the difference has been seen
  if (tryTapped.size >= 2) tryWatched = true;
  paintCoach();
}
function tryEnd() {
  tryDone = true;
  tryTicket++;
  dropRun();
  resetStage();
  $("caption").textContent = "Press Show time! to see your code run.";
  updateEditor();
  coachFocus();
}

// ---- 🤔 Which line? -------------------------------------------------------------------------
let pickDone = false, pickWrong = -1, pickEarly = false;
function pickShowing() {
  const p = view && view.pick;
  if (!p || pickDone || view.best[0] || coachMode() !== "type" || tryShowing()) return false;
  const lines = $("code").value.split("\n"), before = coachTarget().split("\n").slice(0, p.line).join("\n");
  return lines.length - 1 === p.line && !lines[p.line].trim() && lines.slice(0, p.line).join("\n") === before;
}
function paintPick(box, names) {
  const p = view.pick, right = pickWrong >= 0;
  box.innerHTML = stepList(names, p.line) +
    `<p class="coach-say">🤔 Which one? <b class="want">${fmt(p.want)}</b> <button class="hear" data-coach="hear" title="Read this to me" aria-label="Read this to me">🔈</button></p>
     <div class="pick-row">${p.choices.map((c, i) => `<button class="pick-code" data-coach="pick" data-n="${i}"${i === pickWrong ? " disabled" : ""}>${c.split("\n").map(l => paintCode(l).trimEnd()).join("\n")}</button>`).join("")}</div>` +
    (right ? `<p class="coach-oops soft" role="status">That is: <b>${fmt(p.does)}</b>. Tap the other one!</p>`
      : pickEarly ? `<p class="coach-oops soft" role="status">👆 Tap one first. Or press Skip.</p>` : "") +
    `<div class="coach-row"><button class="btn" data-coach="pickSkip">Skip</button></div>`;
}
function pickTap(n) {
  if (!pickShowing()) return;
  const p = view.pick;
  if (pickWrong < 0) post("/pixel/picked", {id: me, level: mode, n}).catch(() => null);      // only the first one tells the teacher anything
  if (n !== p.right) { pickWrong = n; pickEarly = false; paintCoach(); return; }
  pickEnd("✅ Yes! Now type it.");
}
function pickEnd(said) {
  pickDone = true;
  easeSaid = said;
  updateEditor();
  coachFocus();
}
/** A key or Show time! while one of these cards is up. True if it was dealt with. */
function graspHolds(e) {
  if (e && (e.ctrlKey || e.metaKey || e.altKey || e.key === "Tab" || e.key === "Shift")) return false;
  if (tryShowing()) {                                // a key is often just habit, so it doesn't close the card: it points at it
    if (e) e.preventDefault();
    if (!e || e.key.length === 1 || e.key === "Enter") { tryOops = tryWatched ? "👇 Press the pink button." : "👆 Tap one first. Or press Skip."; paintCoach(); }
    return true;
  }
  if (!pickShowing()) return false;
  if (e && e.key === "Backspace") return false;
  if (e) e.preventDefault();
  if (!e || e.key.length === 1 || e.key === "Enter") { pickEarly = true; paintCoach(); }
  return true;
}

// ---- What each piece is for, under its keys ----------------------------------------------------
const PIECE_WORDS = {say: "talk", right: "walk right", left: "walk left", feel: "face", wait: "wait", wear: "put on", pet: "bring a pet",
  pet_trick: "pet does a trick", look: "eyes look", note: "sing", for: "repeat", if: "only if", elif: "or only if", else: "if not", while: "keep going while",
  def: "new command", return: "hand back", range: "count", len: "how many", choice: "surprise pick", randint: "surprise number",
  clicks: "clicks so far", x: "pal's spot", append: "add to the list", upper: "BIG letters", and: "both", or: "either one"};
const NUMBER_WORDS = {right: "step", left: "step", range: "time"};        // said with the number: 5 times
const TEXT_WORDS = {say: "the words", feel: "which face", wear: "which one", pet: "which pet", pet_trick: "which trick", look: "which way", note: "which note"};
/** A guide line in pieces: [text, what it's for or ""]. Every letter of the line is in one piece. */
function linePieces(line) {
  const out = [], calls = [];
  let last = "";
  for (const t of line.match(/\s+|f?"(?:[^"\\]|\\.)*"|f?'(?:[^'\\]|\\.)*'|\d+|[A-Za-z_]\w*|[=!<>+\-*]=|\S/g) || []) {
    const call = calls[calls.length - 1] || "", two = /^\s*for .*range\(\d+\):/.test(line);
    let words = "";
    if (t === "(") calls.push(last);
    else if (t === ")") calls.pop();
    else if (/^f?["']/.test(t)) words = TEXT_WORDS[call] || "";
    else if (/^\d/.test(t)) words = NUMBER_WORDS[call] && (call !== "range" || two) ? `${t} ${NUMBER_WORDS[call]}${t === "1" ? "" : "s"}` : "";
    else if (t === "=") words = "keeps";
    else if (t === "==") words = "same?";
    else if (t === "!=") words = "not the same?";
    else if (t === "+=") words = "add";
    else words = t in PIECE_WORDS && (t !== "range" || !two) && Object.hasOwn(PIECE_WORDS, t) ? PIECE_WORDS[t] : "";
    if (t.trim()) last = t;
    out.push([t, words]);
  }
  // A label is wider than a lone 5, so its brackets go in the same piece: ( 5 ) has room for "5 times".
  for (let i = out.length - 2; i > 0; i--) {
    if (/^["'\d]/.test(out[i][0]) && out[i][1] && out[i - 1][0] === "(" && out[i + 1][0] === ")") out.splice(i - 1, 3, [`(${out[i][0]})`, out[i][1]]);
  }
  return out;
}
/** The keys of a line, in pieces. A label shows once its piece is reached, and its room is kept till then, so nothing jumps. */
function pieceKeys(line, typed, tile) {
  let at = 0;
  const labels = !!view.grasp;
  return linePieces(line).map(([text, words]) => {
    const from = at, keys = [...text].map(ch => tile(ch, at++)).join("");
    if (!labels) return keys;
    const on = typed >= from && typed < at, seen = typed >= from;
    return words ? `<span class="piece${on ? " on" : ""}"><span>${keys}</span><small>${seen ? esc(words) : "&nbsp;"}</small></span>` : keys;
  }).join("");
}

// ---- 🐢 Show me slowly: after a guess that wasn't it, the same show again, counted out loud ----------
let lastShow = null;
function keepShow(out) { lastShow = {steps: out.steps, out, level: mode, code: $("code").value}; }
function slowButton() { return ` <button class="btn" data-why-slow="1">🐢 Show me slowly</button>`; }
async function showSlowly() {
  if (running || !lastShow || lastShow.level !== mode || $("code").value !== lastShow.code) return;
  const won = !$("win").hidden;            // the win card comes back after, with its gift still on it
  $("win").hidden = true;
  const show = lastShow, seen = {};
  stopPokes();
  running = true;
  const ticket = ++runTicket;
  paintCoach();
  $("runButton").disabled = true;
  $("palSelect").disabled = true;
  $("doRow").classList.add("playing");
  resetStage();
  stage.slow(true);
  await stage.play(show.steps, {onStep(s) {
    setRunLine(s.line);
    const text = captionFor(s);
    if (!text) return;
    seen[s.do] = (seen[s.do] || 0) + 1;
    $("caption").innerHTML = text + (seen[s.do] > 1 || show.steps.filter(o => o.do === s.do).length > 1 ? ` <b class="count">${seen[s.do]}</b>` : "");
  }});
  stage.slow($("slow").getAttribute("aria-pressed") === "true");
  if (ticket !== runTicket) return;
  finishRun();
  setRunLine(0);
  listenForPokes(show.out);
  if (won) $("win").hidden = false;
}
