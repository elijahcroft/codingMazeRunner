// 🕹️ The Arcade: whole games in real Python, made in 🛠️ My games and played by the class.
//
// Every game runs in one <iframe sandbox="allow-scripts"> (pixel_arcade_frame.html), so a
// game's code can't reach this page, the student's id or anyone's cookies. This page only
// sends it {type: "run", code, pics} and reads back plain messages: what printed, a mistake
// and its line, a finished game's score. Nothing a game sends is ever put in as HTML.
"use strict";

const Arcade = (() => {
  let data = null;                // GET /pixel/arcade
  let mode = "home";              // home: pick something. edit: one of My games. play: a class game
  let gid = null;                 // the game open in edit
  let playing = null;             // the class game open in play (GET /pixel/arcade/game)
  let frameReady = false, queued = null, running = false, played = false, lastError = null;
  let saveTimer = 0, dirty = false, saving = null, refreshTimer = 0, openRetry = 0, sureDelete = 0, sureRevert = 0;
  let planPick = {}, hintFor = {}, planBusy = false, ideaBusy = false;   // 💭 the plan step open in each game; the last 🆘 hint
  let missionPick = {}, missionsWas = {};   // 🎯 which mission is open in each game; how many were done last time (to cheer)
  const missionsAway = new Set(JSON.parse(localStorage.getItem("arcMissionsAway") || "[]"));
  let stepWas = null, sureStep = 0, cheer = null;   // 📘 the step showing last time (to cheer when it moves on); two taps for Do it for me; cheer: {k, until}

  const el = id => document.getElementById(id);
  const frame = () => el("arcFrame");
  const mine = () => (data && data.mine || []).find(g => g.gid === gid);

  // ---- The game box ---------------------------------------------------------------
  function toFrame(msg) {
    if (!frameReady) {
      queued = msg.type === "warm" ? queued || msg : msg;
      if (frame()) frame().contentWindow.postMessage({type: "ping"}, "*");     // it may have said hello before we listened
      return;
    }
    frame().contentWindow.postMessage(msg, "*");
  }
  addEventListener("message", e => {
    if (!frame() || e.source !== frame().contentWindow) return;      // only the game box talks to us
    const m = e.data;
    if (!m || typeof m.type !== "string") return;
    if (m.type === "hello") {
      if (frameReady) return;
      frameReady = true;
      const q = queued; queued = null;
      toFrame({type: "warm"});
      if (q && q.type !== "warm") toFrame(q);
      return;
    }
    if (m.type === "status") { say(String(m.text || ""), "info"); return; }
    if (m.type === "started") {
      running = true;
      lastError = null;
      paintGutter(); paintStep();
      say(mode === "edit" ? "▶ Running. Click the game to play it. Esc stops it." : "", "info");
      if (mode === "play" && playing && !played) {
        played = true;
        post("/pixel/arcade", {id: me, action: "play", gid: playing.gid}).then(r => {
          if (r && r.ok && playing) { playing.plays += 1; paintTop(); refreshLists(); }
        }).catch(() => {});
      }
      paintTop();
      return;
    }
    if (m.type === "print") { printLines(Array.isArray(m.lines) ? m.lines : []); return; }
    if (m.type === "error") {
      running = false;
      lastError = {text: String(m.text || "Something went wrong."), line: Number.isInteger(m.line) ? m.line : null, tip: String(m.tip || "")};
      if (mode === "edit") showError(); else { say(`🐞 This game hit a mistake: ${lastError.text}. Its maker will see it.`, "bad"); report(); }
      paintGutter(); paintTop(); paintStep();
      return;
    }
    if (m.type === "stuck") {
      running = false;
      const lines = Array.isArray(m.lines) ? m.lines.filter(Number.isInteger) : [];
      const line = Number.isInteger(m.line) ? m.line : null;
      lastError = {text: `The game froze in ${String(m.where || "your code")}. ` + (line ? `Maybe the while loop on line ${line} never ends?`
        : lines.length ? `Maybe one of the while loops (lines ${lines.join(", ")}) never ends?` : "Maybe a loop that never ends, or one that's far too big?"), line};
      paintGutter();
      if (mode === "edit") showError(); else { say("🧊 " + lastError.text + " Its maker will see it.", "bad"); report(); }
      paintTop();
      return;
    }
    if (m.type === "stopped") { running = false; paintTop(); return; }
    if (m.type === "save" && typeof m.data === "string" && m.data.length <= 4000) {
      if (mode === "play" && playing) { playing.saved = m.data; keep(playing.gid, m.data); }
      else if (mode === "edit" && gid) { data.saves = data.saves || {}; data.saves[gid] = m.data; keep(gid, m.data); }
      return;
    }
    if (m.type === "snap") { const w = snapWaiting; snapWaiting = null; if (w) w(typeof m.data === "string" ? m.data : null); return; }
    if (m.type === "over") {
      running = false;
      paintTop();
      if (mode === "play" && playing && Number.isInteger(m.score)) sendScore(m.score);
      else if (mode === "edit" && Number.isInteger(m.score)) say(`🏁 Game over: score ${m.score}. (Scores count when someone plays it from the Class Arcade.)`, "info");
    }
  });

  // The game box's picture of the game right now, for its card. null if it hasn't drawn anything.
  let snapWaiting = null;
  function snapNow() {
    return new Promise(done => {
      if (!frameReady) { done(null); return; }
      snapWaiting = done;
      toFrame({type: "snap"});
      setTimeout(() => { if (snapWaiting === done) { snapWaiting = null; done(null); } }, 1000);
    });
  }

  // 🐛 A class game crashed while someone played it: tell its maker, once a run.
  let reported = false;
  function report() {
    if (reported || !playing || !lastError) return;
    reported = true;
    post("/pixel/arcade", {id: me, action: "crash", gid: playing.gid, text: lastError.text, line: lastError.line, tip: lastError.tip || ""}).catch(() => {});
  }

  function run(code, pics, saved) {
    reported = false;
    lastError = null;
    clearConsole();
    paintGutter();
    toFrame({type: "run", code, pics, saved: typeof saved === "string" ? saved : null, muted: StageSFX.muted});
  }
  // 💾 What the game save()d, kept for this player: sent a moment after the last save, not every frame.
  // One waiting save per game, and a failed one is tried again: the Wi-Fi, or the server, may come back.
  const keepWhat = new Map(), keepTimers = new Map();
  function keep(gidNow, text) {
    keepWhat.set(gidNow, text);
    clearTimeout(keepTimers.get(gidNow));
    keepTimers.set(gidNow, setTimeout(() => sendKeep(gidNow), 600));
  }
  async function sendKeep(gidNow) {
    keepTimers.delete(gidNow);
    if (!keepWhat.has(gidNow)) return;
    const text = keepWhat.get(gidNow);
    keepWhat.delete(gidNow);
    const r = await post("/pixel/arcade", {id: me, action: "keep", gid: gidNow, data: text}).catch(() => null);
    if (r && r.ok) return;
    if (r && /isn't in the Arcade/.test(r.error || "")) return;    // taken down: nothing to save it to
    if (!keepWhat.has(gidNow)) keepWhat.set(gidNow, text);         // a newer save of this game wins over this one
    clearTimeout(keepTimers.get(gidNow));
    keepTimers.set(gidNow, setTimeout(() => sendKeep(gidNow), 5000));
  }
  function stop() { toFrame({type: "stop"}); running = false; paintTop(); }

  // ---- Loading and lists ----------------------------------------------------------
  async function load(since) {
    const r = await get("/pixel/arcade?id=" + encodeURIComponent(me) + (since ? "&since=" + since : "")).catch(() => null);
    if (!r || r.you === null) return false;
    if (r.same) return "same";              // nothing new for the class since the last look
    data = r;
    return true;
  }

  async function open() {
    el("arcadeView").hidden = false;
    clearTimeout(openRetry);
    if (!await load()) {         // the server may be restarting: keep trying, so the Arcade isn't left blank
      openRetry = setTimeout(() => { if (!el("arcadeView").hidden) open(); }, 5000);
      return;
    }
    if (el("arcadeView").hidden) return;      // they left while it was loading
    if (mode === "edit" && !mine()) mode = "home";
    paint();
    toFrame({type: "warm"});
    clearInterval(refreshTimer);
    refreshTimer = setInterval(async () => {          // new games and scores from the class, now and then
      if (el("arcadeView").hidden || mode === "edit" && dirty) return;
      const was = data;
      const got = await load(was && was.n);
      if (got !== true) return;
      const different = !was || was.open !== data.open || was.play !== data.play
        || mode === "edit" && !data.mine.some(g => g.gid === gid);
      if (different) paint(); else paintLists();     // a teacher's switch (or a gone game) changes the whole view
    }, 20000);
  }

  async function close() {
    if (el("arcadeView").hidden) return;
    clearTimeout(openRetry);
    stop();
    toFrame({type: "sleep"});       // Python's memory goes back to the rest of Pixel Pals (a Chromebook needs it)
    clearInterval(refreshTimer);
    await saveNow();
    el("arcadeView").hidden = true;
  }

  async function refreshLists() {        // the cards on the left, after a play or a score changed them
    const keep = data && data.mine;
    if (await load()) { if (mode === "edit" && keep) data.mine = keep; paintLists(); }
  }

  function paint() {
    if (mode === "edit" && (!data.open || !data.mine.some(g => g.gid === gid))) {
      stop();                               // the teacher locked it, or another tab deleted the game
      const locked = !data.open;
      mode = "home"; gid = null; playing = null;
      el("arcTop").innerHTML = "";
      el("arcCode").dataset.gid = "";
      flashToast(locked ? "🔒 The Arcade is locked again." : "That game isn't there any more.");
    } else if (!data.play) {
      stop();
      mode = "home"; gid = null; playing = null;
      el("arcTop").innerHTML = "";
    }
    el("arcMain").dataset.mode = mode;
    el("arcLocked").hidden = data.play;
    el("arcSide").hidden = !data.play;
    el("arcMain").hidden = !data.play;
    if (!data.play) {
      el("arcLockedNote").textContent = data.needs ? `Finish ${data.needs} more mission${data.needs === 1 ? "" : "s"} and it opens.` : "";
      return;
    }
    paintLists();
    paintTop();
    if (mode === "home") paintHome();
    if (mode === "edit") paintEditor();
    if (mode === "play") paintScores();
    paintStep();
  }

  function card(g, kind) {
    const on = kind === "mine" ? mode === "edit" && g.gid === gid : mode === "play" && playing && playing.gid === g.gid;
    const top = g.top && g.top[0] ? `🏆 ${esc(g.top[0].name)} ${g.top[0].score}` : "No scores yet";
    return kind === "mine"
      ? `<button class="arc-card${on ? " on" : ""}" data-edit="${esc(g.gid)}"><b>${esc(g.title || "Untitled game")}</b>
           <small>${g.posted ? (g.changed ? "📤 Changed: post again" : `✅ In the Arcade · ▶ ${g.plays}`) : "Not posted yet"}${g.bugs && g.bugs.length ? ` · 🐛 ${g.bugs.length}` : ""}</small></button>`
      : `<button class="arc-card${on ? " on" : ""}${g.snap ? " pic" : ""}" data-play="${esc(g.gid)}">${g.snap ? `<img src="${esc(g.snap)}" alt="">` : ""}<b>${esc(g.title)}</b>
           <small>${g.mine ? "⭐ Yours" : "by " + esc(g.by)} · ▶ ${g.plays}${g.likes ? ` · ❤️ ${g.likes}` : ""}</small><small>${top}</small></button>`;
  }

  function paintLists() {
    el("arcClass").innerHTML = data.class.length ? data.class.map(g => card(g, "class")).join("")
      : `<p class="arc-empty">No games yet. Yours could be the first!</p>`;
    el("arcMine").innerHTML = !data.open ? `<p class="arc-empty">🔒 Make your own games when every mission is done${data.needs ? ` (${data.needs} more)` : ""}.</p>`
      : data.mine.map(g => card(g, "mine")).join("") || `<p class="arc-empty">Start one with ➕ New game.</p>`;
    el("arcNew").hidden = !data.open;
    if (!data.open) return;
    el("arcNew").disabled = data.mine.length >= data.max_games;
    el("arcNew").title = el("arcNew").disabled ? `You have ${data.max_games} games. Delete one to start another.` : "";
  }

  // 💭 Type your own idea, get a plan of small steps. Off unless the teacher turned it on.
  const IDEA_EGS = ["A cat that catches falling fish", "Dodge the lava and jump to the top", "A car race that avoids cones"];
  function ideaSection() {
    const st = data.ideas || {};
    if (!st.on) return "";
    if (!st.unlocked) return `<h3>💭 Or plan your own game</h3><p class="arc-small">🔒 Post a game first (📘 is a good one). Then tell us your own idea and get a plan.</p>`;
    return `<h3>💭 Or plan your own game</h3>
      <div class="arc-idea">
        <label for="arcIdea"><b>What game do you want to make?</b> Say what you move, and how you win or lose.</label>
        <textarea id="arcIdea" rows="2" maxlength="200" placeholder="A frog that hops over cars. Get hit 3 times and it's over."></textarea>
        <div class="arc-idea-egs">Like: ${IDEA_EGS.map(t => `<button class="btn" data-idea-eg="${esc(t)}">${esc(t)}</button>`).join("")}</div>
        <div class="arc-idea-go"><button class="btn main" id="arcIdeaGo"${ideaBusy || !st.left ? " disabled" : ""}>${ideaBusy ? "✨ Making your plan… (about 10 seconds)" : "✨ Plan it with me"}</button>
          <span class="arc-small">${st.left} left today. You write the code: the plan shows the steps.</span></div>
        <p id="arcIdeaSay" role="status"></p>
      </div>`;
  }

  async function planIdea() {
    const text = el("arcIdea").value.trim();
    if (text.length < 4) { el("arcIdeaSay").textContent = "Tell me a bit more about your game idea."; return; }
    ideaBusy = true; paintHome();
    const r = await post("/pixel/arcade/ai", {id: me, action: "idea", text}).catch(() => null);
    ideaBusy = false; paintHome();
    if (el("arcIdea")) el("arcIdea").value = text;
    const say = m => { if (el("arcIdeaSay")) el("arcIdeaSay").textContent = m; };
    if (!r) return say("That didn't reach the server. Try again?");
    if (r.error) return say(r.error);
    if (r.kinder) return say("💭 " + r.kinder);
    data.mine = r.mine;
    if (r.ideas) data.ideas = r.ideas;
    await edit(r.gid);
  }

  function paintHome() {
    const typed = el("arcIdea") && el("arcIdea").value, focused = document.activeElement === el("arcIdea");
    paintHomeNow();
    if (typed && el("arcIdea")) { el("arcIdea").value = typed; if (focused) el("arcIdea").focus(); }
  }

  function paintHomeNow() {
    if (!data.open) {
      el("arcHome").innerHTML = `
        <h2>🕹️ The Class Arcade</h2>
        <p>Your classmates made these games in <b>real Python</b>. Pick one on the left to play it,
          try to get on its 🏆 table, and press 👀 Code to see how it works.</p>
        <p>When every mission is done${data.needs ? ` (${data.needs} more to go)` : ""}, you can make your own games here too.</p>`;
      return;
    }
    const group = (level, title) => {
      const list = data.starters.filter(s => s.level === level);
      return list.length ? `<h3>${title}</h3><div class="arc-starters ${level}">${list.map(s => `
        <button class="arc-starter" data-starter="${esc(s.key)}"><b>${esc(s.name)}</b><span>${esc(s.about)}</span></button>`).join("")}
      </div>` : "";
    };
    el("arcHome").innerHTML = `
      <h2>🕹️ Make a game in real Python. Post it for the class.</h2>
      ${group("start", "New here? Start with this")}
      ${ideaSection()}
      ${group("easy", "Easier games to change")}
      ${group("hard", "Harder games to change")}
      <p class="arc-small">You get ${data.maker_pay} 🪙 when someone new plays your posted game.</p>`;
  }

  // ---- The top bar of the main side ------------------------------------------------
  function paintTop() {
    const top = el("arcTop");
    if (mode === "edit") {
      const g = mine();
      if (!g) return;
      if (!top.querySelector("#arcTitle")) {
        top.innerHTML = `
          <input id="arcTitle" maxlength="${data.title_max}" placeholder="Name your game" aria-label="Game name" autocomplete="off">
          <button class="btn main" id="arcRun" title="Ctrl+Enter">▶ Run</button>
          <button class="btn" id="arcStop">⏹ Stop</button>
          <button class="btn" id="arcFull" title="Play it full screen. Esc comes back">⛶ Full screen</button>
          <button class="btn" id="arcPost"></button>
          <button class="btn" id="arcRevert" title="Throw away the changes since you last posted it">↩ Back to posted</button>
          <button class="btn" id="arcHelp">📖 Game kit</button>
          <span class="gap"></span>
          <span id="arcSaved" role="status"></span>
          <button class="btn" id="arcDelete">🗑️</button>`;
        el("arcTitle").value = g.title;
      }
      el("arcStop").disabled = !running;
      el("arcPost").textContent = !g.posted ? "📤 Post to the Arcade" : g.changed || dirty ? "📤 Update in the Arcade" : "✅ In the Arcade";
      el("arcPost").classList.toggle("main", !g.posted || g.changed || dirty);
      el("arcDelete").textContent = sureDelete > Date.now() ? "🗑️ Really delete?" : "🗑️";
      el("arcRevert").hidden = !(g.posted && (g.changed || dirty));
      el("arcRevert").textContent = sureRevert > Date.now() ? "↩ Really throw away changes?" : "↩ Back to posted";
      el("arcDelete").title = "Delete this game";
      return;
    }
    if (mode === "play" && playing) {
      top.innerHTML = `
        <button class="btn" data-arc-home>← Arcade</button>
        <h2 class="arc-title">${esc(playing.title)} <small>${playing.mine ? "⭐ yours" : "by " + esc(playing.by)} · ▶ ${playing.plays} play${playing.plays === 1 ? "" : "s"}</small></h2>
        <button class="btn main" id="arcAgain">▶ Play${running ? " again" : ""}</button>
        <button class="btn" id="arcStop" ${running ? "" : "disabled"}>⏹ Stop</button>
        <button class="btn" id="arcFull" title="Play it full screen. Esc comes back">⛶ Full screen</button>
        ${playing.mine ? "" : `<button class="btn" id="arcLike" aria-pressed="${!!playing.liked}" title="Like this game">${playing.liked ? "❤️" : "🤍"} ${playing.likes}</button>`}
        <button class="btn" id="arcSeeCode" aria-pressed="${el("arcOut").dataset.show === "code"}">👀 Code</button>
        ${data.open ? `<button class="btn" id="arcRemix" title="Make a copy in My games to read and change">🔁 Remix</button>` : ""}`;
      return;
    }
    top.innerHTML = "";
  }

  // ---- 🛠️ The editor ----------------------------------------------------------------
  const KW = new Set("False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield".split(" "));
  const KIT = new Set("clear background rect circle polygon line text sprite pictures frames picture sound tone save load pressed overlap distance game_over time_now frame_count keys mouse Actor WIDTH HEIGHT update draw on_key on_click".split(" "));
  const BUILTIN = new Set("print len range int float str list dict set tuple abs min max round sum sorted enumerate zip any all isinstance super self random math".split(" "));
  const TOKEN = /("""[\s\S]*?(?:"""|$)|'''[\s\S]*?(?:'''|$)|[rRbBfFuU]{0,2}"(?:[^"\\\n]|\\.)*"?|[rRbBfFuU]{0,2}'(?:[^'\\\n]|\\.)*'?|#[^\n]*|\b\d[\d_]*(?:\.\d+)?\b|\b[A-Za-z_]\w*\b)/g;

  function highlight(code) {
    let out = "", at = 0, prev = "";
    code.replace(TOKEN, (tok, _1, i) => {
      out += esc(code.slice(at, i));
      at = i + tok.length;
      const c = tok[0];
      let cls = "";
      if (c === "#") cls = "cm";
      else if (/["']/.test(tok.replace(/^[rRbBfFuU]{0,2}/, "")[0] || "")) cls = "st";
      else if (/\d/.test(c)) cls = "nu";
      else if (KW.has(tok)) cls = "kw";
      else if (prev === "def" || prev === "class") cls = "fn";
      else if (KIT.has(tok)) cls = "kit";
      else if (BUILTIN.has(tok)) cls = "bi";
      if (/\w/.test(c)) prev = tok;
      out += cls ? `<span class="${cls}">${esc(tok)}</span>` : esc(tok);
      return tok;
    });
    return out + esc(code.slice(at)) + "\n";
  }

  let hlQueued = false;
  function repaintCode() {
    if (hlQueued) return;
    hlQueued = true;
    requestAnimationFrame(() => {
      hlQueued = false;
      el("arcHl").innerHTML = highlight(el("arcCode").value);
      paintGutter();
      syncScroll();
    });
  }
  function paintGutter() {
    const box = el("arcCode");
    if (!box || mode !== "edit") return;
    const n = box.value.split("\n").length, bad = lastError && lastError.line;
    let html = "";
    const here = stepLines(box.value);
    for (let i = 1; i <= n; i++) html += i === bad ? `<b>${i}</b>\n` : here.has(i) ? `<i>${i}</i>\n` : i + "\n";
    el("arcGutter").innerHTML = html;
    syncScroll();
  }
  function syncScroll() {
    const box = el("arcCode");
    el("arcHl").style.transform = `translate(${-box.scrollLeft}px, ${-box.scrollTop}px)`;
    el("arcGutter").style.transform = `translateY(${-box.scrollTop}px)`;
  }

  function paintEditor() {
    const g = mine();
    if (!g) return;
    const box = el("arcCode");
    if (box.dataset.gid !== g.gid) {
      box.value = g.code;
      box.dataset.gid = g.gid;
      box.scrollTop = 0;
      box.setSelectionRange(0, 0);
      lastError = null;
      clearConsole();
      say("Press ▶ Run (or Ctrl+Enter) to play your game. 📖 Game kit lists everything you can use.", "info");
      for (const b of g.bugs || []) {          // 🐛 what players hit in the posted version
        const row = document.createElement("div");
        row.className = "arc-line bad arc-error";
        const what = document.createElement("span");
        what.textContent = `🐛 Players hit this${b.count > 1 ? ` (${b.count} times)` : ""}: ${b.line ? `Line ${b.line}: ` : ""}${b.text}`;
        row.appendChild(what);
        if (Number.isInteger(b.line)) {
          const go = document.createElement("button");
          go.className = "btn"; go.textContent = "Go to line " + b.line; go.dataset.line = b.line;
          row.appendChild(go);
        }
        el("arcConsole").appendChild(row);
        if (b.tip) {
          const tip = document.createElement("div");
          tip.className = "arc-line arc-tip";
          tip.textContent = "💡 " + b.tip;
          el("arcConsole").appendChild(tip);
        }
      }
    }
    repaintCode();
    paintStep();
  }

  // ---- 📘 First game, step by step -------------------------------------------------------
  // Shown while the code starts with the 📘 line. The step is the first one whose checks don't all
  // match yet (worked out from the code each time, so nothing is saved). After the code steps: post it.
  function stepAt(code) {
    const steps = data.steps || [];
    for (let i = 0; i < steps.length; i++)
      if (!passes(code, steps[i].checks)) return i;
    return steps.length;
  }

  const ticks = t => esc(t).replace(/`([^`]+)`/g, "<code>$1</code>");     // `code` in a step's words

  // Where a part of a step goes, as {n: line number, how: "" | "above" | "after"}, or null.
  // "on:RE" that line, "above:RE", "after:RE", "end:NAME" the last line of def NAME().
  function placeOf(code, at) {
    const lines = code.split("\n"), cut = at.indexOf(":"), how = at.slice(0, cut), what = at.slice(cut + 1);
    if (how === "end") {
      const d = lines.findIndex(l => new RegExp(`^def ${what}\\b`).test(l));
      if (d < 0) return null;
      let last = d;
      for (let i = d + 1; i < lines.length && (!lines[i].trim() || /^\s/.test(lines[i])); i++) if (lines[i].trim()) last = i;
      return {n: last + 1, how: "after"};
    }
    const i = lines.findIndex(l => new RegExp(what).test(l));
    return i < 0 ? null : {n: i + 1, how: how === "on" ? "" : how};
  }

  // The lines the 📍s point at, for the gutter: the 📘 step or the open 🎯 mission.
  function stepLines(code) {
    if (mode !== "edit") return new Set();
    let st = null;
    if ((data.steps || []).length && code.startsWith(data.steps_mark)) st = data.steps[stepAt(code)];
    else if (missionsOf(mine())) st = missionsOf(mine())[missionOpen(mine(), code)];
    return new Set(st ? st.parts.map(p => placeOf(code, p.at)).filter(Boolean).map(p => p.n) : []);
  }

  // A check that starts with "!" must NOT match (the starter's own line is gone).
  const passes = (code, checks) => checks.every(c => c[0] === "!" ? !new RegExp(c.slice(1), "m").test(code) : new RegExp(c, "m").test(code));

  // ---- 🎯 Change-it missions: a starter's 3 ways to make it yours --------------------------
  function missionsOf(g) {
    const ms = g && g.starter && (data.missions || {})[g.starter];
    return ms && !missionsAway.has(g.gid) ? ms : null;
  }
  function missionOpen(g, code) {           // the one picked, or the first not done yet
    const ms = missionsOf(g), pick = missionPick[g.gid];
    if (Number.isInteger(pick) && ms[pick]) return pick;
    const i = ms.findIndex(m => !passes(code, m.checks));
    return i < 0 ? 0 : i;
  }

  // ---- 💭 A plan for the kid's own idea: one step at a time, they write the code ------------------
  const codeRows = text => `<div class="arc-step-code">${text.split("\n").map(l => `<div class="arc-step-line"><code>${highlight(l).trimEnd()}</code></div>`).join("")}</div>`;
  function paintPlan(box, g) {
    const P = g.plan, n = P.steps.length, at = Math.min(P.at || 0, n);
    const picked = Number.isInteger(planPick[g.gid]), open = picked ? planPick[g.gid] : Math.min(at, n - 1), st = P.steps[open];
    const hint = hintFor[g.gid] && hintFor[g.gid].step === open ? hintFor[g.gid] : null;
    const tabs = data.kit_tabs || {}, left = (data.ideas || {}).hints_left;
    const yay = cheer && cheer.k === "p" + g.gid && cheer.until > Date.now();
    box.innerHTML = `<div class="arc-step-head"><b>💭 Your plan: ${at < n ? `step ${at + 1} of ${n}` : "every step done!"}</b>
        ${yay ? `<span class="arc-step-yay">✅ Step done!</span>` : ""}</div>
      <p class="arc-small arc-plan-idea">Your idea: ${esc(P.idea)}</p>
      <div class="arc-missions">${P.steps.map((x, j) => `<button class="btn${j === open ? " on" : ""}" data-plan-step="${j}">${j < at ? "✅" : j === at ? "👉" : "⬜"} ${esc(x.title)}</button>`).join("")}</div>
      ${at >= n && !picked ? `<p class="arc-step-do">🎉 You built your own game! Give it a name and 📤 Post it. Then add ideas of your own.</p>` : `
      <p class="arc-step-do">${open < at ? "✅ " : ""}${esc(st.do)}</p>
      <p class="arc-step-why">💡 ${esc(st.why)}</p>
      ${st.kit.length ? `<div class="arc-kit-chips">Use: ${st.kit.map(k => `<button class="btn" data-kit-tab="${esc(tabs[k] || "frame")}">📖 ${esc(k)}</button>`).join("")}</div>` : ""}
      ${st.example ? `<p class="arc-step-where">An example of the idea (yours will look different):</p>${codeRows(st.example)}` : ""}
      ${hint ? `<div class="arc-plan-hint"><p>🆘 ${esc(hint.hint)}</p>
        ${hint.line ? `<button class="btn" data-line="${hint.line}">📍 Look at line ${hint.line}</button>` : ""}
        ${hint.example ? codeRows(hint.example) : ""}</div>` : ""}
      <div class="arc-step-then">
        ${open === at ? `<button class="btn main" id="arcPlanDone"${planBusy ? " disabled" : ""}>✓ I did it, and it runs</button>
          <button class="btn" id="arcPlanStuck"${planBusy || !left ? " disabled" : ""}>${planBusy ? "🆘 Thinking…" : "🆘 I'm stuck"}</button>`
        : open < at ? `<button class="btn" id="arcPlanUndo">↩ Not done yet</button>` : `<p>Do step ${at + 1} first.</p>`}
      </div>`}`;
  }

  async function planMove(at) {
    const g = mine();
    const r = await post("/pixel/arcade", {id: me, action: "plan_step", gid: g.gid, at}).catch(() => null);
    if (!r || r.error) { flashToast("That didn't save. Try again?"); return; }
    if (at > (g.plan.at || 0)) { StageSFX.play("pop"); cheer = {k: "p" + g.gid, until: Date.now() + 5000}; setTimeout(paintStep, 5100); }
    g.plan = r.plan;
    delete planPick[g.gid];
    paintStep();
  }

  async function planStuck() {
    const g = mine();
    await saveNow();                        // the helper looks at the code as it is now
    planBusy = true; paintStep();
    const r = await post("/pixel/arcade/ai", {id: me, action: "stuck", gid: g.gid, error: lastError ? lastError.text : ""}).catch(() => null);
    planBusy = false;
    if (!r || r.error) { paintStep(); flashToast(r && r.error || "That didn't reach the server. Try again?"); return; }
    if (data.ideas) data.ideas.hints_left = Math.max(0, (data.ideas.hints_left || 1) - 1);
    hintFor[g.gid] = Object.assign({step: Math.min(g.plan.at || 0, g.plan.steps.length - 1)}, r);
    paintStep();
  }

  function paintMissions(box, g, code) {
    const ms = missionsOf(g), done = ms.map(m => passes(code, m.checks)), n = done.filter(Boolean).length;
    const was = missionsWas[g.gid];
    if (was !== undefined && n > was) {
      StageSFX.play("pop");
      cheer = {k: "m" + g.gid, until: Date.now() + 6000};
      setTimeout(paintStep, 6100);
    }
    missionsWas[g.gid] = n;
    const yay = cheer && cheer.k === "m" + g.gid && cheer.until > Date.now();
    const i = missionOpen(g, code), m = ms[i];
    box.innerHTML = `<div class="arc-step-head"><b>🎯 Make it yours: ${n} of ${ms.length} missions done</b>
        ${yay ? `<span class="arc-step-yay">✅ Mission done!</span>` : ""}</div>
      <div class="arc-missions">${ms.map((x, j) => `<button class="btn${j === i ? " on" : ""}" data-mission="${j}">${done[j] ? "✅" : "⬜"} ${esc(x.title)}</button>`).join("")}</div>
      <p class="arc-step-do">${done[i] ? "✅ " : ""}${esc(m.do)}</p>
      <p class="arc-step-why">💡 ${ticks(m.why)}</p>
      ${m.parts.map(p => stepPart(code, p)).join("")}
      <div class="arc-step-then"><p>${g.posted ? "▶ Run it, then 📤 Update." : n ? "✅ You can post it now. Or try another mission!" : "▶ Run and try it. Do one mission to unlock 📤 Post."}</p>
      ${n ? `<button class="btn" id="arcMissionsAway">✕ Put this box away</button>` : ""}</div>`;
  }

  // One part of a step: where (with its 📍 line), then each line to type with what it means under it.
  function stepPart(code, p) {
    const at = placeOf(code, p.at);
    const pin = at ? `<span class="arc-step-pin">📍 ${at.how ? at.how + " " : ""}line ${at.n}</span>` : "";
    const rows = p.lines.split("\n").map((line, j) => {
      const pad = line.length - line.trimStart().length;
      return `<div class="arc-step-line"><code>${highlight(line).trimEnd()}</code>
        ${p.says[j] ? `<span class="arc-step-says" style="margin-left:${pad}ch">↳ ${esc(p.says[j])}</span>` : ""}</div>`;
    }).join("");
    return `<p class="arc-step-where">${pin}${ticks(p.where)}</p><div class="arc-step-code">${rows}</div>`;
  }

  function paintStep() {
    const box = el("arcStep"), g = mine();
    const code = el("arcCode").value;
    const on = mode === "edit" && g && data.steps && code.startsWith(data.steps_mark);
    const mission = mode === "edit" && !on && missionsOf(g);
    const plan = mode === "edit" && !on && g && g.plan;
    el("arcMain").classList.toggle("stepping", !!(on || mission || plan));
    if (mission) { box.hidden = false; stepWas = null; return paintMissions(box, g, code); }
    if (plan) { box.hidden = false; stepWas = null; return paintPlan(box, g); }
    if (!on) { box.hidden = true; stepWas = null; return; }
    const steps = data.steps, n = steps.length + 1, i = stepAt(code);
    if (stepWas !== null && i > stepWas) {
      StageSFX.play("pop");
      cheer = {k: i, until: Date.now() + 6000};
      setTimeout(paintStep, 6100);
    }
    stepWas = i;
    const done = cheer && cheer.k === i && cheer.until > Date.now();
    box.hidden = false;
    const head = (k, title) => `<div class="arc-step-head"><b>📘 Step ${k + 1} of ${n}: ${esc(title)}</b>
      ${done ? `<span class="arc-step-yay">✅ Step ${k} done!</span>` : `<span class="arc-step-dots" aria-hidden="true">${"●".repeat(k)}${"○".repeat(n - k)}</span>`}</div>`;
    if (i < steps.length) {
      const st = steps[i];
      const fix = lastError ? `<p class="arc-step-fix">🐞 First fix the mistake${lastError.line ? ` on line ${lastError.line}` : ""} (the red box below says how), then ▶ Run.</p>` : "";
      box.innerHTML = head(i, st.title) + fix + `
        <p class="arc-step-do">${esc(st.do)}</p>
        <p class="arc-step-why">💡 ${ticks(st.why)}</p>
        ${st.parts.map(p => stepPart(code, p)).join("")}
        <div class="arc-step-then"><p>${esc(st.then)}</p>
        <button class="btn" id="arcStepDo">${sureStep > Date.now() ? "🙋 Sure? It changes your code" : "🙋 Do this step for me"}</button></div>`;
    } else if (!g.posted) {
      box.innerHTML = head(steps.length, "Post it") + `
        <p class="arc-step-do">Your game works! Give it a name in the box at the top, then press 📤 Post to the Arcade.</p>
        <p>Then the class can play it, and you get coins when someone new does.</p>`;
    } else {
      box.innerHTML = `<div class="arc-step-head"><b>🎉 You made a game and posted it!</b></div>
        <p class="arc-step-do">Now make it yours. Try one:</p>
        <ul><li>Change the 4 in <code>star_y += 4</code> to make stars faster.</li>
          <li>Change "gold" and "midnightblue" to other colours.</li>
          <li>Make the stars fall faster as the score goes up.</li></ul>
        <p>Press 📤 Update to send the new version to the class.</p>
        <button class="btn" id="arcStepAway">✕ Put this box away</button>`;
    }
  }

  function stepForMe() {
    if (sureStep < Date.now()) { sureStep = Date.now() + 4000; paintStep(); setTimeout(paintStep, 4100); return; }
    sureStep = 0;
    const st = data.steps[stepAt(el("arcCode").value)];
    if (!st) return;
    const box = el("arcCode");
    box.focus();
    box.select();
    insert(st.full);
    box.setSelectionRange(0, 0);
    box.scrollTop = 0;
    changed();
    say("🙋 Done! Read the new lines, then ▶ Run.", "info");
  }

  function stepAway() {                // takes the 📘 line off the top, which puts the box away
    const box = el("arcCode"), first = box.value.indexOf("\n");
    box.focus();
    box.setSelectionRange(0, first < 0 ? box.value.length : first + 1);
    insert("");
    changed();
  }

  function lineStart(text, i) { return text.lastIndexOf("\n", i - 1) + 1; }
  function insert(text) { document.execCommand("insertText", false, text); }     // keeps Ctrl+Z working

  function editorKeys(e) {
    const box = e.target, v = box.value, s = box.selectionStart, end = box.selectionEnd;
    const ctrl = e.ctrlKey || e.metaKey;
    if (ctrl && e.key === "Enter") { e.preventDefault(); runMine(); return; }
    if (ctrl && e.key.toLowerCase() === "s") { e.preventDefault(); saveNow(); return; }
    if (ctrl && e.key === "/") {                      // # on or off for the lines picked
      e.preventDefault();
      const a = lineStart(v, s), b = v.indexOf("\n", end - (end > s && v[end - 1] === "\n" ? 1 : 0));
      const stop = b < 0 ? v.length : b, lines = v.slice(a, stop).split("\n");
      const off = lines.filter(l => l.trim()).every(l => /^\s*#/.test(l));
      const changed = lines.map(l => !l.trim() ? l : off ? l.replace(/^(\s*)# ?/, "$1") : l.replace(/^(\s*)/, "$1# ")).join("\n");
      box.setSelectionRange(a, stop);
      insert(changed);
      box.setSelectionRange(a, a + changed.length);
      return;
    }
    if (e.key === "Tab") {
      e.preventDefault();
      if (s === end && !e.shiftKey) { insert("    "); return; }
      const a = lineStart(v, s), stop = end > s && v[end - 1] === "\n" ? end - 1 : end;
      const b = v.indexOf("\n", stop), last = b < 0 ? v.length : b;
      const lines = v.slice(a, last).split("\n");
      const changed = lines.map(l => e.shiftKey ? l.replace(/^ {1,4}/, "") : "    " + l).join("\n");
      box.setSelectionRange(a, last);
      insert(changed);
      box.setSelectionRange(a, a + changed.length);
      return;
    }
    if (e.key === "Enter" && !ctrl && !e.shiftKey && !e.altKey) {
      e.preventDefault();
      const a = lineStart(v, s), before = v.slice(a, s);
      let indent = before.match(/^ */)[0];
      if (/:\s*(#.*)?$/.test(before)) indent += "    ";
      else if (/^\s*(return|pass|break|continue|raise)\b/.test(before)) indent = indent.slice(4);
      insert("\n" + indent);
      return;
    }
    if (e.key === "Backspace" && s === end && s > 0) {          // back out a whole indent step
      const a = lineStart(v, s), before = v.slice(a, s);
      if (before.length && /^ +$/.test(before)) {
        e.preventDefault();
        const n = before.length % 4 || 4;
        box.setSelectionRange(s - n, s);
        insert("");
      }
    }
  }

  function changed() {
    dirty = true;
    repaintCode();
    paintTop();
    paintStep();
    el("arcSaved").textContent = "";
    clearTimeout(saveTimer);
    saveTimer = setTimeout(saveNow, 1200);
  }

  function retry() {                // the Wi-Fi dropped or the server restarted: try again by itself
    clearTimeout(saveTimer);
    saveTimer = setTimeout(saveNow, 5000);
  }

  async function saveNow() {
    clearTimeout(saveTimer);
    if (saving) await saving;
    const g = mine();
    if (!dirty || !g || mode !== "edit") return;
    dirty = false;
    const code = el("arcCode").value, title = el("arcTitle") ? el("arcTitle").value : g.title;
    const wasGid = g.gid;
    saving = post("/pixel/arcade", {id: me, action: "save", gid: g.gid, code, title}).then(async r => {
      if (r && r.ok) {
        Object.assign(g, r.game);
        if (el("arcSaved")) el("arcSaved").textContent = "✓ Saved";
        paintLists(); paintTop();
      } else if (r && /isn't there|isn't in the Arcade|Arcade opens/.test(r.error || "")) {
        dirty = false;                    // no point trying again: it was deleted, taken down or locked
        if (el("arcSaved")) el("arcSaved").textContent = "";
        flashToast(/Arcade opens/.test(r.error) ? "🔒 The Arcade is locked again." : "That game isn't there any more.");
        if (gid === wasGid) {             // unless they've already opened another game
          await load();
          mode = "home"; gid = null; el("arcTop").innerHTML = ""; el("arcCode").dataset.gid = "";
          paint();
        }
      } else { dirty = true; retry(); if (el("arcSaved")) el("arcSaved").textContent = "Not saved yet"; }
    }).catch(() => { dirty = true; retry(); if (el("arcSaved")) el("arcSaved").textContent = "Not saved: is the internet on?"; })
      .finally(() => { saving = null; });
    await saving;
  }

  function runMine() {
    run(el("arcCode").value, data.pics, (data.saves || {})[gid]);
    paintTop();
  }

  async function postMine() {
    await saveNow();
    const g = mine();
    if (!g) return;
    if (g.posted && !g.changed) { say("✅ It's in the Arcade. Change something, then post it again to update it.", "info"); return; }
    const snap = await snapNow();
    const r = await post("/pixel/arcade", {id: me, action: "post", gid: g.gid, snap}).catch(() => null);
    if (!r) return;
    if (r.error) {
      say("📤 " + r.error, "bad");
      if (r.line) goToLine(r.line);
      if (/name/i.test(r.error) && el("arcTitle")) el("arcTitle").focus();
      return;
    }
    Object.assign(g, r.game);
    flashToast(r.first ? "🕹️ Your game is in the Arcade! Everyone can play it now." : "📤 Updated! The class plays the new version now.");
    StageSFX.play("fanfare");
    if (r.badges && r.badges.length) showRewards({badges: r.badges});
    await load();
    paintLists(); paintTop(); paintStep();
  }

  function goToLine(n) {
    const box = el("arcCode");
    const lines = box.value.split("\n");
    if (!(n >= 1 && n <= lines.length)) return;
    const a = lines.slice(0, n - 1).reduce((t, l) => t + l.length + 1, 0);
    box.focus();
    box.setSelectionRange(a, a + lines[n - 1].length);
    const lh = parseFloat(getComputedStyle(box).lineHeight) || 22;
    box.scrollTop = Math.max(0, (n - 4) * lh);
    syncScroll();
  }

  // ---- The panel under the game: what printed, mistakes, scores, code -------------------
  function clearConsole() { el("arcConsole").innerHTML = ""; }
  function say(text, kind) {
    if (!text) return;
    const row = document.createElement("div");
    row.className = "arc-line " + (kind || "");
    row.textContent = text;
    el("arcConsole").appendChild(row);
    trimConsole();
  }
  function printLines(lines) {
    const box = el("arcConsole");
    for (const l of lines) {
      const row = document.createElement("div");
      row.className = "arc-line out";
      row.textContent = String(l);
      box.appendChild(row);
    }
    trimConsole();
  }
  function trimConsole() {
    const box = el("arcConsole");
    while (box.childElementCount > 300) box.firstElementChild.remove();
    box.scrollTop = box.scrollHeight;
  }
  function showError() {
    const row = document.createElement("div");
    row.className = "arc-line bad arc-error";
    const what = document.createElement("span");
    what.textContent = (lastError.line ? `🐞 Line ${lastError.line}: ` : "🐞 ") + lastError.text;
    row.appendChild(what);
    if (lastError.line) {
      const b = document.createElement("button");
      b.className = "btn";
      b.textContent = "Go to line " + lastError.line;
      b.dataset.line = lastError.line;
      row.appendChild(b);
    }
    el("arcConsole").appendChild(row);
    if (lastError.tip) {
      const tip = document.createElement("div");
      tip.className = "arc-line arc-tip";
      tip.textContent = "💡 " + lastError.tip;
      el("arcConsole").appendChild(tip);
    }
    trimConsole();
  }

  function paintScores(scores) {
    if (!playing) return;
    if (scores) playing.scores = scores;
    const out = el("arcOut");
    if (out.dataset.show === "code") {
      el("arcScores").innerHTML = `<pre class="arc-read">${highlight(playing.code)}</pre>`;
      return;
    }
    const rows = playing.scores.map((r, i) => `<li class="${r.me ? "me" : ""}"><span>${i + 1}</span><b>${esc(r.name)}</b><i>${r.score}</i></li>`).join("");
    el("arcScores").innerHTML = `<h3>🏆 High scores${playing.low ? " <small>(lowest wins)</small>" : ""}</h3>
      ${rows ? `<ol class="arc-table">${rows}</ol>` : `<p class="arc-empty">No scores yet. Be the first!</p>`}`;
  }

  async function sendScore(score) {
    const r = await post("/pixel/arcade", {id: me, action: "score", gid: playing.gid, score}).catch(() => null);
    if (!r || !r.ok) {
      if (r && r.error === "bad") flashToast("That score is too big for the table.");
      else if (r && r.error && r.error !== "join") flashToast(r.error);
      return;
    }
    paintScores(r.scores);
    refreshLists();
    if (r.best && r.rank === 1) { flashToast(`🏆 ${score}! You're top of ${playing.title}!`); StageSFX.play("fanfare"); }
    else if (r.best && r.rank) flashToast(`⭐ New best: ${score}! You're #${r.rank}.`);
    else flashToast(`🏁 Score: ${score}`);
  }

  // ---- Switching what's open ---------------------------------------------------------
  async function edit(id) {
    await saveNow();
    stop();
    gid = id; mode = "edit"; playing = null;
    el("arcTop").innerHTML = "";
    el("arcOut").dataset.show = "console";
    paint();
    el("arcCode").focus();
  }

  async function play(id) {
    await saveNow();
    stop();
    const r = await get(`/pixel/arcade/game?id=${encodeURIComponent(me)}&gid=${encodeURIComponent(id)}`).catch(() => null);
    if (!r || r.error) { flashToast(r && r.error || "That game didn't load. Try again?"); await load(); paintLists(); return; }
    playing = r; mode = "play"; played = false;
    el("arcOut").dataset.show = "scores";
    clearConsole();
    paint();
    run(r.code, r.pics, r.saved);
  }

  async function home() {
    await saveNow();
    stop();
    mode = "home"; playing = null;
    paint();
  }

  async function newGame(how) {
    await saveNow();
    const r = await post("/pixel/arcade", Object.assign({id: me, action: "new"}, how)).catch(() => null);
    if (!r || r.error) { flashToast(r && r.error || "That didn't work. Try again?"); return; }
    data.mine = r.mine;
    await edit(r.gid);
    runMine();
  }

  async function deleteMine() {
    if (sureDelete < Date.now()) { sureDelete = Date.now() + 4000; paintTop(); setTimeout(paintTop, 4100); return; }
    sureDelete = 0;
    stop();
    const r = await post("/pixel/arcade", {id: me, action: "delete", gid}).catch(() => null);
    if (!r || r.error) return;
    data.mine = r.mine;
    dirty = false;
    el("arcCode").dataset.gid = "";
    await load();
    mode = "home";
    paint();
  }

  async function revertMine() {
    if (sureRevert < Date.now()) { sureRevert = Date.now() + 4000; paintTop(); setTimeout(paintTop, 4100); return; }
    sureRevert = 0;
    clearTimeout(saveTimer);
    if (saving) await saving;
    dirty = false;
    stop();
    const r = await post("/pixel/arcade", {id: me, action: "revert", gid}).catch(() => null);
    if (!r || r.error) { say("↩ " + (r && r.error || "That didn't work. Try again?"), "bad"); return; }
    Object.assign(mine(), r.game);
    el("arcCode").dataset.gid = "";          // load the posted code into the box
    el("arcTop").innerHTML = "";
    paint();
    say("↩ Back to the version in the Arcade.", "info");
  }

  // ---- 📖 The game kit card ----------------------------------------------------------
  // 📖 The game kit, one tab at a time: each thing on its own row, the code and what it does.
  const HELP = [
    {key: "frame", label: "🎬 Every frame", html: `
    <p class="kit-intro">Your game is real Python. The Arcade runs these functions for you: you fill them in. No <code>import</code> needed.</p>
    <div class="kit-rows">
      <div class="kit-row"><pre>def update():</pre><p>Runs 30 times a second. Move things, check keys and change the score here.</p></div>
      <div class="kit-row"><pre>def draw():</pre><p>Runs after each <code>update()</code>. Start with <code>clear()</code>, then draw everything where it is now.</p></div>
      <div class="kit-row"><pre>def on_key(key):</pre><p>Runs once each time a key goes down. <code>key</code> is its name: <code>"left"</code>, <code>"space"</code>, <code>"a"</code>…</p></div>
      <div class="kit-row"><pre>def on_click(x, y):</pre><p>Runs once each time the game is clicked. <code>x, y</code> is where.</p></div>
      <div class="kit-row"><pre>global score</pre><p>The first line inside <code>update()</code> when it changes a variable made at the top, like <code>score</code>. Without it, Python says it doesn't know <code>score</code> yet.</p></div>
      <div class="kit-row"><pre>def update(dt):</pre><p>Like <code>update()</code>, and <code>dt</code> is the seconds since the last frame.</p></div>
      <div class="kit-row"><pre>WIDTH = 640
HEIGHT = 480</pre><p>At the top, these change the game's size. It starts 480 wide and 360 tall.</p></div>
    </div>`},
    {key: "draw", label: "🎨 Drawing", html: `
    <p class="kit-intro">Use these inside <code>draw()</code>. Each one draws on top of what's already there. <code>x</code> is how far from the left, <code>y</code> is how far from the top.</p>
    <div class="kit-xy" aria-label="x goes right, y goes down">
      <span class="kit-xy-tl">(0, 0)</span><span class="kit-xy-x">x grows →</span>
      <span class="kit-xy-y">y grows ↓</span><span class="kit-xy-br">(480, 360)</span><i></i><span class="kit-xy-dot">(290, 200)</span></div>
    <div class="kit-rows">
      <div class="kit-row"><pre>clear("black")</pre><p>Fills the whole game with one colour. Do it first, or old drawings stay. (<code>background()</code> is the same.)</p></div>
      <div class="kit-row"><pre>rect(x, y, w, h, "red")</pre><p>A box. <code>x, y</code> is its top-left corner, <code>w</code> is how wide, <code>h</code> is how tall.</p></div>
      <div class="kit-row"><pre>rect(x, y, w, h, "red", outline=True)</pre><p>Just the edge of a box.</p></div>
      <div class="kit-row"><pre>circle(x, y, r, "gold")</pre><p>A circle. <code>x, y</code> is its middle, <code>r</code> is how far the edge is from the middle.</p></div>
      <div class="kit-row"><pre>line(x1, y1, x2, y2, "white", width=2)</pre><p>A line from one spot to another. <code>width</code> is how thick.</p></div>
      <div class="kit-row"><pre>polygon([(0, 0), (40, 0), (20, 30)], "lime")</pre><p>Joins the spots into a shape. These three make a triangle.</p></div>
      <div class="kit-row"><pre>text("Score: 5", x, y, "white", size=20)</pre><p>Writes words, with their top-left at <code>x, y</code>.</p></div>
      <div class="kit-row"><pre>text("GAME OVER", WIDTH / 2, HEIGHT / 2, center=True, size=40)</pre><p><code>center=True</code> puts the middle of the words at <code>x, y</code>.</p></div>
    </div>
    <p>Colours: a name like <code>"tomato"</code>, <code>"#ff8800"</code>, or <code>(255, 136, 0)</code> for red, green, blue.
       <code>(255, 0, 0, 0.5)</code> is half see-through.</p>`},
    {key: "pics", label: "🖼️ Pictures", html: `
    <p class="kit-intro">Draw pictures instead of shapes.</p>
    <div class="kit-rows">
      <div class="kit-row"><pre>sprite("pal", x, y, 48)</pre><p>Draws a picture 48 big, with its top-left at <code>x, y</code>. <code>"pal"</code> is your pal, <code>"pip"</code> is Pip. Every name you can use: <span id="arcPicNames"></span></p></div>
      <div class="kit-row"><pre>sprite("pal", x, y, 48, flip=True, angle=90)</pre><p><code>flip=True</code> faces the other way. <code>angle=90</code> turns it.</p></div>
      <div class="kit-row"><pre>sprite("pal", x, y, 48, frame=1)</pre><p>Some pictures have more than one frame: this picks one. <code>frames("pal")</code> says how many.</p></div>
      <div class="kit-row"><pre>print(pictures())</pre><p>Shows the name of every picture you can use.</p></div>
      <div class="kit-row"><pre>picture("gem", [
    ".bb.",
    "bwwb",
    ".bb.",
], {"b": "blue", "w": "white"})</pre><p>Makes your own picture from letters. Each letter is a colour and <code>.</code> is see-through. Then <code>sprite("gem", x, y, 32)</code> draws it.</p></div>
    </div>`},
    {key: "keys", label: "⌨️ Keys & mouse", html: `
    <p class="kit-intro">Check these in <code>update()</code>, then move things.</p>
    <div class="kit-rows">
      <div class="kit-row"><pre>keys.left</pre><p>True while ← is held down. There's also <code>keys.right</code>, <code>keys.up</code>, <code>keys.down</code> and <code>keys.space</code>.</p></div>
      <div class="kit-row"><pre>"a" in keys</pre><p>True while the A key is held down. Any letter or number works.</p></div>
      <div class="kit-row"><pre>pressed("space")</pre><p>True only on the frame the key went down. Good for a jump or a shot: holding it doesn't repeat.</p></div>
      <div class="kit-row"><pre>mouse.x, mouse.y</pre><p>Where the mouse is over the game.</p></div>
      <div class="kit-row"><pre>mouse.down</pre><p>True while the mouse button is held down.</p></div>
      <div class="kit-row"><pre>mouse.clicked</pre><p>True only on the frame it was clicked.</p></div>
    </div>`},
    {key: "actors", label: "🧍 Actors", html: `
    <p class="kit-intro">An Actor is one thing in your game: a player, an enemy, a coin. It remembers its own spot, size and speed, so lots of them are easy.</p>
    <div class="kit-rows">
      <div class="kit-row"><pre>hero = Actor("pal", 100, 100, size=48)</pre><p>Makes one: its picture, <code>x</code>, <code>y</code> and size. Make it at the top, not inside <code>update()</code>.</p></div>
      <div class="kit-row"><pre>wall = Actor(None, 0, 300, w=200, h=20, color="cyan")</pre><p>A plain coloured box instead of a picture.</p></div>
      <div class="kit-row"><pre>hero.x += 3</pre><p><code>hero.x</code> and <code>hero.y</code> are where it is. Change them to move it.</p></div>
      <div class="kit-row"><pre>hero.vx = 3
hero.move()</pre><p><code>vx</code> and <code>vy</code> are its speed. <code>move()</code> adds them to <code>x</code> and <code>y</code>: call it in <code>update()</code>.</p></div>
      <div class="kit-row"><pre>hero.draw()</pre><p>Draws it. Call it in <code>draw()</code>.</p></div>
      <div class="kit-row"><pre>hero.touching(enemy)</pre><p>True if the two are overlapping. Use it with <code>if</code>.</p></div>
      <div class="kit-row"><pre>overlap(hero, (x, y, w, h))</pre><p>The same, for an Actor and a box.</p></div>
      <div class="kit-row"><pre>distance(x1, y1, x2, y2)</pre><p>How far apart two spots are.</p></div>
      <div class="kit-row"><pre>hero.cx, hero.cy</pre><p>Its middle. <code>hero.w</code> and <code>hero.h</code> are its size. <code>hero.on_screen()</code> is True if any of it is in the game.</p></div>
      <div class="kit-row"><pre>hero.flip = True</pre><p>Faces the other way. <code>hero.frame</code> picks a picture frame.</p></div>
      <div class="kit-row"><pre>class Boss(Actor):
    pass</pre><p>Makes your own kind of Actor, with your own functions.</p></div>
    </div>`},
    {key: "sound", label: "🔊 Sound & the end", html: `
    <p class="kit-intro">Sounds, time, and ending the game.</p>
    <div class="kit-rows">
      <div class="kit-row"><pre>sound("coin")</pre><p>Plays a sound. Try coin, jump, hit, win, lose, laser, pop, boom, blip, power.</p></div>
      <div class="kit-row"><pre>tone("C4")</pre><p>Plays a note. <code>tone(440, 0.5, "sine")</code> plays 440 Hz for half a second.</p></div>
      <div class="kit-row"><pre>tone("E4"); tone("G4")</pre><p>A few notes in the same frame make a chord.</p></div>
      <div class="kit-row"><pre>time_now()</pre><p>Seconds since the game started.</p></div>
      <div class="kit-row"><pre>frame_count()</pre><p>Frames since it started (30 a second).</p></div>
      <div class="kit-row"><pre>game_over(score)</pre><p>Ends the game. The score goes on the 🏆 table.</p></div>
      <div class="kit-row"><pre>LOW_SCORE_WINS = True</pre><p>Put this at the top when the smallest score is best, like a race time.</p></div>
    </div>`},
    {key: "save", label: "💾 Save", html: `
    <p class="kit-intro">Remember things for each player until next time they play (up to 4000 characters).</p>
    <div class="kit-rows">
      <div class="kit-row"><pre>save({"coins": 40, "level": 3})</pre><p>Keeps this for the player. A dict holds lots of things, each with a name.</p></div>
      <div class="kit-row"><pre>best = load({"coins": 0, "level": 1})</pre><p>Gets their last save. If they have none yet, you get the dict you gave.</p></div>
      <div class="kit-row"><pre>save(None)</pre><p>Forgets it.</p></div>
    </div>`},
    {key: "tips", label: "💡 Tips", html: `
    <ul><li><code>print()</code> shows under the game.</li>
      <li>A mistake shows its line: <b>Go to line</b> jumps there.</li>
      <li>Ctrl+Enter runs. Ctrl+/ turns lines into # notes. Tab and Shift+Tab move lines in and out.</li>
      <li>A game frozen for 3 seconds is stopped for you.</li></ul>`},
  ];
  let helpTab = "frame";

  function openHelp() {
    const sheet = el("arcHelpSheet");
    paintHelp();
    sheet.hidden = false;
    el("arcHelpClose").focus();
  }

  function paintHelp() {
    const tab = HELP.find(t => t.key === helpTab) || HELP[0];
    el("arcHelpBody").innerHTML = `<h2>📖 The game kit</h2>
      <div class="arc-help-tabs" role="tablist">${HELP.map(t => `
        <button class="btn${t.key === tab.key ? " on" : ""}" role="tab" aria-selected="${t.key === tab.key}" data-help-tab="${t.key}">${t.label}</button>`).join("")}
      </div>${tab.html}`;
    for (const pre of el("arcHelpBody").querySelectorAll(".kit-row pre")) pre.innerHTML = highlight(pre.textContent).trimEnd();
    const names = el("arcPicNames");
    if (names) names.textContent = Object.keys(data.pics || {}).sort().map(n => `"${n}"`).join(", ");
  }

  // ---- Clicks ---------------------------------------------------------------------
  document.addEventListener("click", async e => {
    if (el("arcadeView").hidden) return;
    const t = e.target.closest("button");
    if (!t) return;
    if (t.dataset.edit) return edit(t.dataset.edit);
    if (t.dataset.play) return play(t.dataset.play);
    if (t.dataset.starter) return newGame({starter: t.dataset.starter});
    if (t.dataset.helpTab) { helpTab = t.dataset.helpTab; return paintHelp(); }
    if (t.dataset.ideaEg) { el("arcIdea").value = t.dataset.ideaEg; return el("arcIdea").focus(); }
    if (t.dataset.planStep) { planPick[mine().gid] = Number(t.dataset.planStep); return paintStep(); }
    if (t.dataset.kitTab) { helpTab = t.dataset.kitTab; return openHelp(); }
    if (t.dataset.mission) { missionPick[mine().gid] = Number(t.dataset.mission); paintStep(); return paintGutter(); }
    if (t.dataset.line) return goToLine(Number(t.dataset.line));
    if (t.hasAttribute("data-arc-home")) return home();
    switch (t.id) {
      case "arcNew": return home();
      case "arcRun": return runMine();
      case "arcStop": return stop();
      case "arcPost": return postMine();
      case "arcHelp": return openHelp();
      case "arcHelpClose": el("arcHelpSheet").hidden = true; return;
      case "arcDelete": return deleteMine();
      case "arcRevert": return revertMine();
      case "arcStepDo": return stepForMe();
      case "arcStepAway": return stepAway();
      case "arcIdeaGo": return planIdea();
      case "arcPlanDone": return planMove((mine().plan.at || 0) + 1);
      case "arcPlanUndo": return planMove(planPick[mine().gid]);
      case "arcPlanStuck": return planStuck();
      case "arcMissionsAway":
        missionsAway.add(mine().gid);
        localStorage.setItem("arcMissionsAway", JSON.stringify([...missionsAway].slice(-60)));
        paintStep(); return paintGutter();
      case "arcFull": {
        const stage = document.querySelector(".arc-stage");
        if (stage.requestFullscreen) stage.requestFullscreen().then(() => frame().focus()).catch(() => {});
        return;
      }
      case "arcAgain": played = false; return run(playing.code, playing.pics, playing.saved);
      case "arcSeeCode":
        el("arcOut").dataset.show = el("arcOut").dataset.show === "code" ? "scores" : "code";
        paintScores(); paintTop(); return;
      case "arcRemix": return newGame({remix: playing.gid});
      case "arcLike": {
        const r = await post("/pixel/arcade", {id: me, action: "like", gid: playing.gid}).catch(() => null);
        if (r && r.ok) { playing.likes = r.likes; playing.liked = r.liked; paintTop(); refreshLists(); if (r.liked) StageSFX.play("pop"); }
        return;
      }
    }
  });
  document.addEventListener("input", e => {
    if (e.target.id === "arcCode") changed();
    if (e.target.id === "arcTitle") changed();
  });
  document.addEventListener("keydown", e => {
    if (e.target.id === "arcCode") editorKeys(e);
    else if (e.key === "Escape" && !el("arcHelpSheet").hidden) el("arcHelpSheet").hidden = true;
  });
  document.addEventListener("scroll", e => { if (e.target.id === "arcCode") syncScroll(); }, true);
  addEventListener("beforeunload", () => {         // closing the tab: send what's typed, without waiting for an answer
    const g = mine();
    if (!dirty || !g || mode !== "edit") return;
    const body = JSON.stringify({id: me, action: "save", gid: g.gid, code: el("arcCode").value, title: el("arcTitle") ? el("arcTitle").value : g.title});
    navigator.sendBeacon("/pixel/arcade", new Blob([body], {type: "application/json"}));
  });
  document.addEventListener("click", e => {          // 🔊 the page's sound button counts for games too
    if (e.target.closest("#mute")) setTimeout(() => toFrame({type: "mute", muted: StageSFX.muted}), 0);
  });

  // 🕹️ Mini Arcade: the way in from the last mission and the Missions map. Opens their 📘 First game,
  // step by step, the one they started before if there is one, so they carry on where they were.
  async function firstGame() {
    for (let i = 0; i < 40 && !data; i++) await new Promise(r => setTimeout(r, 250));      // open() is still loading
    if (!data) await open();
    if (!data || !data.play) { flashToast("🔒 The Arcade opens when every mission is done."); return; }
    const had = (data.mine || []).find(g => data.steps_mark && g.code.startsWith(data.steps_mark));
    if (had) { await edit(had.gid); return; }
    await newGame({starter: "steps"});
  }

  return {open, close, firstGame, isOpen: () => !el("arcadeView").hidden};
})();
