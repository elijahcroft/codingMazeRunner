// Pixel Pals: the Hang out. Everyone's pal is in one soft little world at the same
// moment, and what one child taps, everyone sees. Words are tapped from a list unless
// the teacher turns typing on.
"use strict";

let roomStage = null, stopRoom = null, stopBack = null, roomInfo = null, roomJoining = false, roomPane = "do";
let artArmed = null, moveReadyAt = 0, clapFor = null, clapTimer = 0, bannerTimer = 0;
let furnArmed = null, buyArmed = null, fishing = null, homeSeen = "", peopleSeen = "", coinsSeen = null, houseSeen = "";
let weddingAsk = null, weddingSeen = "", birthdayPartySeen = 0, birthdayBannerUntil = 0;
let houseBusy = false, houseInviteSeen = null;
let newsShown = false, newsDeferred = false, newsMarkPending = false;     // ✨ the one-time New! card
let welcomeUntil = 0;     // the first-time welcome banner is up until then
let muralInk = 0, muralWhoMode = false;     // 🖼️ the colour picked, and "who painted?" instead of painting
// At home: ✋ moving things (a click picks one up, instead of playing with it), and which room is on screen.
let moving = false, roomInView = 0;
const atHome = () => !!(roomInfo && roomInfo.home), myHome = () => atHome() && roomInfo.home.mine;
const onIsland = () => !!(roomInfo && roomInfo.island), myIsland = () => onIsland() && roomInfo.island.mine;     // 🏝️

const ROOM_PANES = {
  do: [["👋", "Wave", "move", "wave"], ["💃", "Dance", "move", "dance"], ["🦘", "Jump", "move", "jump"], ["🎉", "Cheer", "move", "cheer"],
       ["🌀", "Spin", "move", "spin"], ["😴", "Nap", "move", "nap"], ["🪑", "Sit", "rest", "sit"], ["📖", "Read", "rest", "read"], ["😊", "Happy", "feel", "happy"], ["😢", "Sad", "feel", "sad"],
       ["😮", "Wow", "feel", "surprised"], ["😠", "Cross", "feel", "angry"], ["🤪", "Silly", "feel", "silly"], ["😎", "Cool", "feel", "cool"]],
  party: [["💕", "Hearts", "fx", "hearts"], ["🌸", "Petals", "fx", "petals"], ["🎊", "Confetti", "fx", "confetti"], ["⭐", "Stars", "fx", "stars"],
          ["💐", "Flowers", "fx", "bouquet"], ["🔔", "Bells", "fx", "bells"], ["🎵", "Wedding music", "fx", "march"], ["🎂", "Cake", "fx", "cake"]],
};
// The Python for a Hang out button, so playing shows the code that does the same thing.
function tapCode(what, name) {
  if (what === "move" && name !== "nap") return name + "()";
  if (what === "feel") return `feel("${name}")`;
  if (what === "fx" && ["hearts", "stars", "confetti"].includes(name)) return name + "()";
  return "";
}
const PLACE_NAMES = {park: ["🌳", "Park"], wedding: ["💒", "Wedding"], beach: ["🏖️", "Beach"], night: ["🌙", "Night"],
                     snowy: ["⛄", "Snowy hill"], candy: ["🍭", "Candy land"], space: ["🚀", "Space"], sea: ["🌊", "Under the sea"],
                     petpark: ["🐾", "Pet Park"], market: ["🛍️", "Market Street"], street: ["🛍️", "Market Street"], artpark: ["🎨", "Art Park"], court: ["⚖️", "Court room"], pizza: ["🍕", "Pizza place"], school: ["🏫", "School"], doctor: ["🩺", "Pal doctor"], workshop: ["🎅", "Santa's workshop"], museum: ["🏛️", "Museum"], village: ["❄️", "Snow Village"], cavern: ["💎", "Crystal cave"], funpark: ["🎡", "Fun Park"]};
const SLOT_NAMES = {ride: "🛹 Rides", back: "🪽 Wings and capes", hat: "Hats", face: "Faces", sparkle: "Sparkles"};
const ROOM_TIP = "👆 Click the ground or press W A S D to walk. Stand on a ring to sit, play or fish. Find 💎 gems and 🧰 chests!";
const HOME_TIP = "Click the floor to walk. Walk through doorways, and click the stairs to go up or down! 🏗️ My house plan shows every room. The brown door goes outside.";
// While you're in a round, the tip under the world says what to do in that game.
function gameTip(g) {
  const you = roomInfo.you, it = g.it === you;
  if (g.kind === "tag") return it ? "You're IT! Click near a friend to tag them." : "Run! Click the ground to get away from IT.";
  if (g.kind === "hide" && g.phase === "hiding") return it ? "You're counting. Everyone else is hiding!" : "Hide! Pick a hiding place on the right.";
  if (g.kind === "hide") return it ? "Click a hiding place to walk there and look." : "Stay still! The seeker is looking.";
  if (g.kind === "race") return "Green light: press Run or → again and again. Red light: stop!";
  if (g.kind === "petrace") return "🐾 Your pet is racing! Tap 📣 Cheer on the right to help it.";
  if (g.kind === "dance") return "Tap the lit-up move on the right, in order.";
  if (g.kind === "apples") return "Walk onto apples! Golden ones are worth 3. Most apples when time is up wins.";
  if (g.kind === "ball") {
    const team = (g.teams || {})[you];
    return team === "blue" ? "🔵 Blue: walk into the ball to kick it right, into the blue goal!"
      : team === "orange" ? "🟠 Orange: walk into the ball to kick it left, into the orange goal!"
      : "Cheer for your friends! Wait for the next round to play.";
  }
  if (g.kind === "draw") return g.pause ? "Look! The next picture is coming." : g.drawer === you ? "You're drawing! Click squares on the right. No letters!"
    : (g.guessed || []).includes(you) ? "You got it! Watch the picture grow." : "What is it? Tap the picture on the right!";
  if (g.kind === "code") return (g.bonus || []).includes(you) ? "Bonus done! Clap for your friends while they finish."
    : (g.solved || []).includes(you) ? "You solved it! Try the 🌟 Bonus on the right, or clap for your friends." : "Build your code on the right, then press ▶ Run my code.";
  if (g.kind === "fashion") return g.phase === "dressing" ? "Dress up! Tap your things on the right, then Ready!"
    : g.phase === "runway" ? (g.walker === you ? "🌟 You're on the runway! Show everyone your look!" : "Watch the runway! Tap 👏 😍 or ✨ on the right.")
    : "🌈 Every walker got a kind ribbon!";
  return ROOM_TIP;
}
// At a 🧰 chest, the tip under the world keeps the puzzle in view, even when a small laptop scrolls the code box.
const chestTip = () => { const c = roomPane === "chest" && chestNow(); return c && !c.open ? `🧰 ${c.job} ${c.icons}` : ""; };
const weddingTip = () => inWedding() && !(roomInfo && roomInfo.wedding)
  ? "💒 Tap 🎉 Party, then Hold a wedding. Pick a friend in the garden!" : "";
// 🐾 In the Pet Park, the tip says what's special here.
function petParkTip() {
  const me = myMember(), places = roomStage && roomStage.state && roomStage.state.places;
  if (!me || atHome() || !places || places[Math.floor(me.x / PalStage.W)] !== "petpark") return "";
  return me.pet ? `🐾 Click the hoop and ${me.pet.name} jumps through! Click the balls to play fetch.` : "🐾 This is the Pet Park! Hatch a pet in 🐾 Pets, then bring it here to play.";
}
const ISLAND_TIP = "🏝️ Tap the door to go in. Tap ➕ to build, a 🐚 to open it, and creatures to say hi!";
const roomTipNow = () => (onIsland() ? (myIsland() ? ISLAND_TIP : `🏝️ ${roomInfo.island.name}'s island! Tap their creatures and things, and give it a ❤️ in 🏝️ Island.`) : atHome() ? HOME_TIP : inRound() ? gameTip(currentGame()) : chestTip() || weddingTip() || petParkTip() || museumTip() || artParkTip() || marketTip() || ROOM_TIP);

// The picture is as big as fits beside the side panel with no scroll bar.
// ⛶ Full screen: the picture fills the monitor, as big as it goes and still 16:9.
function fitRoomScreen() {
  const host = $("roomHost"), wrap = host.parentElement, main = wrap.parentElement;
  const full = document.fullscreenElement === wrap;
  const tall = main.clientHeight - $("meterBar").closest(".hang-meter").offsetHeight - $("codeBarRow").offsetHeight - $("gameStatus").offsetHeight - $("houseStatus").offsetHeight - $("roomTabs").offsetHeight - ($("roomTabs").offsetHeight ? 72 : 62);     // the gaps and the frame
  const narrow = matchMedia("(max-width: 900px)").matches;       // 📱 one column: the page scrolls, so the full width
  const width = full ? Math.min(wrap.clientWidth - 32, (wrap.clientHeight - 36) * 16 / 9) : narrow ? wrap.clientWidth - 16 : Math.min(wrap.clientWidth - 16, tall * 16 / 9);     // full: room for the white frame
  host.style.width = Math.max(120, Math.floor(width)) + "px";
}
function bigScreen() {
  const wrap = $("roomHost").parentElement;
  if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
  else if (wrap.requestFullscreen) wrap.requestFullscreen().catch(() => {});
}
document.addEventListener("fullscreenchange", () => { fitRoomScreen(); mapKey = ""; miniMapNow(); });

function tap(what, more = {}) {
  return post("/pixel/room/do", Object.assign({id: me, what}, more)).then(out => { powerSaw(out); return out; }).catch(() => null);
}

// ---- 💒 Weddings: pick a friend, one-tap yes, then watch the ceremony -------------------
const weddingCouple = e => e.partner_name ? `${e.host_name} and ${e.partner_name}` : e.host_name;
function inWedding() {
  const m = myMember(), places = roomStage && roomStage.state && roomStage.state.places;
  return !!(m && !atHome() && places && places[Math.floor(m.x / PalStage.W)] === "wedding");
}
function weddingButtonHtml() {
  if (!inWedding()) return "";
  if (roomInfo && roomInfo.wedding)
    return `<button data-wedding-start="1" disabled><span>💒</span>A wedding is on!<small>Watch the couple</small></button>`;
  return `<button data-wedding-start="1"><span>💒</span>Hold a wedding<small>Pick a friend from the garden</small></button>`;
}
function clearWeddingCard() {
  weddingAsk = null;
  const el = $("weddingCard");
  if (el) { el.hidden = true; el.innerHTML = ""; }
}
function paintWeddingCard() {
  const el = $("weddingCard");
  if (!el) return;
  if (!weddingAsk) { el.hidden = true; el.innerHTML = ""; return; }
  let html = "";
  if (weddingAsk.mode === "pick") {
    html = `<h3>💒 Who will you marry?</h3><p>Pick a friend here in the Wedding garden.</p><div class="wedding-list">` +
      (weddingAsk.candidates || []).map(c => `<button data-wedding="pick" data-seat="${c.seat}" data-name="${esc(c.name)}">💍 ${esc(c.name)}</button>`).join("") +
      `</div><button class="wedding-no" data-wedding="cancel">Not now</button>`;
  } else if (weddingAsk.mode === "waiting") {
    html = `<h3>💍 Waiting for ${esc(weddingAsk.name)}…</h3><p>Your friend has one tap: <b>Yes! 💍</b> or <b>Not now</b>.</p>` +
      `<button class="wedding-no" data-wedding="cancel">Stop the wedding</button>`;
  } else if (weddingAsk.mode === "invite") {
    html = `<h3>💍 ${esc(weddingAsk.from)} asks you!</h3><p>Will you say yes at the Wedding garden?</p>` +
      `<div class="wedding-pair"><button class="wedding-yes" data-wedding="yes">Yes! 💍</button><button class="wedding-no" data-wedding="no">Not now</button></div>`;
  } else if (weddingAsk.mode === "declined") {
    html = `<h3>💍 Not this time</h3><p>${esc(weddingAsk.name)} ${weddingAsk.noAnswer ? "did not answer" : 'said "Not now"'}. Ask another friend from the garden!</p>` +
      `<div class="wedding-pair"><button class="wedding-yes" data-wedding="retry">Ask another friend</button><button class="wedding-no" data-wedding="dismiss">OK</button></div>`;
  } else if (weddingAsk.mode === "note") {
    html = `<h3>💒 Wedding</h3><p>${esc(weddingAsk.text)}</p><button class="wedding-no" data-wedding="dismiss">OK</button>`;
  }
  el.innerHTML = html;
  el.hidden = !html;
}
async function startWedding() {
  if (weddingAsk) return;
  PalStage.SFX.wake();
  const out = await tap("wedding");
  if (!out || !out.ok) { tipFor((out && out.error) || "Couldn't start a wedding. Try again.", 6000); return; }
  PalStage.SFX.play("ding");
  weddingAsk = {mode: "pick", candidates: out.candidates || []};
  paintWeddingCard();
}
async function pickWeddingPartner(seat, name) {
  const out = await tap("wedding_pick", {seat: +seat});
  if (!out || !out.ok) { tipFor((out && out.error) || "Pick another friend.", 6000); return; }
  PalStage.SFX.play("ding");
  weddingAsk = {mode: "waiting", name};
  paintWeddingCard();
}
async function answerWedding(yes) {
  const out = await tap(yes ? "wedding_yes" : "wedding_no");
  if (!out || !out.ok) {
    tipFor((out && out.error) || "That invite has ended.", 6000);
    if (!out || !/garden/i.test(out.error || "")) clearWeddingCard();
    return;
  }
  clearWeddingCard();
  if (!yes) tipFor("No wedding this time. Maybe another day!", 4000);
}
async function cancelWedding() {
  await tap("wedding_cancel");
  clearWeddingCard();
  tipFor("No wedding this time.", 3000);
}
function restoreWeddingAsk(data) {
  // A reload throws away the little card, but the server still has the moment.
  // Put the one-tap answer (or the host's waiting/pick card) back.
  if (weddingAsk || !data.wedding) return;
  const w = data.wedding, you = data.you;
  if (w.phase === "invite" && w.partner === you) {
    weddingAsk = {mode: "invite", from: w.host_name};
    paintWeddingCard();
  } else if (w.phase === "invite" && w.host === you) {
    weddingAsk = {mode: "waiting", name: w.partner_name};
    paintWeddingCard();
  } else if (w.phase === "pick" && w.host === you) {
    const friends = (data.people || []).filter(m => m.seat !== you && !m.loc && m.where === "wedding")
      .map(m => ({seat: m.seat, name: m.name}));
    if (friends.length) { weddingAsk = {mode: "pick", candidates: friends}; paintWeddingCard(); }
  }
}
function weddingEvent(e, you) {
  const mine = myMember(), places = roomStage && roomStage.state && roomStage.state.places;
  const atGarden = !!(mine && !atHome() && places && places[Math.floor(mine.x / PalStage.W)] === "wedding");
  const forMe = e.to === you || e.host === you || e.partner === you || e.catcher === you;
  if (e.phase === "pick") {
    if (atGarden && e.host !== you) banner(`💒 ${esc(e.host_name)} is getting married!`, 3500);
  } else if (e.phase === "invite") {
    if (e.to === you) {
      weddingAsk = {mode: "invite", from: e.host_name};
      paintWeddingCard();
      PalStage.SFX.play("ding");
      if (atGarden) banner("💍 A friend asks you to a wedding!", 3000);
    } else if (atGarden) {
      banner(`💍 ${esc(e.host_name)} asked ${esc(e.partner_name)}…`, 3500);
    }
  } else if (e.phase === "start") {
    clearWeddingCard();
    if (atGarden || forMe) {
      banner(`💒 ${esc(weddingCouple(e))}'s wedding!<small>Here comes the couple!</small>`, 5000, true, true);
      PalStage.SFX.play("bells");
    }
  } else if (e.phase === "rings") {
    if (atGarden) banner("💍 Do you promise?<small>I do!</small>", 3200);
  } else if (e.phase === "bouquet") {
    if (atGarden) banner("💐 Catch the flowers!", 3000);
  } else if (e.phase === "catch") {
    if (atGarden) banner(`💐 ${esc(e.catcher_name)} caught the flowers!`, 4000, true);
  } else if (e.phase === "done") {
    clearWeddingCard();
    if (atGarden || forMe) {
      banner(`💒 ${esc(weddingCouple(e))} are married!<small>Congratulations!</small>`, 6000, true, true);
      PalStage.SFX.play("yay");
    }
  } else if (e.phase === "declined") {
    if (e.host === you) {
      weddingAsk = {mode: "declined", name: e.by_name || e.partner_name || "Your friend", noAnswer: e.reason === "no_answer"};
      paintWeddingCard();
      PalStage.SFX.play("nope");
    } else clearWeddingCard();
  } else if (e.phase === "cancelled") {
    if (e.host === you) {
      weddingAsk = {mode: "note", text: e.reason === "couple_left" ? "The wedding stopped because someone left the garden." : "The wedding stopped. Ask a friend again!"};
      paintWeddingCard();
    } else clearWeddingCard();
  }
}

// ---- 🔓 Hang out buttons still shut: coding opens them, two at a time -------------------------
const TAB_NAMES = {home: "🏠 Home", shop: "🛍️ Shop", pets: "🐾 Pets", art: "🖼️ Art", make: "✏️ Make", party: "🎉 Party", island: "🏝️ Island"};
const shutLeft = pane => (S.hang.shut || {})[pane] || 0;
function freshTabs(add, drop) {     // ✨ a button coding just opened sparkles until it is pressed (this device only)
  let list = [];
  try { list = JSON.parse(localStorage.getItem("pp-tabs-fresh") || "[]"); } catch (e) { list = []; }
  if (add || drop) {
    list = list.filter(p => p !== drop).concat((add || []).filter(p => !list.includes(p)));
    try { localStorage.setItem("pp-tabs-fresh", JSON.stringify(list)); } catch (e) { /* no storage: no sparkle */ }
  }
  return list;
}
function paintShutTabs() {
  const fresh = freshTabs(), shut = [];
  document.querySelectorAll("#roomTabs [data-pane]:not(.soon-tab)").forEach(b => {
    const left = shutLeft(b.dataset.pane);
    b.classList.toggle("shut", left > 0);
    b.classList.toggle("fresh", !left && fresh.includes(b.dataset.pane));
    b.title = left ? `Opens after ${missionsWord(left)}` : "";
    if (left > 0) shut.push([left, b.dataset.pane]);
  });
  // 🔒 The buttons that aren't open yet fold into one, so a new kid sees what they *can* do.
  // It opens the card for the one that opens first, which lists all of them.
  const soon = $("soonTab");
  soon.hidden = !shut.length;
  if (shut.length) {
    soon.dataset.pane = shut.sort((a, b) => a[0] - b[0])[0][1];
    soon.querySelector("b").textContent = `${shut.length} soon`;
    soon.title = shut.map(([left, p]) => `${TAB_NAMES[p]}: ${missionsWord(left)}`).join("\n");
  }
}
function visitingHome() { return roomPane === "home" && atHome() && !myHome(); }
function shutHtml(pane) {
  const left = shutLeft(pane), steps = S.hang.tab_steps || {}, done = steps[pane] - left, groups = {};
  for (const [p, need] of Object.entries(steps)) if (shutLeft(p)) (groups[need] = groups[need] || []).push(p);
  const dots = Array.from({length: Math.min(steps[pane], 12)}, (_, i) => `<i class="${i < done ? "on" : ""}"></i>`).join("");
  const next = Object.entries(groups).sort((a, b) => a[0] - b[0])
    .map(([need, panes]) => `<li><b>${panes.map(p => TAB_NAMES[p]).join(" and ")}</b> in ${missionsWord(need - done)}</li>`).join("");
  return `<div class="shut-card"><p class="shut-big">🔒 ${TAB_NAMES[pane]} opens after ${missionsWord(left)}!</p>
    <p>The more you code, the more of the Hang out opens.</p><p class="shut-dots" aria-hidden="true">${dots}</p>
    <button class="wide" data-shut-code="1"><span>💻</span>Code a mission now<small>Your turn and Fix it count too</small></button>
    <ul class="shut-next">${next}</ul></div>`;
}

