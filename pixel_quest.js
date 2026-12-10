// Pixel Pals: what coding wins, where kids see it. 🪄 Magic and 🏷️ titles (one of each for every chapter,
// pixel_magic.py), the treasure chest that gives them, the Missions map, and the 🎡 Fun Park's board.
"use strict";

const Quest = (() => {
  const spell = key => S.magic.spells[key];
  const chapters = () => S.chapters.map(ch => {
    const done = ch.levels.filter(l => l.stars[0]).length, gems = ch.levels.filter(masteredLevel).length;
    return {key: ch.key, icon: ch.icon, name: ch.name, levels: ch.levels, done, gems, all: ch.levels.length, left: ch.levels.length - done};
  });
  const chestPic = () => `<img class="chest-pic" src="${PalMagic.chest()}" alt="">`;
  const pips = (have, all, on = "●") => `<span class="pips" aria-hidden="true">${Array.from({length: all}, (_, i) => `<i class="${i < have ? "on" : ""}">${i < have ? on : "○"}</i>`).join("")}</span>`;
  const more = n => `${n} more mission${n === 1 ? "" : "s"}`;
  /** The chapter to point at: the one this mission is in if it isn't finished, or else the next to finish, or to master. */
  function target(level = null) {
    const all = chapters();
    return all.find(c => c.left && c.levels.some(l => l.key === level)) || all.find(c => c.left && c.levels.some(l => l.open)) || all.find(c => c.left)
      || all.find(c => c.gems < c.all) || null;
  }

  // ---- A pal doing its magic, in a canvas, until the canvas is taken off the page ----------------
  function show(cv, key, big) {
    const W = 320, H = 176, g = cv.getContext("2d"), pal = currentPal() || S.pip, pup = PalStage.puppet(pal, Math.max(1, Math.round(46 / pal.size)), 5);
    const rig = pup.rigOf(0), tall = rig.empty ? 40 : (rig.feet - (rig.headTop == null ? rig.top : rig.headTop) + 1) * pup.scale;
    const ms = spell(key).ms * (big ? 1.4 : 1), began = performance.now();
    cv.width = W * 2; cv.height = H * 2;
    const frame = now => {
      if (!cv.isConnected) return;
      requestAnimationFrame(frame);
      const t = (now - began) % (ms + 900);
      g.setTransform(2, 0, 0, 2, 0, 0);
      g.imageSmoothingEnabled = false;
      const sky = g.createLinearGradient(0, 0, 0, H);
      sky.addColorStop(0, "#4a3a8f"); sky.addColorStop(.72, "#b88ad6"); sky.addColorStop(.73, "#7fbf8c"); sky.addColorStop(1, "#5fa370");
      g.fillStyle = sky; g.fillRect(0, 0, W, H);
      const x = W / 2, base = H - 26, name = PalMagic.MOVE[key];
      g.fillStyle = "#1b153033"; g.beginPath(); g.ellipse(x, base + 1, 20, 5, 0, 0, 7); g.fill();
      const on = t < ms, move = on && (name === "dance" || name === "cheer" && t < 1400) ? name : null;
      const draw = () => pup.draw(g, 0, PalStage.livePose(rig, pup.lifeline, now / 1000, {move, moveT: t / 1000, mood: "happy"}), x, base, {});
      if (on) PalMagic.draw(g, key, {x, base, t, ms, big, seed: Math.floor((now - began) / (ms + 900)) * 7 + 3, name: S.you.name, tall, calm: PalStage.calm}, draw);
      else draw();
    };
    requestAnimationFrame(frame);
  }

  // ---- 👀 See it, and the treasure chest -----------------------------------------------------------
  const sheet = document.createElement("div");
  sheet.className = "joy-sheet quest-sheet";
  sheet.setAttribute("role", "dialog");
  sheet.setAttribute("aria-modal", "true");
  const close = () => { sheet.remove(); PalStage.SFX.play("click"); };
  function put(label, html, focus = ".btn.main") {
    sheet.setAttribute("aria-label", label);
    sheet.innerHTML = html;
    document.body.appendChild(sheet);
    const b = sheet.querySelector(focus);
    if (b) b.focus();
  }
  /** One chapter's magic, playing on their own pal, and how to win it. */
  function preview(key) {
    const c = chapters().find(x => x.key === key), s = spell(key), level = S.magic.won[key] || 0;
    const go = c.levels.find(l => l.open && !l.stars[0]) || (level === 1 ? c.levels.find(l => !masteredLevel(l)) : null);
    const how = !level ? `Finish <b>${c.icon} ${esc(c.name)}</b> to win it: ${more(c.left)}. ${pips(c.done, c.all)}`
      : level === 1 ? `It's yours! Get all the 💎 in <b>${c.icon} ${esc(c.name)}</b> to make it <b>SUPER</b>. ${pips(c.gems, c.all, "💎")}<small>💎 = 3 stars, Your turn and Fix it.</small>`
      : "It's yours, and it's SUPER!";
    PalStage.SFX.play("pop");
    put(s.name + " magic", `<div class="joy-card quest-card${level === 2 ? " super" : ""}"><p class="joy-word small">${s.icon} ${level === 2 ? "SUPER " : ""}${esc(s.name)}</p>
      <canvas class="quest-show" aria-label="${esc(s.say)}"></canvas><p class="joy-say">${esc(s.say)}</p>
      <p class="quest-how">${how}</p><p class="quest-title">🏷️ Title: <b>${esc(s.title)}</b></p>
      <div class="joy-do">${go ? `<button class="btn main" data-view="stage" data-mission="${esc(go.key)}">💻 ${level ? "Work on it" : `Code it: ${esc(go.name)}`}</button>` : ""}
      ${level === 1 ? `<button class="btn" data-quest-super="${key}">👀 See SUPER</button>` : ""}<button class="btn${go ? "" : " main"}" data-quest-close="1">Close</button></div></div>`);
    show(sheet.querySelector(".quest-show"), key, level === 2);
  }
  const waiting = [];
  const busy = () => sheet.isConnected || !$("win").hidden || !$("shelf").hidden || document.querySelector(".sheet:not([hidden]), .joy-sheet, .quiz-sheet, .daily-shake") || ["giftCard", "hangNews"].some(id => $(id) && !$(id).hidden);
  setInterval(() => { if (waiting.length && S && !$("app").hidden && !busy() && !document.querySelector("#yourTurn.on")) chest(waiting.shift()); }, 600);
  function chest(won) {
    if (won.hello) { hello(); return; }
    const c = chapters().find(x => x.key === won.key);
    PalStage.SFX.play("gift");
    put("A treasure chest", `<div class="joy-rays" aria-hidden="true"></div><div class="joy-card quest-card"><p class="joy-word small">${won.super ? "💎 All mastered! 💎" : "🏁 Chapter finished!"}</p>
      <p class="joy-say">${won.super ? `You have every 💎 in ${c.icon} ${esc(c.name)}.` : `You finished ${c.icon} ${esc(c.name)}!`}</p>
      <button class="quest-chest btn main" data-quest-open="${won.key}" data-super="${won.super ? 1 : ""}"><span aria-hidden="true">${won.super ? "💎" : chestPic()}</span>Tap to open!</button></div>`);
  }
  function opened(key, big) {
    const s = spell(key), out = !S.hang.needs && !S.lesson;
    PalStage.SFX.play("jackpot");
    Joy.party(big ? 200 : 130);
    put("Your treasure", `<div class="joy-rays" aria-hidden="true"></div><div class="joy-card quest-card${big ? " super" : ""}"><p class="joy-word small">🪄 ${big ? "SUPER " : ""}${esc(s.name)}!</p>
      <canvas class="quest-show" aria-label="${esc(s.say)}"></canvas><p class="joy-say">${big ? "Your magic is SUPER now! Bigger and longer." : `You won this magic! ${esc(s.say)}`}</p>
      ${big ? "" : `<p class="quest-title">🏷️ And a title: <b>${esc(s.title)}</b></p>`}<p class="quest-how">Use it in the Hang out: press <b>👋 Do</b>, then 🪄.</p>
      <div class="joy-do">${big ? "" : `<button class="btn main" data-quest-title="${key}">🏷️ Wear my title</button>`}${out ? `<button class="btn" data-quest-hang="1">🎉 Try it!</button>` : ""}<button class="btn${big ? " main" : ""}" data-quest-close="1">Yay!</button></div></div>`);
    show(sheet.querySelector(".quest-show"), key, big);
  }
  /** 🎁 Once: the magic their coding had already won before there was magic. */
  function hello() {
    const keys = Object.keys(S.magic.won);
    post("/pixel/news", {id: me, magic: true}).catch(() => {});
    S.magic.hello = false;
    if (!keys.length) return;
    const best = keys[keys.length - 1], supers = keys.filter(k => S.magic.won[k] === 2).length;
    PalStage.SFX.play("jackpot");
    Joy.party(140);
    put("Your magic", `<div class="joy-rays" aria-hidden="true"></div><div class="joy-card quest-card"><p class="joy-word small">🪄 You know magic!</p>
      <canvas class="quest-show" aria-label="${esc(spell(best).say)}"></canvas>
      <p class="joy-say">Your coding already won ${keys.length === 1 ? "this magic" : `${keys.length} magic tricks`}${supers ? `, and ${supers} ${supers === 1 ? "is" : "are"} SUPER` : ""}!</p>
      <p class="quest-icons">${keys.map(k => `<span title="${esc(spell(k).name)}">${spell(k).icon}</span>`).join("")}</p>
      <p class="quest-how">In the Hang out press <b>👋 Do</b>, then 🪄. Finish more chapters to win more!</p>
      <div class="joy-do"><button class="btn main" data-quest-close="1">Yay! 🎉</button></div></div>`);
    show(sheet.querySelector(".quest-show"), best, S.magic.won[best] === 2);
  }
  sheet.addEventListener("click", async e => {
    const pick = name => { const el = e.target.closest(`[data-${name}]`); return el && el.getAttribute(`data-${name}`); };
    if (pick("quest-open")) { const b = e.target.closest("[data-quest-open]"); opened(b.dataset.questOpen, !!b.dataset.super); return; }
    if (pick("quest-super")) { const key = pick("quest-super"), cv = sheet.querySelector(".quest-show"), fresh = cv.cloneNode(); cv.replaceWith(fresh); show(fresh, key, true); e.target.closest("button").remove(); PalStage.SFX.play("chime"); return; }
    if (pick("quest-title")) { const key = pick("quest-title"); close(); await wearTitle(key); return; }
    if (pick("quest-feed")) { feed(+pick("quest-feed")); return; }
    if (pick("quest-other")) {
      const pets = S.hang.pets;
      for (let k = 1; k <= pets.length; k++) { const j = (feedAt + k) % pets.length; if (!grownUp(pets[j])) { PalStage.SFX.play("click"); feedCard(j); return; } }
    }
    if (pick("quest-hang")) { close(); document.querySelector('[data-view="hang"]').click(); goPane(); return; }
    if (pick("quest-code")) { close(); goCode(); return; }
    if (pick("mission")) { sheet.remove(); closeSheets(); return; }        // the page opens the mission
    if (pick("quest-close") || e.target === sheet && !waiting.length && !sheet.querySelector(".quest-chest")) close();
  });
  addEventListener("keydown", e => { if (e.key === "Escape" && sheet.isConnected && !sheet.querySelector(".quest-chest")) sheet.remove(); });
  document.addEventListener("click", e => { const b = e.target.closest("[data-magic]"); if (b && S && S.magic) preview(b.dataset.magic); });

  // ---- 🍓 Grow berries: every mission, Your turn and Fix it is one, and they grow a pet up ---------------
  const steps = () => S.hang.grow, full = () => steps()[steps().length - 1][0];
  const stageOf = pet => steps().filter(([need]) => (pet.grown || 0) >= need).length - 1;
  const grownUp = pet => (pet.grown || 0) >= full();
  /** The pet to feed: the one that's out, or else the first that can still grow. -1 for none. */
  function hungry() {
    const pets = S.hang.pets || [], out = S.hang.pet_out;
    return pets[out] && !grownUp(pets[out]) ? out : pets.findIndex(p => !grownUp(p));
  }
  const berries = n => `${n} grow berr${n === 1 ? "y" : "ies"}`;
  /** What a pet is now, and how many berries it wants to grow again. */
  function growWords(pet) {
    const at = stageOf(pet), next = steps()[at + 1];
    if (!next) return `<b>${esc(steps()[at][1])}</b>, all grown up!`;
    return `<b>${esc(next[1])}</b> in ${next[0] - (pet.grown || 0)} 🍓 ${pips((pet.grown || 0) - steps()[at][0], next[0] - steps()[at][0])}<small>${esc(next[1])} = ${esc(next[2])}!</small>`;
  }
  function growHtml(pet, i) {
    const n = S.hang.berries || 0;
    return `<div class="pet-love pet-grow"><b>🍓 ${esc(pet.name)} is a ${esc(steps()[stageOf(pet)][1])}</b><p class="grow-words">${growWords(pet)}</p>` +
      (grownUp(pet) ? "" : n ? `<button class="btn main" data-pet-feed="${i}">🍓 Feed ${esc(pet.name)}: you have ${n}</button>` : `<small>Every mission, Your turn and Fix it gives you 1 🍓.</small>`) +
      (stageOf(pet) >= 3 && i === S.hang.pet_out ? `<button class="btn" data-pet-ride="1">${S.hang.riding ? "👇 Get off" : `🐾 Ride ${esc(pet.name)}`}</button>` : "") + `</div>`;
  }
  let feedAt = 0, fedAt = 0, grewAt = 0, held = null;       // held: the old size, until the berry is eaten
  function feedCard(i, grew = null) {
    const pet = (S.hang.pets || [])[i];
    if (!pet) return;
    const n = S.hang.berries || 0, at = stageOf(pet), others = S.hang.pets.filter(p => !grownUp(p)).length, can = n && !grownUp(pet);
    const top = grew ? `🎉 ${esc(pet.name)} grew! 🎉` : `🍓 Feed ${esc(pet.name)}`;
    const say = grew ? `${esc(pet.name)} is a <b>${esc(steps()[at][1])}</b> now: ${esc(steps()[at][2])}!` : `${esc(pet.name)} is a <b>${esc(steps()[at][1])}</b>.`;
    feedAt = i;
    put("Feed your pet", `${grew ? `<div class="joy-rays" aria-hidden="true"></div>` : ""}<div class="joy-card quest-card"><p class="joy-word small">${top}</p>
      <canvas class="quest-show" aria-label="${esc(pet.name)}"></canvas><p class="joy-say">${say}</p>
      <p class="quest-how">${grew && at === 3 ? "To ride it, go to the Hang out and press <b>🐾 Pets</b>. " : ""}${growWords(pet)}</p>
      <div class="joy-do">${can ? `<button class="btn main" data-quest-feed="${i}">🍓 Feed (${n} left)</button>` : ""}
      ${others > (grownUp(pet) ? 0 : 1) && n ? `<button class="btn" data-quest-other="1">🐾 Other pet</button>` : ""}
      <button class="btn${can ? "" : " main"}" data-quest-close="1">${can ? "Later" : n ? "Yay!" : "Code for more 🍓"}</button></div></div>`);
    showPet(sheet.querySelector(".quest-show"), i);
  }
  function showPet(cv, i) {
    const W = 320, H = 176, g = cv.getContext("2d");
    cv.width = W * 2; cv.height = H * 2;
    const frame = now => {
      const pet = S.hang.pets[i];
      if (!cv.isConnected || !pet) return;
      requestAnimationFrame(frame);
      g.setTransform(2, 0, 0, 2, 0, 0);
      g.imageSmoothingEnabled = false;
      const sky = g.createLinearGradient(0, 0, 0, H);
      sky.addColorStop(0, "#8fd3f4"); sky.addColorStop(.72, "#d8f3ff"); sky.addColorStop(.73, "#8fd18a"); sky.addColorStop(1, "#6fb56c");
      g.fillStyle = sky; g.fillRect(0, 0, W, H);
      const calm = PalStage.calm, fed = now - fedAt, grew = now - grewAt, chew = fed > 420 && fed < 1300 && !calm, at = held === null ? stageOf(pet) : held, z = PalStage.petSize(at) * 1.6;
      const stretch = grew < 1000 && !calm ? 1 + Math.sin(grew / 1000 * Math.PI * 4) * .2 * (1 - grew / 1000) : 1;
      const base = H - 22 - (fed > 1300 && fed < 1900 && !calm ? Math.abs(Math.sin((fed - 1300) / 600 * Math.PI * 2)) * 12 : 0), tall = 16 * z;
      g.fillStyle = "#1b153033"; g.beginPath(); g.ellipse(W / 2, H - 21, 8 * z * .6, 4, 0, 0, 7); g.fill();
      g.save(); g.translate(W / 2, base); g.scale(z / 2 * stretch, z / 2 * (chew ? 1 - Math.abs(Math.sin(fed / 90)) * .08 : 1) * (2 - stretch));
      PalStage.petBody(g, Object.assign({}, pet, {stage: at, dress: petDress(pet)}), now, calm);
      g.restore();
      if (fed < 420) {                 // the berry on its way to its mouth
        const u = fed / 420, x = W / 2 + (1 - u) * 90, y = base - tall * .42 - Math.sin(u * Math.PI) * 40 + (1 - u) * 20;
        g.fillStyle = "#000"; g.font = `${24 - u * 8}px sans-serif`; g.textAlign = "center"; g.fillText("🍓", x, y);
      }
    };
    requestAnimationFrame(frame);
  }
  const petDress = pet => (S.hang.pet_steps || []).filter(([need]) => (pet.love || 0) >= need).map(([, key]) => key);
  let feeding = false;
  async function feed(i) {
    if (feeding) return;
    feeding = true;
    const out = await post("/pixel/room/do", {id: me, what: "pet", do: "feed", pet: i}).catch(() => null);
    feeding = false;
    if (!out || !out.ok) return;
    const was = stageOf(S.hang.pets[i]);
    petTake(out);
    fedAt = performance.now();
    PalStage.SFX.play("pop");
    const still = PalStage.calm ? 0 : 900;
    if (out.grew) held = was;
    if (out.grew) setTimeout(() => { held = null; grewAt = performance.now(); PalStage.SFX.play("levelup"); Joy.party(out.stage > 2 ? 180 : 90); if (sheet.isConnected) feedCard(i, true); }, still);
    if (out.grew) sheet.querySelectorAll(".joy-do .btn").forEach(b => { b.disabled = true; });
    else feedCard(i);
    if (stopRoom && roomPane === "pets") buildRoomButtons();
    if (!$("verdict").className.includes("good") && $("verdict").querySelector(".next-prize")) verdict("");
  }
  /** One line for the win card: the berry this run won. */
  function berryWin(r) {
    if (r.berries === undefined || !r.bricks) return "";
    const i = hungry(), pet = (S.hang.pets || [])[i];
    return `<p class="win-quest">🍓 +${r.bricks} grow berr${r.bricks === 1 ? "y" : "ies"}${pet ? ` <button class="btn small" data-feed="${i}">Feed ${esc(pet.name)}</button>` : " for your first pet"}</p>`;
  }
  document.addEventListener("click", e => { const b = e.target.closest("[data-feed]"); if (b && S) { PalStage.SFX.play("click"); feedCard(+b.dataset.feed); } });

  // ---- After a mission run --------------------------------------------------------------------------
  function won(r) {
    if (r.park) S.park = r.park;
    if (r.berries !== undefined) S.hang.berries = r.berries;
    if (r.spell) waiting.push({key: r.spell.key, super: r.spell.super});
  }
  /** Two short lines for the win card: how far the chapter's treasure is, and the brick. */
  function winLines(r) {
    const c = chapters().find(x => x.levels.some(l => l.key === mode)), s = c && spell(c.key);
    const prize = !c ? "" : r.spell ? `<p class="win-quest got">🎉 ${r.egg ? "And treasure" : "Chapter finished! Treasure"} is waiting!</p>`
      : c.left ? `<p class="win-quest">${s.icon} ${esc(s.name)} magic: <b>${more(c.left)}</b> ${pips(c.done, c.all)}</p>` : "";
    const belt = r.belt ? `<p class="win-quest got">🪐 You reached the <b>${r.belt.icon} ${esc(r.belt.name)}</b>: ${esc(r.belt.about)}!</p>` : "";
    const fewer = !r.fewer ? "" : r.fewer.done ? `<p class="win-quest got">⛳ Just ${r.fewer.lines} lines, like Pip! +${r.fewer.coins} 🪙</p>`
      : `<p class="win-quest">⛳ Extra challenge: can you do it in <b>${r.fewer.pip} lines</b>? Yours has ${r.fewer.lines}. (+${r.fewer.coins} 🪙)</p>`;
    const door = r.door ? `<p class="win-quest got">📅 Door ${r.door.n} of your winter calendar opened! +${r.door.coins} 🪙` +
      `${r.door.home ? ` And a 🔮 ${esc(r.door.home.name)} for your home!` : ""}${r.door.last ? " 🎉 That's every door!" : ""}</p>` : "";
    return ticketLine(r) + belt + door + fewer + (mode === "m1" ? prize : prize + brickLine(r));       // My Move has all its names to fit in
  }
  function brickLine(r) { return brickWords(r) + berryWin(r) + (r.shell ? `<p class="win-quest">🐚 A shell washed up on your 🏝️ island!</p>` : ""); }
  function brickWords(r) {
    if (!r.bricks || !r.park) return "";
    const p = r.park, gold = r.ride && r.ride.startsWith("gold:"), ride = r.ride && p.rides[r.ride.replace("gold:", "")];
    if (ride) return `<p class="win-quest got">${ride.icon} Your brick finished the <b>${gold ? "Gold " : ""}${esc(ride.name)}</b>! ${gold ? "Go and see it shine!" : "The class can ride it now!"}</p>`;
    return p.next ? `<p class="win-quest">🧱 +${r.bricks} for the class ${p.rides[p.next].icon} ${esc(p.name)}: <b>${p.have} of ${p.need}</b></p>` : "";
  }
  // ---- The box under the stage while they code: the next treasure --------------------------------------
  function idle() {
    if (!S || !S.magic || !view || view.free) return "";
    const i = hungry(), pet = (S.hang.pets || [])[i], n = S.hang.berries || 0;
    if (pet && n) return `<div class="next-prize"><canvas class="next-icon" data-petpic="${esc(pet.kind)}"></canvas><p><b>🍓 You have ${berries(n)}!</b>
      <small>Feed ${esc(pet.name)} to help it grow up.</small></p><button class="btn main" data-feed="${i}">🍓 Feed it</button></div>`;
    const c = target(mode), shut = S.hang.shut || {}, soon = Object.keys(shut).length && !S.hang.needs ? Math.min(...Object.values(shut)) : 0;
    if (soon && (!c || !c.left || soon <= c.left)) {      // 🔓 more of the Hang out opens sooner than the next magic
      const panes = Object.keys(shut).filter(p => shut[p] === soon), need = S.hang.tab_steps[panes[0]];
      return `<div class="next-prize"><span class="next-icon" aria-hidden="true">🔓</span><p><b>🎁 Next: ${panes.map(p => TAB_NAMES[p]).join(" and ")} in the Hang out</b>
        <small>${more(soon)} to open ${panes.length > 1 ? "them" : "it"} ${pips(need - soon, need)}</small></p></div>`;
    }
    if (!c) return "";
    const s = spell(c.key), sup = !c.left;
    return `<div class="next-prize"><span class="next-icon" aria-hidden="true">${s.icon}</span><p><b>🎁 Next: ${sup ? "SUPER " : ""}${esc(s.name)} magic</b>
      <small>${sup ? `Get the 💎 in ${c.icon} ${esc(c.name)}` : `${more(c.left)} to win it`} ${sup ? pips(c.gems, c.all, "💎") : pips(c.done, c.all)}</small></p><button class="btn" data-magic="${c.key}">👀 See it</button></div>`;
  }
  // ---- 🗺️ Missions: every chapter with its treasure ----------------------------------------------------
  function treasure(key) {
    const c = chapters().find(x => x.key === key), s = spell(key), level = S.magic.won[key] || 0;
    const words = level === 2 ? "⭐ SUPER!" : level ? `✔ Won! 💎 ${c.gems} of ${c.all} to make it SUPER` : `${more(c.left)} ${pips(c.done, c.all)}`;
    return `<button class="treasure${level ? " got" : ""}${level === 2 ? " super" : ""}" data-magic="${key}"><span class="t-icon" aria-hidden="true">${level ? s.icon : chestPic()}</span>
      <span><b>${level ? "" : s.icon + " "}${esc(s.name)}</b><small>${words}</small></span></button>`;
  }
  /** 🪐 The planet line at the top of the Missions map: the planet they're on, and what the next one needs. */
  function beltLine() {
    const b = S.belt, have = b.have ? S.belts[b.have - 1] : null, next = b.next ? S.belts[b.have] : null;
    const names = keys => keys.map(k => { const c = S.chapters.find(x => x.key === k); return c ? `${c.icon} ${esc(c.name)}` : k; }).join(", ");
    const needs = next ? [b.next.missions ? more(b.next.missions) : "", b.next.gems.length ? `a 💎 in ${names(b.next.gems)}` : ""].filter(Boolean).join(", and ") : "";
    return `<p class="belt-line"><b>🪐 ${have ? `${have.icon} ${esc(have.name)}` : "No planet yet"}</b><small>${next
      ? `Next: ${next.icon} ${esc(next.name)} (${esc(next.about)}). It needs ${needs}.` : "Every planet! You've been all the way round the Python galaxy."}</small></p>`;
  }
  function mapTop() {
    const won = Object.keys(S.magic.won).length, all = S.chapters.length, c = target(), p = S.park;
    const t = S.team_goal, team = !t ? "" : `<p class="belt-line"><b>🏆 Class goal: ${t.icon} ${t.need} ${esc(t.words)} together</b><small>${t.done ? "We did it! 🏆" : `${t.have} of ${t.need} so far. Everything you do adds to it.`}</small></p>`;
    const d = S.today_idea, ideaName = d ? `${d.icon} ${esc(d.name)}` : "";
    const idea = !d ? "" : `<p class="belt-line"><b>📅 Today's idea: ${ideaName}</b><small>${
      d.me === "behind" ? `It's coming up! Keep going with your missions to get there.`
      : d.me === "here" ? `That's where you are! ${esc(d.learn)}`
      : d.show_off && S.free_open && extraOn("show_off") ? `You know it already! Try its build: <button class="btn main" data-show-off="${esc(d.ch)}">🏗️ Show it off</button>`
      : `You know it already! Help a friend with it.`}</small></p>`;
    return `<div class="quest-top">${idea}${team}${S.belt ? beltLine() : ""}<p><b>🪄 Magic won: ${won} of ${all}</b><i class="goal-bar"><i style="width:${won / all * 100}%"></i></i><small>Finish a chapter to open its ${chestPic()} treasure.</small></p>` +
      (p && p.next ? `<p><b>${p.rides[p.next].icon} Our class builds: ${esc(p.name)}</b><i class="goal-bar"><i style="width:${p.have / p.need * 100}%"></i></i><small>🧱 ${p.have} of ${p.need}. Every mission is a brick!</small></p>` : "") + `</div>`;
  }
  // ---- 👋 Do: the magic they have, and the next one to win ---------------------------------------------
  /** 🎉 Try it!: 👋 Do, with the magic at the top, as soon as the Hang out has opened. */
  function goPane(tries = 20) {
    if (roomInfo && roomInfo.you && !$("hangView").hidden) { document.querySelector('#roomTabs [data-pane="do"]').click(); return; }
    if (tries) setTimeout(() => goPane(tries - 1), 250);
  }
  let readyAt = 0, allMagic = false;
  const MAGIC_SHOWN = 7;     // with the next one to win: two rows of four, not a wall of 34
  /** The magic cast lately on this computer, the latest first. */
  function recentMagic() {
    try { return JSON.parse(localStorage.getItem("pp-magic-recent") || "[]"); } catch (e) { return []; }
  }
  function doHtml() {
    if (!S.magic.on) return "";
    const won = Object.keys(S.magic.won), c = target(), next = c && c.left ? c : null, wait = readyAt > performance.now();
    const recent = recentMagic().filter(k => S.magic.won[k]);
    const keys = recent.concat(won.reverse().filter(k => !recent.includes(k)));     // used lately, then the newest won
    const room = MAGIC_SHOWN + (next ? 0 : 1), shown = allMagic ? keys : keys.slice(0, room);     // always two full rows
    return `<h4>🪄 Magic: ${won.length} of ${S.chapters.length}</h4><div class="magic-row${wait ? " wait" : ""}" id="magicRow">` +
      (next ? `<button data-magic="${next.key}" class="locked"><span>${spell(next.key).icon}</span>${esc(spell(next.key).name)}<small>🔒 ${more(next.left)}</small></button>` : "") +
      shown.map(k =>
        `<button data-cast="${k}" class="${S.magic.won[k] === 2 ? "super" : ""}"><span>${spell(k).icon}</span>${esc(spell(k).name)}</button>`).join("") + `</div>` +
      (keys.length > room ? `<button class="wide more-toggle" data-magic-all="1">${allMagic ? "▲ Fewer" : `✨ All my magic (${keys.length})`}</button>` : "");
  }
  async function cast(key) {
    PalStage.SFX.wake();
    try { localStorage.setItem("pp-magic-recent", JSON.stringify([key].concat(recentMagic().filter(k => k !== key)).slice(0, MAGIC_SHOWN + 1))); } catch (e) { /* no storage: newest first */ }
    const out = await tap("magic", {key});
    if (!out || out.error) { if (out && out.error.length > 3) tipFor(out.error, 3500); return; }
    readyAt = performance.now() + out.wait * 1000;
    const row = $("magicRow");
    if (row) row.classList.add("wait");
    setTimeout(() => { const r = $("magicRow"); if (r && readyAt <= performance.now() + 60) r.classList.remove("wait"); }, out.wait * 1000);
  }
  async function wearTitle(key) {
    const out = await post("/pixel/room/do", {id: me, what: "title", key}).catch(() => null);
    if (!out || !out.ok) return;
    S.magic.title = key;
    showRewards({badges: [{icon: "🏷️", name: key ? S.magic.titles[key] : "No title"}]});
    if (roomPane === "me" && stopRoom) buildRoomButtons();
  }
  let allTitles = false;
  /** 🏷️ The title you wear, in one line; ✏️ Change opens every title you have. */
  function titlesHtml() {
    const have = S.magic.titles, c = target(), next = c && c.left ? c : null, n = Object.keys(have).length;
    const now = S.magic.title && have[S.magic.title] ? esc(have[S.magic.title]) : "none";     // not "None": in a Python class that reads like Python
    const head = `<div class="title-now"><span>🏷️ Your title: <b>${now}</b><small>${n} of ${S.chapters.length + 1}</small></span>` +
      (n ? `<button data-titles-open="1" aria-expanded="${allTitles}">${allTitles ? "▲ Done" : "✏️ Change"}</button>` : "") + `</div>`;
    if (!allTitles && n) return head;
    return head + `<div class="title-row"><button data-title="" aria-pressed="${!S.magic.title}">None</button>` +
      Object.entries(have).map(([k, t]) => `<button data-title="${k}" aria-pressed="${S.magic.title === k}">${esc(t)}</button>`).join("") +
      (next ? `<button class="locked" data-magic="${next.key}">🔒 ${esc(spell(next.key).title)}</button>` : "") + `</div>`;
  }
  // ---- 🏆 Unlock: all the magic there is ---------------------------------------------------------------
  function unlockHtml() {
    return `<h4>🪄 Magic, won by finishing chapters</h4><div class="magic-all">` + chapters().map(c => {
      const level = S.magic.won[c.key] || 0;
      return `<button data-magic="${c.key}" class="${level ? "got" : ""}${level === 2 ? " super" : ""}" title="${esc(spell(c.key).name)}"><span>${spell(c.key).icon}</span><small>${level === 2 ? "⭐" : level ? "✔" : `${c.done}/${c.all}`}</small></button>`;
    }).join("") + `</div>`;
  }
  $("roomButtons").addEventListener("click", e => {
    const b = e.target.closest("[data-cast]"), t = e.target.closest("[data-title]");
    if (b) cast(b.dataset.cast);
    else if (t) { allTitles = false; wearTitle(t.dataset.title); }
    else if (e.target.closest("[data-titles-open]")) { allTitles = !allTitles; buildRoomButtons(); }
    else if (e.target.closest("[data-magic-all]")) { allMagic = !allMagic; buildRoomButtons(); }
    else if (e.target.closest("[data-park]")) openPark();
  });

  // ---- 🎡 The Fun Park ------------------------------------------------------------------------------------
  let boardSeen = "";
  function park(view) {
    if (!view) { if (roomStage) roomStage.state.park = null; return; }
    S.park = view;
    if (roomStage) roomStage.state.park = view;
    const board = sheet.isConnected && sheet.querySelector(".park-list");
    const now = JSON.stringify([view.open, view.gold, view.have, view.by]);
    if (board && now !== boardSeen) { boardSeen = now; board.innerHTML = parkRows(); paintRides(); }
  }
  function parkRows() {
    const p = S.park;
    return Object.entries(p.rides).map(([key, r]) => {
      const now = p.next === key, golden = p.open.includes(key) && (now || p.gold.includes(key)), open = p.open.includes(key) && !now, by = p.by[(golden ? "gold:" : "") + key] || [];
      const names = by.length ? `${open ? "Built by" : "Helping:"} ${by.slice(0, 6).map(esc).join(", ")}${by.length > 6 ? ` and ${by.length - 6} more` : ""}` : "";
      return `<div class="park-ride${open ? " got" : now ? " now" : ""}"><canvas data-ride="${key}"></canvas><p><b>${r.icon} ${golden ? "Gold " : ""}${esc(r.name)}</b>` +
        (open ? `<small>✔ ${golden ? "Gold!" : "Open!"} ${names}</small>` : now ? `<i class="goal-bar"><i style="width:${p.have / p.need * 100}%"></i></i><small>🧱 ${p.have} of ${p.need}. ${names}</small>` : `<small>🔒 🧱 ${r.bricks} bricks</small>`) + `</p></div>`;
    }).join("");
  }
  function paintRides() {
    sheet.querySelectorAll("[data-ride]").forEach(cv => { cv.width = 192; cv.height = 144; PalPark.picture(cv.getContext("2d"), cv.dataset.ride, 192, 144, S.park.gold.includes(cv.dataset.ride)); });
  }
  function openPark() {
    const p = S.park, next = nextCoding();
    PalStage.SFX.play("pop");
    put("Our Fun Park", `<div class="joy-card quest-card park-card"><p class="joy-word small">🎡 Our Fun Park</p>
      <p class="joy-say">${p.next && p.open.length === Object.keys(p.rides).length ? "All built! Now we turn it to gold." : p.next ? "The class builds it with bricks." : "The class built it all! 🎉"} You added <b>🧱 ${p.mine || 0}</b>.</p>
      <div class="park-list">${parkRows()}</div><p class="quest-how">🧱 A brick for every mission, Your turn and Fix it.</p>
      <div class="joy-do">${next && !next.free && p.next ? `<button class="btn main" data-quest-code="1">💻 Code a brick</button>` : ""}<button class="btn" data-quest-close="1">Close</button></div></div>`, ".btn");
    paintRides();
  }
  /** A click in the Fun Park, at a spot in the world. True when it was for a ride or the board. */
  function parkClick(x, y) {
    const places = roomStage.state.places || [], left = places.indexOf("funpark") * PalStage.W, p = roomStage.state.park;
    if (left < 0 || !p || x < left || x >= left + PalStage.W) return false;
    const dx = x - left;
    if (dx > 16 && dx < 64 && y > 112 && y < 152) { openPark(); return true; }
    const key = PalPark.at(dx, y, p);
    if (!key) return false;
    if (!p.open.includes(key)) { if (key === p.next) openPark(); return key === p.next; }
    const mine = myMember();
    if (mine && mine.rest === "ride:" + key) { tipFor("👇 Click the ground to get off.", 3500); return true; }
    tap("ride", {key}).then(out => {
      if (out && out.error) { if (out.error.length > 4) tipFor(out.error, 4000); }
      else if (key !== "fireworks") tipFor(`${p.rides[key].icon} Hop on! Click the ground to get off.`, 4500);
    });
    return true;
  }
  // ---- What happens in the Hang out -----------------------------------------------------------------------
  const told = new Set();
  function event(e, you) {
    if (e.kind === "petgrow" && e.grew && e.seat !== you && (e.pet.stage || 0) >= 3) {
      const who = roomStage && roomStage.state.room && roomStage.state.room.find(m => m.seat === e.seat), mine = myMember();
      if (who && mine && Math.abs(who.x - mine.x) < PalStage.W / 2) tipFor(`🍓 ${e.pet.name} grew into a ${e.word}! Code to grow your pet.`, 5000);
    } else if (e.kind === "parkopen") {
      banner(`${e.icon} The ${esc(e.name)} is ${e.gold ? "shining" : "open"}!<small>The class built it with code. Go to 🎡 Fun Park!</small>`, 6000, true);
      PalStage.SFX.play("party");
      Joy.party(160);
    } else if (e.kind === "magicoff") {
      S.magic.on = e.on;
      if (roomPane === "do") buildRoomButtons();
    } else if (e.kind === "fireworks") {
      const mine = myMember();
      if (mine && Math.abs(mine.x - e.x - PalStage.W / 2) < PalStage.W) banner(`🎆 <b>${esc(e.by)}</b> set off the fireworks!`, 3000);
    } else if (e.kind === "magic" && e.seat !== you && !S.magic.won[e.key] && !told.has(e.key) && roomStage) {
      const who = roomStage.state.room && roomStage.state.room.find(m => m.seat === e.seat), mine = myMember(), c = chapters().find(x => x.key === e.key);
      if (!who || !mine || Math.abs(who.x - mine.x) > PalStage.W / 2) return;        // only one they can see
      told.add(e.key);
      tipFor(`🪄 ${spell(e.key).icon} ${spell(e.key).name} magic! Finish ${c.icon} ${c.name} to win it.`, 5500);
    }
  }
  /** The state just came: older students get their card once. */
  function sync() { if (S.magic && S.magic.hello && Object.keys(S.magic.won).length && !waiting.some(w => w.hello)) waiting.push({hello: true}); }
  return {preview, feedCard, feed, growHtml, won, winLines, brickLine, idle, treasure, mapTop, doHtml, titlesHtml, unlockHtml, openPark, park, parkClick, event, sync, target, spell, pending: () => waiting.length > 0 || sheet.isConnected};
})();
