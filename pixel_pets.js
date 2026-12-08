// Pixel Pals: 🐾 Pets. Tap an egg to warm it up and it hatches into a pet that follows your
// pal around the Hang out. Anyone can click a pet to pat it. Names are picked, not typed.
// The server side is server.py room_pet; the pictures are PalStage.PET_ART.
"use strict";

let petNaming = -1;           // which pet's name list is open
let petHats = false;          // the hat list for the pet that's out
let petCollars = false;       // the collar list
let petShopOpen = false;      // the egg shelf
let petBusy = false;          // a tap on its way, so a fast double tap doesn't count twice
let petCardTimer = 0;
// 🎓 Pet school (pixel_petschool.py): the code box for the pet that's out. What's typed survives the pane being rebuilt.
let petSchool = null;         // {code, chips, name} while the box is open
let schoolDraft = null, schoolCaret = null, schoolMsg = "";
const PET_TRICKS = [["fetch", "🎾", "Fetch"], ["hop", "🦘", "Hop"], ["spin", "🌀", "Spin"], ["love", "💕", "Hug"], ["nap", "💤", "Nap"]];

const petKinds = () => S.hang.pet_kinds || {};
const eggKinds = () => S.hang.egg_kinds || {};
const myPets = () => S.hang.pets || [];
const myEggs = () => S.hang.eggs || [];
const petName = kind => (petKinds()[kind] || {name: kind}).name;
function petTake(out) {
  if (!out) return;
  if (out.pets) S.hang.pets = out.pets;
  if (out.eggs) S.hang.eggs = out.eggs;
  if (out.out !== undefined) S.hang.pet_out = out.out;
  if (out.today) S.hang.today = out.today;
  if (out.berries !== undefined) S.hang.berries = out.berries;
  if (out.riding !== undefined) S.hang.riding = out.riding;
  if (out.collars) S.hang.collars = out.collars;
  if (out.coins !== undefined) { S.hang.coins = out.coins; coinsSeen = out.coins; paintCoins(); }
}
/** Draws a pet (or its dark shape, for one not found yet) into a canvas. */
function petPictureInto(cv, kind, zoom = 3, shadow = false, shiny = false) {
  const img = PalStage.petPicture(kind, 1, shiny);
  if (!img) return;
  cv.width = img.width * zoom; cv.height = img.height * zoom;
  const g = cv.getContext("2d");
  g.imageSmoothingEnabled = false;
  g.drawImage(img, 0, 0, cv.width, cv.height);
  if (shadow) { g.globalCompositeOperation = "source-in"; g.fillStyle = "#b9b2c9"; g.fillRect(0, 0, cv.width, cv.height); }
}
// An egg, drawn here so it can wobble and crack as it warms up.
const EGG_INK = {egg: ["#fff7e6", "#f0dcb4"], spotty: ["#e8f6ff", "#7ab8ff"], golden: ["#ffe58a", "#f2b630"], snow: ["#f4fbff", "#9fd8ee"], legend: ["#6a4fd0", "#ffd93b"]};
function eggPictureInto(cv, egg, warm, zoom = 4) {
  const rows = ["....kkkk....", "...kwwwwk...", "..kwwwwwwk..", ".kwwswwwwwk.", ".kwwwwwwswk.", "kwwwwwwwwwwk",
                "kwswwwwwwwwk", "kwwwwwswwwwk", "kwwwwwwwwswk", ".kwwswwwwwk.", "..kwwwwwwk..", "...kkkkkk..."];
  const [w, s] = EGG_INK[egg] || EGG_INK.egg, ink = {k: "#1b1530", w, s: egg === "egg" ? w : s};
  const crack = [[3, 5], [4, 6], [5, 5], [6, 6], [7, 7], [6, 4], [5, 3], [8, 6]].slice(0, Math.max(0, warm * 2 - 2));
  cv.width = 12 * zoom; cv.height = 12 * zoom;
  const g = cv.getContext("2d");
  rows.forEach((row, y) => Array.from(row).forEach((ch, x) => {
    if (ch === ".") return;
    g.fillStyle = crack.some(([cy, cx]) => cy === y && cx === x) ? "#1b1530" : ink[ch];
    g.fillRect(x * zoom, y * zoom, zoom, zoom);
  }));
}