// ---- The buttons ----------------------------------------------------------------------
function buildRoomButtons() {
  if (roomPane !== "make" && typeof mkSheet === "function") mkSheet(false);     // ✏️ the drawing sheet goes with the Make pane
  if (bannerHeld && !chestBusy()) { const held = bannerHeld; bannerHeld = null; setTimeout(() => banner(...held), 600); }
  document.querySelectorAll("[data-pane]").forEach(b => b.setAttribute("aria-pressed", b.dataset.pane === roomPane));
  paintShutTabs();
  const petTab = document.querySelector('#roomTabs [data-pane="pets"]');      // 🥚 an egg waiting to hatch shows on the tab
  if (petTab) petTab.classList.toggle("has-egg", !!(S.hang.eggs && S.hang.eggs.length));
  paintWearDot();
  const tab = document.querySelector(`#roomTabs [data-pane="${roomPane}"]`);     // the side says what you picked
  $("paneTitle").textContent = tab ? `${tab.firstElementChild.textContent} ${tab.lastChild.textContent}` : "";
  const box = $("roomButtons"), keepScroll = box.scrollTop;
  box.classList.remove("games-pane");
  box.classList.toggle("words", roomPane === "say");
  $("hangView").classList.toggle("chesting", roomPane === "chest" || roomPane === "tinker" || roomPane === "bugwild" || codePane());
  $("hangView").classList.toggle("decorating", ["shop", "home", "unlock"].includes(roomPane));     // fewer cards above the buttons
  $("hangView").classList.toggle("me-open", roomPane === "me");     // 🧢 You are, Switch, Buddies and Be a prop live in Me
  box.classList.toggle("me-pane", ["me", "art", "shop", "home", "mural", "pets", "unlock"].includes(roomPane));
  const big = ([icon, word, what, name]) => {
    const code = tapCode(what, name);
    return `<button data-tap="${what}" data-name="${name}"><span>${icon}</span>${esc(word)}${code ? `<code class="tap-code">${esc(code).replace("(", "(<wbr>")}</code>` : ""}</button>`;
  };
  if (shutLeft(roomPane) && !visitingHome()) {     // 🔓 not open yet: say how much coding opens it
    box.innerHTML = shutHtml(roomPane) + (roomPane === "home" ? (atHome() ? `<button class="wide" data-home="out"><span>🚪</span>Go back outside</button>` : "") + friendHomes() : "") +
      (roomPane === "art" ? `<button class="wide" data-pane="mural"><span>🧱</span>Class mural<small>Paint a square with the whole class. That's open now!</small></button>` : "");
  } else if (roomPane === "games") {
    buildGamePane(box);
  } else if (roomPane === "chest") {
    buildChestPane(box);
  } else if (roomPane === "bugwild") {
    Wild.pane(box);
  } else if (roomPane === "tinker") {
    buildTinkerPane(box);
  } else if (codePane()) {
    buildBotPane(box);
  } else if (roomPane === "tree") {
    buildTreePane(box);
  } else if (roomPane === "say") {
    // Wedding words come first at the Wedding and Court words in the Court room, and last everywhere else.
    const me = myMember(), here = me && !atHome() && roomStage.state.places ? roomStage.state.places[Math.floor(me.x / PalStage.W)] : "";
    const OWN = {wedding: "Wedding", court: "Court", pizza: "Pizza", school: "School", doctor: "Doctor", workshop: "Christmas", village: "Christmas"}, rank = group => group === OWN[here] ? -1 : Object.values(OWN).includes(group) ? 1 : 0;
    const groups = Object.entries(S.room_words).sort(([a], [b]) => rank(a) - rank(b));
    box.innerHTML = groups.map(([group, words]) =>
      `<h4>${esc(group)}</h4>` + words.map(w => `<button data-tap="say" data-name="${esc(w)}">${esc(w)}</button>`).join("")).join("");
  } else if (roomPane === "shop") {
    buildShopPane(box);
  } else if (roomPane === "island") {
    buildIslandPane(box);
  } else if (roomPane === "home") {
    buildHomePane(box);
  } else if (roomPane === "me") {
    buildMePane(box);
  } else if (roomPane === "unlock") {
    buildUnlockPane(box);
  } else if (roomPane === "make") {
    buildMakePane(box);
  } else if (roomPane === "pets") {
    buildPetPane(box);
  } else if (roomPane === "art") {
    buildArtPane(box);
  } else if (roomPane === "mural") {
    buildMuralPane(box);
  } else if (roomPane === "do") {
    box.innerHTML = Quest.doHtml() + (Quest.doHtml() ? `<h4>👋 Moves and faces</h4>` : "") + ROOM_PANES.do.map(big).join("") +
      (S.free_open && S.hang.free_show
        ? `<button data-perform="1"><span>🎤</span>My show<small>Play your Free stage show for everyone</small></button>` : "") +
      (S.hang.card ? `<button data-showcard="1"><span>🗂️</span>Show my card<small>It pops up over your pal</small></button>` : "") +
      photoButtonHtml(false) + weddingButtonHtml();
  } else box.innerHTML = ROOM_PANES[roomPane].map(big).join("") + (roomPane === "party" ? weddingButtonHtml() : "");
  box.scrollTop = keepScroll;     // a poll refreshes the same pane in place, not back to the top
  fitRoomScreen();     // the main buttons hide at a chest: the picture takes their room
}
// ---- Coins and the shop ---------------------------------------------------------------------
// 🛍️ A gentle nudge for a student with coins who has never bought anything: one quiet
// line in the coin bar, only in the Hang out, and never under a card or during a round.
function paintShopNudge() {
  const el = $("coinNudge");
  if (!el) return;
  const cardUp = !$("hangNews").hidden;
  const welcomeUp = performance.now() < welcomeUntil;
  const g = roomInfo && roomInfo.game;
  const round = roomInfo && ((typeof inRound === "function" && inRound()) ||
    (g && ["hiding", "playing", "dressing", "runway"].includes(g.phase)));
  el.hidden = !(roomInfo && roomInfo.open && S.hang.shop_nudge && !shutLeft("shop") && !cardUp && !welcomeUp &&
                !round && !$("hangView").hidden);
}
function paintCoins(data) {
  if (data && data.coins !== undefined) {
    if (data.shop_nudge !== undefined) S.hang.shop_nudge = !!data.shop_nudge;
    if (data.lv) S.lv = data.lv;
    if (coinsSeen !== null && data.coins > coinsSeen) {
      const bar = $("coinBar");
      bar.classList.remove("bump"); void bar.offsetWidth; bar.classList.add("bump");
    }
    if (data.coins !== coinsSeen && roomPane === "shop") { S.hang.coins = data.coins; buildRoomButtons(); }
    const wish = S.hang.wish && S.hang.shop[S.hang.wish];
    if (wish && coinsSeen !== null && coinsSeen < wish.price && data.coins >= wish.price) {
      banner(`⭐ YOU SAVED UP! ⭐<small>Buy the ${esc(wish.name)} in 🛍️ Shop</small>`, 6000, true);
      PalStage.SFX.play("fanfare");
    }
    coinsSeen = S.hang.coins = data.coins;
    if (data.progress) S.hang.progress = data.progress;
    const fresh = (data.owned || []).filter(key => !S.hang.gifts.includes(key));
    if (fresh.length) {
      S.hang.gifts.push(...fresh);
      const got = fresh.filter(key => S.hang.catalog[key].goal);
      if (got.length) {
        banner(`🔓 UNLOCKED! 🔓<small>${got.map(key => esc(S.hang.catalog[key].name)).join(", ")}: put it on in 🧢 Me!</small>`, 6000, true);
        PalStage.SFX.play("gift");
      }
    }
    if (fresh.length && ["me", "unlock"].includes(roomPane)) buildRoomButtons();
    coinsDone = data.play_left <= 0;
  }
  $("coinCount").textContent = S.hang.coins;
  // What they're ⭐ saving up for, and how close they are.
  const wish = S.hang.wish && S.hang.shop[S.hang.wish];
  $("coinNote").innerHTML = coinsDone ? `🎮 Games are done paying today. <button class="coin-more" type="button" data-quest="open">💻 A mission: +${S.play_more || 20} more</button>` : "";
  $("pipQuest").classList.toggle("hot", coinsDone);
  $("coinWish").hidden = !wish;
  if (wish) {
    $("coinWishName").textContent = `⭐ ${wish.name}: ${Math.min(S.hang.coins, wish.price)} / ${wish.price}`;
    $("coinWishBar").style.width = Math.min(100, S.hang.coins / wish.price * 100) + "%";
  }
  paintShopNudge();
  paintWearDot();
  showStars();
}
let coinsDone = false, shopTab = "";     // 🛍️ one list, no tabs: shopTab is a part of it to jump to once ("room", "wear"...)
const SHOP_TABS = [["furniture", "🛋️", "Furniture"], ["room", "🔨", "Rooms for your home"], ["ride", "🛹", "Rides & wings"], ["look", "🎨", "Walls & floors"], ["wear", "🧢", "Clothes"], ["eggs", "🥚", "Pet eggs: hatch a pet!"]];
// What you can buy now, by kind, then one list to save up for. Things you already have aren't shown.
function buildShopPane(box) {
  const {shop, coins, gifts, stuff, wish} = S.hang;
  const picture = (key, item) => item.kind === "wear" ? `<canvas data-pic="${key}"></canvas>`
    : item.kind === "furniture" ? `<canvas data-furnpic="${key}"></canvas>`
    : `<canvas class="roompic" data-roompic="${key}"></canvas>`;
  const kindsOf = {furniture: ["furniture"], room: ["room"], look: ["wall", "floor"], wear: ["wear"], ride: ["wear"]};
  const rideTab = item => item.slot === "ride" || item.slot === "back";      // 🛹 rides and things for the back have their own part
  const partOf = item => item.kind === "wear" ? (rideTab(item) ? "ride" : "wear") : Object.keys(kindsOf).find(k => kindsOf[k].includes(item.kind));
  // Furniture can be bought again and again. Everything else is bought once.
  const mine = (key, item) => item.kind !== "furniture" && (gifts.includes(key) || stuff.includes(key));
  const capped = (key, item) => item.kind === "furniture" && stuff.filter(k => k === key).length >= S.hang.copy_max;     // 🛋️ as many as your ⭐ level lets you
  const tile = ([key, item]) => {
    const have = stuff.filter(k => k === key).length, dear = coins < item.price;
    const short = item.price - coins;
    const locked = item.needs && !stuff.includes(item.needs);
    const word = capped(key, item) ? `🔒 ${have} of ${S.hang.copy_max}: ⭐ level up for more` : locked ? `🔒 ${S.hang.rooms[item.needs].name} first` : buyArmed === key ? "Click again to buy!"
      : wish === key && short > 0 ? `⭐ ${short} more` : `🪙 ${item.price}${have ? ` · ✔ ${have}` : ""}`;     // ✔ 2: you have two (the button's title says it in words)
    const fancy = item.kind === "wear" && item.price >= S.hang.fancy ? "✨ " : "", star = (wish === key ? "⭐ " : "") + (item.set ? S.hang.sets[item.set].icon + " " : "");
    return `<button data-buy="${key}" ${have ? `title="You have ${have} of ${S.hang.copy_max}" ` : ""}${capped(key, item) ? "disabled" : ""} class="${dear ? "dear" : ""}${locked ? " locked" : ""}${item.kind === "room" ? " room-tile" : ""}${item.legend ? " legend" : ""}" aria-pressed="${buyArmed === key || wish === key}">` +
      `${picture(key, item)}${star}${item.legend ? "👑 " : fancy}${item.icon && item.kind === "room" ? item.icon + " " : ""}${esc(item.name)}<small>${word}</small></button>`;
  };
  const merry = !!(S.xmas && S.xmas.on);      // 🎄 Christmas things have a shelf of their own, and only in winter
  const all = Object.entries(shop).filter(([key, item]) => partOf(item) && !mine(key, item)).sort(([, a], [, b]) => a.price - b.price);
  const xmas = merry ? all.filter(([, item]) => item.xmas) : [], open = all.filter(([, item]) => !item.xmas);
  const dreams = open.filter(([, item]) => item.dream);      // 🌟 big things to save up for, on their own shelf
  const legends = open.filter(([, item]) => item.legend);    // 👑 the dearest of every kind, on a shelf of their own
  const now = open.filter(([, item]) => !item.dream && !item.legend && coins >= item.price), later = open.filter(([, item]) => !item.dream && !item.legend && coins < item.price);
  // 🎁 The Mystery box: something to wear from the gift boxes, but which? Only while there's one left to find.
  const mystery = S.hang.mystery_left > 0 ? `<button class="wide mystery-box${coins < S.hang.mystery_price ? " dear" : ""}" data-mystery="1" aria-pressed="${buyArmed === "mystery"}">` +
    `<span>🎁</span>${buyArmed === "mystery" ? "Click again to open it!" : `Mystery box · 🪙 ${S.hang.mystery_price}`}<small>Something new to wear... but what? ${S.hang.mystery_left} to find</small></button>` : "";
  const xmasShelf = xmas.length ? `<h4 class="xmas-head" data-shopsec="xmas">🎄 Christmas: only here this winter!</h4>` +
    `<p class="me-note">Hats, rides, wings and things for your home. Click a dear one to ⭐ save up for it.</p>` + xmas.map(tile).join("") : "";
  box.innerHTML = xmasShelf + ticketBoothHtml() + (now.length ? "" : `<p class="me-note">🪙 Not enough coins yet. A coding mission pays the most!</p>`) +
    SHOP_TABS.map(([part, icon, word]) => {
      if (part === "eggs") return `<h4 data-shopsec="eggs">${icon} ${word}</h4>` + eggShopHtml() + `<button class="wide" data-pane="pets"><span>🐾</span>My pets and eggs</button>`;
      const list = now.filter(([, item]) => partOf(item) === part).map(tile).join("") + (part === "wear" ? mystery +
        `<button class="wide" data-pane="me"><span>✏️</span>Wear my drawing<small>🪙 ${S.hang.my_wear_price} · Make it in 🧢 Me</small></button>` : "");
      return list ? `<h4 data-shopsec="${part}">${icon} ${word}</h4>` + list : "";
    }).join("") +
    (later.length ? `<h4 data-shopsec="later">💰 Save up: click one to ⭐ wish for it</h4>` + later.map(tile).join("") : "") +
    (dreams.length ? `<h4>🌟 Dream buys: big things to save up for!</h4>` + dreams.map(tile).join("") : "") +
    (legends.length ? `<h4 class="legend-head" data-shopsec="legend">👑 LEGENDARY: the rarest things in Pixel Pals</h4>` +
      `<p class="me-note">The best of everything. Walls and floors that move! Click one to ⭐ save up for it.</p>` + legends.map(tile).join("") : "");
  paintPanePictures(box);
  paintPetPictures(box);
  if (shopTab) {     // "Build a room" and friends land on their part of the list
    const head = box.querySelector(`[data-shopsec="${shopTab}"]`) || box.querySelector('[data-shopsec="later"]');
    shopTab = "";
    if (head) setTimeout(() => { box.scrollTop = head.offsetTop - box.offsetTop - 4; });
  }
}
function paintPanePictures(box) {
  const copy = (cv, img) => { cv.width = img.width; cv.height = img.height; cv.getContext("2d").drawImage(img, 0, 0); };
  box.querySelectorAll("[data-pic]").forEach(cv => wearInto(cv, cv.dataset.pic, 3));
  box.querySelectorAll("[data-furnpic]").forEach(cv => {
    const thing = madeThing(cv.dataset.furnpic);      // ✏️ a drawn home thing has its own picture
    copy(cv, PalHang.furniturePicture(cv.dataset.furnpic, +(cv.dataset.paint || 0), thing && thing.art));
  });
  box.querySelectorAll("[data-placepic]").forEach(cv => copy(cv, PalHang.placePicture(cv.dataset.placepic)));
  box.querySelectorAll("[data-roompic]").forEach(cv => {     // a room as it'll look, or a wall or floor in a plain room
    const key = cv.dataset.roompic, room = S.hang.rooms[key];
    copy(cv, room ? PalHang.roomPicture(key, room.wall, room.floor)
      : PalHang.roomPicture("", key in S.hang.walls ? key : "w_cream", key in S.hang.floors ? key : "f_wood"));
  });
}
// 👀 A ride or a thing for the back shows on your own pal for a few seconds, before it's yours.
function tryItOn(key) {
  const item = S.hang.catalog[key];
  if (item && ["ride", "back"].includes(item.slot) && roomStage) roomStage.tryOn(item.slot, key);
}
async function wishFor(key) {
  const out = await tap("wish", {key});
  if (!out || !out.ok) return;
  buyArmed = null;        // a wish isn't the first click of a purchase
  S.hang.wish = out.wish;
  if (key) { tryItOn(key); PalStage.SFX.play("ding"); tipFor(`⭐ Saving up for the ${S.hang.shop[key].name}! You need ${S.hang.shop[key].price - S.hang.coins} more coins. A coding mission pays the most!`, 5000); }
  paintCoins();
  buildRoomButtons();
}
async function buy(key) {
  const item = S.hang.shop[key];
  if (item.needs && !S.hang.stuff.includes(item.needs)) {
    const need = S.hang.rooms[item.needs];
    tipFor(`🔒 The ${item.name} is underground! Build a ${need.icon} ${need.name} first.`, 5000);
    return;
  }
  if (S.hang.coins < item.price) { if (item.legend) tryItOn(key); wishFor(S.hang.wish === key ? null : key); return; }     // 👑 a peek at what you're saving for
  if (buyArmed !== key) { buyArmed = key; tryItOn(key); buildRoomButtons(); return; }
  buyArmed = null;
  const out = await tap("buy", {key});
  if (!out || !out.ok) { if (out && out.error) tipFor(out.error); buildRoomButtons(); return; }
  Object.assign(S.hang, {coins: out.coins, gifts: out.gifts, stuff: out.stuff});
  S.hang.shop_nudge = false;     // they have bought something now: the nudge stops for good
  coinsSeen = out.coins;
  PalStage.SFX.play(item.legend ? "fanfare" : "gift");
  Joy.burst(item.legend ? 140 : 40);     // 🛍️ it's yours!
  if (item.legend) banner(`👑 LEGENDARY! 👑<small>The ${esc(item.name)} is yours! Everyone in the class will hear about it.</small>`, 6000, true);
  if (S.hang.wish === key) S.hang.wish = null;
  const here = myHome() && item.kind === "furniture";
  if (item.kind === "room" && myHome()) planAfterBuy = key;     // the 🏗️ house plan opens to put it where you like
  tipFor(item.kind === "room" ? `You built a ${item.name.toLowerCase()}! ${myHome() ? "🏗️ Pick where it goes in your house!" : "Go to 🏠 Home and press 🏗️ My house plan to see it."}${key === "r_tree" ? " It has a ladder up to a Treetop!" : key === "r_basement" ? " ⛏️ Go down the stairs and click the dirt wall to dig for treasure!" : ""}`
    : here ? `🛍️ Got it: ${item.name}! 👉 Now click the floor to put it there.`
    : `🛍️ Got it: ${item.name}! ${item.kind === "wear" ? "Put it on in 🧢 Me." : "Put it out in 🏠 Home."}`, 5000);
  if (here) { roomPane = "home"; furnArmed = {key}; moving = false; }     // straight to putting it out
  homeGrew(out.grew);
  if (item.slot === "ride" || item.slot === "back") {      // 🛹 straight onto it
    S.hang.wear[item.slot] = key;
    tap("wear", {slot: item.slot, item: key});
    tipFor(`🛹 Got it: ${item.name}! You have it on now. Take it off in 🧢 Me.`, 5000);
  }
  if (out.set_won) Prizes.card([out.set_won.key], `${S.hang.sets[S.hang.furniture[out.set_won.key].set_prize].icon} You have the whole ${out.set_won.set} set!`);
  else if (item.set) {
    const left = S.hang.sets[item.set].pieces.filter(k => !out.stuff.includes(k)).length;
    if (left) tipFor(`${S.hang.sets[item.set].icon} ${left} more to finish the ${S.hang.sets[item.set].name} set and win the ${S.hang.furniture[S.hang.sets[item.set].prize].name}!`, 5500);
  }
  paintCoins();
  buildRoomButtons();
  if (here) $("roomButtons").scrollTop = 0;     // straight to the top, to put the new thing out
}

// 🎁 Buying a Mystery box: click once to pick it, again to open it. It shakes... and out comes something new.
async function mysteryBox() {
  if (S.hang.coins < S.hang.mystery_price) { tipFor(`🎁 You need ${S.hang.mystery_price - S.hang.coins} more coins. A coding mission pays the most!`); return; }
  if (buyArmed !== "mystery") { buyArmed = "mystery"; buildRoomButtons(); return; }
  buyArmed = null;
  const out = await tap("mystery");
  if (!out || !out.ok) { if (out && out.error) tipFor(out.error); buildRoomButtons(); return; }
  Object.assign(S.hang, {coins: out.coins, gifts: out.gifts, mystery_left: out.left});
  coinsSeen = out.coins;
  const el = $("giftCard"), wait = PalStage.calm ? 0 : 900;
  el.innerHTML = `<h3>🎁 Mystery box</h3><div class="mystery-shake">🎁</div>`;
  el.hidden = false;
  [0, 300, 600].forEach((t, i) => setTimeout(() => PalStage.SFX.plink(4 + i * 3), wait ? t : 0));
  setTimeout(() => {
    el.innerHTML = `<h3>🎁 It's a ${esc(out.name)}!</h3><canvas id="mysteryPic"></canvas>
      <p>Something new to wear! Put it on in 🧢 Me.</p>
      <div class="gift-row"><button class="gift-use" data-mystery-go="me"><span>👉</span> Show me</button><button data-mystery-go="">Yay! 🎉</button></div>`;
    const img = PalStage.wearPicture(out.key), cv = $("mysteryPic");
    if (img) { cv.width = img.width * 4; cv.height = img.height * 4; const g = cv.getContext("2d"); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, cv.width, cv.height); }
    PalStage.SFX.play("gift");
    Joy.party(120);
    paintCoins();
    buildRoomButtons();
  }, wait);
}
$("giftCard").addEventListener("click", e => {
  const b = e.target.closest("[data-mystery-go]");
  if (!b) return;
  e.stopPropagation();
  $("giftCard").hidden = true;
  if (b.dataset.mysteryGo) { roomPane = b.dataset.mysteryGo; buildRoomButtons(); $("roomButtons").scrollTop = 0; }
  PalStage.SFX.play("click");
});

