// Pixel Pals: the joy layer. Little rewards that make doing things feel good:
//   ⭐ a level ring in the top bar that every coin fills (spending never empties it),
//   🎉 a LEVEL UP! card with the student's own pal, and a 🎡 prize wheel for each level,
//   🪙 coins that fly from where you clicked into your coin counter,
//   🎨 a soft bell for each square you paint, and pixel confetti for a finished picture
//   (or a little burst from one spot, like an egg you tap),
//   ⚡ and a countdown while the teacher's Double coins is on.
// It loads right after stage.js, and only uses the other scripts' names (S, me, post, showStars,
// paintCoins...) once the page is running, so they can call Joy from anywhere.
// The wheel's slots must match pixel.py SPIN_SLOTS, in the same order.
"use strict";

const Joy = (() => {
  const SLOTS = [["🪙", "10", "#ffd93b"], ["🎁", "Gift", "#ff8fc7"], ["🪙", "20", "#7ab8ff"], ["🪙", "15", "#35d0bd"],
                 ["🥚", "Egg", "#c5a3ff"], ["🪙", "25", "#ffa95c"], ["💰", "50!", "#ff5fa2"], ["🪙", "30", "#8fe07a"]];
  const SFX = PalStage.SFX;
  // ⭐ What a name tag looks like from each level (pixel_stage.js TAG_TIERS draws them).
  const TIERS = {5: "a ✨ gold name tag", 10: "a 🌈 rainbow name tag", 20: "a 🌌 galaxy name tag"};
  const calm = () => PalStage.calm;
  const shown = el => !!el && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== "hidden";
  const el = (tag, cls, html = "") => { const e = document.createElement(tag); if (cls) e.className = cls; e.innerHTML = html; return e; };

  // ---- Where the last click was: coins fly out from there ----------------------------
  let lastTap = {x: 0, y: 0, at: -1e9};
  addEventListener("pointerdown", e => { lastTap = {x: e.clientX, y: e.clientY, at: performance.now()}; }, true);
  const from = () => performance.now() - lastTap.at < 2500 ? lastTap : {x: innerWidth / 2, y: innerHeight / 2};

  // ---- ⭐ The level ring ----------------------------------------------------------------
  let lv = null, waitingLevel = 0, fromLevel = 0;
  const badge = document.getElementById("lvBadge");
  function paintRing() {
    if (!badge || !lv) return;
    badge.hidden = false;
    badge.querySelector("b").textContent = lv.level;
    badge.style.setProperty("--p", Math.round(lv.into / lv.need * 100));
    badge.classList.toggle("spin-ready", lv.spins > 0);
    badge.title = lv.spins > 0 ? "A prize wheel spin is waiting! Click me." : `Level ${lv.level}. ${lv.need - lv.into} more coins to level ${lv.level + 1}.`;
    badge.setAttribute("aria-label", badge.title);
  }
  function sync(next) {
    if (!next || typeof next.level !== "number") return;
    const was = lv;
    if (was && (next.level < was.level || (next.level === was.level && next.into < was.into))) return;     // an older answer
    lv = next;
    if (was && next.level > was.level) {
      if (!fromLevel) fromLevel = was.level;                   // the level they were at when the last card was up
      waitingLevel = next.level;
      badge && badge.style.setProperty("--p", 100);          // fill up all the way first...
      setTimeout(paintRing, calm() ? 0 : 700);                 // ...then start the new level's ring
    } else {
      if (!was && next.spins > 0) waitingLevel = -1;           // a spin left from last time: say hello with it
      paintRing();
    }
    if (was && next.into > was.into && next.level === was.level) pop(badge);
  }
  function pop(target) {
    if (!target || calm()) return;
    target.classList.remove("joy-pop"); void target.offsetWidth; target.classList.add("joy-pop");
  }
  badge && badge.addEventListener("click", () => {
    SFX.wake();
    if (!lv) return;
    if (lv.spins > 0) { openCard(false); return; }
    const goal = Math.ceil((lv.level + 1) / 5) * 5;        // the next big one: a golden wheel (pixel.py SPIN_GOLDEN_EVERY), maybe a new tag
    const road = typeof Prizes !== "undefined" && S && S.hang && S.hang.road && S.hang.road.find(([at]) => at > lv.level);      // ⭐ the next thing on the Level road
    floatText(`⭐ Level ${lv.level} · ${lv.need - lv.into} more 🪙 to level ${lv.level + 1}${road ? `\nLevel ${road[0]}: 🎁 ${Prizes.item(road[1]).name}` : ""}\nLevel ${goal}: 🌟 golden wheel${TIERS[goal] ? ` + ${TIERS[goal]}` : ""}!`, badge, "joy-float-tip");
    SFX.play("click");
  });

  // ---- Something else on screen? Then the level up waits its turn ---------------------
  function busy() {
    if (document.querySelector(".sheet:not([hidden]), .daily-shake, .quiz-sheet, .unlock-sheet") || card.isConnected || typeof Quest !== "undefined" && Quest.pending()) return true;     // 🔮 a quiz answer can level up: wait till it's closed
    for (const id of ["giftCard", "hangNews"]) { const e = document.getElementById(id); if (e && !e.hidden) return true; }
    if (typeof chestBusy === "function" && !document.getElementById("hangView").hidden && chestBusy()) return true;     // coding in the Hang out: it waits till the code works
    if (document.querySelector('nav [data-view="stage"].on')) return true;     // 💻 coding: the win card says it, and the ⭐ ring waits to be tapped
    if (document.querySelector('nav [data-view="arcade"].on')) return true;    // 🕹️ making or playing a game: the wheel never covers it
    if (document.querySelector('nav [data-view="bake"].on')) return true;      // 🎂 baking: nor a cake. It waits till they leave the Bakery
    const game = typeof currentGame === "function" && currentGame();
    if (game && (game.joined || []).includes(roomInfo.you)) return true;      // in a game: its lobby, round and results come first
    if (typeof welcomeUntil !== "undefined" && performance.now() < welcomeUntil + 1500) return true;     // the Hang out's hello first
    const app = document.getElementById("app");
    return !app || app.hidden;
  }
  const inHang = () => { const h = document.getElementById("hangView"); return !!h && !h.hidden; };
  setInterval(() => {
    if (!waitingLevel || !lv || lv.spins <= 0 || busy()) return;
    if (!inHang()) { openCard(waitingLevel > 0); return; }
    // 🎉 In the Hang out the wheel never covers the room: a short banner, and the ⭐ ring waits to be tapped.
    if (waitingLevel > 0 && typeof banner === "function") banner(`⭐ Level ${lv.level}!<small>Tap ⭐ at the top to spin</small>`, 3000, true);
    waitingLevel = 0;
    pop(badge);
  }, 700);

  // ---- 🎉 LEVEL UP! and the 🎡 wheel -----------------------------------------------------
  const card = el("div", "joy-sheet");
  card.setAttribute("role", "dialog");
  card.setAttribute("aria-modal", "true");
  card.setAttribute("aria-label", "Level up");
  let turning = false, angle = 0;
  function palCanvas() {
    const cv = document.createElement("canvas");
    try {
      const d = (S.drawings || []).find(x => x.key === S.pal) || S.pip, f = PixelArt.decode(d.frames[0]);
      cv.width = cv.height = d.size;
      const g = cv.getContext("2d");
      f.forEach((n, i) => { if (n >= 0) { g.fillStyle = d.palette[n]; g.fillRect(i % d.size, Math.floor(i / d.size), 1, 1); } });
    } catch (_) { cv.width = cv.height = 1; }
    cv.className = "joy-pal";
    return cv;
  }
  // ⭐ What the Level road (pixel_items.py) gives at this level, and what comes next.
  function roadHtml() {
    if (typeof Prizes === "undefined" || !S || !S.hang || !S.hang.road) return "";
    const won = S.hang.road.filter(([at]) => at > (fromLevel || lv.level - 1) && at <= lv.level), next = S.hang.road.find(([at]) => at > lv.level);
    Prizes.roadWon(won.map(([, key]) => key));
    return won.map(([, key]) => `<p class="joy-road won"><canvas data-prizepic="${key}"></canvas><b>🎁 You won: ${Prizes.item(key).name}!</b></p>`).join("") +
      (next ? `<p class="joy-road"><canvas data-prizepic="${next[1]}"></canvas><span>Level ${next[0]} wins: <b>${Prizes.item(next[1]).name}</b></span></p>` : "");
  }
  function openCard(levelUp) {
    waitingLevel = 0;
    if (card.isConnected || !lv) return;
    const gold = !!lv.golden;             // 🌟 every 5th level's spin: coins are doubled
    card.classList.toggle("joy-golden", gold);
    card.innerHTML = `<div class="joy-rays" aria-hidden="true"></div><div class="joy-card"><button class="joy-x joy-close" aria-label="Close">✕</button>
      ${levelUp ? `<p class="joy-word">${[..."LEVEL UP!"].map((c, i) => `<span style="animation-delay:${i * 60}ms">${c === " " ? "&nbsp;" : c}</span>`).join("")}</p>` : `<p class="joy-word small">🎡 Prize wheel!</p>`}
      <div class="joy-hero"><span class="joy-star"><b>${lv.level}</b></span></div>
      ${levelUp && TIERS[lv.level] ? `<p class="joy-tier">🏷️ New: ${TIERS[lv.level]} in the Hang out!</p>` : ""}
      <p class="joy-say">${levelUp ? `Your pal is level ${lv.level}! Spin the wheel for a prize.` : `You have ${lv.spins === 1 ? "a spin" : lv.spins + " spins"} waiting. Every spin wins something!`}</p>
      ${levelUp ? roadHtml() : ""}
      <p class="joy-gold-note">🌟 GOLDEN WHEEL! Coins x2! 🌟</p>
      <div class="joy-wheel-box"><canvas class="joy-wheel" width="520" height="520"></canvas><i class="joy-pointer" aria-hidden="true"></i></div>
      <p class="joy-prize" role="status"></p>
      <div class="joy-do"><button class="btn main joy-go">🎡 Spin!</button></div></div>`;
    card.querySelector(".joy-hero").prepend(palCanvas());
    if (typeof Prizes !== "undefined") Prizes.paint(card);
    fromLevel = 0;
    document.body.appendChild(card);
    drawWheel(card.querySelector(".joy-wheel"), angle, gold);
    card.querySelector(".joy-go").addEventListener("click", spin);
    if (levelUp) { SFX.play("levelup"); party(); }
    else SFX.play("gift");
    setTimeout(() => { const b = card.querySelector(".joy-go"); b && b.focus(); }, 50);
  }
  function closeCard() {
    if (turning) return;      // the wheel finishes first
    card.remove();
    SFX.play("click");
  }
  card.addEventListener("click", e => { if (e.target.closest(".joy-close")) closeCard(); });
  addEventListener("keydown", e => { if (e.key === "Escape" && card.isConnected) closeCard(); });

  function drawWheel(cv, turn, gold = false) {
    const g = cv.getContext("2d"), R = cv.width / 2, n = SLOTS.length, step = Math.PI * 2 / n;
    g.clearRect(0, 0, cv.width, cv.height);
    g.save();
    g.translate(R, R);
    g.rotate(turn);
    SLOTS.forEach(([icon, word, ink], i) => {
      const a = -Math.PI / 2 + i * step;          // slot 0 starts at the top and they go clockwise
      g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, R - 10, a, a + step); g.closePath();
      g.fillStyle = ink; g.fill();
      g.lineWidth = 6; g.strokeStyle = "#1b1530"; g.stroke();
      g.save();
      g.rotate(a + step / 2 + Math.PI / 2);
      g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#1b1530";
      g.font = "52px system-ui, sans-serif"; g.fillText(icon, 0, -R * .66);
      g.font = "900 38px ui-rounded, system-ui, sans-serif"; g.fillText(gold ? word.replace(/\d+/, n => n * 2) : word, 0, -R * .4);
      g.restore();
    });
    g.restore();
    // pixel bulbs round the edge, and the hub
    g.lineWidth = 10; g.strokeStyle = "#1b1530"; g.beginPath(); g.arc(R, R, R - 8, 0, Math.PI * 2); g.stroke();
    for (let i = 0; i < 24; i++) {
      const a = i / 24 * Math.PI * 2;
      g.fillStyle = (i + Math.floor(performance.now() / (gold ? 90 : 160))) % 2 ? "#fff6c9" : gold ? "#ff9a3c" : "#ffd93b";
      g.fillRect(R + Math.cos(a) * (R - 8) - 6, R + Math.sin(a) * (R - 8) - 6, 12, 12);
    }
    g.fillStyle = "#1b1530"; g.beginPath(); g.arc(R, R, 34, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#ffd93b"; g.beginPath(); g.arc(R, R, 22, 0, Math.PI * 2); g.fill();
  }

  async function spin() {
    if (turning) return;
    const go = card.querySelector(".joy-go");
    go.disabled = true;
    turning = true;
    let out = null;
    try { out = await post("/pixel/spin", {id: me}); } catch (_) {}
    if (!out || !out.ok) {
      turning = false;
      card.querySelector(".joy-prize").textContent = (out && out.error) || "The wheel is stuck! Try again in a moment.";
      go.disabled = false;
      return;
    }
    const n = SLOTS.length, step = Math.PI * 2 / n, slot = out.prize.slot;
    // Land the middle of the slot (give or take a little) under the pointer at the top.
    const land = -(slot + .5) * step + (Math.random() - .5) * step * .6;
    const start = angle, end = start - (start % (Math.PI * 2)) + Math.PI * 2 * (calm() ? 1 : 6) + land;
    const ms = calm() ? 600 : 4600, t0 = performance.now(), cv = card.querySelector(".joy-wheel"), gold = card.classList.contains("joy-golden");
    let lastSlot = -1;
    await new Promise(done => {
      const frame = now => {
        const t = Math.min(1, (now - t0) / ms), ease = 1 - Math.pow(1 - t, 4);
        angle = start + (end - start) * ease;
        drawWheel(cv, angle, gold);
        const under = Math.floor((((-angle) % (Math.PI * 2)) + Math.PI * 2) % (Math.PI * 2) / step);
        if (under !== lastSlot) { if (lastSlot >= 0) SFX.play("tick"); lastSlot = under; }
        if (t < 1) requestAnimationFrame(frame); else done();
      };
      requestAnimationFrame(frame);
    });
    turning = false;
    won(out);
  }

  function won(out) {
    const p = out.prize, big = p.kind !== "coins" || p.coins >= 30;
    let words = "";
    if (p.kind === "coins") words = (p.golden ? "🌟 x2! " : "") + (p.coins >= 50 ? `💰 JACKPOT! ${p.coins} coins! 💰` : `🪙 ${p.coins} coins!`);
    else if (p.kind === "wear") words = `🎁 ${esc(p.name)}! Put it on in 🧢 Me.`;
    else words = `🥚 A ${esc(p.name.toLowerCase())}! Hatch it in 🐾 Pets.`;
    const prize = card.querySelector(".joy-prize");
    prize.innerHTML = words;
    prize.classList.remove("joy-pop"); void prize.offsetWidth; prize.classList.add("joy-pop");
    SFX.play(big ? "jackpot" : "tada");
    party(big ? 140 : 70);
    // Tell the rest of the page.
    if (S && S.hang) {
      if (out.gifts) S.hang.gifts = out.gifts;
      if (out.eggs) S.hang.eggs = out.eggs;
      if (typeof out.coins === "number") S.hang.coins = out.coins;
    }
    if (S) S.lv = out.lv;
    sync(out.lv);
    if (typeof paintCoins === "function" && document.getElementById("coinCount")) {
      try { if (typeof coinsSeen !== "undefined") coinsSeen = S.hang.coins; paintCoins(); } catch (_) {}
    }
    if (typeof showStars === "function") showStars();
    if (typeof buildRoomButtons === "function" && typeof roomPane !== "undefined" && ["me", "pets", "shop"].includes(roomPane)) buildRoomButtons();
    const more = lv.spins;
    if (more > 0 && !!lv.golden !== card.classList.contains("joy-golden")) {      // the next spin is (or was) the golden one
      card.classList.toggle("joy-golden", !!lv.golden);
      drawWheel(card.querySelector(".joy-wheel"), angle, !!lv.golden);
    }
    card.querySelector(".joy-do").innerHTML = more > 0
      ? `<button class="btn main joy-go">🎡 Spin again! (${more} left)</button> <button class="btn joy-close">Later</button>`
      : `<button class="btn main joy-close">Yay! 🎉</button><small class="joy-next">Earn ${lv.need - lv.into} more 🪙 for level ${lv.level + 1}</small>`;
    const again = card.querySelector(".joy-go");
    if (again) again.addEventListener("click", spin);
    card.querySelector(".joy-do .btn.main").focus();
  }

  // ---- 🪙 Coins that fly into the counter ----------------------------------------------
  let coinsKnown = null;
  function coinsNow(total) {
    if (typeof total !== "number") return;
    const was = coinsKnown;
    coinsKnown = total;
    if (was !== null && total > was) {
      coins(total - was, was);
      const hundred = Math.floor(total / 100) * 100;            // 💰 past a round hundred: say so
      if (hundred > was && hundred > 0) setTimeout(() => {
        const to = coinTarget();
        floatText(`💰 ${hundred} coins!`, to, "joy-float-coins");
        SFX.play("tada");
      }, calm() ? 0 : 1300);
    }
  }
  // The number in the counter goes up with each coin that lands.
  function countTo(to, value) {
    if (to.id === "coinBar") { const b = document.getElementById("coinCount"); if (b) b.textContent = value; }
    else if (to.id === "studioCoins") to.textContent = value;
    else if (to.id === "starCount") { const c = to.querySelector(".star-coins"); if (c) c.textContent = value; }
  }
  function coinTarget() {
    for (const id of ["coinBar", "studioCoins", "starCount", "lvBadge"]) { const e = document.getElementById(id); if (shown(e)) return e; }
    return null;
  }
  function coins(n, was = null) {
    const to = coinTarget(), start = from();
    if (!to) return;
    floatText(`+${n} 🪙`, null, "joy-float-coins", start);
    firstTip();
    if (calm()) { SFX.play("coin"); return; }
    const box = to.getBoundingClientRect(), tx = box.left + box.width / 2, ty = box.top + box.height / 2;
    const many = Math.max(3, Math.min(12, Math.ceil(n / 3)));
    if (was !== null) countTo(to, was);
    let landed = 0;
    for (let i = 0; i < many; i++) {
      const c = el("span", "joy-coin", "🪙");
      c.style.left = start.x + "px"; c.style.top = start.y + "px";
      document.body.appendChild(c);
      const a = Math.random() * Math.PI * 2, r = 30 + Math.random() * 50;
      const bx = Math.cos(a) * r, by = Math.sin(a) * r - 30;
      const anim = c.animate([
        {transform: "translate(-50%,-50%) scale(.4)", opacity: 0},
        {transform: `translate(calc(-50% + ${bx}px), calc(-50% + ${by}px)) scale(1.15)`, opacity: 1, offset: .3},
        {transform: `translate(calc(-50% + ${tx - start.x}px), calc(-50% + ${ty - start.y}px)) scale(.7)`, opacity: 1},
      ], {duration: 650 + i * 70, easing: "cubic-bezier(.5,0,.6,1)", delay: i * 35});
      anim.onfinish = () => {
        c.remove();
        SFX.coinUp(landed++);
        if (was !== null) countTo(to, was + Math.round(n * landed / many));
        pop(to);
      };
    }
  }

  // The first coins anyone earns come with one line about the ring, once per computer.
  function firstTip() {
    let seen = null;
    try { seen = localStorage.getItem("pixelLevelTip"); localStorage.setItem("pixelLevelTip", "1"); } catch (_) {}
    if (seen || !shown(badge)) return;
    setTimeout(() => floatText("⭐ Every coin you earn fills your level ring. Fill it for a prize!", badge, "joy-float-tip"), 1200);
  }

  // ---- Words that float up -------------------------------------------------------------
  function floatText(text, near, cls = "", at = null) {
    if (!at) {
      const b = near ? near.getBoundingClientRect() : {left: innerWidth / 2, width: 0, bottom: innerHeight / 2};
      at = {x: b.left + b.width / 2, y: b.bottom + 8};
    }
    const f = el("div", "joy-float " + cls);
    f.textContent = text;
    f.style.left = Math.max(90, Math.min(innerWidth - 90, at.x)) + "px";
    f.style.top = at.y + "px";
    document.body.appendChild(f);
    setTimeout(() => f.remove(), cls.includes("tip") ? 3200 : 2200);
  }

  // ---- 🎊 Pixel confetti over the whole page -------------------------------------------
  let confetti = null;
  function party(count = 110, at = null) {
    if (calm()) return;
    if (!confetti) {
      confetti = {cv: el("canvas", "joy-confetti"), bits: [], on: false};
      confetti.cv.setAttribute("aria-hidden", "true");
    }
    const {cv, bits} = confetti;
    if (!cv.isConnected) document.body.appendChild(cv);
    cv.width = innerWidth; cv.height = innerHeight;
    const inks = ["#ff5fa2", "#ffd93b", "#35d0bd", "#7ab8ff", "#c5a3ff", "#ffa95c", "#ffffff"];
    for (let i = 0; i < count; i++) {
      const left = i % 2 === 0, a = Math.random() * Math.PI * 2, v = 3 + Math.random() * 6;
      bits.push(at ? {x: at.x, y: at.y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 4,      // a little burst from one spot
                      s: 4 + Math.floor(Math.random() * 2) * 3, ink: inks[i % inks.length], life: 0}
                   : {x: left ? -10 : cv.width + 10, y: cv.height * (.35 + Math.random() * .4),
                      vx: (left ? 1 : -1) * (4 + Math.random() * 9), vy: -(7 + Math.random() * 9),
                      s: 6 + Math.floor(Math.random() * 3) * 3, ink: inks[i % inks.length], life: 0});
    }
    if (confetti.on) return;
    confetti.on = true;
    const g = cv.getContext("2d");
    const frame = () => {
      g.clearRect(0, 0, cv.width, cv.height);
      for (const b of bits) {
        b.vy += .28; b.vx *= .985; b.x += b.vx; b.y += b.vy; b.life++;
        g.fillStyle = b.ink;
        const w = b.s * Math.abs(Math.cos(b.life / 6));      // they flutter as they turn
        g.fillRect(Math.round(b.x - w / 2), Math.round(b.y), Math.max(2, Math.round(w)), b.s);
      }
      for (let i = bits.length - 1; i >= 0; i--) if (bits[i].y > cv.height + 20) bits.splice(i, 1);
      if (bits.length) requestAnimationFrame(frame);
      else { confetti.on = false; cv.remove(); }
    };
    requestAnimationFrame(frame);
  }

  // ---- 🎨 A tune while painting --------------------------------------------------------
  let note = 0, noteAt = 0;
  function paint(squares) {
    if (!squares) return;
    const now = performance.now();
    if (now - noteAt < 45) return;
    if (now - noteAt > 1200) note = 0;
    noteAt = now;
    SFX.plink(note++);
  }

  // ---- ⚡ The teacher's Double coins: a countdown on every page ----------------------------
  let rushEnd = 0;
  const rushPill = el("div", "joy-rush");
  rushPill.hidden = true;
  rushPill.setAttribute("role", "status");
  function rush(left) {
    if (typeof left !== "number") return;
    const was = rushEnd > Date.now();
    rushEnd = left > 0 ? Date.now() + left * 1000 : 0;
    if (!rushPill.isConnected) document.body.appendChild(rushPill);
    if (left > 0 && !was) {
      SFX.play("jackpot");
      floatText("⚡ DOUBLE COINS! Every mission pays double!", null, "joy-float-tip");
      party(90);
    }
    paintRush();
  }
  function paintRush() {
    const left = Math.ceil((rushEnd - Date.now()) / 1000);
    rushPill.hidden = left <= 0;
    if (left <= 0) return;
    rushPill.textContent = `⚡ x2 coins · ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
    const b = shown(badge) && badge.getBoundingClientRect();     // it hangs just under the ⭐ level ring
    rushPill.style.left = b ? `${b.left + b.width / 2}px` : "50%";
    rushPill.style.top = b ? `${b.bottom - 4}px` : "4px";
  }
  // 🙋 What the server is told with each ask: the view showing, the mission open in Code (for the teacher's
  // Needs you and 👀 Look), and 💻 the lines of code so far (for the projector's board).
  let asked = "";
  function rushNews() {
    const view = document.querySelector("nav [data-view].on"), open = typeof mode === "string" ? mode : "", code = document.getElementById("code");
    const typed = open && code ? code.value.split("\n").filter(l => l.trim() && !l.trim().startsWith("#")).length : 0;
    return `&v=${view ? view.dataset.view : ""}&m=${encodeURIComponent(open)}&l=${typed}${document.querySelector("#easePay[data-hand]") ? "&h=1" : ""}`;
  }
  // 📽️ Say so soon when they change view, open a mission or write another line, so the projector keeps up.
  function askIfNew() {
    if (rushNews() !== asked) askRush();
  }
  function askRush() {
    const app = document.getElementById("app");
    if (document.hidden || !app || app.hidden) return;
    asked = rushNews();
    const who = typeof me === "string" && me ? `?id=${encodeURIComponent(me)}${asked}` : "";
    fetch("/pixel/rush" + who).then(r => r.json()).then(o => { rush(o.left); if (o.lesson !== undefined && typeof lessonNews === "function") lessonNews(o.lesson); if (o.note) teacherNote(o.note); if (typeof monsterNews === "function") monsterNews(o.monster); if (o.ask && typeof friendAskCard === "function") friendAskCard(o.ask); if (o.ask_news) flashToast(o.ask_news); if (o.breather && typeof Breather !== "undefined") Breather.together(o.breather); if (typeof ClassTimer !== "undefined") ClassTimer.update(o.timer || null); }).catch(() => {});
  }
  // 📣 A word from the teacher (a hint, or "I'm coming"): stays until OK, or 30 s.
  function teacherNote(text) {
    let el = document.getElementById("teacherNote");
    if (!el) {
      el = document.createElement("div");
      el.id = "teacherNote";
      el.setAttribute("role", "status");
      el.style.cssText = "position:fixed;left:50%;top:70px;transform:translateX(-50%);z-index:80;width:min(92vw,520px);padding:12px 16px;" +
        "border:3px solid #1b1530;border-radius:16px;background:#fff8e1;color:#1b1530;font:800 18px/1.35 ui-rounded,Nunito,system-ui,sans-serif;box-shadow:0 8px 28px #1b153055";
      document.body.appendChild(el);
    }
    el.innerHTML = `<div style="font-size:14px;color:#57506e">📣 From your teacher</div><div></div>` +
      `<button type="button" style="margin-top:8px;padding:6px 16px;border:2px solid #1b1530;border-radius:10px;background:#ffd27a;font:inherit;cursor:pointer">OK 👍</button>`;
    el.children[1].textContent = text;
    el.hidden = false;
    try { SFX.play("ding"); } catch (_) {}          // a soft ding, so a student deep in their code looks up (🔊 mutes it)
    el.querySelector("button").onclick = () => { el.hidden = true; };
    clearTimeout(teacherNote.timer);
    teacherNote.timer = setTimeout(() => { el.hidden = true; }, 30000);
  }
  setInterval(paintRush, 1000);
  setInterval(askRush, 15000);
  setInterval(askIfNew, 4000);
  setTimeout(askRush, 1500);

  const burst = n => party(n, from());      // a little burst where the last click was
  /** One line for the win card when that mission levelled the pal up: the wheel itself waits off the Code page. */
  let saidLevel = 0;
  function levelLine() {
    if (!(waitingLevel > 0) || !lv || lv.level <= saidLevel) return "";
    saidLevel = lv.level;
    return `<p class="guess-said win-level">⭐ Level ${lv.level}! Tap the ⭐ ring up top to spin the 🎡 wheel.</p>`;
  }
  return {busy, sync, levelLine, coinsNow, coins, party, burst, paint, floatText, askRush, get level() { return lv; }};
})();
