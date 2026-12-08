// 📖 Read my code: each line of the student's code beside plain words for what it does.
// Only lines it is sure about get words; the rest stay quiet. For kids who can type a line but
// can't yet say what it does. SHORT, the words under each chip, lives here so the 📄 weekly pages can use it too.
// The short line under each chip (pixel_page.js) and 📖's words for a command: what it does, in a few plain words, so nobody has to hover.
const SHORT = {
  wave: "👋 waves", dance: "💃 dances", cheer: "🙌 cheers", feel: "🙂 changes its face", say: "💬 talks",
  right: "➡️ walks right", left: "⬅️ walks left", jump: "⬆️ jumps", spin: "🌀 spins", wait: "⏳ waits",
  put: "⭐ puts a thing", take: "✋ picks it up", touching: "👀 on it?",
  hearts: "💗 hearts", stars: "⭐ stars", confetti: "🎉 confetti", grow: "🔼 gets bigger", shrink: "🔽 gets smaller",
  shake: "〰️ wobbles", look: "👀 moves its eyes", clicks: "🖱️ how many clicks", x: "📍 where it stands",
  scene: "🏞️ changes the place", sound: "🔔 plays a sound", note: "🎵 sings a note", wear: "👑 puts something on",
  rain: "🌧️ rain", snow: "❄️ snow", friend: "🐱 brings a friend", friend_say: "💬 friend talks",
  friend_jump: "⬆️ friend jumps", bye: "👋 friend leaves", hide: "🫥 disappears", appear: "✨ comes back",
  pet: "🐶 brings a pet", pet_trick: "🐾 pet does a trick",
};
const ReadCode = (() => {
  const sheet = document.createElement("section");
  sheet.id = "readCodeSheet";
  sheet.className = "sheet";
  sheet.setAttribute("role", "dialog");
  sheet.setAttribute("aria-modal", "true");
  sheet.setAttribute("aria-label", "My code in words");
  sheet.hidden = true;
  document.body.appendChild(sheet);

  const OPS = [[/\s*==\s*/g, " is "], [/\s*!=\s*/g, " is not "], [/\s*>=\s*/g, " is at least "], [/\s*<=\s*/g, " is at most "],
               [/\s*>\s*/g, " is more than "], [/\s*<\s*/g, " is less than "]];
  const test = c => OPS.reduce((t, [re, to]) => t.replace(re, to), c.trim());
  function value(v) {
    v = v.trim();
    if (/^-?\d+(\.\d+)?$/.test(v)) return `the number ${v}`;
    if (/^"[^"]*"$|^'[^']*'$/.test(v)) return `the words ${v}`;
    if (/^f"[^"]*"$/.test(v)) return `the words ${v.slice(1)} with the { } filled in`;
    if (v === "True" || v === "False") return v;
    if (v === "[]") return "an empty list";
    if (/^\[.*\]$/.test(v)) return "a list";
    if (v === "{}") return "an empty card";
    if (/^\{.*\}$/.test(v)) return "a card";
    if (/^\w+$/.test(v)) return `what's in ${v}`;
    return `what ${v} works out to`;
  }
  const plus = (name, by) => /^\d+$/.test(by) ? `➕ ${name} gets ${by} bigger` : `➕ ${name} gets ${by} added on`;
  function words(line, mine) {
    const l = line.trim();
    let m;
    if (!l) return "";
    if (l.startsWith("#")) return "📝 a note for people: Python skips it";
    if ((m = l.match(/^for (\w+) in range\((\d+)\):$/))) return `🔁 do the lines pushed in under this ${m[2]} times`;
    if ((m = l.match(/^for (\w+) in range\((\d+), *(\d+)\):$/))) return `🔁 ${m[1]} counts from ${m[2]} up to ${+m[3] - 1}, doing the lines under this each time`;
    if ((m = l.match(/^for (\w+) in (.+):$/))) return `🔁 for each thing in ${m[2]}: call it ${m[1]} and do the lines under this`;
    if ((m = l.match(/^while (.+):$/))) return `🔁 keep doing the lines under this while ${test(m[1])}`;
    if ((m = l.match(/^if (.+):$/))) return `❓ only if ${test(m[1])}: do the lines under this`;
    if ((m = l.match(/^elif (.+):$/))) return `❓ if not, but ${test(m[1])}: do the lines under this`;
    if (l === "else:") return "↪️ otherwise: do the lines under this";
    if ((m = l.match(/^def (\w+)\(\):$/))) return `🧩 a new command called ${m[1]}(): the lines under this are what it does`;
    if ((m = l.match(/^def (\w+)\((.+)\):$/))) return `🧩 a new command called ${m[1]}(), that needs ${m[2]}: the lines under this are what it does`;
    if (l === "break") return "⏹️ stop the loop now";
    if (l === "pass") return "nothing here yet";
    if ((m = l.match(/^return (.+)$/))) return `↩️ give back ${value(m[1])}`;
    if ((m = l.match(/^(\w+) \+= (.+)$/))) return plus(m[1], m[2]);
    if ((m = l.match(/^(\w+) = (\w+) \+ (.+)$/)) && m[1] === m[2]) return plus(m[1], m[3]);
    if ((m = l.match(/^(\w+) -= (\d+)$/))) return `➖ ${m[1]} gets ${m[2]} smaller`;
    if ((m = l.match(/^(\w+)\.append\((.+)\)$/))) return `➕ put ${value(m[2]).replace(/^what (.+) works out to$/, "$1")} on the end of the list ${m[1]}`;
    if ((m = l.match(/^(\w+) = (.+)$/))) return `🏷️ ${m[1]} now holds ${value(m[2])}`;
    if ((m = l.match(/^say\((.+)\)$/))) return `💬 your pal says ${/^f["']/.test(m[1]) ? `${m[1].slice(1)} with the { } filled in` : /^["']/.test(m[1]) ? m[1] : `what's in ${m[1]}`}`;
    if ((m = l.match(/^(\w+)\((.*)\)$/))) {
      if (mine.has(m[1])) return `▶️ do your own command ${m[1]}()`;
      if (SHORT[m[1]]) {
        const by = /^\d+$/.test(m[2]) && m[2] !== "1" && /walks|waits/.test(SHORT[m[1]]) ? ` (${m[2]}${/waits/.test(SHORT[m[1]]) ? " seconds" : " steps"})` : "";
        return `${/^friend|^bye/.test(m[1]) ? "" : "your pal "}${SHORT[m[1]]}${by}`;
      }
    }
    return "";
  }
  function open() {
    const code = $("code").value, mine = new Set([...code.matchAll(/^\s*def (\w+)\(/gm)].map(m => m[1]));
    const rows = code.split("\n").map((line, i) => ({n: i + 1, line, says: words(line, mine)})).filter(r => r.line.trim());
    sheet.innerHTML = `<div class="panel sheet-card rc-card">
      <div class="shelf-head"><h2>📖 My code in words</h2><button class="btn" data-rc-close="1">Close</button></div>
      ${rows.length ? `<table class="rc-rows">${rows.map(r => `<tr><td class="rc-n">${r.n}</td><td><code>${esc(r.line)}</code></td>
        <td class="rc-says">${r.says ? esc(r.says) : ""}</td></tr>`).join("")}</table>
        <p class="rc-note">The lines pushed in (with spaces in front) belong to the line above them that ends in <code>:</code></p>`
        : `<p>Write some code first, then I can read it to you.</p>`}</div>`;
    sheet.hidden = false;
    if (typeof easyReadCard === "function") easyReadCard(rows.map(r => r.says).filter(Boolean).join(". "));
  }
  sheet.addEventListener("click", e => { if (e.target.closest("[data-rc-close]")) sheet.hidden = true; });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && !sheet.hidden) sheet.hidden = true; });
  return {open, words};
})();