function schoolKeep() {
  const t = $("schoolCode");
  if (!t) return;
  schoolDraft = t.value;
  schoolCaret = document.activeElement === t ? [t.selectionStart, t.selectionEnd] : null;
}
function schoolHtml(pet) {
  const code = schoolDraft !== null ? schoolDraft : petSchool.code;
  return `<div class="school-head"><canvas data-petpic="${esc(pet.kind)}" data-zoom="2"${pet.shiny ? ' data-shiny="1"' : ""}></canvas><b>🎓 Teach ${esc(pet.name)} a routine</b></div>
    <div class="card-box school-box">
      <textarea id="schoolCode" rows="4" spellcheck="false" autocapitalize="off" aria-label="${esc(pet.name)}'s routine">${esc(code)}</textarea>
      <button class="wide school-run" data-school-run="1"><span>▶</span>Show me, ${esc(pet.name)}!</button>
      <p id="schoolMsg" class="me-note" role="status">${schoolMsg || `Each line is one trick. ${esc(pet.name)} does it for everyone here.`}</p>
      <div class="school-chips">${petSchool.chips.map(c => `<button class="chip" data-school-chip="${esc(c)}">${esc(c)}</button>`).join("")}</div>
      ${petSchool.class_example ? `<button class="wide" data-school-class="1"><span>🐣</span>Make it a class, like in My Own Kind of Thing</button>` : ""}
      <p class="me-note">💡 Try a loop: <code>for i in range(3):</code> then push the trick in under it. Up to 8 tricks.</p>
    </div>
    <button class="wide" data-school-close="1"><span>✔</span>Done</button>`;
}
function schoolBack() {
  const t = $("schoolCode");
  if (!t || !schoolCaret) return;
  t.focus({preventScroll: true});
  t.setSelectionRange(...schoolCaret);
}
async function schoolOpen() {
  const out = await tap("pet", {do: "school"});
  if (!out || !out.ok) { if (out && out.error) tipFor(out.error, 4000); return; }
  petSchool = {code: out.code, chips: out.chips, class_example: out.class_example};
  schoolDraft = schoolCaret = null; schoolMsg = "";
  PalStage.SFX.play("click");
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
}
async function schoolRun() {
  const t = $("schoolCode");
  if (!t) return;
  const code = t.value, out = await tap("pet", {do: "school", code});
  if (!out) { schoolMsg = "Couldn't reach the game. Try again."; }
  else if (out.error) schoolMsg = esc(out.error);
  else if (!out.ran) {
    schoolMsg = `🐞 ${esc(out.message)}${out.bug ? `<br><i class="bug-wiggle">${out.bug.emoji}</i> A <b>${esc(out.bug.name)}</b>! Fix it to catch it for your 🫙 jar.` : ""}`;
    PalStage.SFX.play("nope");
  } else {
    petTake(out);
    petSchool.code = code; schoolDraft = null;
    schoolMsg = esc(out.message) + (out.paid ? ` +${out.paid} 🪙` : "");
    if (out.bug) { schoolMsg = `${out.bug.emoji} You caught a <b>${esc(out.bug.name)}</b>! ` + schoolMsg; if (S.bugs) S.bugs[out.bug.key] = out.bug.count; }
    if (out.badges && out.badges.length) showRewards({badges: out.badges});
    PalStage.SFX.play("pop");
  }
  schoolKeep();
  buildRoomButtons();
}
function buildPetPane(box) {
  if (!S.hang.pet_kinds) { box.innerHTML = `<p class="me-note">Reload the page to see your 🐾 Pets.</p>`; return; }
  const pets = myPets(), eggs = myEggs(), need = S.hang.pet_warm || 5;
  let html = "";
  if (petSchool && pets[S.hang.pet_out]) {
    schoolKeep();
    box.innerHTML = schoolHtml(pets[S.hang.pet_out]);
    paintPetPictures(box);
    schoolBack();
    return;
  }
  petSchool = null;
  if (eggs.length) {
    html += `<h4>🥚 Your eggs: tap one to warm it up!</h4>`;
    html += eggs.map((e, i) => `<button class="pet-egg" data-pet-warm="${i}"><canvas data-eggpic="${i}"></canvas>` +
      `${esc((eggKinds()[e.egg] || {}).name || "Egg")}<small>${"🔥".repeat(e.warm)}${"·".repeat(Math.max(0, need - e.warm))} ${need - e.warm} more ${need - e.warm === 1 ? "tap" : "taps"}</small></button>`).join("");
  }
  const outI = S.hang.pet_out;
  if (petNaming >= 0 && pets[petNaming]) {
    const pet = pets[petNaming];
    html = `<div class="mk-card"><canvas data-petpic="${esc(pet.kind)}" data-zoom="4"></canvas><p><b>Pick a name for your ${esc(petName(pet.kind).toLowerCase())}</b><br><small>Now: ${esc(pet.name)}</small></p></div>
      <div class="mk-chips">` + [petName(pet.kind), ...(S.hang.pet_names || [])].map(n =>
        `<button data-pet-name="${esc(n)}" aria-pressed="${n === pet.name}">${esc(n)}</button>`).join("") +
      `</div><button class="wide" data-pet-naming="-1"><span>✔</span>Done</button>`;
    box.innerHTML = html;
    paintPetPictures(box);
    return;
  }
  if (petCollars && pets[outI]) {
    const pet = pets[outI], kinds = S.hang.collar_kinds || {}, have = S.hang.collars || [];
    html = `<div class="mk-card"><canvas data-petpic="${esc(pet.kind)}" data-zoom="4"></canvas><p><b>A collar for ${esc(pet.name)}</b><br><small>Buy one once, then any pet can wear it.</small></p></div>` +
      `<button data-pet-collar="" aria-pressed="${!pet.collar}"><span>🚫</span>No collar</button>` +
      Object.entries(kinds).map(([k, c]) => `<button data-pet-collar="${k}" aria-pressed="${pet.collar === k}"${have.includes(k) || S.hang.coins >= c.price ? "" : ' aria-disabled="true" class="dear"'}>` +
        `<span class="collar-swatch collar-${k}"></span>${c.legend ? "👑 " : ""}${esc(c.name)}<small>${pet.collar === k ? "✅ On" : have.includes(k) ? "Yours" : `🪙 ${c.price}`}</small></button>`).join("") +
      `<button class="wide" data-pet-collars="0"><span>✔</span>Done</button>`;
    box.innerHTML = html;
    paintPetPictures(box);
    return;
  }
  if (petHats && pets[outI]) {
    const pet = pets[outI], hats = (S.hang.gifts || []).filter(k => (S.hang.catalog[k] || {}).slot === "hat");
    html = `<div class="mk-card"><canvas data-petpic="${esc(pet.kind)}" data-zoom="4"></canvas><p><b>Pick a hat for ${esc(pet.name)}</b><br><small>Any hat you have!</small></p></div>` +
      `<button data-pet-hat="" aria-pressed="${!pet.hat}"><span>🚫</span>No hat</button>` +
      hats.map(k => `<button data-pet-hat="${esc(k)}" aria-pressed="${pet.hat === k}"><canvas data-pic="${esc(k)}"></canvas>${esc(S.hang.catalog[k].name)}</button>`).join("") +
      (hats.length ? "" : `<p class="me-note">No hats yet! Finish a mission to open a gift box, or buy one in 🛍️ Shop.</p>`) +
      `<button class="wide" data-pet-hats="0"><span>✔</span>Done</button>`;
    box.innerHTML = html;
    paintPetPictures(box);
    box.querySelectorAll("[data-pic]").forEach(cv => wearInto(cv, cv.dataset.pic, 2));
    return;
  }
  if (pets[outI]) html = Quest.growHtml(pets[outI], outI) + html;
  html += boltCardHtml() + `<h4>🐾 Your pets: ${pets.length}</h4>`;
  if (!pets.length) html += `<p class="me-note">${eggs.length ? "Tap your egg above! Something is inside… 👀" : "Get an egg below and hatch a pet!"}</p>`;
  else {
    html += `<p class="me-note">Your pet follows you around. Friends can click it to pat it! 💕</p>`;
    html += pets.map((pet, i) => `<button class="pet-card" data-pet-out="${i}" aria-pressed="${i === outI}"><canvas data-petpic="${esc(pet.kind)}"${pet.shiny ? ' data-shiny="1"' : ""}></canvas>` +
      `${pet.shiny ? "✨ " : ""}${esc(pet.name)}<small>${i === outI ? "✅ With you" : "Take it out"}${pet.love ? ` · 💕${pet.love}` : ""}</small></button>`).join("");
    if (outI >= 0 && pets[outI]) html += petLoveHtml(pets[outI]) + `<h4>🎾 Play with ${esc(pets[outI].name)}</h4>` +
      `<button class="wide school-open" data-school-open="1"><span>🎓</span>Pet school: code a routine for ${esc(pets[outI].name)}<small>${pets[outI].routine ? "✅ It knows one! Friends see it when they pat it." : "Friends see it when they pat your pet"}</small></button>` +
      PET_TRICKS.map(([name, icon, word]) => `<button data-pet-trick="${name}"><span>${icon}</span>${word}</button>`).join("") +
      petSnacksHtml() +
      `<button data-pet-hats="1"><span>🎩</span>Put a hat on it</button>` +
      `<button data-pet-collars="1"><span>🎀</span>Collars</button>` +
      `<button data-pet-naming="${outI}"><span>✏️</span>Give it a name</button>` +
      `<button data-pet-out="${outI}"><span>🏠</span>Leave it at home</button>`;
  }
  html += `<h4>🛒 Get an egg</h4>` + nextChapterEggHtml() + eggShopHtml();
  html += `<h4>📖 Pet book: ${new Set(pets.map(p => p.kind)).size} of ${Object.keys(petKinds()).length}</h4>
    <div class="pet-book">` + Object.entries(petKinds()).map(([k, p]) => {
      const have = pets.some(x => x.kind === k), egg = eggKinds()[p.egg] || {name: ""};
      return `<button class="pet-slot${have ? " got" : ""}" data-pet-book="${k}" title="${have ? esc(p.name) : `A ${esc(egg.name.toLowerCase())} might have this one`}"><canvas data-petpic="${k}" data-zoom="2"${have ? "" : " data-shadow=\"1\""}></canvas><small>${have ? esc(p.name) : "?"}</small></button>`;
    }).join("") + `</div>`;
  box.innerHTML = html;
  paintPetPictures(box);
}
// 💕 How much love the pet out has, and what it wins next.
function petLoveHtml(pet) {
  const love = pet.love || 0, steps = S.hang.pet_steps || [], next = steps.find(([need]) => love < need);
  const icons = {bow: "🎀", sparkle: "✨", crown: "👑"};
  const won = steps.filter(([need]) => love >= need).map(([, key]) => icons[key] || "").join(" ");
  const today = pet.love_day && pet.love_day[0] === S.hang.today ? pet.love_day[1] : 0;
  const full = today >= (S.hang.pet_love_day || 15);
  return `<div class="pet-love"><b>💕 ${esc(pet.name)}: ${love} love</b>${won ? ` <span>${won}</span>` : ""}` +
    (next ? `<i class="goal-bar"><i style="width:${Math.round(100 * love / next[0])}%"></i></i><small>${icons[next[1]]} ${esc(pet.name)} wins ${esc(next[2])} at ${next[0]} 💕. Pats from friends count too!</small>`
          : `<small>👑 ${esc(pet.name)} has won everything! So loved!</small>`) +
    (full ? `<small>😴 ${esc(pet.name)} is full of love for today. More tomorrow!</small>` : "") + `</div>`;
}
function petSnacksHtml() {
  const snacks = (S.hang.made || []).filter(t => t.kind === "snack");
  return snacks.slice(0, 3).map(t => `<button data-pet-snack="${esc(t.key)}"><canvas data-mkpic="${esc(t.key)}"></canvas>Feed it the ${esc(t.name.toLowerCase())}<small>+${3} 💕</small></button>`).join("");
}
// 💻 The next free egg from coding: the first chapter with an egg that isn't finished yet.
function nextChapterEggHtml() {
  const eggs = S.hang.chapter_eggs || {};
  const ch = (S.chapters || []).find(c => eggs[c.key] && c.levels.some(l => !l.stars[0]));
  if (!ch) return "";
  return `<p class="me-note">💻 A free ${esc((eggKinds()[eggs[ch.key]] || {name: "egg"}).name.toLowerCase())} when you finish the ${esc(ch.icon || "")} ${esc(ch.name)} missions!</p>`;
}
function eggShopHtml() {
  const have = new Set(myPets().map(p => p.kind));
  return Object.entries(eggKinds()).filter(([, egg]) => egg.season !== "winter" || (S.hang.winter && S.hang.winter.on)).map(([key, egg]) => {
    const inside = Object.entries(petKinds()).filter(([, p]) => p.egg === key), got = inside.filter(([k]) => have.has(k)).length;
    return `<button class="pet-buy${egg.legend ? " legend" : ""}" data-pet-buy="${key}" ${S.hang.coins < egg.price ? "aria-disabled=\"true\"" : ""}><canvas data-eggshop="${key}"></canvas>` +
      `${egg.season ? "❄️ " : egg.legend ? "👑 " : ""}${esc(egg.name)}<small>🪙 ${egg.price} · found ${got} of ${inside.length}</small></button>`;
  }).join("");
}
function paintPetPictures(box) {
  if (typeof mkPictureInto === "function") box.querySelectorAll("[data-mkpic]").forEach(cv => { const t = madeThing(cv.dataset.mkpic); if (t) mkPictureInto(cv, t.art, 30); });
  paintBotPictures(box);
  box.querySelectorAll("[data-petpic]").forEach(cv => petPictureInto(cv, cv.dataset.petpic, +(cv.dataset.zoom || 3), !!cv.dataset.shadow, !!cv.dataset.shiny));
  box.querySelectorAll("[data-eggpic]").forEach(cv => { const e = myEggs()[+cv.dataset.eggpic]; if (e) eggPictureInto(cv, e.egg, e.warm); });
  box.querySelectorAll("[data-eggshop]").forEach(cv => eggPictureInto(cv, cv.dataset.eggshop, 0, 3));
}

