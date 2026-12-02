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
    $("bugSheet").hidden = false;
    const f = $("bugBook").querySelector(".focus");
    if (f) f.scrollIntoView({block: "center"});
  }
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
  let open = -1, fixes = null, msg = "", where = -1, good = false;
  const list = () => S && S.hang && S.hang.wild || [];
  let hello = false;
  function look(mine) {
    if (typeof atHome === "function" && atHome()) return;
    const st = roomStage.state, places = st.places || ["park"];
    st.wild = list();
    if (!hello && list().some(b => !b.caught)) {        // once a day on each computer: they're out there
      hello = true;
      const key = `pixelWildHello:${me}:${new Date().toDateString()}`;
      try { if (!localStorage.getItem(key)) { localStorage.setItem(key, "1"); setTimeout(() => banner(`🐞 ${list().length} wild bugs are hiding today!<small>Walk onto one to catch it for your 🫙 jar</small>`, 4000), 6000); } } catch (_) {}
    }
    const i = PalHang.wildAt(places, mine.x, mine.y, st.wild);
    if (i >= 0 && i !== open && roomPane !== "chest" && !inRound()) {
      open = i; fixes = null; msg = ""; where = -1; good = false;
      roomPane = "bugwild"; artArmed = furnArmed = buyArmed = null;
      buildRoomButtons();
      PalStage.SFX.play("ding");
      return;
    }
    if (roomPane === "bugwild" && open >= 0) {
      const b = list()[open], at = b ? places.indexOf(b.place) : -1;
      if (!b || at < 0 || Math.abs(mine.x - (at * PalStage.W + b.x)) > 50 || Math.abs(mine.y - b.deep) > .3) leave();
    } else if (i < 0) open = -1;
  }
  function leave() {
    open = -1;
    if (roomPane === "bugwild") { roomPane = "do"; buildRoomButtons(); }
  }
  function pane(box) {
    const b = list()[open];
    box.classList.add("games-pane");
    if (!b) { box.innerHTML = ""; return; }
    const left = list().filter(x => !x.caught).length;
    let html = `<div class="chest-head"><span class="chest-icon bug-wiggle" aria-hidden="true">${b.emoji}</span>
      <div><h4>${b.caught ? `You caught it!` : `A wild ${esc(b.name)}!`}</h4><small>${b.caught ? `${left} wild bug${left === 1 ? "" : "s"} left today` : `It's hiding in this code`}</small></div>
      <button data-wild-leave="1">← Leave</button></div>`;
    if (b.caught) {
      html += `<p class="race-msg good said">${msg || "🫙 It's in your jar!"}</p>` +
        `<button class="wide" data-bug-jar="${esc(b.kind)}"><span>🫙</span>See it in my Bug jar</button>`;
    } else {
      if (b.goal) html += `<p class="wild-goal">🎯 The code should: <b>${esc(b.goal)}</b></p>`;
      html += `<p class="me-note"><b>${fixes ? "2. Which fix gets rid of it?" : "1. Tap the line with the bug."}</b></p>`;
      html += `<div class="wild-code">${b.lines.map((l, n) => `<button class="wild-line${n === where ? " hiding" : ""}${fixes && n === where ? " picked" : ""}" data-wild-line="${n}"${fixes ? " disabled" : ""}><i>${n + 1}</i><code>${esc(l)}</code>${n === where && !fixes ? `<b class="bug-wiggle">${b.emoji}</b>` : ""}</button>`).join("")}</div>`;
      if (fixes) html += `<div class="wild-fixes">${fixes.map(f => `<button class="wild-fix" data-wild-fix="${esc(f)}"><pre>${esc(f)}</pre></button>`).join("")}</div>`;
      if (msg) html += `<p class="race-msg${good ? " good" : ""}">${msg}</p>`;
      if (!msg) html += `<p class="me-note">💡 ${esc(b.what)}</p>`;
    }
    box.innerHTML = html;
  }
  async function send(more) {
    const b = list()[open];
    if (!b) return;
    const out = await tap("bugwild", Object.assign({i: b.i}, more));
    if (!out || out.error) { msg = esc(out && out.error || "Couldn't reach the Hang out. Try again."); good = false; buildRoomButtons(); return; }
    if (!out.right) {
      msg = esc(out.hint); good = false;
      if (out.where !== undefined) { where = out.where; msg += " 🔦 Look where the bug is sitting!"; }
      PalStage.SFX.play("boing");
    } else if (out.caught) {
      b.caught = true;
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
  document.addEventListener("click", e => {
    const b = e.target.closest("[data-wild-line], [data-wild-fix], [data-wild-leave]");
    if (!b || b.disabled) return;
    if (b.dataset.wildLeave) leave();
    else if (b.dataset.wildLine !== undefined) send({line: +b.dataset.wildLine});
    else send({line: where, fix: b.dataset.wildFix});
  });
  return {look, pane, leave};
})();
