// 🫙 The Bug jar (pixel_bugs.py): a red message names its bug, and fixing it catches that bug.
// The jar sits by 🐢 Slow once the first bug is in it, and opens a picture book of every kind.
const Bugs = (() => {
  const jar = () => S && S.bugs || {};
  const kinds = () => Object.keys(jar()).length;
  const cardOf = key => (S && S.bug_cards || []).find(c => c.key === key);

  function paint() {
    const b = $("bugJar");
    if (!b || !S) return;
    b.hidden = !kinds();
    b.querySelector("b").textContent = kinds();
  }
  // Under a red message: the bug's name, so a mistake is something to catch, not a fail.
  function seen(out) {
    const c = out && out.bug;
    if (!c) return "";
    const have = jar()[c.key];
    return `<p class="bug-seen"><i class="bug-wiggle">${c.emoji}</i> A <b>${esc(c.name)}</b>! Fix it to catch it${have ? " again" : ""} for your 🫙 jar.</p>`;
  }
  // After the fix: the bug flies into the jar. Returns the line for the top of the box.
  function caught(c) {
    if (!c) return "";
    paint();
    fly(c.emoji);
    StageSFX.plink && StageSFX.plink(c.new ? 9 : 5);
    return `<p class="bug-caught">${c.emoji} ${c.new ? "<b>NEW!</b> " : ""}You caught a <b>${esc(c.name)}</b>! <button class="linkish" data-bug-jar="${esc(c.key)}">🫙 See your jar (${c.kinds})</button></p>`;
  }
  function fly(emoji) {
    const to = $("bugJar").getBoundingClientRect(), from = $("verdict").getBoundingClientRect();
    if (PalStage.calm || !to.width) return;
    const el = document.createElement("div");
    el.className = "bug-fly";
    el.textContent = emoji;
    el.style.left = `${from.left + 30}px`;
    el.style.top = `${from.top + 10}px`;
    el.style.setProperty("--dx", `${to.left + to.width / 2 - from.left - 30}px`);
    el.style.setProperty("--dy", `${to.top + to.height / 2 - from.top - 10}px`);
    document.body.appendChild(el);
    setTimeout(() => {
      el.remove();
      const b = $("bugJar");
      b.classList.remove("bump"); void b.offsetWidth; b.classList.add("bump");
    }, 1100);
  }
  function code(text) {
    return text ? `<pre>${esc(text)}</pre>` : "";
  }
  function open(focus) {
    const all = S.bug_cards || [], have = jar();
    $("bugCount").textContent = `${kinds()} of ${all.length} kinds`;
    $("bugBook").innerHTML = all.map(c => {
      const n = have[c.key] || 0;
      return `<div class="bug-card${n ? " got" : ""}${c.key === focus ? " focus" : ""}">
        <div class="bug-top"><i class="${n ? "bug-wiggle" : ""}">${c.emoji}</i><b>${esc(c.name)}</b>${n ? `<span>× ${n}</span>` : `<span class="bug-not">not caught yet</span>`}</div>
        <p>${esc(c.what)}</p>
        ${c.bad ? `<div class="bug-pair"><div><small>❌ Bug</small>${code(c.bad)}</div><div><small>✅ Fixed</small>${code(c.good)}</div></div>` : ""}
        <p class="bug-fix">🔧 ${esc(c.fix)}</p>
      </div>`;
    }).join("");
    $("bugMake").innerHTML = makeHtml();
    $("bugSheet").hidden = false;
    const f = $("bugBook").querySelector(".focus");
    if (f) f.scrollIntoView({block: "center"});
  }
  // 🛠️ Make a bug for the class: lines that work, then break one. The server checks both.
  let makeBad = -1, makeMsg = "";
  function makeHtml() {
    const need = S.make_after || 3;
    if (kinds() < need) return `<h3>🛠️ Make a bug for the class</h3><p class="bug-intro">Catch ${need} kinds of bug first. Then you can make one for your friends to catch!</p>`;
    const m = S.made_bug, ex = ['say("Hi!")', "jump()", "", ""];
    return `<h3>🛠️ Make a bug for the class</h3>
      ${m ? `<p class="bug-mine">${m.emoji} Your ${esc(m.name)} is out there! Caught by classmates <b>${m.caught}</b> time${m.caught === 1 ? "" : "s"}. Making a new one swaps it.</p>` : ""}
      <p class="bug-intro"><b>1.</b> Write code that works. <b>2.</b> Tap 🔨 by one line and break it, so the computer would stop with a red message. Your friends find it in the Hang out.</p>
      <div class="bug-make">${[0, 1, 2, 3].map(i => `<div class="bm-row"><input class="bm-line" data-bm="${i}" maxlength="40" spellcheck="false" autocapitalize="off" placeholder="${i < 2 ? esc(ex[i]) : ""}" aria-label="Line ${i + 1}">
        <button class="btn bm-pick" data-bm-pick="${i}" aria-pressed="${makeBad === i}" title="Break this line">🔨</button></div>`).join("")}</div>
      <div id="bmBroken" ${makeBad < 0 ? "hidden" : ""}><p class="bug-intro">🔨 Line ${makeBad + 1} with a bug in it:</p><input class="bm-line" id="bmBrokenLine" maxlength="40" spellcheck="false" autocapitalize="off" aria-label="The broken line"></div>
      <p><button class="btn main" data-bm-send="1">🐛 Send my bug to the class</button></p>
      <p class="bug-intro" id="bmMsg" role="status">${makeMsg}</p>`;
  }
  document.addEventListener("keydown", e => {         // Tab pushes a line in, like the code box
    if (e.key !== "Tab" || !e.target.classList || !e.target.classList.contains("bm-line") || e.shiftKey) return;
    e.preventDefault();
    e.target.setRangeText("    ", e.target.selectionStart, e.target.selectionEnd, "end");
  });
  const bmLines = () => [...document.querySelectorAll("[data-bm]")].map(i => i.value);
  document.addEventListener("click", async e => {
    const pick = e.target.closest("[data-bm-pick]");
    if (pick) {
      const lines = bmLines(), i = +pick.dataset.bmPick;
      if (!lines[i].trim()) { $("bmMsg").textContent = "Write that line first, then break it."; return; }
      makeBad = i;
      document.querySelectorAll("[data-bm-pick]").forEach(b => b.setAttribute("aria-pressed", +b.dataset.bmPick === i));
      $("bmBroken").hidden = false;
      $("bmBroken").querySelector("p").textContent = `🔨 Line ${i + 1} with a bug in it:`;
      $("bmBrokenLine").value = lines[i];
      $("bmBrokenLine").focus();
      return;
    }
    if (e.target.closest("[data-bm-send]")) {
      const out = await post("/pixel/bugmake", {id: me, lines: bmLines(), bad: makeBad, broken: $("bmBrokenLine").value}).catch(() => null);
      if (!out || out.error) { $("bmMsg").textContent = "🐞 " + (out && out.error || "Couldn't reach the game. Try again."); return; }
      S.made_bug = out.made;
      makeBad = -1;
      makeMsg = `🎉 Your ${esc(out.made.name)} is out there! Classmates will find it in the Hang out.`;
      $("bugMake").innerHTML = makeHtml();
      if (StageSFX.plink) StageSFX.plink(9);
    }
  });
  $("bugJar").addEventListener("click", () => open());
  $("closeBugs").addEventListener("click", () => { $("bugSheet").hidden = true; });
  document.addEventListener("click", e => {
    const b = e.target.closest("[data-bug-jar]");
    if (b) open(b.dataset.bugJar);
  });
  return {paint, seen, caught, open};
})();