async function petWarm(i, el) {
  if (petBusy) return;
  petBusy = true;
  // Each tap shakes the egg harder and rings a higher note, and sparks fly off it.
  const warm = (myEggs()[i] || {}).warm || 0, box = el.getBoundingClientRect();
  el.style.setProperty("--shake", 1 + warm * .3);
  if (!document.body.classList.contains("calm")) { el.classList.remove("wobble"); void el.offsetWidth; el.classList.add("wobble"); }
  PalStage.SFX.play("boing");
  const out = await tap("pet", {do: "warm", egg: i});
  petBusy = false;
  if (!out || out.error) { if (out && out.error && out.error.length > 8) tipFor(out.error); return; }
  PalStage.SFX.plink(3 + warm * 2);
  Joy.party(out.hatched ? 90 : 6 + warm * 5, {x: box.left + box.width / 2, y: box.top + box.height / 3});
  petTake(out);
  if (out.hatched) {
    petNaming = -1;
    PalStage.SFX.play("levelup");
    showHatched(out.hatched);
    if (out.hatched.badges && out.hatched.badges.length) setTimeout(() => showRewards({badges: out.hatched.badges}), 1200);
  }
  buildRoomButtons();
}
function showHatched(h) {
  const el = $("giftCard");
  const i = myPets().length - 1;
  el.innerHTML = `<h3>${h.shiny ? "✨ WOW! A SHINY" : "🐣 It's a"} ${esc(petName(h.kind).toLowerCase())}!</h3><canvas id="petHatchPic"></canvas>
    <p>${h.shiny ? "Shiny pets are super rare! It sparkles all the time. " : ""}${h.new ? "A new one for your 📖 Pet book! " : ""}It will follow you everywhere. Friends can click it to pat it.</p>
    <div class="gift-row"><button class="gift-use" data-pet-card="name" data-i="${i}"><span>✏️</span> Give it a name</button>
    <button data-pet-card="ok">Yay! 🎉</button></div>`;
  petPictureInto($("petHatchPic"), h.kind, 6, false, h.shiny);
  el.hidden = false;
  setTimeout(() => { PalStage.SFX.play("fanfare"); Joy.party(h.shiny ? 220 : 140); }, PalStage.calm ? 0 : 500);
  clearTimeout(petCardTimer);
  petCardTimer = setTimeout(() => { if (el.querySelector("[data-pet-card]")) el.hidden = true; }, 20000);
}
$("giftCard").addEventListener("click", e => {
  const b = e.target.closest("[data-pet-card]");
  if (!b) return;
  e.stopPropagation();
  $("giftCard").hidden = true;
  clearTimeout(petCardTimer);
  if (b.dataset.petCard === "name") { petNaming = +b.dataset.i; roomPane = "pets"; buildRoomButtons(); $("roomButtons").scrollTop = 0; }
  PalStage.SFX.play("click");
});
$("roomButtons").addEventListener("click", async e => {
  if (roomPane !== "pets" && roomPane !== "shop") return;     // 🥚 eggs are in the Shop list too
  const el = e.target.closest("button");
  if (!el || el.disabled) return;
  const d = el.dataset;
  if (d.schoolOpen !== undefined) { schoolOpen(); return; }
  if (d.schoolClose !== undefined) { petSchool = null; schoolDraft = null; schoolMsg = ""; PalStage.SFX.play("click"); buildRoomButtons(); return; }
  if (d.schoolRun !== undefined) { schoolRun(); return; }
  if (d.schoolClass !== undefined) {        // 🐣 the routine as a class: the box gets an example to change
    const t = $("schoolCode");
    if (t && petSchool && petSchool.class_example) { t.value = petSchool.class_example; schoolKeep(); t.focus(); }
    schoolMsg = "🐣 Now it's a class! Change the tricks in show(), or the name in MyPet( ). Then press Show me.";
    const m = $("schoolMsg"); if (m) m.textContent = schoolMsg;
    return;
  }
  if (d.schoolChip !== undefined) {         // a chip adds its line under the last one, pushed in like the line above
    const t = $("schoolCode"), lines = t.value.replace(/\s+$/, "").split("\n"), last = lines[lines.length - 1] || "";
    const pad = /:\s*$/.test(last) ? (last.match(/^\s*/)[0] + "    ") : last.match(/^\s*/)[0];
    t.value = (t.value.trim() ? t.value.replace(/\s+$/, "") + "\n" : "") + pad + d.schoolChip + "\n";
    t.focus(); t.setSelectionRange(t.value.length, t.value.length);
    PalStage.SFX.plink(2 + lines.length);
    return;
  }
  if (d.petBook !== undefined) {        // 📖 a pet you have comes out; a grey one says which egg might have it
    const i = myPets().findIndex(p => p.kind === d.petBook), kind = petKinds()[d.petBook] || {};
    if (i < 0) { tipFor(`📖 A ${((eggKinds()[kind.egg] || {}).name || "egg").toLowerCase()} might have a ${(kind.name || "pet").toLowerCase()} inside!`, 5000); PalStage.SFX.play("click"); return; }
    if (i !== S.hang.pet_out) petTake(await tap("pet", {do: "out", pet: i}));
    PalStage.SFX.play("pop"); buildRoomButtons();
  } else if (d.petWarm !== undefined) petWarm(+d.petWarm, el);
  else if (d.petFeed !== undefined) Quest.feedCard(+d.petFeed);
  else if (d.petRide !== undefined) {
    const out = await tap("pet", {do: "ride"});
    if (out && out.ok) { petTake(out); PalStage.SFX.play("boing"); buildRoomButtons(); if (S.hang.riding) tipFor(`🐾 You ride ${myPets()[S.hang.pet_out].name}! Click the ground to go.`, 4500); }
    else if (out && out.error && out.error.length > 5) tipFor(out.error, 4000);
  } else if (d.petOut !== undefined) {
    PalStage.SFX.play("click");
    petTake(await tap("pet", {do: "out", pet: +d.petOut}));
    buildRoomButtons();
  } else if (d.petCollars !== undefined) { petCollars = d.petCollars === "1"; petHats = false; PalStage.SFX.play("click"); buildRoomButtons(); $("roomButtons").scrollTop = 0; }
  else if (d.petCollar !== undefined) {
    const out = await tap("pet", {do: "collar", pet: S.hang.pet_out, collar: d.petCollar || null});
    if (!out || out.error) { if (out && out.error) { tipFor(out.error, 6000); PalStage.SFX.play("nope"); } return; }
    petTake(out); PalStage.SFX.play("pop"); buildRoomButtons();
  } else if (d.petHats !== undefined) { petHats = d.petHats === "1"; PalStage.SFX.play("click"); buildRoomButtons(); $("roomButtons").scrollTop = 0; }
  else if (d.petHat !== undefined) {
    const out = await tap("pet", {do: "hat", pet: S.hang.pet_out, hat: d.petHat || null});
    if (out && out.ok) { petTake(out); PalStage.SFX.play("pop"); buildRoomButtons(); }
  } else if (d.petNaming !== undefined) { petNaming = +d.petNaming; PalStage.SFX.play("click"); buildRoomButtons(); $("roomButtons").scrollTop = 0; }
  else if (d.petTrick !== undefined) {
    const out = await tap("pet", {do: "trick", name: d.petTrick});
    if (out && out.error === "wait") PalStage.SFX.play("click");
    else if (out && out.ok) { petTake(out); buildRoomButtons(); }
  } else if (d.petSnack !== undefined) {
    const out = await tap("pet", {do: "snack", item: d.petSnack});
    if (out && out.ok) { petTake(out); mkTakeBag(out); buildRoomButtons(); }
  } else if (d.petName !== undefined) {
    const out = await tap("pet", {do: "name", pet: petNaming, name: d.petName});
    petTake(out);
    PalStage.SFX.play("pop");
    buildRoomButtons();
  } else if (d.petBuy !== undefined) {
    const egg = eggKinds()[d.petBuy];
    if (S.hang.coins < egg.price) { tipFor(`🪙 The ${egg.name.toLowerCase()} costs ${egg.price}. You need ${egg.price - S.hang.coins} more. A coding mission pays the most!`, 6000); PalStage.SFX.play("nope"); return; }
    const out = await tap("pet", {do: "buy", egg: d.petBuy});
    if (!out || out.error) { if (out && out.error) tipFor(out.error, 6000); return; }
    petTake(out);
    PalStage.SFX.play("gift");
    tipFor(`🥚 You got a ${egg.name.toLowerCase()}! Tap it to warm it up.`, 5000);
    roomPane = "pets";      // bought in the Shop: straight to the egg
    buildRoomButtons();
    $("roomButtons").scrollTop = 0;
  }
});
/** The pet under a click in the Hang out, if there is one: a click pats it. */
function petAt(x, y) {
  const home = roomStage && roomStage.homePets ? roomStage.homePets() : [];
  return [...home, ...((roomStage && roomStage.state.room) || []).map(m => m.pet).filter(Boolean)].reverse().find(p => {
    const k = PalStage.scaleAt(p.y), base = PalStage.groundOf(p);
    return Math.abs(x - p.x) < 15 * k * PalStage.petSize(p.stage) / 2 && y > base - 15 * k * PalStage.petSize(p.stage) && y < base + 4;
  });
}

