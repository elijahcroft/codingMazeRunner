// Pixel Pals: 🏆 Unlock, where everything there is to work towards is shown in one place:
//   ⭐ the Level road, 🏅 prizes that only coding wins, and 🧩 furniture sets (pixel_items.py).
// And the card that comes up when one is won.
"use strict";

const Prizes = (() => {
  const item = key => S.hang.catalog[key] || S.hang.furniture[key] || S.hang.walls[key] || S.hang.floors[key];
  const has = key => S.hang.gifts.includes(key) || S.hang.stuff.includes(key);
  const wearable = key => !!S.hang.catalog[key];

  /** The picture of anything that can be won, in a canvas `zoom` times its size. */
  function pictureInto(cv, key, zoom = 2) {
    const img = wearable(key) ? PalStage.wearPicture(key) : S.hang.furniture[key] ? PalHang.furniturePicture(key)
      : PalHang.roomPicture("", key in S.hang.walls ? key : "w_cream", key in S.hang.floors ? key : "f_wood");
    if (!img) return;
    const z = wearable(key) ? zoom : Math.max(1, zoom - 1), room = !wearable(key) && !S.hang.furniture[key];
    cv.width = room ? 80 : img.width * z; cv.height = room ? 45 : img.height * z;
    const g = cv.getContext("2d");
    g.imageSmoothingEnabled = false;
    g.drawImage(img, 0, 0, cv.width, cv.height);
  }
  const paint = box => box.querySelectorAll("[data-prizepic]").forEach(cv => pictureInto(cv, cv.dataset.prizepic));

  // ---- 🏆 The Unlock pane ------------------------------------------------------------------
  function roadHtml() {
    const lv = S.lv || {level: 1, into: 0, need: 1}, next = S.hang.road.find(([at]) => at > lv.level);
    const bar = `<p class="me-note road-now"><b>⭐ You are level ${lv.level}.</b> ${lv.need - lv.into} more 🪙 coins to level ${lv.level + 1}.` +
      `<i class="goal-bar"><i style="width:${Math.round(lv.into / lv.need * 100)}%"></i></i>` +
      `<small>Every coin you earn fills it up. Spending coins never empties it!</small></p>`;
    return `<h4>⭐ Level road</h4>` + bar + `<div class="road" id="levelRoad">` + S.hang.road.map(([at, key]) =>
      `<button class="road-stop${at <= lv.level ? " got" : ""}${next && next[1] === key ? " next" : ""}" data-unlocktip="${key}">` +
      `<i>${at <= lv.level ? "✔" : "⭐"} ${at}</i><canvas data-prizepic="${key}"></canvas><span>${esc(item(key).name)}</span></button>`).join("") + `</div>`;
  }
  // 🏅 One row for each thing coding is counted for: what the next one is, and all of them underneath.
  function codeHtml() {
    const rows = S.hang.code_goals.map(what => {
      const keys = Object.keys(S.hang.catalog).filter(k => (S.hang.catalog[k].goal || [])[0] === what).sort((a, b) => S.hang.catalog[a].goal[1] - S.hang.catalog[b].goal[1]);
      const have = (S.hang.progress || {})[what] || 0, next = keys.find(k => !has(k));
      return {what, keys, have, next, part: next ? have / S.hang.catalog[next].goal[1] : 2};
    }).sort((a, b) => (a.part > 1) - (b.part > 1) || b.part - a.part);
    return `<h4>🏅 Won by coding: you can't buy these!</h4>` + rows.map(({what, keys, have, next}) => {
      const n = next && S.hang.catalog[next].goal[1];
      const shelf = `<div class="code-shelf">` + keys.map(k => `<button class="${has(k) ? "got" : ""}" data-unlocktip="${k}" title="${esc(S.hang.catalog[k].name)}"><canvas data-prizepic="${k}"></canvas><small>${has(k) ? "✔" : S.hang.catalog[k].goal[1]}</small></button>`).join("") + `</div>`;
      const top = next ? `<button class="wide goal" data-unlocktip="${next}"><canvas data-prizepic="${next}"></canvas><span><b>${esc(S.hang.catalog[next].name)}</b>` +
          `<small>${GOAL_WORDS[what][0]} ${esc(GOAL_WORDS[what][1](n))}: ${have} of ${n}</small><i class="goal-bar"><i style="width:${have / n * 100}%"></i></i></span></button>`
        : `<p class="me-note">${GOAL_WORDS[what][0]} You won all of these! 🎉</p>`;
      return top + shelf;
    }).join("");
  }
  function setsHtml() {
    const rows = Object.values(S.hang.sets).map(row => ({row, have: row.pieces.filter(has).length, done: has(row.prize)}))
      .sort((a, b) => a.done - b.done || b.have - a.have);
    return `<h4>🧩 Furniture sets</h4><p class="me-note">Get all 5 things in a set and you win a big one that <b>moves</b>! Press a thing to find it in the 🛍️ Shop.</p>` +
      rows.map(({row, have, done}) => `<div class="set-card${done ? " got" : ""}"><b>${row.icon} ${esc(row.name)}</b><em>${done ? "✔ Finished!" : `${have} of ${row.pieces.length}`}</em><div>` +
        row.pieces.map(k => `<button class="${has(k) ? "got" : ""}" data-setpiece="${k}" title="${esc(item(k).name)}"><canvas data-prizepic="${k}"></canvas><small>${has(k) ? "✔" : `🪙 ${item(k).price}`}</small></button>`).join("") +
        `</div><button class="set-prize${done ? " got" : ""}" data-unlocktip="${row.prize}"><canvas data-prizepic="${row.prize}"></canvas><span><small>${done ? "You won" : "Wins"}</small>${esc(item(row.prize).name)}</span></button></div>`).join("");
  }
  function tabsHtml() {        // 🔓 Hang out buttons still shut: the first thing coding opens
    const shut = S.hang.shut || {};
    if (!Object.keys(shut).length) return "";
    const groups = {};
    for (const [p, left] of Object.entries(shut)) (groups[left] = groups[left] || []).push(p);
    return `<h4>🔓 More of the Hang out</h4>` + Object.entries(groups).sort((a, b) => a[0] - b[0]).map(([left, panes]) =>
      `<button class="wide" data-pane="${panes[0]}"><span>🔒</span>${panes.map(p => TAB_NAMES[p]).join(" and ")}<small>${missionsWord(+left)} to open</small></button>`).join("");
  }
  function build(box) {
    box.innerHTML = tabsHtml() + Quest.unlockHtml() + roadHtml() + codeHtml() + setsHtml();
    paint(box);
    const road = $("levelRoad"), next = road.querySelector(".next");
    if (next) road.scrollLeft += next.getBoundingClientRect().left - road.getBoundingClientRect().left - road.clientWidth / 2 + next.clientWidth / 2;
  }
  /** A press on something in the pane: how to get it, or put it on if it's yours. */
  function tip(key) {
    const it = item(key);
    if (wearable(key) && has(key)) {
      const wear = S.hang.wear, on = wear[it.slot] === key;
      if (on) delete wear[it.slot]; else wear[it.slot] = key;
      tap("wear", {slot: it.slot, item: on ? null : key});
      tipFor(on ? `You took off the ${it.name}.` : `✔ You have the ${it.name} on now!`, 4000);
      return;
    }
    if (wearable(key)) { tryItOn(key); tipFor(howToGetLong(key), 6000); return; }
    if (has(key)) tipFor(`The ${it.name} is yours! Put it out in 🏠 Home.`, 5000);
    else if (it.level) tipFor(`Get to ⭐ level ${it.level} to win the ${it.name}! Coins you earn fill your level.`, 6000);
    else if (it.set_prize) {
      const row = S.hang.sets[it.set_prize], left = row.pieces.filter(k => !has(k));
      tipFor(`${row.icon} Get ${left.length} more to win the ${it.name}: ${left.map(k => item(k).name).join(", ")}.`, 7000);
    }
  }
  /** A piece of a set: to the Shop, with that piece on the screen. */
  function shopFor(key) {
    if (has(key)) { tipFor(`You have the ${item(key).name}! Put it out in 🏠 Home.`, 4000); return; }
    roomPane = "shop"; shopTab = "furniture"; buyArmed = null;
    buildRoomButtons();
    const b = $("roomButtons").querySelector(`[data-buy="${key}"]`);
    if (!b) return;
    b.scrollIntoView({block: "center"});
    b.classList.add("look-here");
    tipFor(S.hang.coins >= item(key).price ? `👉 ${item(key).name}: press it to buy it.` : `👉 ${item(key).name}: press it to save up for it.`, 5000);
  }

  // ---- 🔓 The card for something just won -----------------------------------------------------
  // It waits for the win card, a level up or a gift to close first.
  const waiting = [];
  const sheet = document.createElement("div");
  sheet.className = "joy-sheet unlock-sheet";
  sheet.setAttribute("role", "dialog");
  sheet.setAttribute("aria-modal", "true");
  sheet.setAttribute("aria-label", "You unlocked something");
  const busy = () => sheet.isConnected || typeof Quest !== "undefined" && Quest.pending() || !$("shelf").hidden || document.querySelector(".sheet:not([hidden]), .joy-sheet, .quiz-sheet, .daily-shake") || ["giftCard", "hangNews"].some(id => $(id) && !$(id).hidden);
  function card(keys, words) { if (keys.length) waiting.push({keys, words}); }
  function open({keys, words, hello}) {
    if (hello) post("/pixel/news", {id: me, prizes: true}).catch(() => {});
    const key = keys[0], it = item(key), worn = wearable(key);
    sheet.innerHTML = `<div class="joy-rays" aria-hidden="true"></div><div class="joy-card unlock-card"><p class="joy-word small">${hello ? "🎁 Look what you won!" : "🔓 UNLOCKED!"}</p>
      <div class="unlock-pics">${keys.map(k => `<span><canvas data-prizebig="${k}"></canvas><b>${esc(item(k).name)}</b></span>`).join("")}</div>
      <p class="joy-say">${esc(words)}</p>
      <div class="joy-do">${worn ? `<button class="btn main" data-unlock-wear="${key}">👉 Put on the ${esc(it.name)}</button> ` : ""}<button class="btn${worn ? "" : " main"}" data-unlock-close="1">Yay! 🎉</button></div></div>`;
    sheet.querySelectorAll("[data-prizebig]").forEach(cv => pictureInto(cv, cv.dataset.prizebig, keys.length > 2 ? 3 : 5));
    document.body.appendChild(sheet);
    PalStage.SFX.play("jackpot");
    Joy.party(140);
    sheet.querySelector(".joy-do .btn.main").focus();
  }
  sheet.addEventListener("click", async e => {
    const put = e.target.closest("[data-unlock-wear]");
    if (!put && !e.target.closest("[data-unlock-close]")) return;
    sheet.remove();
    PalStage.SFX.play("click");
    if (!put) return;
    const key = put.dataset.unlockWear, slot = S.hang.catalog[key].slot;
    const out = await post("/pixel/room/do", {id: me, what: "wear", slot, item: key}).catch(() => null);
    if (out && out.ok) S.hang.wear[slot] = key;
    else if (typeof showRewards === "function") showRewards({badges: [{icon: "🧢", name: "Put it on in the Hang out: 🧢 Me"}]});
  });
  addEventListener("keydown", e => { if (e.key === "Escape" && sheet.isConnected) sheet.remove(); });
  setInterval(() => {
    if (!waiting.length || busy() || $("app").hidden) return;
    const w = waiting.shift();
    if ($("hangView").hidden || typeof banner !== "function") { open(w); return; }
    // 🔓 In the Hang out: a short banner, not a card over the room.
    if (w.hello) post("/pixel/news", {id: me, prizes: true}).catch(() => {});
    banner(`🔓 ${w.keys.map(k => esc(item(k).name)).join(", ")}!<small>${wearable(w.keys[0]) ? "Put it on in 🧢 Me" : "Find it in 🏆 Unlock"}</small>`, 3500, true);
    PalStage.SFX.play("gift");
  }, 600);

  /** 🎁 Once: what their coding had already won them before there were prizes. The best ones, then how many more. */
  function hello(keys) {
    if (!keys || !keys.length || waiting.some(w => w.hello)) return;
    const more = keys.length - 4;
    waiting.push({keys: keys.slice(0, 4), hello: true, words: `You won ${keys.length === 1 ? "this" : "these"} for the coding you already did!${more > 0 ? ` And ${more} more: see 🏆 Unlock in the Hang out.` : ""}`});
  }
  /** What a mission run won. Level road things show on the LEVEL UP card, so this is only what coding won. */
  function won(r) {
    if (r.progress) S.hang.progress = r.progress;
    if (!r.unlocked) return;
    S.hang.gifts = r.gifts;
    S.hang.stuff = r.stuff;
    const keys = r.unlocked.filter(k => S.hang.catalog[k] && S.hang.catalog[k].goal);
    card(keys, keys.length === 1 ? `${GOAL_WORDS[S.hang.catalog[keys[0]].goal[0]][0]} You won it by coding. You can't buy it!` : "You won these by coding. You can't buy them!");
  }
  /** 🎯 The next prize for this kind of coding, for the button that does it: its name, or how close it is. */
  function next(what) {
    const goal = k => S.hang.catalog[k].goal || [], have = (S.hang.progress || {})[what] || 0;
    const key = Object.keys(S.hang.catalog).filter(k => goal(k)[0] === what && !has(k)).sort((a, b) => goal(a)[1] - goal(b)[1])[0];
    if (!key) return null;
    const n = goal(key)[1];
    return {key, words: n - have <= 1 ? `Wins the ${item(key).name}!` : `${have} of ${n} to win the ${item(key).name}`};
  }
  function roadWon(keys) {
    for (const k of keys) if (!has(k)) (wearable(k) ? S.hang.gifts : S.hang.stuff).push(k);
  }
  return {item, paint, build, tip, shopFor, card, hello, won, next, roadWon};
})();
const buildUnlockPane = Prizes.build;