// 🐞 Wild bugs in the Hang out (pixel_bugs.py PUZZLES): standing on one opens its pane on the right.
// Tap the line it's hiding on, then pick the fix. Wrong taps only get a hint, and after two the bug
// sits on its line. Walking away puts the usual buttons back.
const Wild = (() => {
  let src = "wild", open = -1, fixes = null, msg = "", where = -1, good = false, puzzle = null, done = false;
  const list = () => S && S.hang && S.hang.wild || [];
  const swarmBugs = () => roomStage && roomStage.state.swarm && roomStage.state.swarm.bugs || [];
  // The bug the pane is about: one of today's wild bugs, or one in the swarm (gone from the list once caught).
  const bugNow = () => src === "wild" ? list()[open] : (swarmBugs().find(b => b.id === open) || (done && puzzle && puzzle.bug));
  let hello = false;
  function start(kind, id) {
    src = kind; open = id; fixes = null; msg = ""; where = -1; good = false; done = false; puzzle = null;
    roomPane = "bugwild"; artArmed = furnArmed = buyArmed = null;
    PalStage.SFX.play("ding");
    if (kind === "swarm") {            // a swarm bug's code depends on who catches it, so ask for it
      const b = swarmBugs().find(x => x.id === id);
      tap("swarm", {bug: id}).then(out => {
        if (src !== "swarm" || open !== id) return;
        if (out && out.lines) puzzle = Object.assign(out, {bug: b});
        else if (out && out.taken) msg = `${esc(out.taken)} caught that one first! Find another.`;
        else if (out && out.error) msg = esc(out.error);
        buildRoomButtons();
      });
    }
    buildRoomButtons();
  }
  function look(mine) {
    if (typeof atHome === "function" && atHome()) return;
    const st = roomStage.state, places = st.places || ["park"];
    st.wild = list();
    if (!hello && list().some(b => !b.caught)) {        // once a day on each computer: they're out there
      hello = true;
      const key = `pixelWildHello:${me}:${new Date().toDateString()}`;
      try { if (!localStorage.getItem(key)) { localStorage.setItem(key, "1"); setTimeout(() => banner(`🐞 ${list().length} wild bugs are hiding today!<small>Walk onto one to catch it for your 🫙 jar</small>`, 4000), 6000); } } catch (_) {}
    }
    const free = roomPane !== "chest" && !inRound();
    const i = PalHang.wildAt(places, mine.x, mine.y, st.wild);
    if (i >= 0 && !(src === "wild" && i === open) && free) return start("wild", i);
    const k = PalHang.wildAt(places, mine.x, mine.y, swarmBugs());
    if (k >= 0 && !(src === "swarm" && swarmBugs()[k].id === open) && free && (roomPane !== "bugwild" || good || done)) return start("swarm", swarmBugs()[k].id);
    if (roomPane === "bugwild" && open >= 0) {
      const b = bugNow(), at = b ? places.indexOf(b.place) : -1;
      if (!b || at < 0 || Math.abs(mine.x - (at * PalStage.W + b.x)) > 50 || Math.abs(mine.y - b.deep) > .3) leave();
    } else if (i < 0 && k < 0) open = -1;
  }
  function leave() {
    open = -1;
    if (roomPane === "bugwild") { roomPane = "do"; buildRoomButtons(); }
  }
  function pane(box) {
    const b = bugNow();
    box.classList.add("games-pane");
    if (!b) { box.innerHTML = msg ? `<p class="race-msg">${msg}</p><button class="wide" data-wild-leave="1">← Back</button>` : ""; return; }
    const swarm = src === "swarm", caught = swarm ? done : b.caught;
    const lines = swarm ? puzzle && puzzle.lines : b.lines, goal = swarm ? puzzle && puzzle.goal : b.goal;
    const left = swarm ? swarmBugs().length : list().filter(x => !x.caught).length;
    let html = `<div class="chest-head"><span class="chest-icon bug-wiggle" aria-hidden="true">${b.emoji}</span>
      <div><h4>${caught ? "You caught it!" : `${swarm ? "A swarm" : "A wild"} ${esc(b.name)}!`}</h4><small>${caught ? `${left} ${swarm ? "more in the swarm" : `wild bug${left === 1 ? "" : "s"} left today`}` : b.by ? `🛠️ Made by ${esc(b.by)}!` : "It's hiding in this code"}</small></div>
      <button data-wild-leave="1">← Leave</button></div>`;
    if (caught) {
      html += `<p class="race-msg good said">${msg || "🫙 It's in your jar!"}</p>` +
        (swarm && left ? `<p class="me-note">🐞 Walk onto another bug to catch it!</p>` : "") +
        `<button class="wide" data-bug-jar="${esc(b.kind)}"><span>🫙</span>See it in my Bug jar</button>`;
    } else if (!lines) {
      html += `<p class="me-note">${msg || "👀 Looking..."}</p>`;
    } else {
      if (goal) html += `<p class="wild-goal">🎯 The code should: <b>${esc(goal)}</b></p>`;
      html += `<p class="me-note"><b>${fixes ? "2. Which fix gets rid of it?" : "1. Tap the line with the bug."}</b></p>`;
      html += `<div class="wild-code">${lines.map((l, n) => `<button class="wild-line${n === where ? " hiding" : ""}${fixes && n === where ? " picked" : ""}" data-wild-line="${n}"${fixes ? " disabled" : ""}><i>${n + 1}</i><code>${esc(l)}</code>${n === where && !fixes ? `<b class="bug-wiggle">${b.emoji}</b>` : ""}</button>`).join("")}</div>`;
      if (fixes) html += `<div class="wild-fixes">${fixes.map(f => `<button class="wild-fix" data-wild-fix="${esc(f)}"><pre>${esc(f)}</pre></button>`).join("")}</div>`;
      if (msg) html += `<p class="race-msg${good ? " good" : ""}">${msg}</p>`;
      else html += `<p class="me-note">💡 ${esc(b.what)}</p>`;
    }
    box.innerHTML = html;
  }
  async function send(more) {
    const b = bugNow();
    if (!b) return;
    const out = src === "swarm" ? await tap("swarm", Object.assign({bug: b.id}, more)) : await tap("bugwild", Object.assign({i: b.i}, more));
    if (!out || out.error) { msg = esc(out && out.error || "Couldn't reach the Hang out. Try again."); good = false; buildRoomButtons(); return; }
    if (out.taken) { msg = `${esc(out.taken)} caught that one first! Find another.`; good = false; done = false; buildRoomButtons(); return; }
    if (!out.right) {
      msg = esc(out.hint); good = false;
      if (out.where !== undefined) { where = out.where; msg += " 🔦 Look where the bug is sitting!"; }
      PalStage.SFX.play("boing");
    } else if (out.caught) {
      if (src === "wild") b.caught = true;
      else { done = true; if (puzzle) puzzle.bug = b; }
      if (out.bug) { S.bugs = S.bugs || {}; S.bugs[out.bug.key] = out.bug.count; Bugs.paint(); }
      msg = `${b.emoji} ${out.bug && out.bug.new ? "<b>NEW!</b> " : ""}Caught! ${out.paid ? `+${out.paid} 🪙` : ""}`;
      good = true;
      PalStage.SFX.play("fanfare");
      Joy.party(70);
      if (out.badges && out.badges.length) showRewards({badges: out.badges});
    } else {
      fixes = out.fixes; where = more.line; good = !out.wrong_fix;
      msg = out.wrong_fix ? esc(out.hint) : "✅ Yes! That's the line.";
      PalStage.SFX.play(out.wrong_fix ? "boing" : "chime");
    }
    buildRoomButtons();
  }
  // 🐞 The swarm: its bar on the picture, kept up from each poll and each event.
  function swarm(sw) {
    if (!roomStage) return;
    roomStage.state.swarm = sw || null;
    let bar = document.getElementById("swarmBar");
    if (!bar) {
      bar = document.createElement("div");
      bar.id = "swarmBar";
      $("roomHost").appendChild(bar);
    }
    bar.hidden = !sw || (typeof atHome === "function" && atHome());
    if (sw) bar.innerHTML = sw.done ? `🫙 Swarm caught! <b>${sw.of} / ${sw.of}</b>` : `🐞 Bug swarm: <b>${sw.caught} / ${sw.of}</b> caught · ${Math.floor(sw.left / 60)}:${String(sw.left % 60).padStart(2, "0")}`;
    if (src === "swarm" && roomPane === "bugwild" && !done && open >= 0 && !swarmBugs().some(b => b.id === open)) {
      msg = "Someone caught that one first! Find another."; puzzle = null; buildRoomButtons();
    }
  }
  function swarmEvent(e, you) {
    swarm(e.swarm);
    if (e.started) banner(`🐞 BUG SWARM!<small>Walk onto a bug to catch it. Catch them all together!</small>`, 5000, true);
    else if (e.done) { banner(`🫙 The class caught the whole swarm!<small>Everyone who caught one gets a bonus 🪙</small>`, 5000, true); Joy.party(160); PalStage.SFX.play("fanfare"); }
    else if (e.gone) banner(`🐞 The swarm flew away!<small>The class caught ${e.caught || 0}</small>`, 3500);
  }
  document.addEventListener("click", e => {
    const b = e.target.closest("[data-wild-line], [data-wild-fix], [data-wild-leave]");
    if (!b || b.disabled) return;
    if (b.dataset.wildLeave) leave();
    else if (b.dataset.wildLine !== undefined) send({line: +b.dataset.wildLine});
    else send({line: where, fix: b.dataset.wildFix});
  });
  return {look, pane, leave, swarm, swarmEvent};
})();
