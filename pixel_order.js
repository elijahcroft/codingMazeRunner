// 🧩 Lines in order: the mission's lines, shuffled. Tap them into order, push the ones inside a
// loop or an if in with ⇥, then ▶ Try it puts the code in the box and runs the show as usual
// (same stars). For students who freeze at the keyboard: offered from the start at the 🐢 gentle
// pace, and to everyone after 2 misses in a row on a mission. Away from 🐢 gentle, one spare line
// that doesn't belong is mixed in, so it's still a puzzle and not a free answer.
const LinesOrder = (() => {
  const sheet = document.createElement("section");
  sheet.id = "orderSheet";
  sheet.className = "sheet";
  sheet.setAttribute("role", "dialog");
  sheet.setAttribute("aria-modal", "true");
  sheet.setAttribute("aria-label", "Put the lines in order");
  sheet.hidden = true;
  document.body.appendChild(sheet);
  let pool = [], placed = [];         // {id, text, depth}
  let tried = false;                  // the next show is one from the puzzle (counted for the teacher)

  function shuffle(list) {
    const out = list.slice();
    for (let i = out.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [out[i], out[j]] = [out[j], out[i]]; }
    return out.length > 1 && out.every((x, i) => x === list[i]) ? out.slice(1).concat(out[0]) : out;   // never already in order
  }
  const SWAP = ["jump", "wave", "dance", "cheer", "hearts", "confetti"];
  /** 🧩 One line that doesn't belong: a real line with its number changed, or its command swapped. */
  function spareLine(lines) {
    const real = new Set(lines.map(l => l.trim()));
    for (const l of lines.map(x => x.trim()).sort(() => Math.random() - .5)) {
      const n = l.match(/\b(\d+)\b/);
      const tries = n ? [String(+n[1] > 2 ? +n[1] - 2 : +n[1] + 2)].map(v => l.slice(0, n.index) + v + l.slice(n.index + n[1].length))
        : SWAP.filter(w => new RegExp(`^${w}\\(\\)$`).test(l)).length ? SWAP.map(w => `${w}()`) : [];
      const pick = tries.find(t => !real.has(t));
      if (pick) return pick;
    }
    return null;
  }
  let spare = null;
  function open() {
    const lines = view.coach.map(c => c[0]).filter(l => l.trim());
    spare = S.pace === "gentle" ? null : spareLine(lines);       // 🐢 gentle: no spare line
    pool = shuffle([...lines.map((l, i) => ({id: i, text: l.trim(), depth: 0})), ...(spare ? [{id: -1, text: spare, depth: 0}] : [])]);
    placed = [];
    paint();
    sheet.hidden = false;
  }
  const code = () => placed.map(p => "    ".repeat(p.depth) + p.text).join("\n");
  function paint() {
    sheet.innerHTML = `<div class="panel sheet-card order-card">
      <div class="shelf-head"><h2>🧩 Put the lines in order</h2><button class="btn" data-or-close="1">Close</button></div>
      <p class="order-job">${esc($("job").textContent || "")}</p>
      <div class="order-cols">
        <div><h3>👆 Tap the next line</h3>${spare ? `<p class="order-note">⚠️ One line doesn't belong! Read the job, and leave that one out.</p>` : ""}${pool.map(p => `<button class="order-tile" data-or-take="${p.id}"><code>${esc(p.text)}</code></button>`).join("") || `<p class="order-note">All in! Check the pushed-in lines, then try it.</p>`}${spare && pool.length === 1 ? `<p class="order-note">Is the line left over the one that doesn't belong?</p>` : ""}</div>
        <div><h3>💻 Your code</h3>${placed.map((p, i) => `<div class="order-row"><span class="order-n">${i + 1}</span>
            <button class="order-in" data-or-out="${i}" ${p.depth ? "" : "disabled"} aria-label="Pull line ${i + 1} out">⇤</button>
            <button class="order-in" data-or-in="${i}" ${p.depth >= 3 ? "disabled" : ""} aria-label="Push line ${i + 1} in">⇥</button>
            <code style="padding-left:${p.depth * 1.6}em">${esc(p.text)}</code>
            <button class="order-x" data-or-back="${i}" aria-label="Take line ${i + 1} back">✕</button></div>`).join("") || `<p class="order-note">Tap a line on the left to start.</p>`}</div>
      </div>
      <p class="order-note">A line ending in <code>:</code> needs the lines under it pushed in with ⇥.</p>
      <p><button class="btn main" data-or-try="1" ${pool.length > (spare ? 1 : 0) ? "disabled" : ""}>▶ Try it</button></p></div>`;
  }
  sheet.addEventListener("click", e => {
    const b = e.target.closest("button");
    if (!b || b.disabled) return;
    const d = b.dataset;
    if (d.orClose) { sheet.hidden = true; return; }
    if (d.orTake !== undefined) {
      const item = pool.find(p => p.id === +d.orTake), last = placed[placed.length - 1];
      pool = pool.filter(p => p !== item);
      item.depth = last ? last.depth + (last.text.endsWith(":") ? 1 : 0) : 0;     // a help: under a : it starts pushed in
      placed.push(item);
    } else if (d.orBack !== undefined) {
      const [item] = placed.splice(+d.orBack, 1);
      item.depth = 0;
      pool.push(item);
    } else if (d.orIn !== undefined) placed[+d.orIn].depth++;
    else if (d.orOut !== undefined) placed[+d.orOut].depth--;
    else if (d.orTry) {
      sheet.hidden = true;
      coachWay = "own";            // their own code now: the typing guide steps aside
      setCode(code());
      saveCode();
      paintCoach();
      tried = true;
      runShow();
      return;
    }
    paint();
  });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && !sheet.hidden) sheet.hidden = true; });
  /** Whether to offer it on this mission now. */
  function offer() {
    return !!(view && mode && !view.free && view.coach && view.coach.length >= 2 && !fixOn && !remixOn
              && (S.pace === "gentle" || missStreak >= 2));
  }
  /** True once after ▶ Try it, for the run it starts. */
  function take() { const was = tried; tried = false; return was; }
  return {open, offer, take};
})();