// ⛏️ Digging at the dirt wall in your own Basement: a few times a day, and each time something
// comes out of the ground. Something new goes into 🛋️ My things, to put out like furniture.
let digBusy = false;
async function dig(spot) {
  if (!myHome()) { tipFor("⛏️ This is a friend's basement. Dig in your own! Build one in the 🛍️ Shop, under 🔨 Rooms.", 5000); return; }
  if (digBusy) return;
  digBusy = true;
  walkTo(spot.x, spot.y);
  PalStage.SFX.wake();
  const out = await tap("dig");
  if (!out || !out.ok) { digBusy = false; if (out && out.error) tipFor(out.error, 5000); return; }
  Object.assign(S.hang, {coins: out.coins_now, stuff: out.stuff});
  if (roomInfo.home) roomInfo.home.digs_left = out.left;
  const el = $("giftCard"), wait = PalStage.calm ? 0 : 1000;
  el.innerHTML = `<h3>⛏️ Dig, dig, dig...</h3><div class="mystery-shake">⛏️</div>`;
  el.hidden = false;
  [0, 330, 660].forEach((t, i) => setTimeout(() => PalStage.SFX.plink(2 + i * 2), wait ? t : 0));
  setTimeout(() => {
    digBusy = false;
    const more = out.left ? `You can dig ${out.left} more time${out.left === 1 ? "" : "s"} today.` : "That's all the digging for today. Come back tomorrow!";
    el.innerHTML = `<h3>${out.new ? "🎉 You found something new!" : "You found another one"}</h3><canvas id="mysteryPic"></canvas>
      <p><b>${out.icon} ${esc(out.name)}</b><br>${out.new ? `It's your ${out.found} of ${out.of} treasures!` : `You have one already, so here are 🪙 ${out.coins} coins.`}<br>${more}</p>
      <div class="gift-row">${out.new ? `<button class="gift-use" data-dig-go="${out.key}"><span>👉</span> Put it out</button>` : ""}<button data-dig-go="">Yay! 🎉</button></div>`;
    const img = PalHang.furniturePicture(out.key), cv = $("mysteryPic");
    cv.width = img.width * 2; cv.height = img.height * 2;
    const g = cv.getContext("2d"); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, cv.width, cv.height);
    PalStage.SFX.play(out.new ? "gift" : "ding");
    if (out.new) Joy.party(out.found === out.of ? 200 : 90); else Joy.burst(20);
    paintCoins();
    buildRoomButtons();
  }, wait);
}
$("giftCard").addEventListener("click", e => {
  const b = e.target.closest("[data-dig-go]");
  if (!b) return;
  e.stopPropagation();
  $("giftCard").hidden = true;
  PalStage.SFX.play("click");
  if (!b.dataset.digGo) return;
  roomPane = "home"; homeTab = "things"; furnArmed = {key: b.dataset.digGo}; moving = false;
  tipFor(`👉 Click the floor to put out your ${S.hang.furniture[b.dataset.digGo].name.toLowerCase()}!`, 5000);
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
});
// 🗝️ The Secret room: its owner can give it a password. A friend clicks the shut door and types it.
function secretAsk(n) {
  const home = roomInfo && roomInfo.home, room = home && home.rooms[n];
  if (!room) return;
  const el = $("giftCard");
  el.innerHTML = `<h3>🗝️ A secret door!</h3><p>The ${esc(room.name.toLowerCase())} is locked. Type the password to go in:</p>
    <form class="secret-form" data-secret-room="${n}"><input id="secretWord" maxlength="${S.hang.secret_max}" autocomplete="off" spellcheck="false" aria-label="Password" placeholder="Password">
    <p class="secret-msg" id="secretMsg" role="status"></p>
    <div class="gift-row"><button class="gift-use" type="submit"><span>🔑</span> Open</button><button type="button" data-secret-close="1">Not now</button></div></form>`;
  el.hidden = false;
  PalStage.SFX.wake(); PalStage.SFX.play("click");
  $("secretWord").focus();
}
$("giftCard").addEventListener("submit", async e => {
  const form = e.target.closest("[data-secret-room]");
  if (!form) return;
  e.preventDefault();
  const word = $("secretWord").value;
  if (!word.trim()) { $("secretMsg").textContent = "Type the password first!"; return; }
  const out = await tap("secret", {try: true, password: word});
  if (!out || out.error) {
    $("secretMsg").textContent = (out && out.error) || "Try again!";
    PalStage.SFX.play("nope");
    $("secretWord").select();
    return;
  }
  $("giftCard").hidden = true;
  PalStage.SFX.play("tada");
  Joy.party(90);
  tipFor(`🗝️ It opened! Welcome to the ${out.name}!`, 5000);
});
$("giftCard").addEventListener("click", e => {
  if (!e.target.closest("[data-secret-close]")) return;
  e.stopPropagation();
  $("giftCard").hidden = true;
  PalStage.SFX.play("click");
});
function secretSetHtml(home) {
  const room = home.rooms.find(r => r.kind === "r_secret");
  if (!room) return "";
  return `<h4>🗝️ Secret room password</h4><p class="me-note">${room.password
      ? `Friends have to type <b>${esc(room.password)}</b> to go in. Only you can see it! Tell it to friends you trust. 🤫`
      : "Anyone can go in now. Give it a password, and friends have to type it to get in!"}</p>` +
    `<form class="secret-set" data-secret-set="1"><input id="secretSet" maxlength="${S.hang.secret_max}" autocomplete="off" spellcheck="false" aria-label="New password" placeholder="${room.password ? "A new password" : "Type a password"}">` +
    `<button type="submit"><span>🔒</span>Save</button></form>` +
    (room.password ? `<button class="wide" data-secret-off="1"><span>🔓</span>Take the password off</button>` : "");
}
async function secretSet(word) {
  const out = await tap("secret", {password: word});
  if (!out || !out.ok) { if (out && out.error) tipFor(out.error, 5000); return; }
  const room = roomInfo.home.rooms.find(r => r.kind === "r_secret");
  if (room) { if (out.password) room.password = out.password; else delete room.password; }
  if ($("secretSet")) { $("secretSet").value = ""; $("secretSet").blur(); }      // saved: the box starts empty again
  PalStage.SFX.play(out.password ? "pop" : "click");
  tipFor(out.password ? `🔒 Your Secret room's password is “${out.password}”. Shh! 🤫` : "🔓 Your Secret room is open to everyone now.", 5000);
  buildRoomButtons();
}
$("roomButtons").addEventListener("submit", e => {
  if (!e.target.closest("[data-secret-set]")) return;
  e.preventDefault();
  const word = $("secretSet").value;
  if (word.trim()) secretSet(word);
  else tipFor("Type a password first!");
});

// 🎯 The Home goals book: a finished goal's coins (and maybe a prize) are collected with a press.
async function claimGoal(key) {
  const out = await tap("goal", {key});
  if (!out || !out.ok) { if (out && out.error) tipFor(out.error, 5000); return; }
  Object.assign(S.hang, {coins: out.coins_now, stuff: out.stuff});
  if (roomInfo && roomInfo.home) roomInfo.home.goals = out.goals;
  PalStage.SFX.play("gift");
  Joy.party(out.prize ? 160 : 70);
  const prize = out.prize && S.hang.furniture[out.prize];
  tipFor(`🎯 Goal done! +🪙 ${out.coins}${prize ? ` and a ${prize.name}! Put it out from 🛋️ My things.` : ""}`, 6000);
  paintCoins();
  buildRoomButtons();
}
function goalsHtml(home) {
  const goals = home.goals || [], ready = goals.filter(g => g.done && !g.got), going = goals.filter(g => !g.done), got = goals.filter(g => g.got);
  going.sort((a, b) => b.have / b.need - a.have / a.need);
  const row = g => {
    const part = Math.round(g.have / g.need * 100), prize = g.prize && S.hang.furniture[g.prize];
    const word = g.got ? "✔ Done" : g.done ? `🎁 Get 🪙 ${g.coins}${prize ? " + a prize" : ""}!` : `${g.have} of ${g.need} · 🪙 ${g.coins}${prize ? ` + ${prize.name}` : ""}`;
    return `<button class="goal-row${g.done && !g.got ? " ready" : ""}${g.got ? " got" : ""}" data-goal="${g.key}" ${g.done && !g.got ? "" : "disabled"}>` +
      `<span>${g.icon}</span>${esc(g.words)}<small>${word}</small>${g.done ? "" : `<i class="goal-bar"><i style="width:${part}%"></i></i>`}</button>`;
  };
  const finds = Object.keys(S.hang.dig.finds), have = finds.filter(k => S.hang.stuff.includes(k));
  const dug = (home.house || [])[2] > 0;
  const treasure = `<h4>⛏️ Treasures: ${have.length} of ${finds.length}</h4>` +
    (dug ? `<p class="me-note">Click the dirt wall in your ⛏️ Basement to dig. ${home.digs_left > 0 ? `${home.digs_left} dig${home.digs_left === 1 ? "" : "s"} left today!` : "No digs left today. Come back tomorrow!"}</p>`
         : `<button class="wide" data-pane="shop" data-roomshop="1"><span>⛏️</span>Dig a basement to find treasure<small>in the 🛍️ Shop, under 🔨 Rooms</small></button>`) +
    `<div class="dig-shelf">` + finds.map(k => have.includes(k) ? `<span title="${esc(S.hang.furniture[k].name)}"><canvas data-furnpic="${k}"></canvas></span>` : `<span class="dig-unknown" title="Still in the ground">❓</span>`).join("") + `</div>`;
  return `<p class="me-note">🎯 Do these for your home to win coins! When one is done, press it to get them.</p>` +
    (ready.length ? `<h4>🎁 Done! Press to get your coins</h4>` + ready.map(row).join("") : "") +
    `<h4>🎯 Goals to work on</h4>` + going.map(row).join("") + treasure +
    (got.length ? `<h4>✔ Goals you finished: ${got.length}</h4>` + got.map(row).join("") : "");
}

// ---- A home of your own -----------------------------------------------------------------------
// It's a row of rooms to walk through, and it grows by levels as it fills up (pixel.py
// HOME_LEVELS). Each level wins a prize.
const homeFree = item => !item.price && !item.prize && !item.room && !item.goal && !item.dig && !item.level && !item.set_prize;
function homeLevelCard(home) {
  const levels = S.hang.levels, now = levels[home.level], after = levels[home.level + 1];
  const part = after ? Math.max(0, Math.min(100, Math.round((home.points - now[1]) / (after[1] - now[1]) * 100))) : 100;
  return `<p class="me-note home-level"><b>🏡 ${esc(home.mine ? "Your home" : home.name + "'s home")}: ${esc(now[0])}</b>
    <span>⭐ ${home.points} points · ❤️ ${home.hearts} heart${home.hearts === 1 ? "" : "s"}</span>
    <i class="goal-bar"><i style="width:${part}%"></i></i>
    <small>${after ? `${after[1] - home.points} more point${after[1] - home.points === 1 ? "" : "s"} to <b>${esc(after[0])}</b>` : "The best home there is! 👑"}</small></p>`;
}
// The same, in one short line above your own home's tabs, with the way out beside it.
function homeLevelLine(home) {
  const levels = S.hang.levels, now = levels[home.level], after = levels[home.level + 1];
  const part = after ? Math.max(0, Math.min(100, Math.round((home.points - now[1]) / (after[1] - now[1]) * 100))) : 100;
  return `<div class="home-line"><span><span><b>🏡 ${esc(now[0])}</b> · ⭐ ${home.points} points</span><i class="goal-bar"><i style="width:${part}%"></i></i></span>` +
    `<button data-home="out"><span>🚪</span>Outside</button></div>`;
}
let homeTab = "";     // 🏠 one list, no tabs: a part of it to jump to once ("things", "rooms", "goals"...)
function homeGrew(name) {
  if (!name) return;
  banner(`🏡 YOUR HOME GREW! 🏡<small>It's a ${esc(name)} now!</small>`, 6000, true);
  PalStage.SFX.play("fanfare");
  Joy.party(180);
}
/** The room on the screen now (roomInView is which screen of the house plan is in view). */
const roomNow = () => Math.max(0, atHome() && roomInfo.home ? PalHang.roomAtSlot(roomInfo.home, roomInView) : 0);
// 🎉 Open house: the button in your own home, and its little card while it's on.
function openHouseCard(home) {
  const on = roomInfo && roomInfo.openhouse;
  if (on && on.mine) {
    const friends = on.count, mins = Math.max(1, Math.ceil((on.left || 0) / 60));
    return `<div class="home-level open-house-card"><b>🎉 Your open house is on!</b>
      <span>${friends} friend${friends === 1 ? "" : "s"} here · ${mins} min left</span>
      <button class="wide" data-house-close="1"><span>🚪</span>Close the door</button></div>`;
  }
  if (!home || home.things < 3)
    return `<p class="me-note">🎉 Open house: put 3 things out first! Then you can invite everyone in.</p>`;
  if (home.house_cool > 0) {
    const mins = Math.ceil(home.house_cool / 60);
    return `<p class="me-note">🎉 Open house: try again in ${mins} minute${mins === 1 ? "" : "s"}.</p>`;
  }
  return `<button class="wide house-open" data-openhouse="1"><span>🎉</span>Open house<small>Invite everyone in the Hang out · 2 minutes</small></button>`;
}
function buildHomePane(box) {
  const typing = document.activeElement && document.activeElement.id === "secretSet" ? document.activeElement.value : null;
  try { buildHomePaneNow(box); } finally {
    if (typing !== null && $("secretSet")) { $("secretSet").value = typing; $("secretSet").focus(); }
  }
}
function friendHomes() {      // 🚪 visiting a friend's home works even before your own 🏠 Home opens
  const others = ((roomInfo && roomInfo.people) || []).filter(m => m.seat !== roomInfo.you);
  return others.length ? `<h4>🚪 Visit a friend's home</h4>` + others.map(m => `<button data-home="${m.seat}"><span>🏡</span>${esc(m.name)}</button>`).join("") : "";
}
function buildHomePaneNow(box) {
  const {furniture, walls, floors, stuff, levels} = S.hang, home = roomInfo && roomInfo.home;
  const rooms = home ? `<h4>🚪 ${home.mine ? "Your rooms" : "Rooms"}</h4>` +
    `<button class="wide plan-open" data-plan="1"><span>🏗️</span>${home.mine ? "My house plan<small>See every room, and move them where you like</small>" : "See the whole house"}</button>` + (home.mine && S.hang.bolt ? `<button class="wide" data-bell="1"><span>🔔</span>${S.hang.bell ? "Change my doorbell" : "Code a doorbell"}<small>It plays when a friend visits</small></button>` : "") + home.rooms.map((r, i) =>
    `<button data-goroom="${i}" aria-pressed="${i === roomNow()}"><span>${r.locked ? "🔒" : (S.hang.rooms[r.kind] || {icon: "🛋️"}).icon}</span>${esc(r.name)}${r.locked ? "<small>Locked: click to type the password</small>" : ""}</button>`).join("") +
    (home.mine && home.more ? `<button data-pane="shop" data-roomshop="1"><span>🔨</span>Build a room<small>in the 🛍️ Shop</small></button>` : "") : "";
  const visit = friendHomes();
  if (!home || !home.mine) {
    const heart = home ? `<button class="wide" data-heart="1" ${home.hearted ? "disabled" : ""}><span>❤️</span>${home.hearted ? "You gave this home a heart" : "Give this home a heart"}</button>` : "";
    box.innerHTML = (home ? homeLevelCard(home) : "") + `<p class="me-note">${home ? `You're visiting ${esc(home.name)}'s home. Walk through the doorways and click their things to play!`
      : shutLeft("shop") ? `Everyone has a home. Put your things in it now. In ${missionsWord(shutLeft("shop"))} the 🛍️ Shop opens, for more things and rooms!`
      : "Everyone has a home. Fill yours with things from the 🛍️ Shop, build more rooms, and make it grow into a castle!"}</p>` + heart +
      `${(!home || !home.mine) && !shutLeft("home") ? `<button class="wide" data-home="mine"><span>🏠</span>Go to my home</button>` : ""}` +     // in a friend's home too: the 🏠 tab opens their page there
      `${home ? `<button class="wide" data-home="out"><span>🚪</span>Go back outside</button>` : ""}` +     // 🏝️ and other places: the 🗺️ Map
      (home ? rooms : "") + visit;
    return;
  }
  const kindOf = key => (key in furniture ? furniture : key in walls ? walls : floors)[key];
  const have = key => homeFree(kindOf(key)) || stuff.includes(key);
  const copies = key => stuff.filter(k => k === key).length || 1, outOf = key => home.items.filter(i => i.key === key).length;
  const n = roomNow(), room = home.rooms[n];
  const held = furnArmed && furnArmed.piece && home.items.find(i => i.id === furnArmed.piece);
  const isFrame = furnArmed && isPaintingKey(furnArmed.key);
  const onWall = furnArmed && (isFrame || !!furnArmed.wall);
  const paintName = onWall && ((paintingOf(furnArmed.key) || {}).title || (held || {}).name || "painting");
  const armed = furnArmed && (furniture[furnArmed.key] || madeThing(furnArmed.key) || (onWall && {name: `“${paintName}”`}));
  const note = held && onWall ? `✋ You picked up ${armed.name}! Click the wall to hang it somewhere else.`
    : held ? `✋ You picked up the ${armed.name}! Click the floor to put it down, or change it here.`
    : onWall ? `👉 Click the wall where you want ${armed.name}!`
    : armed ? `👉 Click the floor to put it there: ${armed.name}!`
    : moving ? "✋ Click one of your things in the picture to pick it up." : "Pick one of 🛋️ Your things below. Then click the floor to put it there.";
  // 🧱 Furniture and drawn things can go on the wall or the floor: this is the switch.
  const wallSwitch = armed && !isFrame ? `<button class="wide" data-wallmode="1" aria-pressed="${!!furnArmed.wall}"><span>${furnArmed.wall ? "🧱" : "🟫"}</span>${furnArmed.wall ? "It goes on the wall. Press for the floor" : "It goes on the floor. Press for the wall"}</button>` : "";
  // A thing that's picked up can be painted, flipped and sized. It's free.
  const style = (held && !isFrame ? `<h4>🎨 Paint it</h4><div class="paint-row">` + Array.from({length: S.hang.paints}, (_, i) =>
      `<button data-paint="${i}" aria-pressed="${(held.paint || 0) === i}" title="${i ? "Paint it" : "How it came"}"><canvas data-furnpic="${held.key}" data-paint="${i}"></canvas></button>`).join("") + `</div>` +
    `<h4>📏 Make it</h4>` + ["Small", "Normal", "Big"].map((word, i) =>
      `<button data-size="${i}" aria-pressed="${(held.size === undefined ? 1 : held.size) === i}"><span>${["🐭", "🙂", "🐘"][i]}</span>${word}</button>`).join("") +
    `<button class="wide" data-flip="1"><span>🔁</span>Flip it round</button>` : "");
  const prizes = Object.entries({...furniture, ...walls, ...floors}).filter(([key, item]) => item.prize && !stuff.includes(key));
  const outHere = home.items.filter(i => !i.pic && Math.floor(i.x / PalStage.W) === PalHang.slotOf(room)).length;
  const doing = `<p class="me-note"><b>${esc(room.name)}</b> · ${note}</p>` + wallSwitch +
    `<p class="me-note cap-note">📦 ${outHere} of ${S.hang.item_max} things in this room. ${esc(S.hang.bag_more)}</p>` +
    `<button class="wide" data-moving="1" aria-pressed="${moving || !!held}"><span>✋</span>${moving || held ? "Done" : "Move or paint my things"}</button>`;
  // A thing in hand: only what to do with it.
  if (held) {
    box.innerHTML = doing + style + `<button class="wide" data-away="${furnArmed.piece}"><span>📦</span>Put it away</button>`;
    paintPanePictures(box);
    return;
  }
  // One list, most used first: your things, rooms, walls and floors, goals, then the next prize.
  const houseOn = roomInfo && roomInfo.openhouse && roomInfo.openhouse.mine;
  const nextLevel = Math.min(...prizes.map(([, item]) => item.prize)), next = prizes.filter(([, item]) => item.prize === nextLevel);
  const ready = (home.goals || []).filter(g => g.done && !g.got).length;
  box.innerHTML = homeLevelLine(home) + (houseOn ? openHouseCard(home) : "") + doing +
    (ready ? `<button class="wide" data-homejump="goals"><span>🎁</span>${ready} home goal${ready === 1 ? " is" : "s are"} done! Get your coins ↓</button>` : "") +
    `<h4 data-homesec="things">🛋️ Your things</h4>` + Object.keys(furniture).filter(have).map(key =>
      `<button data-furn="${key}" aria-pressed="${!!furnArmed && !furnArmed.piece && furnArmed.key === key}"><canvas data-furnpic="${key}"></canvas>${esc(furniture[key].name)}<small>${outOf(key)} of ${copies(key)} out</small></button>`).join("") +
    madeHomeTiles(home) + paintingHomeTiles(home) +
    `<button class="wide" data-pane="shop" data-furnshop="1"><span>🛍️</span>Get more things in the Shop</button>` +
    `<span data-homesec="rooms"></span>` + rooms + secretSetHtml(home) +
    `<h4 data-homesec="look">🎨 Walls and floors for the ${esc(room.name.toLowerCase())}</h4>` + [...Object.keys(walls), ...Object.keys(floors)].filter(have).map(key =>
      `<button data-look="${key}" aria-pressed="${room.wall === key || room.floor === key}"><i class="swatch" style="background:${PalHang.lookColour(key)}"></i>${esc(kindOf(key).name)}</button>`).join("") +
    `<button class="wide" data-pane="shop" data-lookshop="1"><span>🛍️</span>More walls and floors in the Shop</button>` +
    (houseOn ? "" : `<h4>🎉 Invite friends</h4>` + openHouseCard(home)) +
    `<h4>🛠️ Make your own furniture</h4>
     <button class="wide" data-drawthing="1"><span>✏️</span>Draw new furniture</button>
     <button class="wide" data-pane="art"><span>🖼️</span>Put a drawing in my home</button>` + thingTiles() +
    `<span data-homesec="goals"></span>` + goalsHtml(home) +
    (next.length ? `<h4 data-homesec="prizes">🏆 Next prize: make your home a ${esc(levels[nextLevel][0])}</h4>` + next.map(([key, item]) =>
      `<button class="locked" data-prize="${key}">${key in furniture ? `<canvas data-furnpic="${key}"></canvas>` : `<i class="swatch" style="background:${PalHang.lookColour(key)}"></i>`}${esc(item.name)}<small>🔒 ${esc(levels[item.prize][0])}</small></button>`).join("") : "") +
    visit;
  paintPanePictures(box);
  paintHomePictures(box);
  box.querySelectorAll("[data-artpic]").forEach(cv => drawingInto(cv, shelfList.find(p => p.key === cv.dataset.artpic)));
  if (homeTab && homeTab !== "things") {     // a button that sends you to one part of the list
    const head = box.querySelector(`[data-homesec="${homeTab}"]`);
    if (head) setTimeout(() => { box.scrollTop = head.offsetTop - box.offsetTop - 4; });
  }
  homeTab = "";
}
async function goHome(where) {
  fishing = null; furnArmed = artArmed = null; moving = false;
  closePlan();
  PalStage.SFX.wake();
  const out = await tap("home", where === "out" ? {out: true} : where === "mine" ? {} : {seat: +where});
  if (out && out.error) tipFor(out.error);
  else if (out && out.ok && where !== "out") { roomPane = "home"; homeTab = "things"; buildRoomButtons(); $("roomButtons").scrollTop = 0; homeGrew(out.grew); if (out.bell) bellHere(out.bell); }
}
async function furnish(data) {
  PalStage.SFX.play("pop");
  const out = await tap("furnish", data);
  if (out && out.error && out.error.length > 8) tipFor(out.error, 5000);
  else if (out && out.ok && isPaintingKey(data.key)) tipFor("🖼️ It's up on your wall! To move it, press ✋ Move or paint my things.", 5000);
  homeGrew(out && out.grew);
}
// 🎉 Open house: invite the class in, or come in when a friend invites you.
async function startOpenHouse() {
  if (houseBusy) return;
  houseBusy = true;
  PalStage.SFX.wake();
  const out = await tap("openhouse", {action: "start"});
  houseBusy = false;
  if (!out || !out.ok) { tipFor((out && out.error) || "Couldn't open your home. Try again.", 6000); return; }
  PalStage.SFX.play("fanfare");
  banner("🎉 YOUR OPEN HOUSE IS ON! 🎉<small>Friends can visit for 2 minutes</small>", 6000, true);
  tipFor("🎉 Your open house is on! Friends can come in for 2 minutes.", 6000);
  buildRoomButtons();
}
async function closeOpenHouse() {
  PalStage.SFX.wake();
  const out = await tap("openhouse", {action: "close"});
  if (!out || !out.ok) { tipFor((out && out.error) || "Couldn't close the door. Try again.", 5000); return; }
  tipFor("🚪 The door is closed. Thanks for coming!", 4000);
  buildRoomButtons();
}
async function joinOpenHouse() {
  const invite = roomInfo && roomInfo.house_invite;
  if (!invite) return;
  PalStage.SFX.wake();
  const out = await tap("openhouse", {action: "join", host: invite.seat});
  if (!out || !out.ok) {
    tipFor((out && out.error) || "That open house has ended.", 5000);
    paintHouseStatus();
    return;
  }
  roomPane = "home";
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
  PalStage.SFX.play("yay");
}
function paintHouseStatus() {
  const el = $("houseStatus");
  if (!el) return;
  const invite = roomInfo && roomInfo.house_invite;
  if (invite) {
    // Count down from the server's "left", not this computer's clock.
    if (!houseInviteSeen || houseInviteSeen.seat !== invite.seat || houseInviteSeen.serverUntil !== invite.until)
      houseInviteSeen = {seat: invite.seat, serverUntil: invite.until,
                         localUntil: Date.now() / 1000 + Math.max(0, invite.left || 0)};
  } else houseInviteSeen = null;
  const left = houseInviteSeen ? Math.max(0, Math.ceil(houseInviteSeen.localUntil - Date.now() / 1000)) : 0;
  const show = !!invite && left > 0 && !$("hangView").hidden;
  if (el.hidden === show) { el.hidden = !show; fitRoomScreen(); }     // the picture makes room for the invite (the tip under it fell off a 1024x600 screen)
  $("hangView").classList.toggle("house-invited", show);
  if (show) {
    $("houseTitle").textContent = `🏠 ${invite.name}'s open house!`;
    $("houseDetail").textContent = `Come in · ${left}s →`;
  }
}
function paintOpenHouseBar(data) {
  const el = $("openHouseBar");
  if (!el) return;
  const house = data && data.openhouse;
  if (!house || $("hangView").hidden) { el.hidden = true; el.innerHTML = ""; return; }
  const friends = house.count;
  el.innerHTML = `<span>🎉 <b>${esc(house.name)}</b>'s open house · ${friends} friend${friends === 1 ? "" : "s"} here</span>` +
    (house.mine ? `<button type="button" data-house-close="1">🚪 Close the door</button>` : "");
  el.hidden = false;
}

// ---- Fishing off the pier -----------------------------------------------------------------------
function fishTick(mine) {
  if (!fishing) return;
  const now = performance.now();
  if (fishing.walk) {
    if (Math.abs(mine.x - fishing.walk.x) > 5 || Math.abs(mine.y - fishing.walk.y) > .08) return;
    fishing = {casting: true};
    tap("fish", {action: "cast"}).then(out => {
      if (!fishing || !fishing.casting) return;
      if (!out || !out.ok) { fishing = null; if (out && out.error) tipFor(out.error); return; }
      fishing = {biteAt: performance.now() + out.wait * 1000};
      tipFor("🎣 Shh... wait for a bite. Then click fast!", 9000);
    });
  } else if (fishing.biteAt && !fishing.bitten && now >= fishing.biteAt) {
    fishing.bitten = true;
    PalStage.SFX.play("ding");
    banner("❗ A bite! Click now!", 2400);
    tipFor("❗ A bite! Click anywhere on the picture!", 2400);
  } else if (fishing.bitten && now > fishing.biteAt + 2400) {
    reelIn();
  }
}
async function reelIn() {
  fishing = null;
  const out = await tap("fish", {action: "reel"});
  if (!out || !out.ok) return;
  if (out.missed) { tipFor(`${out.missed} Click the pier to try again.`); return; }
  const [icon, name, often] = S.hang.fish_book[out.fish];
  S.hang.fish[out.fish] = (S.hang.fish[out.fish] || 0) + 1;
  // The rarer the fish, the bigger the cheer. An old boot gets a laugh.
  const rare = often <= 4, nice = often <= 9, small = out.new ? "<small>New in your fish book! Look in 🧢 Me.</small>" : "";
  if (rare) banner(`🌟 RARE CATCH! 🌟<small>${icon} ${esc(name)}! ${out.new ? "New in your fish book!" : ""}</small>`, 4500, true);
  else banner(`${icon} ${out.fish === "boot" ? "Ha! " : nice ? "Nice catch! " : ""}You caught: ${esc(name)}!${small}`, 3200);
  PalStage.SFX.play(rare ? "jackpot" : out.fish === "boot" ? "boing" : nice ? "tada" : "yay");
  if (rare) Joy.party(140); else if (out.new) Joy.burst(24);
  tipFor(`${icon} ${name}!${out.coins ? ` +${out.coins} 🪙` : ""} Click the pier to fish again.`);
  if (out.badges.length) showRewards({badges: out.badges});
  if (roomPane === "me") buildRoomButtons();
}

// Leaving your other drawings out in the world, for everyone to find.
function buildArtPane(box) {
  const pics = finishedDrawings();
  const out = ((roomStage && roomStage.state.placed) || []).filter(p => p.mine && (!atHome() || Math.floor(p.x / PalStage.W) === roomInView)).length;
  const max = atHome() ? S.hang.art_max : S.hang.place_max, where = atHome() ? "wall or floor of this room" : "world";
  const note = atHome() && !myHome() ? "You can hang drawings up in your own home, or outside."
    : !pics.length ? "Draw something first, then come back and put it up!"
    : artArmed ? `👉 Now click the ${where} where you want it!`
    : `Pick a drawing, then click the ${where} to put it there. Click one you put out to take it back. (${out} of ${max} out${out >= max ? ": a new one replaces your oldest" : ""})`;
  const paintings = (S.hang.paintings || []).length, open = museumIsOpen();
  box.innerHTML = `<button class="wide studio-open" data-studio="paint"><span>🎨</span>Paint a picture<small>Hang it at home${open ? ", or sell it at the Museum" : ""}</small></button>` +
    `<button data-studio="mine"><span>🖼️</span>My paintings<small>${paintings || "None yet"}</small></button>` +
    `<button data-studio="museum"><span>🏛️</span>Museum<small>${open ? "See and buy" : "🔒 Next party"}</small></button>` +
    `<button class="wide" data-pane="mural"><span>🧱</span>Class mural<small>Paint one square with the whole class!</small></button>` +
    `<h4>🧸 Put a drawing out</h4><p class="me-note">${note}</p>` +
    pics.map(d =>
    `<button data-art="${esc(d.key)}" aria-pressed="${artArmed === d.key}"><canvas data-artpic="${esc(d.key)}"></canvas>${esc(d.title || "Drawing")}<small>${S.hang.things[d.key] ? "✨ Coded" : ""}</small></button>`).join("") + thingTiles();
  box.querySelectorAll("[data-artpic]").forEach(cv => drawingInto(cv, pics.find(p => p.key === cv.dataset.artpic)));
}
const finishedDrawings = () => shelfList.filter(d => /[^.]/.test(d.frames[0]));
function drawingInto(cv, d) {
  const pup = PalStage.puppet(d, Math.max(1, Math.round(40 / d.size)), 1);
  cv.width = cv.height = 54;
  cv.style.cssText = "width:54px;height:54px";
  pup.draw(cv.getContext("2d"), 0, PixelRig.pose("idle", 0, pup.rigOf(0)), 27, 50);
}
// ---- 🖼️ The class mural ------------------------------------------------------------------
// The same 40 x 24 grid as the server. One tap paints one square; the server says
// whether it took, and everyone else sees the batch of new squares within a second.
const MURAL_WHO = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
const muralData = () => roomInfo && roomInfo.mural;
function muralPainters(m) {
  const counts = new Map();
  for (const ch of m.who) {
    if (ch === ".") continue;
    const name = m.names[MURAL_WHO.indexOf(ch)];
    if (name) counts.set(name, (counts.get(name) || 0) + 1);
  }
  return [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}
function paintMuralBoard() {
  const cv = $("muralBoard"), m = muralData();
  if (!cv || !m) return;
  cv.width = m.w; cv.height = m.h;
  const g = cv.getContext("2d");
  g.clearRect(0, 0, m.w, m.h);
  for (let i = 0; i < m.w * m.h; i++) {
    const x = i % m.w, y = Math.floor(i / m.w), ink = m.grid[i];
    if (ink && ink !== ".") g.fillStyle = m.colours[parseInt(ink, 16)] || "#fffdf6";
    else g.fillStyle = (x + y) % 2 ? "#f4f0e4" : "#fffdf6";
    g.fillRect(x, y, 1, 1);
  }
}
function muralMineWords(m) {
  const today = m.painted_today || 0, mine = m.mine || 0, at = m.reward_at || 10;
  const squares = n => `square${n === 1 ? "" : "s"}`;
  if (m.reward_done) return `You painted ${today} ${squares(today)} today. 🖼️ You earned a little treat! You have ${mine} ${squares(mine)} on the mural now.`;
  const left = Math.max(0, at - today);
  return `You painted ${today} ${squares(today)} today. ${left ? `Paint ${left} more for a little treat. ` : ""}You have ${mine} ${squares(mine)} on the mural now.`;
}
function mergeMural(full) {
  // A clear/remove arrives as the whole picture for everyone. Keep this screen's
  // own "today" numbers, and work out its squares again from the who string.
  const m = muralData();
  if (!m) { if (roomInfo) roomInfo.mural = full; return; }
  for (const key of ["w", "h", "grid", "who", "names", "colours", "idea", "total"]) if (key in full) m[key] = full[key];
  if (full.me !== undefined && full.me !== null) {
    m.me = full.me;
    if (full.mine !== undefined) m.mine = full.mine;
  } else if (m.me !== null && m.me !== undefined) {
    const ch = MURAL_WHO[m.me];
    m.mine = [...m.who].filter(owner => owner === ch).length;
  }
}
function muralRefresh() {
  const m = muralData(), mine = $("muralMine"), painters = $("muralPainters");
  if (!m) return;
  paintMuralBoard();
  if (mine) mine.textContent = muralMineWords(m);
  if (painters) {
    const list = muralPainters(m);
    painters.innerHTML = list.length ? "Painted by " + list.map(([name, n]) => `<b>${esc(name)}</b> ${n} square${n === 1 ? "" : "s"}`).join(" · ") : "Nobody has painted yet. You can be first!";
  }
}
function applyMuralCell(i, ch, by) {
  const m = muralData();
  if (!m || !(i >= 0 && i < m.grid.length)) return;
  m.grid = m.grid.slice(0, i) + ch + m.grid.slice(i + 1);
  if (ch === ".") m.who = m.who.slice(0, i) + "." + m.who.slice(i + 1);
  else if (by) {
    let slot = m.names.indexOf(by);
    if (slot < 0 && m.names.length < MURAL_WHO.length) { m.names.push(by); slot = m.names.length - 1; }
    m.who = m.who.slice(0, i) + (slot >= 0 ? MURAL_WHO[slot] : ".") + m.who.slice(i + 1);
  }
}
function buildMuralPane(box) {
  const m = muralData();
  if (!m) { box.innerHTML = `<p class="me-note">The class mural is getting ready. Try again in a moment.</p>`; return; }
  box.classList.add("me-pane");
  box.innerHTML = `<p class="me-note mural-idea">🖼️ Today's idea: <b>${esc(m.idea)}</b></p>
    <div class="mural-wrap"><canvas id="muralBoard" width="${m.w}" height="${m.h}" aria-label="The class mural. Tap a square to paint it."></canvas><i id="muralHover" hidden></i></div>
    <div class="mural-inks">` +
    m.colours.map((c, i) => `<button data-mural-ink="${i}" style="background:${c}" aria-pressed="${muralInk === i}" title="Colour ${i + 1}"></button>`).join("") +
    `<button class="mural-eraser" data-mural-ink="-1" aria-pressed="${muralInk === -1}" title="Eraser">🧽</button></div>
    <div class="mural-tools">
      <button data-mural-undo="1"><span>↶</span>Undo last</button>
      <button data-mural-who="1" aria-pressed="${muralWhoMode}"><span>🔍</span>${muralWhoMode ? "Paint again" : "Who painted?"}</button>
    </div>
    <p class="me-note">Tap a colour, then tap a square. One tap paints one square.</p>
    <p class="me-note" id="muralMine"></p>
    <p class="me-note" id="muralPainters"></p>`;
  muralRefresh();
  const cv = $("muralBoard"), hover = $("muralHover");
  const at = e => {
    const r = cv.getBoundingClientRect();
    const col = Math.floor((e.clientX - r.left) / r.width * m.w), row = Math.floor((e.clientY - r.top) / r.height * m.h);
    return col >= 0 && col < m.w && row >= 0 && row < m.h ? {col, row, i: row * m.w + col} : null;
  };
  cv.addEventListener("pointermove", e => {
    const p = at(e);
    hover.hidden = !p;
    if (!p) return;
    hover.style.left = p.col / m.w * 100 + "%"; hover.style.top = p.row / m.h * 100 + "%";
    hover.style.width = 100 / m.w + "%"; hover.style.height = 100 / m.h + "%";
  });
  cv.addEventListener("pointerleave", () => { hover.hidden = true; });
  cv.addEventListener("click", e => {
    const p = at(e);
    if (!p) return;
    PalStage.SFX.wake();
    if (muralWhoMode) {
      const mm = muralData() || m, ch = mm.who[p.i], name = ch && ch !== "." ? mm.names[MURAL_WHO.indexOf(ch)] : "";
      tipFor(name ? `🖼️ That square is by ${name}.` : "🖼️ Nobody has painted that square yet.", 4000);
      return;
    }
    PalStage.SFX.play("click");
    post("/pixel/room/do", {id: me, what: "mural", action: "paint", cell: p.i, ink: muralInk}).then(out => {
      powerSaw(out);
      if (!out) return;
      if (out.error) { tipFor(out.error === "wait" ? "Slow down a little! Wait a moment, then paint again." : out.error, 3500); return; }
      applyMuralCell(out.cell, out.ink, out.by);
      const m2 = muralData();
      if (m2) {
        if (out.me !== undefined && out.me !== null) m2.me = out.me;
        if (out.mine !== undefined) m2.mine = out.mine;
        if (out.painted_today !== undefined) m2.painted_today = out.painted_today;
        if (out.reward_done !== undefined) m2.reward_done = out.reward_done;
      }
      muralRefresh();
      if (out.coins || (out.badges && out.badges.length)) {
        showRewards({coins: out.coins, badges: out.badges});
        if (out.coins) tipFor(`🖼️ You painted 10 squares today! +${out.coins} 🪙 for you.`, 5000);
      }
    });
  });
}
// Who you are in the Hang out. Switch and friends only show when there's more than one drawing to be.
function paintPalStrip() {
  const pics = finishedDrawings(), strip = $("palStrip");
  strip.hidden = !pics.length;
  if (strip.hidden) return;
  $("palSwitch").hidden = $("palFollow").hidden = pics.length < 2;
  const d = pics.find(p => p.key === S.pal) || S.pip;
  drawingInto($("palStripPic"), d);
  $("palStripName").textContent = d.title || "My drawing";
  const on = S.hang.buddies === true;
  $("palFollow").setAttribute("aria-pressed", on);
  $("palFollow").textContent = on ? "👯 Buddies: on" : "👯 Buddies: off";
  $("palFollow").title = "Your other drawings come along with your pal";
}
async function choosePal(key) {
  if (key === S.pal) return;
  PalStage.SFX.wake();
  const out = await tap("pal", {key});
  if (!out || !out.ok) return;
  S.pal = out.pal;
  paintPalStrip();
  if (roomPane === "me") buildRoomButtons();
}
// What a goal counts, as words for a child.
const GOAL_WORDS = {bugs: ["🫙", n => `Catch ${n} kinds of bug in your 🫙 Bug jar`], gems: ["💎", n => `Find ${n} gems`], fish: ["🎣", n => `Catch ${n} kinds of fish`], friends: ["🙌", n => `High-five ${n} friends`],
                    rounds: ["🎮", n => `Play ${n} game rounds`], stars: ["⭐", n => `Earn ${n} mission stars`],
                    chests: ["🧰", n => `Code ${n} chests open`], presents: ["🎁", n => `Find ${n} presents in winter`],
                    doors: ["📅", n => `Open ${n} doors on the winter calendar`],
                    snowballs: ["⛄", n => `Roll ${n} snowballs onto the class snowman`], pets: ["🐾", n => `Hatch ${n} different pets`],
                    crystals: ["💎", n => `Get ${n} weekly crystal${n === 1 ? "" : "s"} in the cave`], bolt: ["🤖", n => `Code ${n} new things for Bolt`], shakes: ["🤝", n => `Make ${n} secret handshakes`],
                    lines: ["💻", n => `Write ${n} lines of code`], memory: ["🧠", n => `Type ${n} line${n === 1 ? "" : "s"} from memory`],
                    remixed: ["🎨", n => `Do ${n} Your turn${n === 1 ? "" : "s"}`], fixed: ["🐞", n => `Fix ${n} bug${n === 1 ? "" : "s"} in 🐞 Fix it`],
                    mastered: ["💎", n => `Master ${n} mission${n === 1 ? "" : "s"} (3 stars, Your turn and Fix it)`],
                    xmas: ["🎄", n => `Do ${n} Christmas mission${n === 1 ? "" : "s"} (the 🎄 button at the top)`]};
const goalLeft = key => { const [what, n] = S.hang.catalog[key].goal; return [Math.min(n, (S.hang.progress || {})[what] || 0), n, what]; };
// How a locked thing is got, short enough for a button.
function howToGet(key) {
  const item = S.hang.catalog[key];
  if (item.goal) { const [have, n, what] = goalLeft(key); return `${GOAL_WORDS[what][0]} ${have} / ${n}`; }
  if (item.level) return `⭐ Level ${item.level}`;
  if (item.tickets) return `🎟️ ${item.tickets}`;
  if (item.price) return `🛍️ 🪙 ${item.price}`;
  if (item.class) return "🎉 Class party";
  return "🎁 Gift box";
}
function howToGetLong(key) {
  const item = S.hang.catalog[key];
  if (item.goal) { const [have, n, what] = goalLeft(key); return `${GOAL_WORDS[what][1](n)} to unlock the ${item.name}! You have ${have}.`; }
  if (item.level) return `Get to ⭐ level ${item.level} to win the ${item.name}! Coins you earn fill your level.`;
  if (item.tickets) return `The ${item.name} is at the 🎟️ Ticket booth in the 🛍️ Shop for ${item.tickets} golden ticket${item.tickets === 1 ? "" : "s"}. Finish extra missions to win tickets!`;
  if (item.price) return `The ${item.name} is in the 🛍️ Shop for 🪙 ${item.price}.`;
  if (item.class) return `The ${item.name} comes when the class party meter fills up!`;
  return `The ${item.name} can come out of a 🎁 gift box. Finish a mission, play a game, or do all 3 of today's 🎯 jobs to get one!`;
}
// ✨ Something new to wear since the last look in 🧢 Me: a sparkle on the tab, and "new" on the thing.
const wearSeenKey = () => `pixelWearSeen:${me}`;
function wearSeen() {
  try { return JSON.parse(localStorage.getItem(wearSeenKey())); } catch (_) { return null; }
}
function paintWearDot() {
  const seen = wearSeen(), tab = document.querySelector('#roomTabs [data-pane="me"]');
  if (!seen) {               // the first time on this computer: what they have already isn't news
    try { localStorage.setItem(wearSeenKey(), JSON.stringify(S.hang.gifts)); } catch (_) {}
    return;
  }
  if (tab) tab.classList.toggle("has-new", roomPane !== "me" && S.hang.gifts.some(key => !seen.includes(key)));
}
// 🗂️ My card: code a card about you. A friend who high-fives you sees it.
// The Me pane is rebuilt when a party, a high-five or a gift comes in, so what's being typed is kept.
let cardDraft = null, cardCaret = null;
function cardKeep() {
  const t = $("cardCode");
  if (!t) return;
  cardDraft = t.value;
  cardCaret = document.activeElement === t ? [t.selectionStart, t.selectionEnd] : null;
}
function cardBack() {
  const t = $("cardCode");
  if (!t || !cardCaret) return;
  t.focus({preventScroll: true});
  t.setSelectionRange(...cardCaret);
}
function cardFacts(facts) {
  return facts.map(([k, v]) => `<span class="card-fact"><b>${esc(k)}</b> ${esc(v)}</span>`).join("");
}
function cardHtml() {
  const h = S.hang;
  if (!h.card_open) return h.card_near ? `<h4>🗂️ My card</h4><p class="me-note">🔒 Finish the 🗂️ Pet card mission, then code a card about you. Friends see it when they high-five you.</p>` : "";      // only once it's a few missions away
  return `<h4>🗂️ My card</h4><div class="card-box"><p class="me-note">Code a card called <code>me</code>. Friends see it when they high-five you.</p>
    <textarea id="cardCode" rows="3" spellcheck="false" autocapitalize="off" aria-label="Your card's code">${esc(cardDraft !== null ? cardDraft : h.card_code || "")}</textarea>
    <button class="wide" data-cardsave><span>💾</span>Save my card</button><p id="cardMsg" class="me-note" role="status"></p>
    ${h.card ? `<div class="card-show">${cardFacts(h.card)}</div>` : ""}</div>`;
}
async function saveCard() {
  const code = $("cardCode").value, out = await tap("card", {code});
  if (!out || !out.ok) { $("cardMsg").textContent = out && out.error ? "🐞 " + out.error : "Couldn't save. Try again."; return; }
  S.hang.card = out.card; S.hang.card_code = code; cardDraft = cardCaret = null;
  if (roomPane === "me") buildRoomButtons();
  if (out.badges && out.badges.length) showRewards({badges: out.badges});
  PalStage.SFX.play("pop");
  tipFor("🗂️ Saved! Friends see your card when they high-five you.", 5000);
}
/** 💌 One kind word for each friend you've high-fived, picked from a list. They go in the class yearbook. */
function thanksHtml() {             // 🙏 thank-yous from friends this student helped
  const got = S.hang.thanks || [];
  return got.length ? `<h4>🙏 Thank-yous</h4>` + got.map(t => `<p class="me-note">💛 <b>${esc(t.word)}</b> from ${esc(t.from)} <small>(${esc(t.mission)})</small></p>`).join("") : "";
}
function kindWordsHtml(friends) {
  const words = S.hang.kind_words, given = S.hang.kind_given || {};
  if (!friends.length || !words) return "";
  return `<h4>💌 Kind words for friends</h4><p class="me-note">Pick a kind word for a friend. It goes in the class yearbook at the end of term!</p>` +
    friends.map(name => `<label class="kind-row"><span>${esc(name)}</span><select data-kind="${esc(name)}" aria-label="A kind word for ${esc(name)}">
      <option value="">Pick a kind word…</option>${Object.entries(words).map(([k, w]) => `<option value="${k}"${given[name] === k ? " selected" : ""}>${esc(w)}</option>`).join("")}</select></label>`).join("");
}
$("roomButtons").addEventListener("change", async e => {
  const pick = e.target.closest("[data-kind]");
  if (!pick) return;
  const out = await tap("kind", {to: pick.dataset.kind, word: pick.value});
  if (out && out.ok) { S.hang.kind_given = out.kind_given; tipFor(pick.value ? `💌 ${S.hang.kind_words[pick.value]}: sent to ${pick.dataset.kind}!` : "💌 Taken back.", 2500); }
  else tipFor(out && out.error && out.error !== "bad" ? out.error : "That didn't work. Try again!");
});
function showFriendCard(m) {
  if (!m || !m.card || !m.card.length) return;
  banner(`🗂️ <b>${esc(m.hid ? "Secret pal" : m.name)}</b>'s card<div class="card-show">${cardFacts(m.card)}</div>`, 6500, false, true);
}
function buildMePane(box) {
  cardKeep();
  const {gifts, catalog, wear, friends} = S.hang, pics = finishedDrawings(), seen = wearSeen() || gifts;
  try { localStorage.setItem(wearSeenKey(), JSON.stringify(gifts)); } catch (_) {}
  const slots = Object.keys(SLOT_NAMES).map(slot => {
    const all = Object.keys(catalog).filter(key => catalog[key].slot === slot && (!catalog[key].admin || gifts.includes(key)));     // 👑 the teacher's own isn't shown locked
    const mine = all.filter(key => gifts.includes(key)), locked = all.filter(key => !gifts.includes(key));
    return `<h4>${SLOT_NAMES[slot]}: ${mine.length} of ${all.length}</h4>` + mine.map(key =>
      `<button data-wear="${key}" data-slot="${slot}" aria-pressed="${wear[slot] === key}"${seen.includes(key) ? "" : ` class="fresh-wear"`}><canvas data-pic="${key}"></canvas>${esc(catalog[key].name)}</button>`).join("") +
      locked.map(key => `<button class="locked" data-locked="${key}"><canvas data-pic="${key}"></canvas>${esc(catalog[key].name)}<small>🔒 ${esc(howToGet(key))}</small></button>`).join("");
  }).join("");
  const next = Object.keys(catalog).filter(key => catalog[key].goal && !gifts.includes(key))
    .sort((a, b) => goalLeft(b)[0] / goalLeft(b)[1] - goalLeft(a)[0] / goalLeft(a)[1]).slice(0, 3);
  const goals = next.length ? `<h4>🔓 Next to unlock</h4>` + next.map(key => {
    const [have, n, what] = goalLeft(key);
    return `<button class="wide goal" data-locked="${key}"><canvas data-pic="${key}"></canvas><span><b>${esc(catalog[key].name)}</b>
      <small>${GOAL_WORDS[what][0]} ${esc(GOAL_WORDS[what][1](n))}: ${have} / ${n}</small><i class="goal-bar"><i style="width:${have / n * 100}%"></i></i></span></button>`;
  }).join("") : "";
  const who = pics.length > 1 ? `<h4>🎨 Pick who you are</h4>` + pics.map(d =>
    `<button data-pal="${esc(d.key)}" aria-pressed="${S.pal === d.key}"><canvas data-palpic="${esc(d.key)}"></canvas>${esc(d.title || "My drawing")}</button>`).join("") : "";
  const book = S.hang.fish_book, fish = S.hang.fish;
  const hide = `<button class="wide" data-hidename aria-pressed="${!!S.hang.hide_name}"><span>🙈</span>${S.hang.hide_name ? "Your name tag is invisible to others. Click to show it." : "Make my name tag disappear"}</button>`;
  const nick = `<div class="isle-name"><b>🏷️ My name in Pixel Pals</b><input id="nickName" maxlength="20" placeholder="${esc(S.you.name)}" value="${esc(S.hang.nick || "")}" autocomplete="off" aria-label="Your name in Pixel Pals">` +
    `<button class="main" data-nicksave>Save</button><small id="nickMsg" role="status">${S.hang.nick ? `Your login is still ${esc(S.you.name)}.` : "Friends see this name. Leave it empty to use your login name."}</small></div>`;
  box.innerHTML = nick + hide + Quest.titlesHtml() + cardHtml() + who + ownWearHtml(pics) + goals + (gifts.length ? "" : `<p class="me-note">Finish a mission or all 3 of today's 🎯 jobs to get a gift box! Click a 🔒 thing to see how to get it.</p>`) + slots +
    `<h4>🙌 Friends you've high-fived: ${friends.length}</h4><p class="me-note">${friends.length ? friends.map(esc).join(", ") : "Click a friend's pal to high-five them."}</p>` +
    postcardMeHtml(friends) + kindWordsHtml(friends) + thanksHtml() +
    `<h4>🎣 Fish book: ${Object.keys(fish).length} of ${Object.keys(book).length}</h4><p class="me-note fish-book">${Object.keys(book).map(k =>
      fish[k] ? `<span title="${esc(book[k][1])}">${book[k][0]}<small>×${fish[k]}</small></span>` : "❔").join(" ")}</p>` +
    (Object.keys(fish).length ? "" : `<p class="me-note">Click the pier at the Beach (the blue ring) to go fishing.</p>`);
  box.querySelectorAll("[data-pic]").forEach(cv => wearInto(cv, cv.dataset.pic, 3));
  box.querySelectorAll("[data-palpic]").forEach(cv => drawingInto(cv, pics.find(p => p.key === cv.dataset.palpic)));
  box.querySelectorAll("[data-sewpic]").forEach(cv => drawingInto(cv, pics.find(p => p.key === cv.dataset.sewpic)));
  box.querySelectorAll("[data-ownpic]").forEach(cv => {
    const own = (S.hang.mywear || []).find(w => w.key === cv.dataset.ownpic), img = own && PalStage.wearPicture("", own.art);
    if (!img) return;
    const zoom = Math.max(1, Math.floor(30 / Math.max(img.width, img.height)));
    cv.width = img.width * zoom; cv.height = img.height * zoom;
    const g = cv.getContext("2d");
    g.imageSmoothingEnabled = false;
    g.drawImage(img, 0, 0, cv.width, cv.height);
  });
  cardBack();
}
// ✏️ Wear your own drawing: pick a drawing, then hat or face. It's a copy, so it stays the same.
let sewPick = null, sewBin = false;
function ownWearHtml(pics) {
  const own = S.hang.mywear || [], price = S.hang.my_wear_price, wear = S.hang.wear, full = own.length >= S.hang.my_wear_max;
  let html = `<h4>✏️ Wear your own drawing <small>🪙 ${price} each</small></h4>`;
  html += own.map(w => sewBin
    ? `<button data-unsew="${esc(w.key)}"><canvas data-ownpic="${esc(w.key)}"></canvas>${esc(w.name)}<small>🗑 Click to throw away</small></button>`
    : `<button data-wear="${esc(w.key)}" data-slot="${w.slot}" aria-pressed="${wear[w.slot] === w.key}"><canvas data-ownpic="${esc(w.key)}"></canvas>${esc(w.name)}<small>${w.slot === "hat" ? "🎩 Hat" : "👓 Face"}</small></button>`).join("");
  if (own.length) html += `<button data-sewbin="1" aria-pressed="${sewBin}"><span>🗑</span>${sewBin ? "Done" : "Throw one away"}</button>`;
  html += `<button class="wide" data-pane="make"><span>✏️</span>Draw one right here<small>in ✏️ Make</small></button>`;
  if (!pics.length) return html + `<p class="me-note">Or draw a hat or some glasses in ✏️ Draw. Then come back and wear it!</p>`;
  if (full) return html + `<p class="me-note">You have ${own.length}, the most you can have. Throw one away to make a new one.</p>`;
  if (!sewPick) return html + `<button class="wide" data-sew="start"><span>🧵</span>Make a new one</button>`;
  if (sewPick === "pick") return html + `<p class="me-note">👉 Which drawing do you want to wear?</p>` +
    pics.map(d => `<button data-sewkey="${esc(d.key)}"><canvas data-sewpic="${esc(d.key)}"></canvas>${esc(d.title || "My drawing")}</button>`).join("") +
    `<button data-sew="cancel"><span>✖</span>Not now</button>`;
  const short = price - S.hang.coins;
  return html + `<p class="me-note">👉 Where does it go? ${short > 0 ? `You need ${short} more 🪙 coins. A coding mission pays the most!` : `It costs 🪙 ${price}.`}</p>
    <button data-sewslot="hat" ${short > 0 ? "disabled" : ""}><span>🎩</span>On my head</button>
    <button data-sewslot="face" ${short > 0 ? "disabled" : ""}><span>👓</span>On my face</button>
    <button data-sew="cancel"><span>✖</span>Not now</button>`;
}
async function sew(slot) {
  const key = sewPick;
  sewPick = null;
  const out = await tap("sew", {key, slot});
  if (!out || !out.ok) { tipFor((out && out.error) || "Couldn't reach the Hang out. Please try again."); buildRoomButtons(); return; }
  Object.assign(S.hang, {coins: out.coins, mywear: out.mywear, wear: out.wear, designs: out.designs});
  S.hang.shop_nudge = false;     // a bought drawing counts as buying something too
  coinsSeen = out.coins;
  PalStage.SFX.play("gift");
  tipFor(`✏️ You're wearing ${out.item.name}! Everyone can see it.`, 5000);
  paintCoins();
  buildRoomButtons();
}
async function unsew(key) {
  const out = await tap("unsew", {item: key});
  if (!out || !out.ok) return;
  Object.assign(S.hang, {mywear: out.mywear, wear: out.wear});
  if (!out.mywear.length) sewBin = false;
  buildRoomButtons();
}
// A picture of a gift. Sparkles have none, so they get their own little star.
function wearInto(cv, key, zoom) {
  const img = PalStage.wearPicture(key);
  if (!img) { cv.width = cv.height = 9 * zoom; const g = cv.getContext("2d"); g.font = `${7 * zoom}px sans-serif`; g.textBaseline = "top"; g.fillText("✨", 0, 0); return; }
  cv.width = img.width * zoom; cv.height = img.height * zoom;
  const g = cv.getContext("2d");
  g.imageSmoothingEnabled = false;
  g.drawImage(img, 0, 0, cv.width, cv.height);
}

function paintMoveButton() {
  const b = $("myMove"), move = S.hang.move;
  const open = S.chapters.flatMap(c => c.levels).find(l => l.key === "m1").open;
  b.classList.toggle("none-yet", !move);
  b.hidden = !move;      // with no move yet it only repeats what 💻 Next mission says, so it waits out of the way
  if (!move) {
    b.disabled = !open;
    b.innerHTML = open ? "<b>🌟 Make your My Move</b><small>Code a routine and it becomes this button</small>"
      : "<b>🔒 My Move</b><small>Finish the missions to make your own</small>";
    return;
  }
  const left = moveReadyAt - performance.now();
  b.disabled = left > 0;
  b.innerHTML = `<b>✨ ${esc(move.title)}</b><small>${left > 0 ? "Getting ready..." : "Press it and everyone sees!"}${move.loop ? " · sparkle trail" : ""}${move.big ? " · big finish" : ""}</small>`;
}
// The next thing to code, with its prize, so the Hang out leads back to the Code tab.
function nextCoding() {
  if (S.check) return {key: S.check, check: true, name: "Pip's check"};       // 🔮 opens the next mission
  const order = S.chapters.flatMap(c => c.levels);
  const next = order.find(l => l.open && !l.stars[0]);
  if (next) return {key: next.key, turn: false, name: next.name};
  const turn = order.find(l => l.stars[0] && !l.remixed);
  if (turn) return {key: turn.key, turn: true, name: turn.name};
  const fix = order.find(l => l.stars[0] && l.fixed === false);
  if (fix) return {key: fix.key, fix: true, name: fix.name};
  return S.free_open ? {key: "free", free: true, name: "Free stage"} : null;     // all done: there's always a show to make
}
/** 🪄 What a mission does towards its chapter's treasure, in a few words. */
function questPrize(key) {
  const c = Quest.target(key), shut = S.hang.shut || {}, soon = Object.keys(shut).length ? Math.min(...Object.values(shut)) : 0;
  if (soon && (!c || !c.left || soon <= c.left)) {         // 🔓 more of the Hang out is the nearer prize
    const panes = Object.keys(shut).filter(p => shut[p] === soon).map(p => TAB_NAMES[p]).join(" and ");
    return soon === 1 ? `🔓 Opens ${panes}!` : `🔓 ${soon} missions to open ${panes}`;
  }
  if (!c || !c.left || !c.levels.some(l => l.key === key)) return "";
  const s = Quest.spell(c.key);
  return c.left === 1 ? `${s.icon} Wins ${s.name} magic!` : `${s.icon} ${c.left} missions to ${s.name} magic`;
}
function paintNextMission() {
  const b = $("nextMission"), next = nextCoding();
  b.hidden = !next;
  if (!next) return;
  const giftLeft = Object.entries(S.hang.catalog).some(([k, g]) => !g.class && !g.price && !g.goal && !g.tickets && !S.hang.gifts.includes(k));
  b.innerHTML = next.check
    ? `<b>🔮 Pip's check</b><small>3 quick questions open your next mission</small>`
    : next.free
    ? `<b>🎬 Free stage</b><small>Make any show you like, with stage toys</small>`
    : next.fix
    ? `<b>🐞 Fix it: ${esc(next.name)}</b><small>Find the bug in Pip's code · +15 🪙</small>`
    : next.turn
    ? `<b>🎨 Your turn: ${esc(next.name)}</b><small>Change the code your own way · +15 🪙</small>`
    : `<b>${questPrize(next.key).includes("Wins") ? `💻 ${esc(next.name)}: ${questPrize(next.key)}` : `💻 Next mission: ${esc(next.name)}`}</b><small>${questPrize(next.key) || `Win up to 50 🪙${giftLeft ? " and a 🎁 gift box" : ""}`}</small>`;
}
// ---- 📜 Pip waits in a corner of the Hang out with the next thing to code, and its prize ----------
function paintPipQuest() {
  const b = $("pipQuest");
  b.hidden = !nextCoding() && !S.quiz_left;
  $("pipQuiz").hidden = !S.quiz_left;
  if (!b.hidden && !b.dataset.drawn) { drawingInto($("pipQuestPic"), S.pip); b.dataset.drawn = "1"; }
  $("questCard").hidden = true;
}
async function openPipQuest() {
  const next = nextCoding(), card = $("questCard");
  if (!next) { if (S.quiz_left) openQuiz(); return; }
  PalStage.SFX.play("pop");
  const level = next.free || next.check ? null : await get(`/pixel/level?id=${encodeURIComponent(me)}&level=${encodeURIComponent(next.key)}`).catch(() => null);
  const prize = [], more = S.play_more || 20;
  if (next.free) prize.push("🎬 Any show you like");
  else if (next.check) prize.push("🔓 your next mission", "🪙 for each one right first time");
  else if (next.turn || next.fix) prize.push(`🪙 +15`);
  else {
    const giftLeft = Object.entries(S.hang.catalog).some(([k, g]) => !g.class && !g.price && !g.goal && !g.tickets && !S.hang.gifts.includes(k));
    const own = (level && level.ease || []).filter(Boolean), mem = own.reduce((a, n) => a + n, 0);
    prize.push(`🪙 up to ${(S.pay ? S.pay[0] + 3 * S.pay[1] : 50) + mem}`);
    const magic = questPrize(next.key);
    if (magic) prize.unshift(magic);
    if (S.park && S.park.next) prize.push(`🧱 a brick for the ${S.park.name}`);
    if (giftLeft) prize.push("🎁 a gift box");
    prize.push(`🎮 games pay +${more} more today`);
    if (own.length) prize.push(`🧠 ${own.length} line${own.length === 1 ? "" : "s"} to type yourself`);
  }
  const what = next.check ? "🔮 Pip's check" : next.free ? "Make a show on the Free stage!" : next.fix ? `🐞 Fix the bug in ${esc(next.name)}` : next.turn ? `🎨 Your turn: ${esc(next.name)}` : `💻 ${esc(next.name)}`;
  const job = next.check ? "3 quick questions about code you made. You can try again if you miss!" : next.free ? "Use everything you know, with stage toys." : next.fix ? "Pip's code has a bug. Can you find it?" : next.turn ? (level ? fmt(level.remix.ask) : "") : (level ? fmt(level.job) : "");
  card.innerHTML = `<h3>📜 Pip has a mission for you!</h3><p class="quest-name">${what}</p><p class="quest-job">${job}</p>
    <div class="quest-prize">${prize.map(t => `<span>${esc(t)}</span>`).join("")}</div>
    <div class="gift-row${S.quiz_left ? " three" : ""}"><button class="main" type="button" data-quest="go">💻 Let's go!</button>` +
    (S.quiz_left ? `<button class="quiz" type="button" data-quest="quiz">🔮 Quiz me!<small>${S.quiz_left} quick question${S.quiz_left === 1 ? "" : "s"}</small></button>` : "") +
    `<button type="button" data-quest="later">Later</button></div>`;
  card.hidden = false;
}
// After a few minutes of play Pip asks out loud, once a visit: most of the class stopped coding for
// good the day the Hang out opened. Only for a new mission, and never over a game or typing.
const PIP_ASKS_MS = 4 * 60 * 1000;
let hangSince = 0, pipAsked = false;
setInterval(() => {
  if (pipAsked || !stopRoom) return;
  const note = $("teacherNote");        // 📣 the teacher is telling them something ("5 minutes left!"): Pip waits all over again
  if (note && !note.hidden) hangSince = performance.now();
  if (performance.now() - hangSince < PIP_ASKS_MS) return;
  const next = nextCoding();
  if (!next || next.turn || next.fix || next.free || Joy.busy() || document.activeElement.matches("input, textarea")) return;
  if (!$("questCard").hidden || !$("artStudio").hidden || $("hangView").matches(".playing, .racing, .chesting, .decorating")) return;
  pipAsked = true;
  openPipQuest();
}, 2000);

// ---- 🔮 Pip's Quiz: read some code and say what it does, or tap the line with the bug ----------
let quiz = null;
async function openQuiz() {
  $("questCard").hidden = true;
  const out = await post("/pixel/quiz", {id: me}).catch(() => null);
  if (!out || !out.quiz) { if (out && out.error) tipFor(out.error, 5000); return; }
  quiz = {data: out.quiz, at: out.quiz.got.findIndex(g => g === null), coins: 0, said: null};
  if (quiz.at < 0) quiz.at = out.quiz.got.length;
  document.querySelector(".quiz-sheet")?.remove();
  const sheet = document.createElement("div");
  sheet.className = "quiz-sheet";
  sheet.innerHTML = `<div class="quiz-card" role="dialog" aria-label="Pip's Quiz"></div>`;
  document.body.appendChild(sheet);
  sheet.addEventListener("click", quizClick);
  PalStage.SFX.play("pop");
  paintQuiz();
}
function closeQuiz() {
  document.querySelector(".quiz-sheet")?.remove();
  quiz = null;
  paintPipQuest();
}
function quizLines(q, said) {
  return q.code.split("\n").map((line, i) => {
    const mark = said && q.kind === "bug" ? (said.answer.includes(i) ? " bug-yes" : said.pick === i ? " bug-no" : "") : "";
    const body = `<b>${i + 1}</b><span>${paintCode(line).slice(0, -1) || " "}</span>`;
    return q.kind === "bug" ? `<button type="button" class="${mark}" data-qline="${i}"${said ? " disabled" : ""}>${body}</button>` : `<div>${body}</div>`;
  }).join("");
}
function paintQuiz() {
  const card = document.querySelector(".quiz-card");
  if (!card || !quiz) return;
  const qs = quiz.data.questions, got = quiz.data.got, n = qs.length;
  const dots = `<div class="quiz-dots">${got.map((g, i) => `<i class="${g === true ? "yes" : g === false ? "no" : i === quiz.at ? "now" : ""}">${g === true ? "✓" : g === false ? "✗" : ""}</i>`).join("")}</div>`;
  if (quiz.at >= n) {
    const right = got.filter(Boolean).length, perfect = right === n;
    card.innerHTML = `<button class="quiz-x" type="button" data-qdo="close" aria-label="Close">✖</button><h3>🔮 Pip's Quiz</h3>${dots}
      <p class="quiz-end">${perfect ? "🌟 PERFECT! 🌟" : right ? `${right} of ${n} right!` : "Good try!"}</p>
      <p class="quiz-ask" style="text-align:center">${perfect ? "You read code like a real coder!" : "Every quiz makes your coding brain stronger. A new one comes tomorrow!"}${quiz.coins ? ` +${quiz.coins} 🪙` : ""}</p>
      <button class="quiz-go" type="button" data-qdo="close">Back to the Hang out</button>`;
    return;
  }
  const q = qs[quiz.at], said = quiz.said;
  const head = q.kind === "bug" ? `🐞 ${esc(q.ask)}` : `🔮 ${esc(q.ask)}`;
  const picks = q.kind === "guess" ? `<div class="quiz-picks">${q.choices.map((c, i) =>
      `<button type="button" data-qpick="${i}" class="${said ? (i === said.answer ? "yes" : i === said.pick ? "no" : "") : ""}"${said ? " disabled" : ""}>${esc(c)}</button>`).join("")}</div>` : "";
  const result = !said ? "" : `<p class="quiz-said ${said.right ? "yes" : "no"}">${said.right ? `✅ Right! +${said.coins} 🪙` : "Not quite!"}<small>${fmt(said.why)}</small></p>
    <button class="quiz-go" type="button" data-qdo="next">${quiz.at + 1 < n ? "Next question →" : "See how I did →"}</button>`;
  card.innerHTML = `<button class="quiz-x" type="button" data-qdo="close" aria-label="Close">✖</button><h3>🔮 Pip's Quiz · ${quiz.at + 1} of ${n}</h3>${dots}
    <p class="quiz-ask">${head}</p>${q.kind === "bug" ? `<p class="quiz-job">The job was: ${fmt(q.job)} ${said ? "" : "<b>Tap the line with the bug.</b>"}</p>` : `<p class="quiz-job">${q.old ? "🔁 <b>Remember this?</b> " : ""}From ${esc(q.name)}. Read the code, then pick.</p>`}
    <div class="quiz-code">${quizLines(q, said)}</div>${picks}${result}`;
}
async function quizAnswer(choice) {
  if (!quiz || quiz.said || quiz.busy) return;
  quiz.busy = true;
  const out = await post("/pixel/quiz", {id: me, n: quiz.at, choice}).catch(() => null);
  quiz.busy = false;
  if (!out || out.error) { if (out && out.quiz) { quiz.data = out.quiz; quiz.at++; paintQuiz(); } return; }
  quiz.data = out.quiz;
  quiz.coins += out.coins || 0;
  quiz.said = {right: out.right, answer: out.answer, pick: choice, why: out.why, coins: out.coins};
  S.quiz_left = out.quiz.got.filter(g => g === null).length;
  if (out.right) { PalStage.SFX.climb(out.quiz.got.filter(Boolean).length * 3); PalStage.SFX.play("ding"); }
  else PalStage.SFX.play("boing");
  if (typeof out.total === "number") { S.hang.coins = out.total; showStars(); }
  if (out.lv) S.lv = out.lv;
  paintQuiz();
  if (out.perfect) setTimeout(() => { PalStage.SFX.play("jackpot"); Joy.party(120); }, 300);
}
function quizClick(e) {
  const t = e.target.closest("[data-qpick], [data-qline], [data-qdo]");
  if (!t) { if (e.target.classList.contains("quiz-sheet") && (!quiz || !quiz.said)) closeQuiz(); return; }
  if (t.dataset.qpick) quizAnswer(+t.dataset.qpick);
  else if (t.dataset.qline) quizAnswer(+t.dataset.qline);
  else if (t.dataset.qdo === "next") { quiz.said = null; quiz.at++; if (quiz.at >= quiz.data.questions.length && quiz.data.got.every(Boolean)) Joy.party(140); paintQuiz(); }
  else closeQuiz();
}
async function goCode() {
  const next = nextCoding();
  if (!next) return;
  await showView("stage");
  await openMission(next.key);
  if (next.turn) startRemix();
  else if (next.fix) startFix();
}
async function pressMyMove() {
  if (!S.hang.move) { await showView("stage"); openMission("m1"); return; }
  if (performance.now() < moveReadyAt) return;
  PalStage.SFX.wake();
  const out = await tap("mymove");
  if (!out || !out.ok) {
    // The server says "wait" if a show is playing. Say so, rather than doing nothing.
    if (out && out.error === "wait") tipFor("One thing at a time! Wait for the show to finish.", 4000);
    else if (out && out.error && out.error.length > 8) tipFor(out.error, 5000);
    return;
  }
  const wait = Math.max(6000, out.ms);
  moveReadyAt = performance.now() + wait;
  paintMoveButton();
  setTimeout(paintMoveButton, wait + 50);
}
async function pressPerform() {
  PalStage.SFX.wake();
  const out = await tap("perform");
  if (!out || !out.ok) {
    tipFor((out && out.error) || "Couldn't start your show. Try again.", 6000);
    return;
  }
  // A show and a My Move use the same pal for everyone: hold My Move until it ends.
  const wait = Math.max(6000, out.ms || 0);
  moveReadyAt = performance.now() + wait;
  paintMoveButton();
  setTimeout(paintMoveButton, wait + 50);
  if (out.badges && out.badges.length) showRewards({badges: out.badges});
}

// ---- What just happened -------------------------------------------------------------------
// While a student codes at a shut 🧰 chest, nothing covers the world: small news is skipped,
// and big news waits until they open it or leave. The teacher's class photo still shows.
let bannerHeld = null;
const chestBusy = () => (roomPane === "chest" && chestNow() && !chestNow().open) || (roomPane === "tinker" && !tinkerDone) || codePaneBusy();
// One banner at a time: one that comes while another shows waits its turn (a few at most), so
// "⭐ YOU SAVED UP!" isn't lost under a level-up that came in the same moment.
let bannerQueue = [];
function bannerNext() {
  const el = $("hangBanner");
  el.hidden = true;
  const next = bannerQueue.shift();
  if (next) setTimeout(() => banner(...next), 250);
}
function banner(html, ms, big = false, now = false) {
  // 🎂 A teacher-started birthday keeps the big banner on every screen for its 20 seconds.
  if (!now && performance.now() < birthdayBannerUntil && !/Happy birthday|birthday party/i.test(html)) return;
  if (!now && chestBusy()) { if (big) bannerHeld = [html, ms, big]; return; }
  const el = $("hangBanner");
  if (!now && !el.hidden && el.innerHTML !== html) {
    if (bannerQueue.length < 3 && !bannerQueue.some(q => q[0] === html)) bannerQueue.push([html, ms, big]);
    return;
  }
  if (now) bannerQueue = [];
  el.innerHTML = html;
  el.className = big ? "big" : "";
  el.hidden = false;
  el.style.top = "";       // 🗺️ never on top of the place bar: just under it if they would meet
  const mm = $("miniMap"), under = mm && !mm.hidden ? mm.offsetTop + mm.offsetHeight + 6 : 0;
  if (el.offsetTop < under) el.style.top = under + "px";
  el.dataset.held = now ? "1" : "";
  if (!now) ms = Math.min(ms, big ? 4000 : 3000);     // short: kids got tired of waiting for them to go
  bannerShownAt = performance.now();
  clearTimeout(bannerTimer);
  bannerTimer = setTimeout(bannerNext, ms);
}
// 👆 A tap on the room puts a banner away (not the teacher's class photo or a birthday).
let bannerShownAt = 0;
$("roomHost").addEventListener("pointerdown", () => {
  const el = $("hangBanner");
  if (!el.hidden && !el.dataset.held && performance.now() - bannerShownAt > 500) { clearTimeout(bannerTimer); bannerNext(); }
}, true);
function showClap(seat, by, ms) {
  clapFor = seat;
  $("clapGo").textContent = `👏 Clap for ${by}!`;
  $("clapGo").hidden = false;
  clearTimeout(clapTimer);
  clapTimer = setTimeout(() => { clapFor = null; $("clapGo").hidden = true; }, ms);
}
function paintMeter(m) {
  $("meterBar").style.width = Math.min(100, m.points / m.goal * 100) + "%";
  $("meterWords").textContent = `${m.points} of ${m.goal}`;
  $("meterNext").textContent = m.next ? `Next: ${m.next}` : "Next: a party!";
}
function roomEvent(e, you) {
  Quest.event(e, you);         // 🪄 🎡
  if (["five", "shake", "shakedone", "rang", "cave"].includes(e.kind)) shakeEvent(e, you);     // 🤝 🔔 🪨
  if (e.kind === "mural") {                  // a batch of new squares from everyone
    if (e.mural) mergeMural(e.mural);
    else if (Array.isArray(e.cells) && roomInfo && roomInfo.mural) for (const cell of e.cells) applyMuralCell(cell[0], cell[1], cell[2] || "");
    if (roomPane === "mural") muralRefresh();
    return;
  }
  if ((e.kind === "place" || e.kind === "unplace") && roomPane === "art") buildRoomButtons();
  if (e.kind === "museum") paintMuseumChanged();
  if (e.kind === "tabs") {      // 🔓 the teacher opened every button, or went back to step by step
    if (e.open) { S.hang.shut = {}; buildRoomButtons(); }
    else get("/pixel/state?id=" + encodeURIComponent(me)).then(data => { if (data && data.hang) { S.hang.shut = data.hang.shut; buildRoomButtons(); } }).catch(() => {});
  }
  if (e.kind === "lesson") Joy.askRush();     // 📚 the teacher switched Lesson time on or off
  if (e.kind === "rush") Joy.askRush();       // ⚡ the teacher's Double coins (asked fresh, so an old event can't start it again)
  if (e.kind === "market") mkMarketChanged();
  if (e.kind === "swarm") Wild.swarmEvent(e, you);
  if (e.kind === "game" && e.message) {
    // "The seeker is counting!" is said to everyone, but the seeker is the one who
    // has to count, so their tip comes from the game itself ("You're counting...").
    const g = (roomStage && roomStage.state.game) || currentGame();     // the event's state, not the last poll's
    const mine = e.moment === "game" && e.focus === you;        // the one who started it is in already
    tipFor(g && g.kind === "hide" && g.phase === "hiding" ? gameTip(g) : mine ? "🎮 You started it! Ask a friend to tap the yellow bar to join you." : e.message);
    if (g && g.kind === "fashion" && e.moment) banner(esc(e.message), 3500);
  } else if (e.kind === "levelup" && e.seat !== you && e.by && roomStage && roomStage.state.room.some(m => m.seat === e.seat)) {      // ⭐ a friend here levelled up: clap for them!
    if ($("clapGo").hidden) showClap(e.seat, e.by, 8000);         // a friend's ✨ My Move being clapped keeps the button
  } else if (e.kind === "postcard") { postcardEvent(e);         // 💌 pixel_postcards.js
  } else if (e.kind === "arcade") {          // 🕹️ a classmate posted a game: the Arcade tab is where to play it
    if (e.play || (S.arcade && S.arcade.play)) banner(`🕹️ <b>${esc(e.by)}</b> ${e.new ? "made a game" : "updated a game"}: ${esc(e.title)}<small>Play it in the 🕹️ Arcade tab</small>`, 4000, true);
    if (e.play && S.arcade && !S.arcade.play) { S.arcade.play = true; $("tabArcade").hidden = false; }
  } else if (e.kind === "mymove") {
    banner(e.perform ? `🎤 <b>${esc(e.by)}</b>'s show` : e.codebar ? `⌨️ <b>${esc(e.by)}</b> typed  <code>${esc(e.title)}</code>` : `✨ <b>${esc(e.by)}</b>: ${esc(e.title)}`, e.ms + 700);
    if (e.seat !== you) showClap(e.seat, e.by, e.ms + 700);
  } else if (e.kind === "party") {
    banner(`🎉 CLASS PARTY! 🎉${e.reward ? `<small>New for everyone: ${esc(e.reward.name)}</small>` : ""}`, 6000, true);
    Joy.party(220);
    if (e.reward && e.reward.kind === "gift" && !S.hang.gifts.includes(e.reward.key)) S.hang.gifts.push(e.reward.key);
    if (e.reward && e.reward.kind === "egg") tap("pet", {do: "list"}).then(out => { if (out && out.ok) { petTake(out); if (roomPane === "pets") buildRoomButtons(); } });
    if (roomPane === "me") buildRoomButtons();
  } else if (e.kind === "photo") {             // a class photo, or a wedding/fashion keepsake for the projector
    if (!e.style) {
      banner(`📸 Class photo! Strike a pose!<small>Pick one at the top of the picture</small>`, 5000, true, true);
      PalStage.SFX.play("ding");
    } else if (e.style === "ready" || e.style === "snap") photoEvent(e);     // 📸 pixel_photo.js
  } else if (e.kind === "danceparty") {        // 3 pals danced at once
    roomStage.roomApply({kind: "fx", name: "confetti", x: e.x}, false);
    banner(`🪩 Dance party! 🪩<small>${e.seats.length} pals dancing together · +1 for the class party</small>`, 4000, true);
    PalStage.SFX.play("yay");
  } else if (e.kind === "shower") {
    // A birthday keeps the big banner, so a shower that follows it still gets its own small line.
    banner("🌠 Star shower! Run and catch them!", 3500, false, performance.now() < birthdayBannerUntil);
  } else if (e.kind === "tree") {
    roomStage.state.tree = e.tree;
    if (roomPane === "tree") buildRoomButtons();
  } else if (e.kind === "snowman") {
    roomStage.state.snowman = {balls: e.balls, need: e.need, built: e.built};
    if (roomPane === "games" && !currentGame()) buildRoomButtons();
    if (e.done) {
      roomStage.state.snowmanDone = performance.now();
      roomStage.roomApply({kind: "fx", name: "confetti", x: e.x}, false);
      banner(`⛄ The class built a snowman! ⛄<small>That's ${e.built} today · +2 for the class party</small>`, 5000, true);
      PalStage.SFX.play("yay");
    }
  } else if (e.kind === "five" && (e.fresh || []).includes(you)) {
    const other = roomStage.state.room.find(m => m.seat === (e.seat === you ? e.other : e.seat));
    if (other && !S.hang.friends.includes(other.name)) S.hang.friends.push(other.name);
    if (other) tipFor(`🙌 New friend: ${other.name}! That's ${S.hang.friends.length}.`);
    if (roomPane === "me") buildRoomButtons();
  } else if (e.kind === "openhouse") {
    if (e.phase === "invite" && e.host !== you && roomInfo.loc !== e.home) {
      PalStage.SFX.play("ding");       // the yellow bar above the world is the invite itself
    } else if (e.phase === "arrive") {
      // The confetti arrives as an ordinary fx event, so every screen plays it.
    } else if (e.phase === "end") {
      if (roomInfo.loc === e.loc) tipFor("🚪 The open house is over. Thanks for coming!", 4500);
      paintOpenHouseBar(roomInfo);
    } else if (e.phase === "invite_end") {
      paintHouseStatus();
    }
  } else if (e.kind === "give" || e.kind === "eat") {
    makeEvent(e, you);
  } else if (e.kind === "wedding") {
    weddingEvent(e, you);
  } else if (e.kind === "birthday") {
    birthdayEvent(e);
  }
}
// 🎂 The teacher starts this, so every screen gets the big banner and the tune.
function birthdayEvent(e) {
  if (e.phase === "start" && e.id && e.id === birthdayPartySeen) return;   // the state banner already said it
  if (e.id) birthdayPartySeen = e.id;
  const name = e.name || "a friend";
  if (e.phase === "start") {
    birthdayBannerUntil = performance.now() + 22000;
    banner(`🎂 Happy birthday, ${esc(name)}!<small>The whole class is coming to the Park</small>`, 7000, true, true);
    PalStage.SFX.play("tada");
  } else if (e.phase === "song") {
    birthdayBannerUntil = Math.max(birthdayBannerUntil, performance.now() + 6500);
    banner(`🎂 Happy birthday, ${esc(name)}!<small>🎵 The class is singing</small>`, 6500, true, true);
    PalStage.SFX.play("birthday");
  } else if (e.phase === "done") {
    birthdayBannerUntil = performance.now() + 6500;
    banner(`🎂 Happy birthday, ${esc(name)}!<small>What a party! 🎉</small>`, 6500, true, true);
    PalStage.SFX.play("yay");
  } else if (e.phase === "cancelled") {
    birthdayBannerUntil = 0;
    banner("🎂 The birthday party stopped.", 3500);
  }
}
function roomState(data) {
  const wasMural = roomInfo && roomInfo.mural;
  const wasBirthday = roomInfo && roomInfo.birthday;
  roomInfo = data;
  if (!data.mural && wasMural) data.mural = wasMural;     // snapshots carry the picture; small updates keep it
  paintGameState(data);
  paintPhotoBar(data.photo);
  paintHouseStatus();
  paintOpenHouseBar(data);
  let freshStuff = false;       // prizes and new rooms arrive here, not only from a buy
  if (data.stuff) {
    const oldStuff = JSON.stringify(S.hang.stuff || []);
    if (oldStuff !== JSON.stringify(data.stuff)) {
      S.hang.stuff = data.stuff;
      freshStuff = true;
    }
  }
  const open = data.open;
  $("roomClosed").hidden = open;
  if (!open) { $("houseStatus").hidden = true; $("openHouseBar").hidden = true; $("hangView").classList.remove("house-invited"); closeNews(); }
  $("roomButtons").style.visibility = open ? "" : "hidden";
  $("myMove").style.visibility = open ? "" : "hidden";
  $("roomType").hidden = !open || !data.words;
  paintMeter(data.meter);
  paintCoins(data);
  paintJobs(data.jobs);
  paintPower(open ? data.power : null);
  paintBolt(data.bolt);
  S.hang.bell = data.bell;
  if (roomStage) roomStage.state.cave = data.cave || null;
  Wild.swarm(data.swarm);
  Quest.park(data.park);
  if (roomStage) {
    roomStage.state.tinkers = data.tinkers || [];
    roomStage.state.snowman = data.snowman || null;
    roomStage.state.wedding = data.wedding || null;
    roomStage.state.birthday = data.birthday || null;
    if (data.tree) roomStage.state.tree = data.tree;
    if ("ornament" in data) myOrnament = data.ornament;
  }
  const wedding = JSON.stringify(data.wedding || null);
  if (wedding !== weddingSeen) {
    weddingSeen = wedding;
    if (roomPane === "do" || roomPane === "party") buildRoomButtons();
  }
  const birthday = data.birthday || null;
  if (birthday && (!wasBirthday || wasBirthday.id !== birthday.id || birthdayPartySeen !== birthday.id)) {
    birthdayPartySeen = birthday.id;
    birthdayBannerUntil = Math.max(birthdayBannerUntil, performance.now() + 6000);
    banner(`🎂 Happy birthday, ${esc(birthday.name || "a friend")}!<small>Look at the Park — there is cake!</small>`, 7000, true, true);
  }
  if (!open) {
    clearWeddingCard(); birthdayPartySeen = 0; birthdayBannerUntil = 0;
    clearTimeout(bannerTimer);
    $("hangBanner").hidden = true; $("hangBanner").innerHTML = ""; bannerQueue = [];
  }
  restoreWeddingAsk(data);
  // Only who is here (not where they are walking) decides whether a panel's list of
  // friends changed. The old JSON of every pal was different on every poll while the
  // class walked about, so the home/shop/art panel was rebuilt from scratch each time.
  const home = JSON.stringify(data.home) + JSON.stringify(data.island);      // 🏝️ an island change rebuilds its pane too
  if (!data.island && isleMoving) { isleMoving = null; if (roomStage) roomStage.state.isleMoving = null; }
  if (roomStage && S.hang.isle && roomStage.state.isleInfo !== S.hang.isle) roomStage.state.isleInfo = S.hang.isle;      // 🏝️ S comes new after a mission
  if (!data.island && roomStage && roomStage.state.isleInfo) roomStage.state.isleInfo.moving = false;
  const people = (data.people || []).map(m => `${m.seat}:${m.name}`).join("|");
  const house = JSON.stringify(data.openhouse ? {
    seat: data.openhouse.seat, name: data.openhouse.name, count: data.openhouse.count,
    mine: data.openhouse.mine, until: data.openhouse.until} : null);
  if (home !== homeSeen || people !== peopleSeen || house !== houseSeen || freshStuff) {
    if (!data.home !== (homeSeen === "null" || !homeSeen)) { furnArmed = artArmed = null; fishing = null; moving = false; $("roomTip").textContent = roomTipNow(); }
    // 🚪 Back outside from a home or an island: its building page has nothing to do out here, so 👋 Do comes back
    const wasInside = homeSeen && homeSeen !== home && !data.home && !data.island;
    homeSeen = home; peopleSeen = people; houseSeen = house;
    if (wasInside && ["home", "island"].includes(roomPane)) { roomPane = "do"; buildRoomButtons(); }
    else if (["home", "art", "shop", "island"].includes(roomPane)) buildRoomButtons();
    const built = planAfterBuy && data.home && data.home.mine ? data.home.rooms.findIndex(r => r.kind === planAfterBuy) : -1;
    if (built >= 0) { planAfterBuy = null; openPlan(built); }
    else paintPlan();
  }
  if (open && !data.you && !roomJoining) {
    roomJoining = true;
    tap("join").finally(() => { roomJoining = false; });
  }
  for (const e of data.events) roomEvent(e, data.you);
  if (data.mural && roomPane === "mural") muralRefresh();
  paintAfterState(data);
  mkAfterState(data);
  paintNewsCard();
  paintShopNudge();
}
// ---- 🎯 Today's jobs: three small things to do, the same for the whole class each day ---------------
let jobsSeen = null;
const jobDone = j => j.have >= j.need;
function paintJobs(jobs) {
  if (!jobs) return;
  const was = jobsSeen;
  jobsSeen = jobs;
  if (JSON.stringify(was) === JSON.stringify(jobs)) return;
  if (roomPane === "games" && !currentGame()) buildRoomButtons();
  if (!was) return;                       // what was done before this screen opened isn't news
  const fresh = jobs.list.filter(j => jobDone(j) && !was.list.some(w => w.key === j.key && jobDone(w)));
  if (!fresh.length) return;
  if (jobs.done && !was.done) {
    const gift = jobs.gift && S.hang.catalog[jobs.gift];
    banner(`🎯 All 3 jobs done! 🎯<small>${gift ? `🎁 A new gift: ${esc(gift.name)}. Put it on in 🧢 Me!` : `+${jobs.coins} 🪙`}</small>`, 6000, true);
    PalStage.SFX.play("fanfare");
    Joy.party(160);
    if (roomPane === "me") buildRoomButtons();
  } else {
    banner(`🎯 Job done: ${esc(fresh[0].words)}!<small>${jobs.list.filter(jobDone).length} of ${jobs.list.length} jobs today</small>`, 3500);
    PalStage.SFX.play("ding");
  }
}
let jobsOpen = false;     // 🎯 folded to one line until it's tapped: the games come first
function jobsHtml() {
  if (!jobsSeen) return "";
  const done = jobsSeen.list.filter(jobDone).length;
  const icons = jobsSeen.list.map(j => jobDone(j) ? "✅" : j.icon).join(" ");
  const head = `<button type="button" class="jobs-head" data-jobs-open="1" aria-expanded="${jobsOpen}"><b>🎯 Today's jobs</b>` +
    `<small>${jobsSeen.done ? "All done! See you next time." : `${done} of ${jobsSeen.list.length} · do all ${jobsSeen.list.length} for a 🎁`}</small>` +
    `<span class="jobs-icons">${jobsOpen ? "▲" : `${icons} ▼`}</span></button>`;
  if (!jobsOpen) return `<div class="jobs folded">${head}</div>`;
  return `<div class="jobs">${head}` +
    jobsSeen.list.map(j => `<p class="job${jobDone(j) ? " done" : ""}"><span>${jobDone(j) ? "✅" : j.icon}</span><span class="job-words">${esc(j.words)}</span>${j.need > 1 ? ` <b>${Math.min(j.have, j.need)}/${j.need}</b>` : ""}` +
      `${j.key === "star" && !jobDone(j) ? `<button class="job-go" data-go-code="1">💻 Go code</button>` : ""}` +
      `${j.key === "chest" && !jobDone(j) ? `<button class="job-go" data-go-chest="1">🧰 Take me</button>` : ""}</p>` +
      (j.how && !jobDone(j) ? `<p class="job-how">${esc(j.how)}</p>` : "")).join("") + `</div>`;
}
const jobsWord = () => (jobsSeen && !jobsSeen.done ? `🎯 ${jobsSeen.list.filter(jobDone).length} of ${jobsSeen.list.length} jobs · ` : "");

let tipTimer = 0;
function tipFor(text, ms = 3500) {
  $("roomTip").textContent = text;
  clearTimeout(tipTimer);
  tipTimer = setTimeout(() => { tipTimer = 0; $("roomTip").textContent = roomTipNow(); }, ms);
}
// The everyday tip follows the game (IT changes, a solve), unless a short message is showing.
function tipKeepUp() {
  if (tipTimer || !roomInfo || $("hangView").hidden) return;
  const text = roomTipNow();
  if ($("roomTip").textContent !== text) $("roomTip").textContent = text;
}

// The page takes the colour of the place in the middle of the screen.
function tintPage() {
  const st = roomStage.state, place = (st.places || ["park"])[Math.floor((st.camX + PalStage.W / 2) / PalStage.W)];
  const inView = Math.max(0, Math.floor((st.camX + PalStage.W / 2) / PalStage.W));
  if (inView !== roomInView) { roomInView = inView; if (atHome() && ["home", "art"].includes(roomPane)) buildRoomButtons(); }
  if (place && $("hangView").dataset.place !== place) $("hangView").dataset.place = place;
}
function lookForGem(mine) {
  tintPage();
  gameTick(mine);
  fishTick(mine);
  if (inRound()) return;
  roomStage.state.chests = S.hang.chests;
  lookForChest(mine);
  lookForWinter(mine);
  Wild.look(mine);
  const st = roomStage.state, key = PalHang.gemAt(st.places || ["park"], mine.x, mine.y, st.found);
  if (!key) return;
  st.found.add(key);
  tap("find", {key}).then(out => {
    if (!out || !out.ok) return;
    if (!S.hang.found.includes(key)) S.hang.found.push(key);     // so the gem stays found when you come back
    tipFor(`💎 You found a gem! That's ${out.found} of ${S.hang.gems}.`);
    PalStage.SFX.play(out.found === S.hang.gems ? "jackpot" : "chime");
    if (out.badges.length) showRewards({badges: out.badges});
  });
}

// ---- Coming and going ------------------------------------------------------------------------
function openRoom() {
  if (codePane()) { roomPane = "do"; botJob = null; }      // 🤖 a Bolt or handshake box left open last visit starts again from 👋 Do
  if (!roomStage) {
    roomStage = PalStage.create($("roomCanvas"), $("roomHost"));
    roomStage.roomHooks({
      caught: star => tap("catch", {star}).then(out => { if (out && out.badges && out.badges.length) showRewards({badges: out.badges}); }),
      tick: lookForGem,
      span: m => {     // at home, the camera keeps to the rooms on the floor your pal is on
        if (!atHome() || !roomInfo.home) return null;
        const [first, last] = homeRunAt(m.x);
        return [first * PalStage.W, (last + 1) * PalStage.W];
      },
      snap: () => !(roomStage.state.game && roomStage.state.game.phase === "playing"),     // 🚪 one room or place at a time, except in a game
      moveEnded: m => { if (m.me && m.claps) tipFor(`👏 ${m.claps} clap${m.claps === 1 ? "" : "s"} for your ${m.perform ? "show" : "move"}!`); },
    });
  }
  if (stopRoom) return;
  roomStage.setPal(S.pip);
  roomStage.fresh();
  roomStage.state.visible = false;
  roomStage.state.soft = true;
  roomStage.state.scene = "park";
  roomStage.state.found = new Set(S.hang.found);
  roomStage.state.isleInfo = S.hang.isle;       // 🏝️ where the house door, the dock and the shells are
  stopBack = PalHang.start($("hangBack"), () => roomStage.state);
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
  paintMoveButton();
  paintNextMission();
  paintPipQuest();
  hangSince = performance.now();
  paintPalStrip();
  fitRoomScreen();
  stopRoom = PalStage.follow(roomStage, {id: me, onState: roomState});
  welcomeOnce();
}
// A student's first time in the Hang out says where to start, once. It's kept for each
// student on this computer; if the browser won't keep it, it stays quiet rather than repeat.
function welcomeOnce() {
  newsDeferred = false;
  welcomeUntil = 0;
  const key = "pixelHangHello:" + me;
  try { if (localStorage.getItem(key)) { tabsNews(); return; } localStorage.setItem(key, "1"); newsDeferred = true; } catch (_) { return; }
  roomPane = "games";
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
  banner(`🎉 Welcome to the Hang out!<small>Click the ground to walk. Today's jobs are in 🎯 Games, under the picture.</small>`, 7000, true);
  welcomeUntil = performance.now() + 7000;
  paintShopNudge();
  setTimeout(paintShopNudge, 7100);
}
// 🔓 Back in the Hang out after coding opened more of it: say so on the picture, once for each button.
function tabsNews() {
  let told = [];
  try { told = JSON.parse(localStorage.getItem("pp-tabs-told") || "[]"); } catch (_) { return; }
  const news = freshTabs().filter(p => !told.includes(p) && !shutLeft(p));
  if (!news.length) return;
  try { localStorage.setItem("pp-tabs-told", JSON.stringify(told.concat(news))); } catch (_) { return; }
  welcomeUntil = performance.now() + 7200;      // 🎡 a LEVEL UP waits until this has been read, like the first welcome
  setTimeout(() => banner(`🔓 New in your Hang out: ${news.map(p => TAB_NAMES[p]).join(" and ")}!<small>Tap ${news.length > 1 ? "them" : "it"} on the right.</small>`, 6000, true), 1200);
}
// ✨ The one-time New! card: big rows that jump to the four new things in the Hang out.
// It is kept on the student's server entry, so it does not come back on another laptop.
// A brand-new student sees the old welcome first; the card waits for a later visit.
function paintNewsCard() {
  const el = $("hangNews");
  if (!el || !roomInfo || newsShown || newsDeferred) return;
  if (!roomInfo.open || roomInfo.you === null || roomInfo.you === undefined) return;
  if (roomInfo.news) return;                 // 1 means this student has already seen it
  if (Object.keys(S.hang.shut || {}).length) return;      // 🔓 still opening the Hang out step by step: it's all new to them anyway
  newsShown = true;
  el.hidden = false;
  const b = $("hangBanner");
  if (b && !b.hidden && /Welcome to the Hang out/i.test(b.innerHTML)) { b.hidden = true; welcomeUntil = 0; }     // one card at a time
  const got = $("newsGotIt");
  if (got) got.focus({preventScroll: true});
  paintShopNudge();
  markNewsSeen();
}
function markNewsSeen() {
  if (newsMarkPending) return;
  newsMarkPending = true;
  post("/pixel/news", {id: me}).then(out => {
    newsMarkPending = false;
    if (out && out.ok && roomInfo) roomInfo.news = 1;
  }).catch(() => { newsMarkPending = false; });
}
function closeNews() {
  const el = $("hangNews");
  if (el) el.hidden = true;
  paintShopNudge();
}
function newsGo(where) {
  closeNews();
  PalStage.SFX.wake();
  PalStage.SFX.play("click");
  artArmed = furnArmed = buyArmed = null;
  moving = false;
  if (where === "pip") { openPipQuest(); return; }
  if (where === "island") { goIsland({}); return; }
  if (where === "map") { openBigMap(); return; }
  if (where === "quiz") { if (S.quiz_left) openQuiz(); else openPipQuest(); return; }
  if (where === "code") { goCode(); return; }
  if (where === "bolt" && !S.hang.bolt) { tipFor("🤖 Bolt is resting today.", 4000); return; }
  if (where === "bolt") { if (S.hang.bolt && S.hang.bolt.found) openBot("bolt"); else findBolt(); return; }
  if (where === "shake") { tipFor("🤝 Click a friend's pal to high-five. Then press the yellow button.", 7000); return; }
  if (where === "magic") { roomPane = "do"; buildRoomButtons(); $("roomButtons").scrollTop = 0; tipFor("🪄 Press one to do magic!", 5000); return; }
  if (where === "park") { tap("go", {name: "funpark"}); setTimeout(() => Quest.openPark(), 900); return; }
  if (where === "ride" || where === "unlock") {
    roomPane = where === "ride" ? "shop" : "unlock";
    shopTab = "ride";
    buildRoomButtons();
    $("roomButtons").scrollTop = 0;
    tipFor(where === "ride" ? "🛹 Press one to try it on your pal!" : "🏆 Here's everything you can win!", 6000);
    return;
  }
  if (where === "fashion") {
    roomPane = "games";
    buildRoomButtons();
    $("roomButtons").scrollTop = 0;
    const card = $("roomButtons").querySelector('[data-game="create"][data-kind="fashion"]');
    if (card) card.scrollIntoView({block: "center"});
    tipFor("👗 Fashion show: tap the big card to start!", 6000);
  } else if (where === "wedding") {
    roomPane = "do";
    buildRoomButtons();
    if (inWedding()) {
      roomPane = "party";
      buildRoomButtons();
      $("roomButtons").scrollTop = 0;
      tipFor("💒 Tap Hold a wedding, then pick a friend!", 7000);
      return;
    }
    tap("go", {name: "wedding"}).then(out => {
      if (out && out.error) { tipFor(out.error, 4500); return; }
      tipFor("💒 Going to the Wedding garden...", 3500);
      const until = performance.now() + 7000;
      const timer = setInterval(() => {
        if (!stopRoom || performance.now() > until) { clearInterval(timer); return; }
        if (!inWedding()) return;
        clearInterval(timer);
        roomPane = "party";             // now the Hold a wedding button is here
        buildRoomButtons();
        $("roomButtons").scrollTop = 0;
        tipFor("💒 Tap Hold a wedding, then pick a friend!", 7000);
      }, 150);
    });
  } else if (where === "pets") {
    roomPane = "pets";
    buildRoomButtons();
    $("roomButtons").scrollTop = 0;
    tipFor(myEggs().length ? "🥚 Tap your egg to warm it up!" : "🐾 Here are your pets!", 6000);
  } else if (where === "daily") {
    tipFor(S.hang.daily && S.hang.daily.ready ? "🎁 Tap the present in the corner of the Hang out!" : "🎁 You opened today's surprise. Come back tomorrow for another one!", 6000);
    paintDaily();
  } else if (where === "mural") {
    roomPane = "mural";
    buildRoomButtons();
    $("roomButtons").scrollTop = 0;
    tipFor("🖼️ Pick a colour, then tap a square!", 6000);
  } else if (where === "home") {
    if (shutLeft("home")) { roomPane = "home"; buildRoomButtons(); $("roomButtons").scrollTop = 0; return; }
    if (atHome() && myHome()) {
      roomPane = "home";
      buildRoomButtons();
      $("roomButtons").scrollTop = 0;
    } else goHome("mine");
    tipFor("🏠 This is your home! Pick a thing to put out.", 6000);
  }
}
function closeRoom() {
  if (!stopRoom) return;
  closeNews();
  clearWeddingCard();
  stopRoom();
  stopBack();
  stopRoom = null;
  tap("leave");
  roomStage.roomStop();
}

// ---- Walking and tapping --------------------------------------------------------------------
function myMember() {
  const st = roomStage && roomStage.state;
  return st && st.room && st.room.find(m => m.seat === st.you);
}
const worldEnd = () => roomStage.state.places.length * PalStage.W - 8;
/** The screens of the rooms side by side with the one at x, at home: [first, last]. */
const homeRunAt = x => PalHang.homeRun(roomInfo.home, x);
/** Where a pal at x can walk, from and to: at home, along the rooms on its floor. Stairs go up and down. */
function walkSpan(x) {
  if (!atHome() || !roomInfo.home) return [8, worldEnd()];
  const [first, last] = homeRunAt(x);
  return [first * PalStage.W + 8, (last + 1) * PalStage.W - 8];
}
/** 🚪 A click near the left or right edge of the screen walks through to the room or place on that
    side, if there is one (its sign is drawn there: PalHang edgeSign). Where to walk to, or 0. */
const EDGE_CLICK = 44;
function edgeWalk(x) {
  const st = roomStage.state, W = PalStage.W, here = Math.round(st.camX / W), at = x - here * W;
  if (st.game && st.game.phase === "playing" || Math.abs(st.camX - here * W) > 3) return 0;
  const way = at < EDGE_CLICK ? -1 : at > W - EDGE_CLICK ? 1 : 0, next = here + way;
  if (!way) return 0;
  if (atHome()) {
    const [first, last] = roomInfo.home ? homeRunAt(here * W + W / 2) : [here, here];
    return next >= first && next <= last ? next * W + W / 2 : 0;
  }
  return st.places && st.places[next] ? next * W + W / 2 : 0;
}
/** Up or down the stairs ({way: "up"} or "down"), or straight to a room of this home ({room: n}). */
async function climb(how) {
  const out = await tap("climb", how);
  if (out && out.secret !== undefined) secretAsk(out.secret);
  else if (out && out.error) tipFor(out.error);
  else if (out && out.ok) {
    PalStage.SFX.play(how.way ? "jump" : "whoosh");
    tipFor(how.way === "up" ? `⬆️ Up the stairs to the ${out.name}!` : how.way === "down" ? `⬇️ Down the stairs to the ${out.name}!` : `🚪 The ${out.name}!`, 4000);
  }
}
/** Goes to room n of this home: walking, if it's on the same floor, or straight there if not. */
function goToRoom(n) {
  const home = roomInfo && roomInfo.home, mine = myMember();
  if (!home || !mine || !home.rooms[n]) return;
  const slot = PalHang.slotOf(home.rooms[n]), [first, last] = homeRunAt(mine.x);
  if (slot >= first && slot <= last) walkTo(slot * PalStage.W + PalStage.W / 2, .5);
  else climb({room: n});
}

// ---- 🏝️ My island (pixel_island.py, drawn by pixel_island.js) ------------------------------
let isleMoving = null;      // 🖌️ changing things: {from: the picked piece's spot (-1: none yet), key, spot: its kind}
let isleTab = "build";      // which part of the 🏝️ Island pane: build, looks, goals or book
async function goIsland(how) {
  const out = await tap("home", Object.assign({island: true}, how));
  if (out && out.error) { tipFor(out.error, 4500); return; }
  if (out && out.ok) { PalStage.SFX.play("whoosh"); roomPane = "island"; buildRoomButtons(); $("roomButtons").scrollTop = 0; }
}
/** A click on the island: the house door, the 🛶 boat, a 🐚 shell, or a piece being moved. True if it was used. */
function islandClick(x, y) {
  const isle = roomInfo.island, info = S.hang.isle;
  if (isleMoving && myIsland()) {
    const picked = PalIsle.partAt(isle, x, y);
    if (picked && picked.at !== isleMoving.from) {
      isleMoving = {from: picked.at, key: picked.key, spot: info.parts[picked.key].spot}; isleTab = "build"; roomPane = "island"; paintIsleMoving();
      const tools = $("roomButtons").querySelector(".isle-edit");
      if (tools) tools.scrollIntoView({block: "nearest", behavior: "smooth"});
      PalStage.SFX.play("click"); tipFor(`🖌️ The ${info.parts[picked.key].name.toLowerCase()}! Change it in 🏝️ Island, or click a dashed ring to move it.`, 4500);
      return true;
    }
    if (isleMoving.from < 0) { tipFor("🖌️ Click one of the things on your island first.", 4000); return true; }
    const at = PalIsle.spotNear(isle, x, isleMoving.spot);
    if (at < 0 || at === isleMoving.from) { if (!picked) tipFor(`Click a dashed ring to move the ${info.parts[isleMoving.key].name.toLowerCase()} there.`, 4000); return true; }
    const from = isleMoving.from;
    isleMoving.from = at; paintIsleMoving();      // still picked, in its new spot
    islandDo({do: "move", from, at}).then(out => { if (out && out.ok) PalStage.SFX.play("pop"); });
    return true;
  }
  if (PalIsle.onDoor(info, x, y)) { tap("home", {house: true}).then(out => { if (out && out.error) tipFor(out.error); else PalStage.SFX.play("whoosh"); }); return true; }
  if (PalIsle.onDock(info, x, y) || x < 34 && Math.round(roomStage.state.camX / PalStage.W) === 0) { goHome("out"); tipFor("🛶 Sailing to the Hang out!", 3000); return true; }
  if (myIsland() && PalIsle.bottleAt(isle, info, x, y)) {
    PalStage.SFX.play("pop");
    islandDo({do: "bottle"}).then(out => {
      if (!out || !out.ok) return;
      PalStage.SFX.play("gift"); Joy.burst(18);
      banner(`🍾 A message in a bottle!<small>“${esc(out.note)}” · +${info.bottle_coins} 🪙</small>`, 6000, true);
    });
    return true;
  }
  const shell = PalIsle.shellAt(isle, info, x, y);
  if (myIsland() && shell >= 0) { openShell(shell); return true; }
  if (!myIsland() && shell >= 0) { tipFor(`🐚 That's ${isle.name}'s shell. Your own missions wash shells up on your island!`, 4000); return true; }
  // 👆 Creatures and the things on an island do something when they're clicked, on anyone's island.
  const now = performance.now(), friend = PalIsle.creatureAt(isle, x, y, now, PalStage.calm);
  if (friend >= 0) {
    const c = isle.creatures[friend], name = (info.creatures[c.key] || [])[1] || "";
    roomStage.state.isleInfo.poke = {creature: friend, at: now};
    PalStage.SFX.play(c.gold ? "chime" : "pop");
    tipFor(`${c.emoji} ${c.gold ? "Your GOLDEN " : isle.mine ? "Your " : ""}${name.toLowerCase()} is happy to see you!`, 2500);
    return true;
  }
  const part = PalIsle.partAt(isle, x, y);
  if (part) {
    roomStage.state.isleInfo.poke = {spot: part.at, at: now};
    PalStage.SFX.play({volcano: "drum", waterfall: "whoosh", pool: "pop", lava: "pop", lighthouse: "ding", balloon: "whoosh", windmill: "whoosh",
                       rainbow: "chime", trophies: "chime", nest: "peep", meadow: "boing", campfire: "click", fountain: "pop", chest: "chime", cake: "yay",
                       hearts: "chime", ship: "drum", rocket: "whoosh", ferris: "whoosh", crystal: "chime", dragon: "drum", fairy: "chime", pond: "ribbit", dino: "roar", snowman: "blip"}[part.key] || "boing");
    return true;
  }
  const free = myIsland() ? PalIsle.freeSpotAt(isle, x, y) : -1;
  if (free >= 0) {       // ＋ an empty spot: what could go there, in the 🏝️ Island pane
    const kind = isle.spots[free][1];
    roomPane = "island"; isleTab = "build"; buildRoomButtons();
    const fits = [...$("roomButtons").querySelectorAll("[data-isle-buy]")].filter(b => info.parts[b.dataset.isleBuy].spot === kind && !b.disabled);
    fits.forEach(b => b.classList.add("fits"));
    (fits[0] || $("roomButtons").querySelector(".isle-parts") || $("roomButtons")).scrollIntoView({block: "center", behavior: "smooth"});
    PalStage.SFX.play("click");
    tipFor(`➕ A ${kind === "big" ? "BIG" : "small"} spot! The ones that fit are glowing in 🏝️ Island. Pick one to build.`, 5000);
    return true;
  }
  return false;
}
function paintIsleMoving() {
  roomStage.state.isleMoving = isleMoving;
  if (roomStage.state.isleInfo) roomStage.state.isleInfo.moving = !!isleMoving;
  if (roomPane === "island") buildRoomButtons();
}
async function islandDo(data, later) {
  const out = await tap("island", data);
  if (!out) return null;
  if (out.error) { tipFor(out.error === "bad" ? "Couldn't do that. Try again." : out.error, 5000); return out; }
  if (out.coins !== undefined) { S.hang.coins = out.coins; paintCoins({coins: out.coins}); }
  if (!later) islandCheers(out);
  return out;
}
function islandCheers(out) {
  if (out.badges && out.badges.length) showRewards({badges: out.badges});
  if (out.grew) { banner(`🏝️ Your island is now a ${esc(out.grew)}!<small>+15 🪙 · keep building!</small>`, 5000, true); PalStage.SFX.play("fanfare"); }
}
let shellBusy = false;
async function openShell(n) {
  if (shellBusy) return;
  shellBusy = true;
  const count = Math.min(roomInfo.island.shells, S.hang.isle.shell_x.length);
  PalStage.SFX.play("pop");
  const out = await islandDo({do: "shell"}, true);      // the island growing waits until the creature is out
  shellBusy = false;
  if (!out || !out.ok) return;
  const c = out.creature;
  // 🐚 ➜ 🦊 the shell wobbles and pops open on the beach, and the creature jumps out with its name
  roomStage.state.isleInfo.reveal = {at: performance.now(), shell: n, count, x: S.hang.isle.shell_x[n], y: PalIsle.shellY(n), emoji: c.emoji, name: c.name, gold: c.gold, new: c.new};
  setTimeout(() => {
    PalStage.SFX.play(c.gold ? "jackpot" : c.new ? "fanfare" : "chime");
    if (c.gold || c.new) Joy.party(c.gold ? 200 : 90);
    const gift = out.gift ? `<small>🎁 It needed a home, so you got a free ${esc(S.hang.isle.parts[out.gift].name.toLowerCase())}!</small>` : "";
    banner(`${c.emoji} ${c.gold ? "A GOLDEN " : c.new ? "A new friend: " : "Another "}${esc(c.name.toLowerCase())}!${gift || `<small>${c.new ? "It's in your 📖 creature book. " : ""}It lives with your ${esc(c.habitat.toLowerCase())}.</small>`}`, 4000, true);
    setTimeout(() => islandCheers(out), out.grew ? 2500 : 0);
  }, 700);
}
const isleOne = part => !!(part.habitat || part.legend || part.one);     // pixel_island.one_only
function buildIslandPane(box) {
  const info = S.hang.isle, isle = onIsland() ? roomInfo.island : null, coins = S.hang.coins || 0;
  const friends = ((roomInfo && roomInfo.people) || []).filter(m => m.seat !== roomInfo.you);
  const visit = friends.length ? `<h4>⛵ Visit a friend's island</h4>` + friends.map(m => `<button data-isle-visit="${m.seat}"><span>🏝️</span>${esc(m.name)}</button>`).join("") : "";
  if (!isle || !isle.mine) {
    box.innerHTML = (isle ? `<div class="isle-card"><b>🏝️ ${isle.title ? `${esc(isle.title)} <small>${esc(isle.name)}'s island</small>` : `${esc(isle.name)}'s island`}</b><span>${esc(isle.level_name)} · ❤️ ${isle.hearts}</span></div>` +
      `<button class="wide" data-isle-heart="1" ${isle.hearted ? "disabled" : ""}><span>❤️</span>${isle.hearted ? "You gave this island a heart" : `Give ${esc(isle.name)}'s island a heart`}<small>They get coins, and their island grows</small></button>` : "") +
      `<button class="wide" data-isle-go="1"><span>🏝️</span>Go to my island<small>Your house is on it! Build it up and find creatures.</small></button>` + visit;
    return;
  }
  const stored = isle.stored || {}, count = {};
  isle.parts.forEach(p => { count[p.key] = (count[p.key] || 0) + 1; });
  const own = new Set([...isle.parts.map(p => p.key), ...Object.keys(stored)]), book = isle.book || {}, levelName = n => info.levels[n][1];
  const goals = isle.goals || [], ready = goals.filter(g => g.done && !g.got);
  const grow = isle.grow ? `<button class="wide" data-isle-grow="1" ${coins < isle.grow ? "disabled" : ""}><span>🗺️</span>Grow my island<small>🪙 ${isle.grow} · more room to build${coins < isle.grow ? ` · you need ${isle.grow - coins} more` : ""}</small></button>` : `<p class="me-note">🗺️ Your island is as big as it gets!</p>`;
  const spotsFree = kind => isle.spots.some(([, k], n) => k === kind && !isle.parts.some(p => p.at === n));
  const locked = part => (part.level || 0) > isle.level;
  const tile = ([key, part]) => {
    const away = stored[key] || 0, have = !away && isleOne(part) && own.has(key), need = part.needs && !own.has(part.needs), lock = !away && locked(part), short = part.price - coins;
    const word = have ? "✅ On your island" : need ? `Needs a ${esc(info.parts[part.needs].name.toLowerCase())}` : lock ? `🔒 At ${esc(levelName(part.level))}`
      : away ? `📦 Put away · free${!spotsFree(part.spot) ? " · 🗺️ no room" : ""}`
      : `🪙 ${part.price}${short > 0 ? ` · ${short} more` : !spotsFree(part.spot) ? " · 🗺️ no room" : ""}${count[key] ? ` · you have ${count[key]}` : ""}`;
    return `<button class="isle-part${have ? " have" : lock ? " locked" : !need && (away || short <= 0) && spotsFree(part.spot) ? " afford" : ""}" data-isle-buy="${key}" ${have || need || lock ? "disabled" : ""}><i>${part.icon}</i><b>${esc(part.name)}</b>` +
      `<small>${word}</small></button>`;
  };
  const parts = Object.entries(info.parts), homes = parts.filter(([, p]) => p.habitat), legends = parts.filter(([, p]) => p.legend && !p.habitat), things = parts.filter(([, p]) => !p.habitat && !p.legend);
  const page = h => {
    const kinds = Object.entries(info.creatures).filter(([, c]) => c[2] === h);
    return `<div class="isle-page"><b>${info.parts[info.habitats[h].part].icon} ${esc(info.habitats[h].name)} <small>${kinds.filter(([k]) => book[k]).length} of ${kinds.length}</small></b>` +
      kinds.map(([k, c]) => `<span class="isle-friend${book[k] ? "" : " unseen"}${book[k] && book[k][1] ? " gold" : ""}" title="${book[k] ? esc(c[1]) : "Not found yet"}">${book[k] ? c[0] : "❔"}${book[k] && book[k][0] > 1 ? `<small>×${book[k][0]}</small>` : ""}</span>`).join("") + `</div>`;
  };
  const earned = (S.badges || []).filter(b => b.got), showing = new Set((isle.show || []).map(b => b.key));
  // 👉 The one thing to do next, in a bright card at the top.
  const room = kind => isle.spots.filter(([, k], n) => k === kind && !isle.parts.some(p => p.at === n)).length;
  const fresh = parts.filter(([k, p]) => !own.has(k) && !(p.needs && !own.has(p.needs)) && !locked(p));
  const canBuild = fresh.filter(([, p]) => room(p.spot) && p.price <= coins).sort((a, b) => b[1].price - a[1].price);
  const wanted = fresh.sort((a, b) => a[1].price - b[1].price)[0];
  const next = isle.shells ? `🐚 Tap a shell on your beach to open it!<small>A creature is hiding inside.</small>`
    : isle.bottle ? `🍾 A message in a bottle washed up!<small>Tap it on your beach for a note and ${info.bottle_coins} 🪙. A new one comes every day.</small>`
    : ready.length ? `🎯 You finished a goal!<small>Get your coins in 🎯 Goals.</small><button class="isle-code" data-isle-tab="goals">🎯 Goals</button>`
    : canBuild.length ? `${canBuild[0][1].icon} You can build a ${esc(canBuild[0][1].name.toLowerCase())}!<small>Tap a yellow ➕ on your island, or pick below.</small>`
    : isle.grow && !room("small") && !room("big") && coins >= isle.grow ? `🗺️ Your island is full. Grow it for more room!<small>Press Grow my island below.</small>`
    : wanted ? `🪙 ${Math.max(1, (isle.grow && !room(wanted[1].spot) ? isle.grow : wanted[1].price) - coins)} more coins for ${isle.grow && !room(wanted[1].spot) ? "more island" : `a ${esc(wanted[1].name.toLowerCase())}`}!<small>Each new mission also washes up a 🐚 shell.</small><button class="isle-code" data-isle-code="1">💻 Do a mission</button>`
    : `🌟 Your island has one of everything! Find every creature for your 📖 book.`;
  const lv = info.levels, from = lv[isle.level][0], to = isle.next || from, pct = isle.next ? Math.round(100 * (isle.points - from) / Math.max(1, to - from)) : 100;
  const tabs = [["build", "🌴", "Build"], ["looks", "🎨", "Looks"], ["goals", "🎯", `Goals${ready.length ? ` <b class="isle-dot">${ready.length}</b>` : ""}`], ["book", "📖", "Book"]];
  let html = `<div class="isle-card"><b>🏝️ ${esc(isle.title || "My island")} · ${esc(isle.level_name)}</b><span>${isle.points} points${isle.next ? ` · next level at ${isle.next}` : " · the top level!"} · ❤️ ${isle.hearts}</span>` +
    `<i class="isle-bar"><i style="width:${pct}%"></i></i></div>` +
    `<div class="isle-next">${next}</div>` +
    `<div class="shop-tabs isle-tabs" role="tablist">${tabs.map(([k, icon, word]) => `<button role="tab" data-isle-tab="${k}" aria-selected="${isleTab === k}"><span>${icon}</span><br>${word}</button>`).join("")}</div>`;
  if (isleTab === "looks") {       // 🎨 the island's sky, sea, sand and grass, and the house's paint
    const looks = isle.look || {}, grad = (part, c) => part === "grass" ? `${c[1]}, ${c[0]}` : part === "sand" ? `${c[0]}, ${c[1]}` : `${c[0]}, ${c[1]}, ${c[2]}`;
    const house = isle.house || {}, swatch = (part, colours) => Object.entries(colours).map(([k, [c, c2]]) =>
      `<button class="isle-swatch" data-isle-paint="${part}:${k}" aria-pressed="${house[part] === k}" style="--c:${c};--c2:${c2}" aria-label="${k}" title="${k}"></button>`).join("");
    html += `<p class="me-note">🎨 Make your island look how YOU like. It's free! The 🔒 ones open as your island grows up.</p>` +
      Object.entries(info.look_parts).map(([part, title]) => `<h4>${title}</h4><div class="isle-looks">` + Object.entries(info.looks[part]).map(([k, look]) => {
        const lock = (look.level || 0) > isle.level;
        return `<button class="isle-look${lock ? " locked" : ""}" data-isle-look="${part}:${k}" aria-pressed="${looks[part] === k}" ${lock ? "disabled" : ""}>` +
          `<i style="background:linear-gradient(${part === "sky" || part === "sea" ? "180deg" : "135deg"}, ${grad(part, look.c)})">${lock ? "🔒" : look.rainbow ? "🌈" : look.sparkle ? "✨" : look.night ? "⭐" : ""}</i>` +
          `<b>${esc(look.name)}</b>${lock ? `<small>${esc(levelName(look.level))}</small>` : ""}</button>`;
      }).join("") + `</div>`).join("") +
      `<h4>🏠 My house <small>${esc(house.home || "")} · ${house.rooms || 1} room${house.rooms === 1 ? "" : "s"}</small></h4>` +
      `<div class="isle-paint"><b>Walls</b>${swatch("wall", info.walls || {})}</div><div class="isle-paint"><b>Roof</b>${swatch("roof", info.roofs || {})}</div>` +
      `<div class="isle-paint"><b>Door</b>${swatch("door", info.doors || {})}</div>`;
  } else if (isleTab === "goals") {
    const row = g => {
      const word = g.got ? "✔ Done" : g.done ? `🎁 Get 🪙 ${g.coins}!` : `${g.have} of ${g.need} · 🪙 ${g.coins}`;
      return `<button class="goal-row${g.done && !g.got ? " ready" : ""}${g.got ? " got" : ""}" data-isle-goal="${g.key}" ${g.done && !g.got ? "" : "disabled"}>` +
        `<span>${g.icon}</span>${esc(g.words)}<small>${word}</small>${g.done ? "" : `<i class="goal-bar"><i style="width:${Math.round(g.have / g.need * 100)}%"></i></i>`}</button>`;
    };
    const going = goals.filter(g => !g.done).sort((a, b) => b.have / b.need - a.have / a.need), got = goals.filter(g => g.got);
    html += `<p class="me-note">🎯 Do these on your island to win coins! When one is done, press it to get them.</p>` +
      (ready.length ? `<h4>🎁 Done! Press to get your coins</h4>` + ready.map(row).join("") : "") +
      (going.length ? `<h4>🎯 Goals to work on</h4>` + going.map(row).join("") : "") +
      `<h4>🏝️ Island levels</h4><div class="isle-levels">${lv.map(([need, name], n) => `<span class="${n <= isle.level ? "got" : ""}">${n <= isle.level ? "✅" : "🔒"} ${esc(name)}<small>${need} points</small></span>`).join("")}</div>` +
      `<h4>🏆 Trophy pier <small>${own.has("trophies") ? `pick up to ${info.show_max}` : "build the trophy pier to show them"}</small></h4>` +
      (earned.length ? `<div class="isle-trophies">${earned.map(b => `<button data-isle-show="${b.key}" aria-pressed="${showing.has(b.key)}" title="${esc(b.how)}" ${own.has("trophies") ? "" : "disabled"}>${b.icon} ${esc(b.name)}</button>`).join("")}</div>` : `<p class="me-note">Win trophies by coding and playing!</p>`) +
      (got.length ? `<h4>✔ Done</h4>` + got.map(row).join("") : "");
  } else if (isleTab === "book") {
    html += `<h4>📖 Creature book <small>${Object.keys(book).length} of ${Object.keys(info.creatures).length}</small></h4>${Object.keys(info.habitats).map(page).join("")}` +
      `<p class="me-note">🐚 Every new mission washes up a shell. Build homes for creatures in 🌴 Build so more kinds can come!</p>`;
  } else {
    const picked = isleMoving && isleMoving.from >= 0 ? isle.parts.find(p => p.at === isleMoving.from) : null;
    const awayKeys = Object.keys(stored).filter(k => stored[k] > 0);
    html += (picked ? `<div class="isle-edit"><canvas data-islepic="${picked.key}:${picked.paint}:${picked.flip ? 1 : 0}"></canvas><b>${info.parts[picked.key].icon} ${esc(info.parts[picked.key].name)}</b>` +
          `<small>Click a dashed ring on the island to move it there.</small>` +
          `<div class="isle-paints">${[...Array(info.part_paints).keys()].map(n => `<button data-isle-tint="${n}" aria-pressed="${picked.paint === n}" title="Colour ${n + 1}"><canvas data-islepic="${picked.key}:${n}:${picked.flip ? 1 : 0}"></canvas></button>`).join("")}</div>` +
          `<div class="isle-edit-row"><button data-isle-flip="1"><span>↔️</span> Flip</button><button data-isle-store="1"><span>📦</span> Put away</button><button class="main" data-isle-stopmove="1"><span>✅</span> Done</button></div></div>`
        : isleMoving ? `<button class="wide" data-isle-stopmove="1" aria-pressed="true"><span>🖌️</span>Click a thing on your island<small>Then paint it, flip it, move it or put it away. Press here to stop.</small></button>`
        : isle.parts.length ? `<button class="wide" data-isle-move="1"><span>🖌️</span>Change things<small>Paint, flip, move or put away the things on your island</small></button>` : "") +
      `<div class="isle-name"><b>✏️ My island's name</b><input id="isleName" maxlength="${info.name_max}" placeholder="Type a name" value="${esc(isle.title || "")}" autocomplete="off">` +
      `<button data-isle-idea="1" title="An idea">🎲</button><button class="main" data-isle-name="1">Save</button></div>` +
      grow +
      (awayKeys.length ? `<h4>📦 Put away <small>free to put back out</small></h4><div class="isle-parts">${awayKeys.map(k => tile([k, info.parts[k]])).join("")}</div>` : "") +
      `<h4>🐾 Homes for creatures</h4><div class="isle-parts">${homes.map(tile).join("")}</div>` +
      `<h4>🌴 Things to build <small>buy as many as you like</small></h4><div class="isle-parts">${things.map(tile).join("")}</div>` +
      `<h4>👑 Legendary</h4><div class="isle-parts">${legends.map(tile).join("")}</div>` +
      `<p class="me-note">🏠 ${(() => { const house = isle.house || {}, nextHouse = [2, 4, 8].find(n => n > (house.rooms || 1)); return nextHouse ? `Get ${nextHouse - (house.rooms || 1)} more room${nextHouse - (house.rooms || 1) === 1 ? "" : "s"} in 🛍️ Shop and your house gets bigger!` : "Your house is as big as it gets!"; })()} Paint it in 🎨 Looks.</p>`;
  }
  box.innerHTML = html + visit;
  box.querySelectorAll("canvas[data-islepic]").forEach(cv => {       // 🖼️ the picked thing, in each colour
    const [key, paint, flip] = cv.dataset.islepic.split(":"), pic = PalIsle.partPicture(key, +paint, flip === "1");
    cv.width = pic.width; cv.height = pic.height; cv.getContext("2d").drawImage(pic, 0, 0);
  });
}
$("roomButtons").addEventListener("keydown", e => {      // ✏️ Enter in the island's name box saves it
  if (e.key === "Enter" && e.target.id === "isleName") { e.preventDefault(); e.target.parentNode.querySelector("[data-isle-name]").click(); }
  if (e.key === "Enter" && e.target.id === "nickName") { e.preventDefault(); saveNick(); }
});
$("roomButtons").addEventListener("click", async e => {
  const b = e.target.closest("[data-isle-go], [data-isle-visit], [data-isle-heart], [data-isle-grow], [data-isle-buy], [data-isle-move], [data-isle-stopmove], [data-isle-show], [data-isle-paint], [data-isle-code], [data-isle-idea], [data-isle-name], " +
                             "[data-isle-tab], [data-isle-look], [data-isle-goal], [data-isle-tint], [data-isle-flip], [data-isle-store]");
  if (!b) return;
  PalStage.SFX.wake();
  const d = b.dataset;
  if (d.isleCode) { goCode(); return; }
  if (d.isleTab) { isleTab = d.isleTab; PalStage.SFX.play("click"); buildRoomButtons(); $("roomButtons").scrollTop = 0; return; }
  if (d.isleLook) {         // 🎨 free: the island changes straight away
    const [part, key] = d.isleLook.split(":");
    const out = await islandDo({do: "look", part, key});
    if (out && out.ok) PalStage.SFX.play("pop");
    return;
  }
  if (d.isleGoal) {
    const out = await islandDo({do: "goal", key: d.isleGoal});
    if (out && out.ok) { PalStage.SFX.play("coin"); Joy.burst(14); tipFor("🎯 Goal done! Your coins are in. 🪙", 4000); }
    return;
  }
  if (d.isleTint || d.isleFlip || d.isleStore) {      // 🖌️ the picked thing: a colour, a flip, or 📦 away
    const part = isleMoving && roomInfo.island.parts.find(p => p.at === isleMoving.from);
    if (!part) return;
    if (d.isleStore) {
      const out = await islandDo({do: "store", from: part.at});
      if (out && out.ok) { isleMoving = {from: -1, key: "", spot: ""}; paintIsleMoving(); PalStage.SFX.play("whoosh"); tipFor(`📦 Put away! It's under 📦 Put away in 🏝️ Island, free to put back out.`, 4500); }
      return;
    }
    const out = await islandDo(d.isleFlip ? {do: "edit", from: part.at, flip: !part.flip} : {do: "edit", from: part.at, paint: +d.isleTint});
    if (out && out.ok) PalStage.SFX.play("pop");
    return;
  }
  if (d.isleIdea) { const ideas = S.hang.isle.name_ideas; $("isleName").value = ideas[Math.floor(Math.random() * ideas.length)]; PalStage.SFX.play("click"); return; }
  if (d.isleName) {
    const out = await islandDo({do: "name", name: $("isleName").value});
    if (out && out.ok) { PalStage.SFX.play("chime"); tipFor($("isleName") && $("isleName").value.trim() ? "✏️ Your island has a name! Friends see it when they visit." : "✏️ Your island is called My island again.", 4000); }
    return;
  }
  if (d.islePaint) {        // 🎨 free: the house on the island changes straight away
    const [part, colour] = d.islePaint.split(":");
    const out = await islandDo({do: "paint", part, colour});
    if (out && out.ok) PalStage.SFX.play("pop");
    return;
  }
  if (d.isleGo) goIsland({});
  else if (d.isleVisit) goIsland({seat: +d.isleVisit});
  else if (d.isleHeart) { const out = await islandDo({do: "heart"}); if (out && out.ok) { PalStage.SFX.play("chime"); tipFor("❤️ You gave the island a heart!"); } }
  else if (d.isleGrow) { const out = await islandDo({do: "grow"}); if (out && out.ok) { banner("🗺️ Your island grew bigger!<small>Walk right to see the new land</small>", 4000, true); PalStage.SFX.play("fanfare"); } }
  else if (d.isleBuy) {
    const away = ((roomInfo.island && roomInfo.island.stored) || {})[d.isleBuy];
    const out = await islandDo({do: "buy", key: d.isleBuy});
    if (out && out.ok) { const part = S.hang.isle.parts[d.isleBuy]; PalStage.SFX.play("ding"); tipFor(`${part.icon} ${away ? "You put the" : "You built a"} ${part.name.toLowerCase()}${away ? " back out" : ""}!${part.habitat ? " Creatures from your 🐚 shells can live here now." : " Paint it with 🖌️ Change things."}`, 5000); if (!onIsland()) goIsland({}); }
  }
  else if (d.isleMove) { tipFor("🖌️ Click a thing on your island.", 5000); isleMoving = {from: -1, key: "", spot: ""}; paintIsleMoving(); }
  else if (d.isleStopmove) { isleMoving = null; paintIsleMoving(); }
  else if (d.isleShow) {
    const keys = new Set(((roomInfo.island && roomInfo.island.show) || []).map(x => x.key));
    if (keys.has(d.isleShow)) keys.delete(d.isleShow);
    else if (keys.size >= S.hang.isle.show_max) { tipFor(`The pier holds ${S.hang.isle.show_max}. Take one off first.`); return; }
    else keys.add(d.isleShow);
    islandDo({do: "show", keys: [...keys]});
  }
});

// ---- 🗺️ Where you are, and the big map -----------------------------------------------------------
// The corner of the stage always says where you are (📍 Park) next to a 🗺️ Map button. The map
// covers the picture with every place as a picture card: its name, a 📍 where you are, which
// friends are there, and your home and island. Click a card to go there. (There's no 🗺️ Go to button under the picture any more: the corner's Map is the one way in.)
// At home, 🏗️ House opens the house plan for the rooms.
let mapKey = "", bigMapKey = "";
/** Where you are, in words: the place, the room in a home, or the island. */
function hereName() {
  const st = roomStage && roomStage.state, me = myMember();
  if (!st || !me) return "";
  const here = Math.floor(Math.max(0, me.x) / PalStage.W), home = atHome() && roomInfo.home;
  if (home) {
    const room = (home.rooms || []).find(r => PalHang.slotOf(r) === here), whose = home.mine ? "" : `${home.name}'s home: `;
    return whose + (room ? `${room.icon || "🚪"} ${room.name}` : "🏠 Home");
  }
  if (onIsland()) return myIsland() ? "🏝️ My island" : `🏝️ ${roomInfo.island.name}'s island`;
  const name = PLACE_NAMES[(st.places || [])[here]];
  return name ? `${name[0]} ${name[1]}` : "";
}
/** The place you're in, as the big map names it ("" at home or on an island). */
function herePlace() {
  const st = roomStage && roomStage.state, me = myMember();
  if (!st || !me || atHome() || onIsland()) return "";
  const n = (st.places || [])[Math.floor(Math.max(0, me.x) / PalStage.W)] || "";
  return n === "street" ? "market" : n;     // 🛍️ the Market and Market Street are one street: one place on the map
}
function miniMapNow() {
  const box = $("miniMap");
  if (!box || !roomStage || !roomStage.state || !myMember() || $("hangView").hidden) return;
  if (!$("bigMap").hidden) paintBigMap();
  // 🪧 Where the bar ends, in the picture's own pixels: a place's title sign (🛍️ MARKET STREET) moves out from under it.
  const cv = $("roomCanvas").getBoundingClientRect(), bar = box.getBoundingClientRect(), k = PalStage.W / (cv.width || PalStage.W);
  roomStage.state.topBar = box.hidden || !bar.width ? null : {right: (bar.right - cv.left) * k, bottom: (bar.bottom - cv.top) * k};
  const where = hereName(), full = !!document.fullscreenElement, key = [where, full, atHome()].join("|");
  if (key === mapKey) return;
  mapKey = key;
  box.hidden = false;
  box.innerHTML = `<div class="mm-row">` +
    `<button type="button" class="mm-here" data-mm-map="1" aria-label="You are in ${esc(where)}. Open the map" title="See every place and go there">${where ? `<span>📍 ${esc(where)}</span>` : ""}<b>🗺️ Map</b></button>` +
    (atHome() ? `<button type="button" class="mm-plan" data-mm-plan="1" title="See every room in this house">🏗️ House</button>` : "") +
    `<button type="button" class="mm-toggle" data-mm-big="1" aria-label="${full ? "Back to small" : "Full screen"}" title="${full ? "Back to small (or press Esc)" : "Make the picture fill the screen"}">${full ? "↙️ Small" : "⛶ Full screen"}</button></div>`;
}
function openBigMap() {
  if (!roomInfo || $("hangView").hidden) return;
  closePlan();
  bigMapKey = "";
  $("bigMap").hidden = false;
  PalStage.SFX.wake(); PalStage.SFX.play("click");
  paintBigMap();
  const first = $("bigMap").querySelector(".here") || $("bigMap").querySelector("[data-bm-go]");
  if (first) first.focus({preventScroll: true});
}
function closeBigMap() { $("bigMap").hidden = true; }
function paintBigMap() {
  const box = $("bigMap");
  const friends = ((roomInfo && roomInfo.people) || []).filter(m => m.seat !== roomInfo.you);
  const here = herePlace(), world = ((roomInfo && roomInfo.world) || ["park"]).filter(n => n !== "street" && PLACE_NAMES[n]);
  const homeOpen = !shutLeft("home"), isleOpen = !shutLeft("island");
  const key = [here, myHome(), myIsland(), homeOpen, isleOpen, world.join(), friends.map(m => `${m.seat}:${m.loc ? "" : m.where}`).join()].join("|");
  if (key === bigMapKey) return;
  bigMapKey = key;
  const who = list => {
    if (!list.length) return "";
    const names = list.slice(0, 2).map(m => esc(m.name)).join(", ");
    return `<small>👫 ${names}${list.length > 2 ? ` +${list.length - 2}` : ""}</small>`;
  };
  const keepScroll = box.querySelector(".bm-grid") ? box.querySelector(".bm-grid").scrollTop : 0;
  box.innerHTML = `<div class="bm-head"><h2 id="bigMapTitle">🗺️ Where do you want to go?</h2><button type="button" data-bm-close="1">✖ Close</button></div>` +
    `<div class="bm-grid">` +
    world.map(n => {
      const there = friends.filter(m => !m.loc && (m.where === n || (n === "market" && m.where === "street")));
      return `<button type="button" class="${n === here ? "here" : ""}" data-bm-go="${n}"><canvas data-placepic="${n}" aria-hidden="true"></canvas>` +
        `<b>${PLACE_NAMES[n][0]} ${esc(PLACE_NAMES[n][1])}</b>${n === here ? `<i>📍 You're here</i>` : ""}${who(there)}</button>`;
    }).join("") +
    (homeOpen ? `<button type="button" class="bm-mine${myHome() ? " here" : ""}" data-bm-home="1"><span class="bm-emoji" aria-hidden="true">🏠</span><b>🏠 My home</b>${myHome() ? `<i>📍 You're here</i>` : ""}</button>` : "") +
    (isleOpen ? `<button type="button" class="bm-mine${myIsland() ? " here" : ""}" data-bm-isle="1"><span class="bm-emoji" aria-hidden="true">🏝️</span><b>🏝️ My island</b>${myIsland() ? `<i>📍 You're here</i>` : ""}</button>` : "") +
    `</div>` +
    // 👫 Go to a friend: your pal lands right next to them (it used to live in the side panel)
    (friends.some(m => !m.loc) ? `<div class="bm-friends"><b>👫 Go to a friend</b>` +
      friends.filter(m => !m.loc).map(m => `<button type="button" data-bm-friend="${m.seat}">🏃 ${esc(m.name)}</button>`).join("") + `</div>` : "");
  paintPanePictures(box);
  box.querySelector(".bm-grid").scrollTop = keepScroll;
}
$("bigMap").addEventListener("click", e => {
  const b = e.target.closest("button");
  if (!b) return;
  PalStage.SFX.wake();
  const d = b.dataset;
  if (d.bmClose) { closeBigMap(); PalStage.SFX.play("click"); return; }
  closeBigMap();
  if (d.bmHome) { if (!myHome()) goHome("mine"); return; }
  if (d.bmIsle) { if (!myIsland()) goIsland({}); return; }
  if (d.bmFriend) { tap("go", {seat: +d.bmFriend}).then(out => { if (out && out.error) tipFor(out.error); }); return; }
  if (d.bmGo && d.bmGo !== herePlace()) {
    PalStage.SFX.play("whoosh");
    tap("go", {name: d.bmGo}).then(out => { if (out && out.error && out.error.length > 3) tipFor(out.error, 4500); });
  }
});
addEventListener("keydown", e => { if (e.key === "Escape" && !$("bigMap").hidden) { e.preventDefault(); closeBigMap(); } });
$("miniMap").addEventListener("click", e => {
  const b = e.target.closest("button");
  if (!b) return;
  PalStage.SFX.wake();
  if (b.dataset.mmBig) { bigScreen(); return; }
  if (b.dataset.mmMap) { openBigMap(); return; }
  if (b.dataset.mmPlan) openPlan();
});
setInterval(miniMapNow, 400);

// ---- 🏗️ The house plan: the whole home at once, like a dollhouse with the front off -----------
// Click a room to go there. In your own home, ✋ Move rooms picks one up and puts it in another
// spot (the ➕ ones), or swaps it with another room. Then the rooms settle like building blocks:
// nothing floats, and the ground floor has no gaps (server.py home_plan_settle).
let planOpen = false, planMoving = false, planPicked = null, planAfterBuy = null;
function planSettle(spots) {
  spots = spots.map(s => s.slice());
  for (const column of new Set(spots.map(s => s[0]))) {
    const here = spots.map((s, n) => [s[1], n]).filter(([, n]) => spots[n][0] === column);
    here.filter(([f]) => f >= 0).sort((a, b) => a[0] - b[0]).forEach(([, n], floor) => { spots[n][1] = floor; });
    here.filter(([f]) => f < 0).sort((a, b) => b[0] - a[0]).forEach(([, n], floor) => { spots[n][1] = -1 - floor; });     // ⛏️ up under the ground
  }
  const columns = [...new Set(spots.map(s => s[0]))].sort((a, b) => a - b);
  for (const s of spots) s[0] = columns[0] + columns.indexOf(s[0]);
  return spots;
}
// ⛏️ A room that has to stay in the basement (pixel.py HOME_ROOMS "deep"), and whether there is one.
const planDeep = n => !!(S.hang.rooms[roomInfo.home.rooms[n].kind] || {}).deep;
const planDug = () => (roomInfo.home.house || [])[2] > 0;
/** Why rooms at these spots can't make a house, or null: server.py home_plan_problem. */
function planProblem(spots) {
  const [cols, most] = roomInfo.home.house || [6, 4], low = planDug() ? -1 : 0, key = s => s.join(","), taken = new Set(spots.map(key));
  if (spots.some(([c, f]) => c < 0 || c >= cols || f < low || f >= most)) return "That's past the edge of your house.";
  if (taken.size < spots.length) return "Two rooms can't be in the same spot.";
  if (spots[0][1]) return "The Living room has the front door, so it stays on the ground.";
  if (spots.some(([c, f]) => f < 0 && !taken.has(key([c, f + 1])))) return "A room in the basement has to be under a room on the ground.";
  const ground = spots.filter(s => s[1] === 0).map(s => s[0]).sort((a, b) => a - b);
  if (ground.some((c, i) => c !== ground[0] + i)) return "Rooms on the ground have to touch each other, side by side.";
  if (spots.some(([c, f]) => f > 0 && !taken.has(key([c, f - 1])))) return "A room upstairs needs a room under it to stand on.";
  if (spots.some((s, n) => s[1] >= 0 && planDeep(n))) return "That room is underground. It has to stay in the basement.";
  return null;
}
/** Where every room ends up if room n goes to `at` (swapping with a room there): the spots, or the problem. */
function planTry(n, at) {
  const spots = roomInfo.home.rooms.map(r => r.at.slice()), other = spots.findIndex(s => s[0] === at[0] && s[1] === at[1]);
  const old = spots[n];
  spots[n] = at.slice();
  if (other >= 0) spots[other] = old;
  if (spots[0][1]) return {problem: "The Living room has the front door, so it stays on the ground."};
  const settled = planSettle(spots), problem = planProblem(settled);
  return problem ? {problem} : {spots: settled};
}
const planWith = (n, at) => planTry(n, at).spots || null;
/** Whether room n can go to the empty spot [c, f]: next to a room on the ground, on top of one, or under one in the basement. */
function planTarget(n, c, f) {
  const home = roomInfo.home, other = (c2, f2) => { const k = PalHang.roomAtSpot(home, c2, f2); return k >= 0 && k !== n; };
  if (PalHang.roomAtSpot(home, c, f) >= 0) return false;
  const near = f > 0 ? other(c, f - 1) : f < 0 ? other(c, f + 1) : other(c - 1, 0) || other(c + 1, 0);
  return near && !!planWith(n, [c, f]);
}
function openPlan(pick = null) {
  if (!atHome() || !roomInfo.home) return;
  planOpen = true;
  planMoving = pick !== null && roomInfo.home.mine;
  planPicked = planMoving ? pick : null;
  $("housePlan").hidden = false;
  PalStage.SFX.wake(); PalStage.SFX.play("click");
  paintPlan();
}
function closePlan() {
  planOpen = planMoving = false;
  planPicked = null;
  $("housePlan").hidden = true;
}
function paintPlan() {
  if (!planOpen) return;
  const home = roomInfo && roomInfo.home;
  if (!atHome() || !home) { closePlan(); return; }
  // Only the floors in use, and one more to build on, so the rooms come out as big as they can.
  // Only the floors and columns in use, and one more each way to build on, so the rooms come
  // out as big as they can.
  const [cols, most, deep = 0] = home.house || [6, 4], W = PalStage.W, floors = Math.min(most, Math.max(...home.rooms.map(r => r.at[1])) + 2), row = f => floors - f + 1;
  const c0 = Math.max(0, Math.min(...home.rooms.map(r => r.at[0])) - 1), c1 = Math.min(cols - 1, Math.max(...home.rooms.map(r => r.at[0])) + 1), col = c => c - c0 + 1;
  const box = $("planHouse").getBoundingClientRect(), tall = Math.max(40, Math.min(box.height / (floors + deep + .9), box.width / (c1 - c0 + 1) * 9 / 16));
  $("planHouse").style.gridTemplateColumns = `repeat(${c1 - c0 + 1}, ${Math.floor(tall * 16 / 9)}px)`;
  $("planHouse").style.gridTemplateRows = `${Math.floor(tall * .55)}px repeat(${floors + deep}, ${Math.floor(tall)}px) ${Math.floor(tall * .3)}px`;
  $("planHouse").classList.toggle("dug", deep > 0);      // ⛏️ the ground line goes over the basement, with dirt round it
  if (!home.mine) planMoving = false;
  const picked = planMoving && planPicked !== null ? home.rooms[planPicked] : null;
  $("planTitle").textContent = home.mine ? "🏗️ My house" : `🏠 ${home.name}'s house`;
  $("planMove").hidden = !home.mine;
  $("planMove").setAttribute("aria-pressed", planMoving);
  $("planMove").textContent = planMoving ? "✅ Done" : "✋ Move rooms";
  $("planTip").textContent = !planMoving ? "Click a room to go there." : picked ? `Where should the ${picked.name} go? Click a ➕ spot, or a room to swap with.`
    : "Click the room you want to move.";
  const me = myMember(), mySlot = me ? Math.floor(me.x / W) : -1;
  const counts = {};
  for (const m of (roomStage && roomStage.state.room) || []) if (!m.me) counts[Math.floor(m.x / W)] = (counts[Math.floor(m.x / W)] || 0) + 1;
  const has = (c, f) => home.rooms.some(r => r.at[0] === c && r.at[1] === f);
  let html = home.rooms.filter(r => !has(r.at[0], r.at[1] + 1)).map(r => `<div class="plan-roof" style="grid-column:${col(r.at[0])};grid-row:${row(r.at[1] + 1)}"></div>`).join("");
  html += home.rooms.map((r, n) => {
    const slot = PalHang.slotOf(r), swap = picked && n !== planPicked && !!planWith(planPicked, r.at);
    const icon = (S.hang.rooms[r.kind] || {icon: "🛋️"}).icon;
    if (r.locked) return `<button class="plan-room plan-secret" data-plan-room="${n}" style="grid-column:${col(r.at[0])};grid-row:${row(r.at[1])}">` +
      `<b>🔒</b><em>🗝️ ${esc(r.name)}</em></button>`;
    return `<button class="plan-room${n === planPicked && planMoving ? " picked" : ""}${swap ? " target" : ""}" data-plan-room="${n}" style="grid-column:${col(r.at[0])};grid-row:${row(r.at[1])}">` +
      `<canvas data-plan-pic="${slot}"></canvas><em>${icon} ${esc(r.name)}</em>${slot === mySlot ? "<i>📍 You</i>" : counts[slot] ? `<i>👫 ${counts[slot]}</i>` : ""}</button>`;
  }).join("");
  if (picked) for (let f = -deep; f < floors; f++) for (let c = c0; c <= c1; c++) {
    if (planTarget(planPicked, c, f))
      html += `<button class="plan-spot" data-plan-at="${c},${f}" style="grid-column:${col(c)};grid-row:${row(f)}" aria-label="Put it here">➕</button>`;
  }
  $("planHouse").innerHTML = html;
  $("planHouse").querySelectorAll("[data-plan-pic]").forEach(cv => {
    const art = PalHang.homeRoomPicture(home, +cv.dataset.planPic);
    cv.width = art.width; cv.height = art.height;
    cv.getContext("2d").drawImage(art, 0, 0);
  });
}
async function movePlan(n, at) {
  const out = await tap("plan", {room: n, at});
  if (!out || out.error) {
    PalStage.SFX.play("nope");
    tipFor(out && out.error && out.error !== "bad" ? out.error : "That room can't go there.", 5000);
    return;
  }
  PalStage.SFX.play("pop");
  tipFor(`🏗️ The ${roomInfo.home.rooms[n].name} moved!`, 3500);
  planPicked = null;
}
new ResizeObserver(() => paintPlan()).observe($("planHouse"));
$("planClose").addEventListener("click", () => { closePlan(); PalStage.SFX.play("click"); });
$("planMove").addEventListener("click", () => { planMoving = !planMoving; planPicked = null; PalStage.SFX.play("click"); paintPlan(); });
$("planHouse").addEventListener("click", e => {
  const room = e.target.closest("[data-plan-room]"), spot = e.target.closest("[data-plan-at]");
  if (spot && planPicked !== null) { movePlan(planPicked, spot.dataset.planAt.split(",").map(Number)); return; }
  if (!room) return;
  const n = +room.dataset.planRoom;
  if (!planMoving) { closePlan(); goToRoom(n); return; }
  if (planPicked === null || planPicked === n) { planPicked = planPicked === n ? null : n; PalStage.SFX.play("click"); paintPlan(); return; }
  const tried = planTry(planPicked, roomInfo.home.rooms[n].at);
  if (tried.problem) { PalStage.SFX.play("nope"); tipFor(tried.problem, 5000); return; }
  movePlan(planPicked, roomInfo.home.rooms[n].at);
});
function walkTo(x, y) {
  const mine = myMember();
  if (!mine) return;
  const [lo, hi] = walkSpan(mine.x);
  x = Math.max(lo, Math.min(hi, x));
  if (inRound()) { tap("walk", {x, y}).then(out => { if (out?.error) tipFor(out.error); }); return; }
  // Walking onto a shut 🧰 chest stops beside it, so the pal doesn't hide it.
  const places = roomStage.state.places || ["park"], c = !atHome() && PalHang.chestAt(places, x, y, S.hang.chests);
  if (c) { const cx = places.indexOf(c.place) * PalStage.W + c.x; x = cx + (mine.x < cx ? -22 : 22); }
  roomStage.roomApply({kind: "walk", seat: mine.seat, x, y});     // at once, without waiting for the server
  tap("walk", {x: Math.round(x), y: Math.round(y * 100) / 100});
}
// The nearest pal under the pointer, front ones first.
function palAt(x, y) {
  return roomStage.state.room.slice().sort((a, b) => b.y - a.y).find(m => {
    if (m.concealed || m.tucked) return false;
    const feet = PalStage.groundOf(m), k = PalStage.scaleAt(m.y);
    return Math.abs(x - m.x) < 24 * k && y > feet - 62 * k && y < feet + 5;
  });
}

new ResizeObserver(fitRoomScreen).observe($("roomHost").closest(".hang-main"));
$("houseStatus").addEventListener("click", joinOpenHouse);
$("openHouseBar").addEventListener("click", e => { if (e.target.closest("[data-house-close]")) closeOpenHouse(); });
$("coinNudge").addEventListener("click", () => {
  roomPane = "shop";
  artArmed = furnArmed = buyArmed = null;
  moving = false;
  buildRoomButtons();
  $("roomButtons").scrollTop = 0;
  paintShopNudge();
});
$("hangNews").addEventListener("click", e => {
  const go = e.target.closest("[data-news-go]");
  if (go) { newsGo(go.dataset.newsGo); return; }
  if (e.target.closest("#newsGotIt")) { closeNews(); PalStage.SFX.play("click"); }
});
setInterval(paintHouseStatus, 250);
$("weddingCard").addEventListener("click", e => {
  const b = e.target.closest("[data-wedding]");
  if (!b) return;
  const what = b.dataset.wedding;
  if (what === "pick") pickWeddingPartner(b.dataset.seat, b.dataset.name || "your friend");
  else if (what === "yes") answerWedding(true);
  else if (what === "no") answerWedding(false);
  else if (what === "cancel") cancelWedding();
  else if (what === "retry") { clearWeddingCard(); startWedding(); }
  else if (what === "dismiss") clearWeddingCard();
});
$("roomTabs").addEventListener("click", e => {
  const b = e.target.closest("[data-pane]");
  // 🏠 Home and 🏝️ Island take you there: their side panel is for building, not a list of places to go.
  // In a friend's home or on a friend's island they open as usual (that's where the ❤️ heart is).
  if (b && b.dataset.pane === "home" && !b.classList.contains("soon-tab") && !shutLeft("home") && !atHome()) { freshTabs(null, "home"); goHome("mine"); return; }
  if (b && b.dataset.pane === "island" && !b.classList.contains("soon-tab") && !shutLeft("island") && !onIsland()) { freshTabs(null, "island"); goIsland({}); return; }
  if (b) { roomPane = b.dataset.pane; freshTabs(null, roomPane); artArmed = furnArmed = buyArmed = null; moving = false; buildRoomButtons(); $("roomButtons").scrollTop = 0; }
});
$("roomButtons").addEventListener("click", e => {
  // dataset keys are camelCase: data-mural-ink is dataset.muralInk
  const pick = name => { const el = e.target.closest(`[data-${name}]`); return el && !el.disabled ? el.dataset[name.replace(/-(\w)/g, (_, c) => c.toUpperCase())] : null; };
  if (e.target.closest("[data-jobs-open]")) { jobsOpen = !jobsOpen; buildRoomButtons(); return; }
  if (e.target.closest("[data-shut-code]")) { goCode(); return; }
  if (e.target.closest("[data-wedding-start]")) { startWedding(); return; }
  if (pick("openhouse")) { startOpenHouse(); return; }
  if (pick("house-close")) { closeOpenHouse(); return; }
  if (pick("perform")) { pressPerform(); return; }
  if (pick("showcard")) { tap("cardshow").then(out => { if (out && out.error) tipFor(out.error, 3000); }); return; }
  if (pick("mural-ink")) {
    muralInk = +pick("mural-ink");
    PalStage.SFX.wake(); PalStage.SFX.play("click");
    $("roomButtons").querySelectorAll("[data-mural-ink]").forEach(b => b.setAttribute("aria-pressed", +b.dataset.muralInk === muralInk));
    return;
  }
  if (pick("mural-who")) {
    muralWhoMode = !muralWhoMode;
    PalStage.SFX.play("click");
    buildRoomButtons();
    return;
  }
  if (pick("mural-undo")) {
    PalStage.SFX.wake();
    post("/pixel/room/do", {id: me, what: "mural", action: "undo"}).then(out => {
      if (!out) return;
      if (out.error) { tipFor(out.error === "nothing" ? "You haven't painted a square yet." : out.error, 3500); return; }
      applyMuralCell(out.cell, out.ink, "");
      const m = muralData();
      if (m) {
        if (out.me !== undefined && out.me !== null) m.me = out.me;
        if (out.mine !== undefined) m.mine = out.mine;
        if (out.painted_today !== undefined) m.painted_today = out.painted_today;
      }
      PalStage.SFX.play("pop");
      muralRefresh();
    });
    return;
  }
  if (pick("buy")) { buy(pick("buy")); return; }
  if (pick("mystery")) { mysteryBox(); return; }
  if (pick("homejump")) { homeTab = pick("homejump"); buildRoomButtons(); return; }
  if (pick("unlocktip")) { Prizes.tip(pick("unlocktip")); return; }
  if (pick("setpiece")) { Prizes.shopFor(pick("setpiece")); return; }
  if (pick("goal")) { claimGoal(pick("goal")); return; }
  if (pick("secret-off")) { secretSet(""); return; }
  if (furnArmed && furnArmed.piece && (pick("paint") || pick("size") || pick("flip"))) {
    const held = roomInfo.home.items.find(i => i.id === furnArmed.piece);
    if (!held) return;
    const change = pick("paint") ? {paint: +pick("paint")} : pick("size") ? {size: +pick("size")} : {flip: !held.flip};
    Object.assign(held, change);     // shows at once; the server's copy follows
    PalStage.SFX.play(pick("flip") ? "whoosh" : "pop");
    tap("style", Object.assign({piece: furnArmed.piece}, change)).then(out => { if (out && out.error && out.error.length > 8) tipFor(out.error); });
    buildRoomButtons();
    return;
  }
  if (pick("home")) { goHome(pick("home")); return; }
  if (pick("friend")) { PalStage.SFX.wake(); tap("go", {seat: +pick("friend")}).then(out => { if (out && out.error) tipFor(out.error); }); return; }
  if (pick("goroom")) { goToRoom(+pick("goroom")); return; }
  if (pick("plan")) { openPlan(); return; }
  if (pick("furn")) { furnArmed = furnArmed && !furnArmed.piece && furnArmed.key === pick("furn") ? null : {key: pick("furn")}; moving = false; buildRoomButtons(); return; }
  if (pick("moving")) { moving = !moving && !(furnArmed && furnArmed.piece); furnArmed = null; buildRoomButtons(); return; }
  if (pick("wallmode")) { if (furnArmed) furnArmed.wall = !furnArmed.wall; buildRoomButtons(); return; }
  if (pick("away")) { tap("unfurnish", {piece: +pick("away")}); furnArmed = null; buildRoomButtons(); return; }
  if (pick("look")) { PalStage.SFX.wake(); tap("look", {key: pick("look"), room: roomNow()}); return; }
  if (pick("prize")) {
    const item = S.hang.furniture[pick("prize")] || S.hang.walls[pick("prize")] || S.hang.floors[pick("prize")];
    tipFor(`Make your home a ${S.hang.levels[item.prize][0]} to win the ${item.name.toLowerCase()}!`, 5000);
    return;
  }
  if (pick("heart")) {
    tap("heart").then(out => {
      if (out && out.error) { tipFor(out.error); return; }
      PalStage.SFX.play("ding");
      tipFor(`❤️ You gave ${roomInfo.home.name}'s home a heart! That gives them coins and points.`, 5000);
    });
    return;
  }
  if (pick("code")) { openThing(pick("code")); return; }
  if (pick("pane")) {
    if (e.target.closest("[data-roomshop]")) shopTab = "room";
    if (e.target.closest("[data-lookshop]")) shopTab = "look";
    roomPane = pick("pane"); artArmed = furnArmed = buyArmed = null; moving = false; buildRoomButtons();
    $("roomButtons").scrollTop = 0; return;
  }
  if (pick("drawthing")) { drawFurniture(); return; }
  if (e.target.closest("[data-hidename]")) { hideMyName(); return; }
  if (e.target.closest("[data-nicksave]")) { saveNick(); return; }
  if (e.target.closest("[data-cardsave]")) { saveCard(); return; }
  if (pick("sew")) { sewPick = pick("sew") === "start" ? "pick" : null; buildRoomButtons(); return; }
  if (pick("sewkey")) { sewPick = pick("sewkey"); buildRoomButtons(); return; }
  if (pick("sewslot")) { sew(pick("sewslot")); return; }
  if (pick("sewbin")) { sewBin = !sewBin; buildRoomButtons(); return; }
  if (pick("unsew")) { unsew(pick("unsew")); return; }
  const pal = e.target.closest("[data-pal]");
  if (pal) { choosePal(pal.dataset.pal); return; }
  const art = e.target.closest("[data-art]");
  if (art) { artArmed = artArmed === art.dataset.art ? null : art.dataset.art; buildRoomButtons(); return; }
  const locked = e.target.closest("[data-locked]");
  if (locked) {
    const key = locked.dataset.locked;
    if (S.hang.catalog[key].price) { roomPane = "shop"; shopTab = ["ride", "back"].includes(S.hang.catalog[key].slot) ? "ride" : "wear"; buildRoomButtons(); }
    tryItOn(key);
    tipFor(howToGetLong(key), 5000);
    return;
  }
  const worn = e.target.closest("[data-wear]");
  if (worn) {
    const {wear: key, slot} = worn.dataset, wear = S.hang.wear, before = {...wear};
    if (wear[slot] === key) delete wear[slot]; else wear[slot] = key;
    PalStage.SFX.wake();
    buildRoomButtons();
    tap("wear", {slot, item: wear[slot] || null}).then(out => {
      if (out && out.ok) return;
      S.hang.wear = before;       // a game (or a moved-on screen) refused it: put it back
      tipFor((out && out.error && out.error.length > 3 && out.error !== "bad") ? out.error
             : "Couldn't change that right now. Try again.", 5000);
      if (roomPane === "me") buildRoomButtons();
    });
    return;
  }
  const b = e.target.closest("[data-tap]");
  if (!b) return;
  PalStage.SFX.wake();
  const {tap: what, name: word} = b.dataset;
  const request = what === "say" ? tap("say", {text: word}) : tap(what, {name: word});
  request.then(out => {
    if (!out || !out.error || out.error.length < 4) return;
    tipFor(out.error === "wait" ? "One moment! Let that finish." : out.error, 4500);
  });
});
async function saveNick() {           // 🏷️ the name friends see; empty goes back to the login name
  const out = await tap("nick", {name: $("nickName").value});
  if (!out || !out.ok) { $("nickMsg").textContent = out && out.error && out.error.length > 4 ? "🙈 " + out.error : "Couldn't save. Try again."; return; }
  S.hang.nick = out.nick;
  if (roomPane === "me") buildRoomButtons();
  PalStage.SFX.play("pop");
  tipFor(out.nick ? `🏷️ Friends now see you as ${out.nick}!` : "🏷️ Friends see your login name again.", 4500);
}
async function hideMyName() {
  const out = await tap("hidename", {on: !S.hang.hide_name});
  if (!out || !out.ok) return;
  S.hang.hide_name = out.on;
  if (roomPane === "me") buildRoomButtons();
}
$("palFollow").addEventListener("click", async () => {
  const out = await tap("buddies", {on: S.hang.buddies !== true});
  if (!out || !out.ok) return;
  S.hang.buddies = out.on;
  paintPalStrip();
});
// Prop hunt: your pal turns into a still picture with no face and no name, so friends have to find you.
let propOn = false;
$("palProp").addEventListener("click", async () => {
  const out = await tap("prop", {on: !propOn});
  if (!out || !out.ok) return;
  propOn = out.on;
  $("palProp").setAttribute("aria-pressed", propOn);
  $("palProp").textContent = propOn ? "🙂 Be me again" : "🪑 Be a prop";
  tipFor(propOn ? "You're a prop! No face, no name. Stay still so friends have to find you." : "You're you again!", 5000);
});
$("palSwitch").addEventListener("click", () => { roomPane = "me"; artArmed = null; buildRoomButtons(); $("roomButtons").scrollTop = 0; });
$("myMove").addEventListener("click", pressMyMove);
$("nextMission").addEventListener("click", goCode);
$("pipQuest").addEventListener("click", openPipQuest);
document.addEventListener("click", e => {
  const q = e.target.closest("[data-quest]");
  if (!q) return;
  if (q.dataset.quest === "open") openPipQuest();
  else if (q.dataset.quest === "go") { $("questCard").hidden = true; goCode(); }
  else if (q.dataset.quest === "quiz") openQuiz();
  else $("questCard").hidden = true;
});
$("clapGo").addEventListener("click", () => { if (clapFor !== null) tap("clap", {seat: clapFor}); });
$("roomButtons").addEventListener("click", e => { if (e.target.closest("[data-go-code]")) goCode(); if (e.target.closest("[data-go-chest]")) goToChest(); });     // the ⭐ job's way to the missions
$("roomCanvas").addEventListener("click", async e => {
  const r = $("roomCanvas").getBoundingClientRect(), mine = myMember();
  const x = roomStage.state.camX + (e.clientX - r.left) / r.width * PalStage.W, y = (e.clientY - r.top) / r.height * PalStage.H;
  if (!mine) return;
  PalStage.SFX.wake();
  if (inRound()) {
    if (propClick(x, y)) return;
    const cover = PalHang.coverAt(roomInfo.cover, x, y);
    if (cover && currentGame().kind === "hide") chooseGameCover(cover.key);
    else {
      gamePendingCover = null;
      walkTo(Math.max(8, Math.min(632, x)), PalStage.depthAt(y));
    }
    return;
  }
  if (fishing && fishing.bitten) { reelIn(); return; }
  fishing = null;
  if (!atHome() && PalHang.muralAt(roomStage.state.places, x, y)) {     // click the wall itself to open the mural
    roomPane = "mural"; artArmed = furnArmed = buyArmed = null; moving = false; muralWhoMode = false;
    PalStage.SFX.wake();
    buildRoomButtons(); $("roomButtons").scrollTop = 0;
    tipFor("🖼️ The class mural! Pick a colour, then tap a square.", 5000);
    return;
  }
  const museum = !atHome() && !artArmed && PalHang.museumAt(roomStage.state.places, x, y), inFront = museum && palAt(x, y);
  if (museum && !(inFront && !inFront.me)) {      // 🏛️ a frame on the wall, or the easel (a friend in front of it gets the high five)
    PalStage.SFX.wake();
    const wall = roomStage.state.museum || [], w = museum.slot !== undefined ? wall[museum.slot] : null;
    if (museum.easel) walkTo(museum.x, museum.y);
    if (w) openStudio("museum", w.key);
    else openStudio("paint");
    return;
  }
  const artEasel = !atHome() && !artArmed && PalHang.artEaselAt(roomStage.state.places, x, y), atEasel = artEasel && palAt(x, y);
  if (artEasel && !(atEasel && !atEasel.me)) {    // 🎨 an easel in Art Park: walk up to it and paint
    PalStage.SFX.wake();
    walkTo(artEasel.x, artEasel.y);
    openStudio("paint");
    return;
  }
  const stall = !atHome() && !artArmed && PalHang.marketAt(roomStage.state.places, x, y), atStall = stall && palAt(x, y);
  if (stall && !(atStall && !atStall.me)) {        // 🛒 a stall: walk up to it, and see what's for sale (a friend in front of it gets the high five)
    PalStage.SFX.wake();
    walkTo(stall.x, .62);         // a step in front of it, so a pal never stands over what's on the counter
    mkOpenMarket(stall.slot);
    return;
  }
  const depth = Math.round(PalStage.depthAt(y) * 100) / 100;
  if (artArmed) {
    const key = artArmed;
    artArmed = null;
    buildRoomButtons();
    tap("place", {key, x: Math.round(Math.max(8, Math.min(worldEnd(), x))), y: depth}).then(out => { if (out && out.error && out.error.length > 8) tipFor(out.error); });
    return;
  }
  if (furnArmed && myHome()) {
    const {key, piece} = furnArmed, furnArmed0 = furnArmed;
    if (PalHang.roomAtSlot(roomInfo.home, Math.floor(x / PalStage.W)) < 0) return;
    furnArmed = null;
    buildRoomButtons();
    // 🎨 a painting goes up on the wall, where the click was; everything else stands on the floor
    const hung = isPaintingKey(key) || !!furnArmed0.wall;
    furnish(Object.assign(piece ? {piece} : {key}, {x: Math.round(Math.max(16, Math.min(worldEnd() - 8, x))), y: hung ? PalHang.wallLevel(y) : depth}, furnArmed0.wall && !isPaintingKey(key) ? {wall: true} : {}));
    return;
  }
  if (moving && myHome()) {     // ✋ picks a thing up, to put it down somewhere else
    const thing = PalHang.furnitureAt(roomInfo.home, x, y);
    if (thing) {
      furnArmed = {key: thing.key, piece: thing.id, wall: !!thing.onwall};
      PalStage.SFX.play("click");
      tipFor(`Got it: ${(S.hang.furniture[thing.key] || thing).name}! Click the ${thing.pic || thing.onwall ? "wall to hang it" : "floor to put it down"}. For another room, press that room in 🚪 Your rooms first.`, 6000);
      buildRoomButtons();
      $("roomButtons").scrollTop = 0;     // 🎨 paint, size and flip are at the top
      return;
    }
  }
  if (atHome() && PalHang.doorAt(roomInfo.home, x, y)) { goIsland({}); return; }      // 🏝️ out the front door onto the island
  if (onIsland() && islandClick(x, y)) return;
  const stairs = atHome() && PalHang.stairsAt(roomInfo.home, x, y);
  if (stairs) { climb({way: stairs}); return; }
  const secret = atHome() ? PalHang.secretAt(roomInfo.home, x, y) : -1;
  if (secret >= 0) { secretAsk(secret); return; }
  const dirt = atHome() && PalHang.digAt(roomInfo.home, x, y);
  if (dirt) { dig(dirt); return; }
  const chestHere = !atHome() && PalHang.chestAt(roomStage.state.places, x, depth, S.hang.chests);
  if (!mkGiveArmed() && !chestHere && clickBolt(x, y, palAt(x, y))) return;      // 🤖 (a Bolt standing by a chest doesn't steal the chest's click)
  chestWanted = chestHere ? chestHere.place : null;     // a click on a chest asks for it; a click anywhere else walks past chests
  const pier = !atHome() && PalHang.fishAt(roomStage.state.places, x, y);
  const front = pier && palAt(x, y);
  if (pier && (!front || front.me)) {
    fishing = {walk: pier};
    walkTo(pier.x, pier.y);
    tipFor("🎣 Walking to the pier...");
    return;
  }
  const hit = palAt(x, y);
  const pet = !mkGiveArmed() && petAt(x, y);     // 🐾 a click on a pet pats it, unless a pal stands in front of it
  if (pet && (!hit || hit.y <= pet.y)) {
    if (pet.homePet) roomStage.patHomePet(pet); else tap("pet", {do: "pat", seat: pet.petOf.seat});
    return;
  }
  const thing = roomPane !== "art" && thingAt(x, y);
  // A friend under the click is a high-five, even if a coded drawing is under them.
  if (thing && !(hit && !hit.me)) { pokeThing(thing); return; }
  const cave = !atHome() && roomStage.state.cave && PalHang.caveAt(roomStage.state.places, x, y);
  if (cave && !(hit && !hit.me)) { clickCave(cave, mine); return; }
  if (!atHome() && !(hit && !hit.me) && Quest.parkClick(x, y)) return;        // 🎢
  const snowy = !atHome() && PalHang.villageAt(roomStage.state.places, x, y);
  if (snowy && !hit) { clickVillage(snowy, mine); return; }
  if (roomPane === "art") {
    const own = roomStage.state.placed.find(p => p.mine && Math.abs(x - p.x) < 22 && y > PalStage.groundOf(p) - 44 && y < PalStage.groundOf(p) + 6);
    if (own) { tap("unplace", {piece: own.id}); return; }
  }
  const places = roomStage.state.places, seat = PalHang.seatAt(places, x, y);
  const piece = atHome() && PalHang.furnitureAt(roomInfo.home, x, y), pieceToy = piece && (piece.art || piece.pic ? "admire" : (S.hang.furniture[piece.key] || {}).toy);
  if (piece && piece.pic) tipFor(`🖼️ “${piece.name}”`, 3000);       // a painting: the pal walks up to the wall and looks
  const toy = PalHang.toyAt(places, x, y) || (pieceToy ? {x: piece.x, y: piece.pic || piece.onwall ? .04 : piece.y, fx: pieceToy} : null);     // at home, the things are toys
  if (hit && hit.me && !seat && !toy && !chestHere) { tap("move", {name: "jump"}); return; }     // a chest under the click wins over your own pal
  if (hit && !hit.me && mkGiveArmed()) { mkClickPal(hit.seat); return; }     // ✏️ giving something: a click on a friend gives it
  // 🚂 A click on a friend driving the Code train (or riding in it) hops you into a car at the back.
  // (null when it isn't one: a false here once sent a hop for every click with your own pal under it)
  const train = hit && !hit.me ? ((hit.rest || "").startsWith("train:") ? +hit.rest.slice(6) : !hit.rest && hit.wear && hit.wear.ride === "codetrain" ? hit.seat : null) : null;
  if (train != null && mine.rest !== "train:" + train) {
    const out = await tap("hop", {seat: train});
    if (out) tipFor(out.ok ? "🚂 All aboard! Click the ground to get off." : out.error);
    return;
  }
  if (hit && !hit.me) {
    const out = await tap("five", {seat: hit.seat});
    if (out && out.badges && out.badges.length) showRewards({badges: out.badges});
    if (out && out.ok) showFriendCard(hit);          // 🗂️ their card, even when the high-five wins a trophy too
    return;
  }
  if (seat) {     // friends on the same bench sit side by side
    tap("rest", {name: "sit", x: Math.max(8, Math.min(worldEnd(), seat.x + (seat.part ? 0 : (mine.seat % 5 - 2) * 9))), y: seat.y});
    if (seat.part) tipFor(`🎭 You are the ${seat.part}! Press 💬 Say for words to play your part.`, 6000);
    return;
  }
  if (toy && (toy.fx === "hoop" || toy.fx === "fetch")) { petParkToy(toy, mine); return; }     // 🐾 Pet Park: your pet plays
  if (toy) { playToyHere(toy); return; }
  const through = !hit && edgeWalk(x);
  if (through) { walkTo(through, y < PalStage.GROUND_TOP - 8 ? mine.ty : PalStage.depthAt(y)); return; }
  walkTo(Math.max(8, Math.min(worldEnd(), x)), y < PalStage.GROUND_TOP - 8 ? mine.ty : PalStage.depthAt(y));
});
// ⌨️ Arrow keys or W A S D walk. The letters only count when nothing is being typed or painted:
// not in a text box, not with Ctrl (Ctrl+S, Ctrl+D), and not while a sheet like 🎨 the studio is open.
const WALK_KEYS = {ArrowLeft: "left", ArrowRight: "right", ArrowUp: "up", ArrowDown: "down", a: "left", d: "right", w: "up", s: "down"};
addEventListener("keydown", e => {
  const way = WALK_KEYS[e.key.length === 1 ? e.key.toLowerCase() : e.key];
  if ($("hangView").hidden || !way || e.target.matches("input, textarea, select, [contenteditable]")) return;
  if (e.key.length === 1 && (e.ctrlKey || e.metaKey || e.altKey || document.querySelector(".sheet:not([hidden])") || studioIsOpen())) return;
  const mine = myMember();
  if (!mine) return;
  e.preventDefault();
  gamePendingCover = null;
  fishing = null;
  const dx = {left: -26, right: 26}[way] || 0, dy = {up: -.25, down: .25}[way] || 0;
  // Step from where the pal is, not where it is headed, so letting go of the key stops it.
  walkTo(Math.max(8, Math.min(worldEnd(), mine.x + dx)), Math.max(0, Math.min(1, mine.y + dy)));
});
$("roomType").addEventListener("submit", e => {
  e.preventDefault();
  const text = $("roomWords").value.trim();
  if (!text) return;
  $("roomWords").value = "";
  tap("say", {text});
});
addEventListener("pagehide", () => {
  if (!stopRoom) return;
  // A reload looks like a closed tab here. During a class moment, let the server's
  // 14-second quiet timeout decide: reloading must not cancel a wedding, a birthday
  // or an open house, and must not drop a player out of a game.
  const busy = roomInfo && (roomInfo.wedding || roomInfo.birthday || roomInfo.openhouse ||
    roomInfo.house_invite || (roomInfo.game && roomInfo.game.phase !== "results"));
  if (busy) return;
  navigator.sendBeacon("/pixel/room/do", new Blob([JSON.stringify({id: me, what: "leave"})], {type: "application/json"}));
});

// ---- Things you drew, with code -------------------------------------------------------------
// Any drawing can have a program. Put it out (🖼️ Art) and anyone who clicks it runs on_click.
const THING_IDEAS = {
  "🦘 Bouncy": 'def on_click():\n    jump()\n    sound("boing")\n    say("Hooray!")\n',
  "💡 Light switch": 'def on_click():\n    if clicks() % 2 == 1:\n        pose(2)\n        sound("ding")\n    else:\n        pose(1)\n        sound("pop")\n',
  "🎉 Party": 'def on_click():\n    spin()\n    for i in range(3):\n        jump()\n    confetti()\n    sound("tada")\n',
  "🎲 Surprise": 'def on_click():\n    pick = randint(1, 3)\n    if pick == 1:\n        hearts()\n    elif pick == 2:\n        stars()\n    else:\n        shake()\n',
  "👻 Peekaboo": 'def on_click():\n    hide()\n    wait(2)\n    appear()\n    sound("pop")\n',
  "🎈 Grow": 'def on_click():\n    if clicks() < 3:\n        grow()\n    else:\n        shrink()\n        shrink()\n',
};
let thingKey = null, thingClicks = 0, thingStage = null, thingSaved = "";
function thingTiles() {
  const pics = finishedDrawings();
  if (!pics.length) return "";
  return `<h4>💻 Code your drawings</h4><p class="me-note">Give a drawing code, then put it out. Anyone who clicks it makes it go!</p>` + pics.map(d =>
    `<button data-code="${esc(d.key)}"><canvas data-artpic="${esc(d.key)}"></canvas>${esc(d.title || "Drawing")}<small>${S.hang.things[d.key] ? "✨ Has code" : "+ Add code"}</small></button>`).join("");
}
// ✏️ A home thing from Make ("mk:" keys) keeps its code on itself, so it goes with it as a present.
const thingMade = () => /^mk:/.test(thingKey || "") ? madeThing(thingKey) : null;
const thingPal = () => { const t = thingMade(); return t ? PalStage.madePal(t.art) : shelfList.find(p => p.key === thingKey); };
function openThing(key) {
  const made = /^mk:/.test(key) ? madeThing(key) : null, d = made || shelfList.find(p => p.key === key);
  if (!d) return;
  thingKey = key;
  thingSaved = (made ? made.code : S.hang.things[key]) || "";
  $("thingTitle").textContent = `💻 Code: ${made ? made.name : d.title || "My drawing"}`;
  $("thingCode").value = thingSaved || S.hang.thing_start;
  $("thingError").textContent = "";
  $("thingChips").innerHTML = Object.values(S.hang.thing_usage).map(u => `<button class="chip" data-put="${esc(u)}">${esc(u)}</button>`).join("");
  $("thingIdeas").innerHTML = Object.keys(THING_IDEAS).map(name => `<button class="btn" data-idea="${esc(name)}">${esc(name)}</button>`).join("");
  $("thingSheet").hidden = false;
  if (!thingStage) thingStage = PalStage.create($("thingCanvas"), $("thingHost"));
  thingAgain();
  $("thingCode").focus();
}
function thingAgain() {
  thingClicks = 0;
  $("thingClicks").textContent = "";
  thingStage.fresh();
  thingStage.setPal(thingPal());
}
async function thingTry() {
  PalStage.SFX.wake();
  thingClicks += 1;
  const out = await post("/pixel/thing/try", {id: me, key: thingKey, code: $("thingCode").value, clicks: thingClicks}).catch(() => null);
  if (!out || out.error) {
    thingClicks -= 1;
    $("thingError").textContent = out ? "🐞 " + out.error : "Couldn't reach the computer. Try again.";
    return;
  }
  const said = out.steps.filter(s => s.do === "say" && !Object.values(S.room_words).flat().includes(s.text));
  $("thingError").textContent = said.length && !(roomInfo && roomInfo.words) ? "💬 Friends see your own words when your teacher turns on typing. Words from 💬 Say always show." : "";
  $("thingClicks").textContent = `Clicks: ${thingClicks}`;
  thingStage.play(out.steps);
}
async function thingSave() {
  const code = $("thingCode").value;
  const made = thingMade();
  const out = await post(made ? "/pixel/made/code" : "/pixel/thing/save", {id: me, key: thingKey, code}).catch(() => null);
  if (!out || !out.ok) { $("thingError").textContent = "Couldn't save. Try again."; return false; }
  thingSaved = code;
  if (made) { if (code.trim()) made.code = code; else delete made.code; }
  else if (code.trim()) S.hang.things[thingKey] = code; else delete S.hang.things[thingKey];
  return true;
}
async function closeThing() {
  const changed = $("thingCode").value !== (thingSaved || S.hang.thing_start);
  if (changed && !(await thingSave())) return;
  $("thingSheet").hidden = true;
  if (thingStage) thingStage.fresh();
  const made = thingMade(), has = made ? made.code : S.hang.things[thingKey];
  if (changed) tipFor(!has ? "Code taken off." : made ? "💾 Saved! Put it in your home, then click it." : "💾 Saved! Put it out from 🖼️ Art, then click it.");
  buildRoomButtons();
}
$("thingTry").addEventListener("click", thingTry);
$("thingAgain").addEventListener("click", thingAgain);
$("thingSave").addEventListener("click", async () => {
  if (await thingSave()) { $("thingError").textContent = "✔ Saved! Click it in the Hang out to see it go."; PalStage.SFX.play("ding"); }
});
$("closeThing").addEventListener("click", closeThing);
$("thingSheet").addEventListener("click", e => {
  const put = e.target.closest("[data-put]"), idea = e.target.closest("[data-idea]");
  const box = $("thingCode");
  if (put) {
    const at = box.selectionStart, lineStart = box.value.lastIndexOf("\n", at - 1) + 1;
    const blank = !box.value.slice(lineStart, at).trim();
    const text = (blank && at === lineStart ? "    " : "") + put.dataset.put;
    box.setRangeText(text, at, box.selectionEnd, "end");
    box.focus();
  } else if (idea) {
    box.value = THING_IDEAS[idea.dataset.idea];
    $("thingError").textContent = idea.dataset.idea.includes("Light") ? "💡 This one needs 2 frames: draw the second one in 🎨 Draw with + Copy frame." : "";
    thingAgain();
  }
});
// Tab puts in 4 spaces, and Enter after a : starts the next line 4 spaces further in.
$("thingCode").addEventListener("keydown", e => {
  const box = e.target, at = box.selectionStart;
  if (e.key === "Tab") { e.preventDefault(); box.setRangeText("    ", at, box.selectionEnd, "end"); }
  else if (e.key === "Enter") {
    const line = box.value.slice(box.value.lastIndexOf("\n", at - 1) + 1, at);
    const indent = line.match(/^ */)[0] + (line.trimEnd().endsWith(":") ? "    " : "");
    e.preventDefault();
    box.setRangeText("\n" + indent, at, box.selectionEnd, "end");
  }
});
/** The coded thing at this spot in the Hang out, if there is one. */
function thingAt(x, y) {
  return ((roomStage && roomStage.state.placed) || []).slice().reverse().find(p => {
    const big = ([1, 1.35, 1.7][p.size - 1] || 1) * PalStage.scaleAt(p.y), base = PalStage.groundOf(p);
    return p.coded && Math.abs(x - p.x) < 22 * big && y > base - 46 * big && y < base + 6;
  });
}
// 🐾 In the Pet Park, the hoop and the ball pile are for pets: walk over, and your pet hops through or fetches.
function petParkToy(toy, mine) {
  if (!mine.pet) {
    tipFor(myPets().length ? "🐾 Take a pet out in 🐾 Pets, then come and play!" : myEggs().length ? "🥚 Hatch your egg in 🐾 Pets, then bring your pet to play!" : "🐾 Get an egg in 🐾 Pets, then bring your pet to play!", 6000);
    return;
  }
  // At the hoop, the pal waits in front of it and off to the side, so everyone sees the pet go through.
  walkTo(toy.x + (toy.fx === "hoop" ? -46 : -26), Math.min(1, toy.y + (toy.fx === "hoop" ? .45 : .12)));
  setTimeout(() => tap("pet", toy.fx === "hoop" ? {do: "trick", name: "hop", at: toy.x, deep: toy.y} : {do: "trick", name: "fetch"}), 900);
  tipFor(toy.fx === "hoop" ? `🐾 Hup! ${mine.pet.name} jumps through the hoop!` : `🎾 ${mine.pet.name} fetches a ball!`, 3500);
}
async function pokeThing(th) {
  const out = await tap("poke", {piece: th.id});
  if (out && out.error && out.error.length > 8) tipFor("🐞 " + out.error, 6000);
}
async function drawFurniture() {
  await showView("draw");
  await openShelf();
  $("furnStart").scrollIntoView({block: "start"});
}

// ---- ❄️ The Snow Village: presents to find, a snowman to roll together, and the class tree --------------
let myOrnament = null, treeNear = false, snowWalk = false, villageHello = false;
const winterOn = () => !!(S.hang.winter && S.hang.winter.on);
function lookForWinter(mine) {
  if (!winterOn()) { roomStage.state.presents = null; return; }
  const st = roomStage.state, places = st.places || ["park"];
  st.presents = S.hang.winter.presents;
  const i = PalHang.presentAt(places, mine.x, mine.y, st.presents);
  if (i >= 0) {
    st.presents[i].found = true;
    tap("present", {i}).then(out => {
      if (!out || !out.ok || out.coins === undefined) return;      // found already
      S.hang.winter.count = out.count;
      PalStage.SFX.play("gift");
      banner(`🎁 You found a present!<small>${out.found} of ${out.of} today${out.coins ? ` · +${out.coins} 🪙` : ""}</small>`, 3500);
      if (S.hang.progress) S.hang.progress.presents = out.count;
    });
  }
  const v = places.indexOf("village"), near = v >= 0 && Math.abs(mine.x - v * PalStage.W - 92) < 30 && mine.y < .45;
  if (!near && treeNear && roomPane === "tree") {     // walking away puts the usual buttons back
    roomPane = "do"; artArmed = furnArmed = buyArmed = null;
    buildRoomButtons();
    tipFor("Walk back to the tree to hang a drawing.", 3500);
  }
  if (near && !treeNear) {
    roomPane = "tree"; artArmed = furnArmed = buyArmed = null;
    buildRoomButtons();
    PalStage.SFX.play("ding");
  }
  treeNear = near;
  if (snowWalk && v >= 0 && Math.abs(mine.x - v * PalStage.W - 238) < 40 && Math.abs(mine.x - mine.tx) < 3) { snowWalk = false; rollSnowball(); }
  if (!villageHello && v >= 0) {           // once a winter on each computer: where the Snow Village is
    villageHello = true;
    const key = "pixelXmasHello:" + me + ":" + new Date().getFullYear();
    try { if (!localStorage.getItem(key)) { localStorage.setItem(key, "1"); setTimeout(() => banner("🎄 Christmas is here!<small>🎅 Santa's workshop is on the 🗺️ Map. The 🛍️ Shop has a Christmas shelf!</small>", 6000, true), 8000); } } catch (_) {}
  }
}
function clickVillage(spot, mine) {
  if (spot.what === "tree") {
    walkTo(spot.x + (mine.x < spot.x ? -24 : 24), spot.y);
    roomPane = "tree"; buildRoomButtons();
    return;
  }
  if (Math.abs(mine.x - spot.x) < 40) { rollSnowball(); return; }
  snowWalk = true;
  walkTo(spot.x + (mine.x < spot.x ? -22 : 22), spot.y);
  tipFor("⛄ Walking to the snowman...");
}
async function rollSnowball() {
  PalStage.SFX.wake();
  const out = await tap("snowball");
  if (!out || out.error === "wait") return;
  if (out.error) { tipFor(out.error); return; }
  PalStage.SFX.play("pop");
  if (S.hang.progress) S.hang.progress.snowballs = out.snowballs;
  if (!out.done) tipFor("⛄ You rolled a snowball! Click the snowman again to roll another.");
}
// At the top of Games while the Snow Village is open: what there is to do in it today.
function winterCard() {
  if (!winterOn()) return "";
  const found = S.hang.winter.presents.filter(p => p.found).length, man = (roomStage && roomStage.state.snowman) || {balls: 0, need: 30};
  return `<div class="jobs winter"><h4>❄️ Snow Village <small>open until 31 December</small></h4>
    <p class="job${found === S.hang.winter.presents.length ? " done" : ""}"><span>🎁</span>Presents found today <b>${found}/${S.hang.winter.presents.length}</b></p>
    <p class="job"><span>⛄</span>Class snowman <b>${man.balls}/${man.need}</b></p>
    <p class="job"><span>🎄</span>Hang a drawing on the class tree${myOrnament ? " ✅" : ""}<button class="job-go" data-go-village="1">❄️ Take me</button></p>
    ${calendarRow()}</div>`;
}
/** 📅 The winter calendar: a door a day, opened by winning a mission star that day. */
function calendarRow() {
  const w = S.hang.winter, prizes = w.door_prizes || {};
  if (!w.of) return "";
  const doors = Array.from({length: w.of}, (_, i) => {
    const n = i + 1, open = n <= w.doors, prize = prizes[n];
    return `<span class="door${open ? " open" : ""}${prize ? " prize" : ""}" title="Door ${n}${prize ? ": " + esc(prize) : ": 🪙"}">${open ? (prize ? "🎁" : "🪙") : n}</span>`;
  }).join("");
  return `<p class="job${w.door_today ? " done" : ""}"><span>📅</span>Winter calendar <b>${w.doors}/${w.of}</b></p>
    <div class="doors">${doors}</div>
    <p class="me-note">${w.door_today ? "Today's door is open! Come back on another day for the next one." : "Win a star on any mission today to open the next door."}</p>`;
}
function buildTreePane(box) {
  const pics = finishedDrawings(), tree = (roomStage && roomStage.state.tree) || [];
  box.classList.add("me-pane");
  if (!winterOn()) { box.innerHTML = `<p class="me-note">The Snow Village is closed until next winter.</p>`; return; }
  box.innerHTML = `<h4>🎄 The class tree <small>· ${tree.length} drawing${tree.length === 1 ? "" : "s"} on it</small></h4>
    <p class="me-note">${myOrnament ? "Your drawing is on the tree! Pick another to swap it." : "Hang one of your drawings on the tree, for everyone to see!"}${tree.length < 10 ? ` The star on top lights up at 10.` : " ⭐ The star is lit!"}</p>` +
    (pics.length ? pics.map(d => `<button data-ornament="${esc(d.key)}" aria-pressed="${myOrnament === d.key}"><canvas data-treepic="${esc(d.key)}"></canvas>${esc(d.title || "My drawing")}</button>`).join("")
      : `<p class="me-note">Draw something first in ✏️ Draw. Then come back!</p>`) +
    `<p class="me-note">⛄ Click the snowman to roll a snowball. Everyone rolls the same one!<br>🎁 Find today's presents: one in each place.</p>`;
  box.querySelectorAll("[data-treepic]").forEach(cv => drawingInto(cv, pics.find(p => p.key === cv.dataset.treepic)));
}
$("roomButtons").addEventListener("click", async e => {
  const b = e.target.closest("[data-ornament]");
  if (b) {
    PalStage.SFX.wake();
    const out = await tap("ornament", {key: b.dataset.ornament});
    if (!out || !out.ok) { tipFor("Couldn't hang it. Please try again."); return; }
    myOrnament = b.dataset.ornament;
    PalStage.SFX.play("gift");
    tipFor("🎄 Your drawing is on the class tree!", 4000);
    buildRoomButtons();
  } else if (e.target.closest("[data-go-village]")) {
    PalStage.SFX.wake();
    tap("go", {name: "village"}).then(out => { if (out && out.error) tipFor(out.error); });
  }
});