// ---- 🎁 Today's surprise -------------------------------------------------------------------------
let dailyBusy = false;
function paintDaily() {
  const el = $("dailyGift");
  if (!el || !S || !S.hang || el.classList.contains("daily-shake")) return;     // it's being opened
  const d = S.hang.daily;
  el.hidden = !(d && d.ready && roomInfo && roomInfo.open && roomInfo.you !== null && roomInfo.you !== undefined &&
                !$("hangView").hidden && $("hangNews").hidden && $("giftCard").hidden &&
                performance.now() > welcomeUntil + 2000);       // one new thing at a time: after the welcome
}
setInterval(paintDaily, 1000);
$("dailyGift").addEventListener("click", async () => {
  if (dailyBusy) return;
  dailyBusy = true;
  PalStage.SFX.wake();
  const out = await tap("daily");
  dailyBusy = false;
  if (!out || out.error) { if (out && out.error) tipFor(out.error); S.hang.daily = Object.assign({}, S.hang.daily, {ready: false}); paintDaily(); return; }
  S.hang.daily = out.daily;
  if (out.gifts) S.hang.gifts = out.gifts;
  petTake(out);
  // The present shakes three times, a note higher each time... then bursts open.
  const box = $("dailyGift"), wait = PalStage.calm ? 0 : 900;
  dailyBusy = true;
  if (wait) {
    box.classList.add("daily-shake");
    [0, 300, 600].forEach((t, i) => setTimeout(() => PalStage.SFX.plink(4 + i * 3), t));
  }
  setTimeout(() => {
    const r = box.getBoundingClientRect();
    box.classList.remove("daily-shake");
    box.hidden = true;
    dailyBusy = false;
    Joy.party(70, {x: r.left + r.width / 2, y: r.top + r.height / 2});
    showDailyPrize(out.prize, out.daily);
    if (roomPane === "pets" || roomPane === "me") buildRoomButtons();
  }, wait);
});
function showDailyPrize(prize, daily) {
  const el = $("giftCard"), left = daily.every - daily.count % daily.every;
  const next = left === daily.every ? "" : left === 1 ? "Tomorrow's surprise is a 🥚 golden egg!" : `${left} more days and a surprise is a 🥚 golden egg!`;
  let title = "", text = "", go = "";
  if (prize.kind === "coins") { title = `🪙 ${prize.coins} coins!`; text = "Spend them in 🛍️ Shop, or on an egg in 🐾 Pets."; }
  else if (prize.kind === "egg") { title = `🥚 A ${esc(prize.name.toLowerCase())}!`; text = "Tap it in 🐾 Pets to hatch it."; go = "pets"; }
  else { title = `🎉 ${esc(prize.name)}!`; text = "Something new to wear. Put it on in 🧢 Me."; go = "me"; }
  el.innerHTML = `<h3>🎁 Today's surprise</h3><canvas id="dailyPic"></canvas><p style="font-size:20px;color:#d9477e">${title}</p>
    <p>${text}${next ? `<br><small>${next}</small>` : ""}</p>
    <div class="gift-row">${go ? `<button class="gift-use" data-daily-go="${go}"><span>👉</span> Show me</button>` : ""}<button data-daily-go="">Yay! 🎉</button></div>`;
  const cv = $("dailyPic");
  if (prize.kind === "egg") eggPictureInto(cv, prize.egg, 0, 5);
  else if (prize.kind === "wear") {
    const img = PalStage.wearPicture(prize.key);
    if (img) { cv.width = img.width * 4; cv.height = img.height * 4; const g = cv.getContext("2d"); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, cv.width, cv.height); }
  } else cv.hidden = true;
  el.hidden = false;
  PalStage.SFX.play("gift");
}
$("giftCard").addEventListener("click", e => {
  const b = e.target.closest("[data-daily-go]");
  if (!b) return;
  e.stopPropagation();
  $("giftCard").hidden = true;
  PalStage.SFX.play("click");
  if (b.dataset.dailyGo) { roomPane = b.dataset.dailyGo; buildRoomButtons(); $("roomButtons").scrollTop = 0; }
});
