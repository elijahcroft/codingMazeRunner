// Pixel Pals: the Code tab. Students write Python, the server runs
// it and sends back a list of steps, and the stage plays them while the line
// that made each step lights up. It all sits on top of pixel_studio.js.
"use strict";

const StageSFX = PalStage.SFX;
let S = null;              // /pixel/state
let mode = null;           // the open mission's key
let view = null;           // the open mission, from /pixel/level
let stage = null;
let running = false, runTicket = 0;

function get(url) { return fetch(url).then(r => r.json()); }

// ---- 📶 The class computer isn't answering (Wi-Fi, or the server restarting) -----------------
// Every tab asks it for things, so any answer or failure says which. In the Hang out the world would
// just stop, with nothing to say why; the page keeps trying and says when it's back.
const askServer = window.fetch.bind(window);
let lostTimer = 0, lostNow = false;
function serverLost() {
  if (lostTimer || lostNow) return;
  lostTimer = setTimeout(() => {              // a blip of a couple of seconds isn't worth saying
    lostTimer = 0;
    lostNow = true;
    $("lost").className = "";
    $("lost").textContent = "📶 Can't reach the class computer. Keep this page open. Trying again...";
    $("lost").hidden = false;
    tryServer();
  }, 2500);
}
function serverBack() {
  clearTimeout(lostTimer);
  lostTimer = 0;
  if (!lostNow) return;
  lostNow = false;
  $("lost").className = "back";
  $("lost").textContent = "✓ We're back!";
  setTimeout(() => { if (!lostNow) $("lost").hidden = true; }, 3000);
}
function tryServer() {
  if (lostNow) askServer("/pixel/rush").then(serverBack, () => setTimeout(tryServer, 3000));
}
window.fetch = (...args) => askServer(...args).then(r => { serverBack(); return r; }, e => {
  if (e.name !== "AbortError") serverLost();
  throw e;
});
addEventListener("offline", serverLost);
// Two spaces on each side of something mark it as code to copy.
function fmt(text) {
  return esc(text).split(/ {2}/).map((part, i) => i % 2 ? `<code>${part}</code>` : part).join(" ")
    .replace(/<\/code> ([.,?!:])/g, "</code>$1");
}
function codeKey(key) { return `pixelCode:${me}:${key}`; }

// ---- Words for every command, shown on chips and in All words ------------------------
const WORDS = {
  wave: "Waves its arm.", dance: "Dances with every part it has.", cheer: "Throws its arms up and jumps.",
  feel: "Changes its face: happy, sad, surprised, angry, sleepy, silly, cool or calm.",
  say: "Your pal says it in a speech bubble.", right: "Walks right. The number is how many spots.",
  left: "Walks left. The number is how many spots.", jump: "Jumps once.", spin: "Spins round.",
  wait: "Waits a moment. Bigger numbers wait longer.",
  hearts: "Hearts float up.", stars: "Stars float up.", confetti: "Confetti falls everywhere.",
  grow: "Gets bigger.", shrink: "Gets smaller again.", shake: "Wobbles like a jelly.",
  look: "Moves its eyes: left, right, up, down or front.",
  clicks: "How many times your pal has been clicked so far: 1, then 2, then 3...",
  x: "The spot your pal is on, from 0 at the left to 10 at the right.",
  put: "Puts a thing on a spot: a star, gem, cake or ball. Spots go from 0 to 10.",
  take: "Picks up the thing your pal is standing on.",
  touching: "True if your pal is standing on that thing, like a star.",
  scene: "Changes the place: stage, wedding, park, beach, night, snowy, candy, space or castle.",
  sound: "Plays a sound: ding, boing, pop, tada, meow, drum, whoosh or yay.",
  note: "Sings a note: C, D, E, F, G, A, B, the high C2, or rest. A second number is how many beats.",
  wear: "Puts something on your pal for this show, like a crown. wear(\"none\") takes it off. It is pretend.",
  rain: "Rain falls.", snow: "Snow falls.",
  friend: "Brings a friend on stage: cat, bunny, kid or bean.", friend_say: "Your friend says something.",
  friend_jump: "Your friend jumps.", bye: "Your friend goes off stage.",
  hide: "Your pal disappears.", appear: "Your pal comes back.",
  pet: "Brings a pet on stage, like puppy, kitten, bunny, frog, panda or unicorn. pet(\"none\") sends it home. It is pretend.",
  pet_trick: "Your pet does a trick: hop, spin, love, nap or fetch.",
};
const SAMPLE = {pet: 'pet("puppy")', pet_trick: 'pet_trick("hop")', scene: 'scene("beach")', sound: 'sound("tada")', note: 'note("C", 2)', friend: 'friend("cat")', friend_say: 'friend_say("Hi!")', say: 'say("Hello!")', right: "right(3)", left: "left(3)", wait: "wait(2)", feel: 'feel("happy")', look: 'look("left")', put: 'put("star", 8)', take: 'take("star")', touching: 'touching("star")'};
const sample = name => SAMPLE[name] || name + "()";
// Commands whose word in quotes isn't easy to guess get a button for every choice. Tap one to write that line.
const CHOICES = {
  pet_trick: [["hop", "🦘 hop"], ["spin", "🌀 spin"], ["fetch", "🎾 fetch"], ["nap", "💤 nap"], ["love", "💕 love = hug"]],
};
// A word in the job that matches a choice gets the same picture, so the two are easy to link up.
const JOB_PICS = [[/\b(hugs?)\b/gi, "$1 💕"]];
const jobFmt = text => JOB_PICS.reduce((t, [re, to]) => t.replace(re, to), fmt(text));
const PYTHON = {
  for: ["for loop", "for i in range(3):\n    ", "Repeats the lines pushed in under it."],
  list: ["list", 'for name in ["Ana", "Ben"]:\n    ', "Visits each thing in the [ ] list, one at a time."],
  variable: ["variable", 'name = "Luna"', "A name tag that keeps a word or a number."],
  fstring: ["f-string", 'say(f"{name}!")', "Puts a variable inside the words, in { } brackets."],
  fsmath: ["sum in { }", 'say(f"{a + b}")', "Python works out the sum inside the { }, then says the answer."],
  replace: [".replace()", 'word.replace("c", "h")', "Makes a new word with one letter swapped for another."],
  split: [".split()", "line.split()", "Cuts a sentence at each space into a list of words."],
  sum: ["sum()", "sum(coins)", "Adds up every number in a list."],
  maxlist: ["max() / min()", "max(heights)", "max finds the biggest in a list, min the smallest."],
  sorted: ["sorted()", "sorted(names)", "A new list in order: A to Z, or small to big."],
  default: ["default", "def hop(times=2):\n    ", "If no number is given, times is 2."],
  tryexcept: ["try / except", "try:\n    n = int(age)\nexcept ValueError:\n    ", "Try something. If it goes wrong, do the except part instead."],
  whiletrue: ["while True", "while True:\n    ", "Goes round and round until a break."],
  classdef: ["class", "class Pet:\n    def __init__(self, name):\n        self.name = name", "A plan for a new kind of thing. __init__ runs when you make one."],
  selfx: ["self.name", "self.name = name", "Each thing keeps its own name on self."],
  method: ["method", "def hello(self):\n    ", "A command that every thing from the class has."],
  def: ["def", "def my_move():\n    ", "Makes a new command. The lines pushed in under it are what it does."],
  if: ["if", "if i == 3:\n    ", "Only runs the lines pushed in under it when the answer is yes."],
  click: ["on click", "def on_click():\n    ", "Makes your pal wait for a click. The lines pushed in under it run every time it's clicked."],
  while: ["while loop", "while x() < 10:\n    ", "Goes round and round as long as its question is yes."],
  else: ["else", "else:\n    ", "Goes under an if, lined up with it. Its lines run when the if's answer is no."],
  random: ["surprise", 'mood = choice(["happy", "silly"])', "choice() picks one thing from a list by surprise. randint(1, 6) picks a number from 1 to 6."],
  len: ["len()", "len(snacks)", "How many things are on a list, or how many letters are in a word."],
  append: [".append()", 'guests.append("Ben")', "Adds one more thing to the end of a list."],
  index: ["[0] and [-1]", "moods[0]", "One thing from a list, or one letter from a word, by its position. [0] is the first, [-1] is the last."],
  word: ["words", 'name = "Luna"', "A word goes in quotes. Keep it in a variable, and * repeats it: name * 3 is LunaLunaLuna."],
  letters: ["for each letter", "for letter in word:\n    ", "Visits each letter in a word, one at a time, like a list."],
  change: ["+=", "points += 2", "Changes a number variable: adds to what it already is."],
  elif: ["elif", "elif roll >= 4:\n    ", "Goes after an if, lined up with it. Asks a second question when the first answer was no."],
  param: ["def with a number", "def hop(n):\n    ", "Makes a command that takes a number. n is whatever goes in its ( )."],
  nested: ["loop in a loop", "for i in range(3):\n    for j in range(2):\n        ", "A loop pushed in under another loop. The inside loop runs all the way through each time the outside loop goes round."],
  return: ["return", "return n * 2", "Hands a value back out of a def, so say(double(3)) can use it."],
  and: ["and", "if n > 3 and n < 7:\n    ", "Asks two questions at once. Both have to be yes."],
  or: ["or", 'if animal == "cat" or animal == "dog":\n    ', "Asks two questions at once. One yes is enough."],
  noteq: ["!=", 'if mood != "sad":\n    ', "Means NOT the same. The opposite of ==."],
  card: ["card { }", 'card = {"kind": "puppy", "name": "Rex"}', 'Keeps facts, each with a name. card["name"] reads one fact.'],
  cardset: ['card["..."] =', 'card["mood"] = "silly"', "Changes one fact on a card, or adds a new one. The other facts stay."],
  biggest: ["keep the biggest", "if s > best:\n    best = s", "In a loop: if this one is bigger than the best so far, it's the new best."],
  filter: ["keep only some", "if s > 5:\n    big.append(s)", "In a loop: add only the ones you want to a new list that starts empty."],
  flag: ["found = True", "found = True", "A True or False variable that remembers if something turned up in a loop."],
  isin: ["in", 'if "cat" in pets:\n    ', "Asks if something is in a list. No loop needed!"],
  break: ["break", "break", "Stops the loop right away, even if there's more to go."],
  step: ["count in steps", "for n in range(2, 11, 2):\n    ", "range's third number is the step: 2, 4, 6, 8, 10."],
  cardlist: ["list of cards", "for buddy in team:\n    ", "A list can hold cards. The loop gives one card at a time: buddy[\"name\"]."],
  cardloop: ["for key in card", "for key in card:\n    ", "Goes through a card. key is one fact's name each time round, and card[key] is its fact."],
  grid: ["grid [ ][ ]", "grid = [[1, 0], [0, 1]]", "A list of lists: each one is a row. grid[0][1] is row 0, square 1."],
};
const ALL_PYTHON = Object.keys(PYTHON);

// ---- 📏 The top bar always fits: icons only when the words would push it off the screen ----------
// Measured, not guessed from the width: what's in the bar changes with the tab, the student and the coins.
// Taking .tight off and putting it back happens in one go, so the sizes settle and the observer stops.
function fitBar() {
  const bar = document.querySelector(".bar");
  if (!bar) return;
  const count = $("starCount");
  bar.classList.remove("tight", "tighter");
  count.style.flexShrink = "0";     // measured at full length: the count only shortens once icons alone aren't enough
  bar.classList.toggle("tight", bar.scrollWidth > bar.clientWidth + 1);
  // Still too wide (ej's 👑 at 1024): the ⭐ goes too (the Missions sheet has it), so the 🪙 number is never cut to "…"
  if (bar.classList.contains("tight")) bar.classList.toggle("tighter", bar.scrollWidth > bar.clientWidth + 1);
  count.style.flexShrink = "";
}
{
  const bar = document.querySelector(".bar"), watch = new ResizeObserver(() => fitBar());
  watch.observe(bar);
  for (const el of bar.querySelectorAll(":scope > *")) watch.observe(el);
}

// ---- Getting going --------------------------------------------------------------------
function pageEnter(data) {
  S = data;
  Prizes.hello(S.prize_hello);
  Quest.sync();
  stage = PalStage.create($("stageCanvas"), $("stageHost"));
  stage.slow($("slow").getAttribute("aria-pressed") === "true");
  stage.setPal(currentPal());
  stage.fresh();
  $("mute").innerHTML = StageSFX.muted ? "🔇<span class=\"w\"> Muted</span>" : "🔊<span class=\"w\"> Sound</span>";
  paintCalm();
  paintTags();
  showStars();
  paintSteps("draw");
  // 👋 Back for another lesson with a pal drawn: straight to the mission they're up to (the first one,
  // for someone who only drew last time). Draw is one tab away. Someone brand new starts in Draw.
  if (S.you.admin) showView("hang");       // 👑 ej has nothing to code: straight to the Hang out
  else if (drewSomething()) showView("stage").then(() => flashToast(S.stars ? "👋 Welcome back! Here's your next mission." : "👋 Welcome back! Let's make your pal talk."));
  if (drewSomething()) CheckIn.maybe();      // 💛 a returning student says how they feel today (once a day)
}
function paintCalm() {
  $("calm").setAttribute("aria-pressed", PalStage.calm);
  document.body.classList.toggle("calm", PalStage.calm);
}
let hideTags = false;
try { hideTags = localStorage.getItem("pixelHideTags") === "1"; } catch (_) {}
function paintTags() {
  $("tags").setAttribute("aria-pressed", hideTags);
  document.body.classList.toggle("no-tags", hideTags);
}
function currentPal() {
  return S.drawings.find(d => d.key === S.pal) || S.pip;
}
function showStars() {
  const gems = S.chapters ? gemCount() : 0;
  // " of 279" is its own piece so a narrow bar can drop it and keep the numbers kids care about
  $("starCount").innerHTML = `<span class="stars-part">⭐ ${S.stars}<span class="of-all"> of ${S.max_stars}</span>${gems ? `<span class="gems"> · 💎 ${gems}</span>` : ""} · </span>🪙 <span class="star-coins">${S.hang.coins}</span>`;
  $("starCount").title = `⭐ ${S.stars} stars won, of the ${S.max_stars} in all the missions${gems ? ` · 💎 ${gems} missions mastered` : ""} · 🪙 ${S.hang.coins} coins`;
  Joy.sync(S.lv);                // ⭐ the level ring, and 🪙 coins flying in for anything new
  Joy.coinsNow(S.hang.coins);
  paintLesson();
  Bugs.paint();
  extrasPaint();
  ticketsPaint();
  postcardsPaint();
}

// ---- 📚 Lesson time: until the missions the teacher asked for are done, only Code opens ----------
let lessonWas = false;
function paintLesson() {
  const on = S.lesson;
  document.body.classList.toggle("lesson", !!on);
  $("lessonNote").hidden = !on;
  if (on) $("lessonNote").textContent = on.done < on.need ? `📚 Lesson: ${on.done} of ${on.need} done` : `📚 Lesson: ${on.mins_left} min to go`;
  if (lessonWas && !on) { flashToast("🎉 Lesson time is done! Go wherever you like."); StageSFX.play("fanfare"); }
  lessonWas = !!on;
}
const minsWord = n => `${n} ${n === 1 ? "minute" : "minutes"}`;
// ⏱️ The missions are done but the teacher's minutes on Code aren't: say how long, and what to do meanwhile.
const lessonWords = () => S.lesson.done < S.lesson.need ? `📚 Lesson time! Finish ${missionsWord(S.lesson.need - S.lesson.done)} to open everything again.`
  : `📚 Lesson time! Keep coding for ${minsWord(S.lesson.mins_left)} more. Then everything opens. Try the next mission!`;
// What the server says about Lesson time, every few seconds: anyone somewhere else is brought to Code.
let lessonMoving = false;
async function lessonNews(lesson) {
  if (!S) return;
  S.lesson = lesson;
  paintLesson();
  if (!lesson || lessonMoving || (!$("stageView").hidden && mode !== "free")) return;
  lessonMoving = true;
  try {
    if (!$("thingSheet").hidden) await closeThing();      // saves the code being written there
    closeTopSheet();
    mkSheet(false);
    closeStudio();
    closeShelf();
    await showView("stage");
    if (mode === "free") await goCode();
    flashToast(lessonWords());
  } finally { lessonMoving = false; }
}

// Whatever show is going, it's over: nothing from it may land on the next screen.
function dropRun() {
  runTicket++;
  stopPokes();
  if (stage) stage.stop();
  finishRun();
  setRunLine(0);
}
async function showView(name) {
  if (!S) return;                    // nobody has joined on this page yet
  if (name === "hang") await refreshState();
  if (S.lesson && name !== "stage") {
    flashToast(lessonWords());
    name = "stage";
  }
  if (name === "hang" && S.hang.needs) {
    flashToast(`🔒 Finish ${missionsWord(S.hang.needs)} to open the Hang out!`);
    name = "stage";
  }
  settle();
  dropRun();
  if (name !== "draw") document.querySelectorAll(".talk-nudge").forEach(c => c.remove());
  document.querySelectorAll("nav [data-view]").forEach(b => b.classList.toggle("on", b.dataset.view === (name === "life" ? "draw" : name)));
  $("drawView").hidden = name !== "draw";
  $("stageView").hidden = name !== "stage";
  $("lifeView").hidden = name !== "life";
  $("hangView").hidden = name !== "hang";
  $("bakeView").hidden = name !== "bake";
  if (name === "bake" && !$("bakeFrame").src) $("bakeFrame").src = "/cake?pals=1";   // 🎂 the same student: both pages keep the login as mazeId
  if (name === "arcade") { closeShelf(); Arcade.open(); } else Arcade.close();
  document.querySelectorAll(".draw-only").forEach(el => { el.hidden = name !== "draw"; });
  document.querySelectorAll(".stage-only").forEach(el => { el.hidden = name !== "stage"; });
  focusLoad(); paintFocus();
  if (name !== "stage") focusRelease();          // 🔕 off Code: what waited comes now
  $("palPick").hidden = name !== "stage";
  if (name === "life") openLife(); else closeLife();     // before the wait, so its buttons always work
  if (name === "hang") openRoom(); else closeRoom();
  if (name !== "draw") await saveNow();
  else if (!drewSomething()) openShelf();       // they coded Pip first: now pick a pal to draw
  if (name === "stage") {
    await refreshState();
    fillPalPick();
    if (!mode) await openMission(S.current);
    else { resetStage(); coachFocus(); }
  }
  paintSteps(name);
}
// A student who has drawn but never coded gets a way into the Code tab from Draw.
function drewSomething() {
  return shelfList.some(d => /[^.]/.test(d.frames[0])) || (!!art && /[^.]/.test(A.encode(art.frames[0])));
}
// 💬 A student who has drawn a real picture but never coded: once a visit, after a save,
// their drawing "wants to talk", with one big button into the first mission.
// It waits until they've been drawing a couple of minutes, so picking a starter pal doesn't
// pop it up straight away, and it goes away when they leave Draw.
const TALK_SQUARES = 40, TALK_AFTER_MS = 2 * 60 * 1000;
let talkNudged = false, drawingSince = 0;
function maybeTalkNudge() {
  if (talkNudged || !S || S.stars || !art || $("drawView").hidden) return;
  if ((A.encode(art.frames[0]).match(/[^.]/g) || []).length < TALK_SQUARES) return;
  drawingSince = drawingSince || Date.now();
  if (Date.now() - drawingSince < TALK_AFTER_MS) return;
  talkNudged = true;
  const card = document.createElement("div");
  card.className = "talk-nudge";
  card.setAttribute("role", "dialog");
  card.innerHTML = `<b>💬 Your drawing wants to talk!</b><span>Write one line of code and it comes alive on a stage.</span>
    <div><button class="btn main" data-talk="go">▶ Make it talk!</button><button class="btn" data-talk="no">Not now</button></div>`;
  document.body.appendChild(card);
  StageSFX.play("pop");
  card.addEventListener("click", async e => {
    const t = e.target.closest("[data-talk]");
    if (!t) return;
    card.remove();
    if (t.dataset.talk === "go") { await showView("stage"); openMission("a1"); }
  });
  setTimeout(() => card.remove(), 20000);
}
// 🕹️ The first time the Arcade opens for making games, say so once (on this computer).
function arcadeHello() {
  if (!S.arcade || !S.arcade.open || S.you.admin) return;
  try { if (localStorage.getItem("pixelArcadeHello") === me) return; localStorage.setItem("pixelArcadeHello", me); } catch (_) { return; }
  flashToast("🕹️ The Arcade is open! Make whole games in real Python and post them for the class.");
  StageSFX.play("fanfare");
}
function missionsWord(n) { return `${n} more mission${n === 1 ? "" : "s"}`; }
// The three steps along the top, and the one big button saying what's next.
function paintSteps(name) {
  $("tabHang").textContent = S.hang.needs ? "🔒 Hang out" : "🎉 Hang out";
  $("tabArcade").hidden = !(S.arcade && S.arcade.play);
  paintXmasTab();
  arcadeHello();
  const go = $("goNext");
  // On Code it points at more code: nothing while a mission is unfinished, the next mission after
  // a win, and the Hang out only once every mission is done. The Hang out tab is always there too.
  const all = S.chapters.flatMap(c => c.levels), todo = all.find(l => l.open && !l.stars[0]);
  // Off Code, the button opens the mission it's about: the one they're in the middle of, or the next
  // one to do. Going back to Code on its own would open the one they just won again.
  const to = all.find(l => l.key === mode && l.open && !l.stars[0]) || todo;
  const next = name === "life" ? ["💻 Code my pal →", "stage"]
    : name === "draw" && !S.stars && drewSomething() ? ["💻 Now code my pal →", "stage"]
    : name === "draw" && S.stars && todo ? ["💻 Keep coding →", "stage", to.key]          // back next lesson: the way to their mission
    : name === "stage" && todo && view && view.best[0] && todo.key !== mode ? ["💻 Next mission →", null, todo.key]
    : name === "stage" && !todo && S.free_open && extraOn("free") && mode !== "free" && view && view.best[0] ? ["🎬 Free stage →", null, "free"]
    : name === "stage" && !todo && !S.hang.needs ? ["🎉 Go hang out →", "hang"]
    : null;      // 🎉 not in the Hang out: its 💻 Next mission button and Pip already lead to code
  go.hidden = !next;
  delete go.dataset.view;
  delete go.dataset.mission;
  if (next) { go.textContent = next[0]; if (next[1]) go.dataset.view = next[1]; if (next[2]) go.dataset.mission = next[2]; }
  $("hangNote").hidden = name !== "stage" || !S.hang.needs;
  $("hangNote").textContent = `🔒 Hang out in ${S.hang.needs} mission${S.hang.needs === 1 ? "" : "s"}`;
}
// 🔕 Focus (ej, Dec 8): while it's on and the Code screen is up, a pop-up the kid didn't just cause
// (no click or key in the last FOCUS_OWN ms) waits. Leaving Code shows what waited, in one line, and the
// newest friend's ask comes back. The teacher's 📣 notes, Lesson time, the Breather and the timer never wait.
const FOCUS_OWN = 1500, FOCUS_KEEP = 3;
let focusOn = false, focusHeld = [], focusAsk = null, lastInput = 0, focusFor = null;
function focusLoad() {           // the switch is kept per student on this computer, read once we know who it is
  if (focusFor === me) return;
  focusFor = me;
  try { focusOn = localStorage.getItem("pixelFocus:" + me) === "1"; } catch (_) { focusOn = false; }
}
addEventListener("pointerdown", () => { lastInput = performance.now(); }, true);
addEventListener("keydown", () => { lastInput = performance.now(); }, true);
function focusHolding() { return focusOn && !$("stageView").hidden && performance.now() - lastInput > FOCUS_OWN; }
function paintFocus() {
  $("focus").setAttribute("aria-pressed", String(focusOn));
  $("focus").innerHTML = focusOn ? "🔕<span class=\"w\"> Focus on</span>" : "🔕<span class=\"w\"> Focus</span>";
}
function focusRelease() {
  const held = focusHeld.splice(0), ask = focusAsk;
  focusAsk = null;
  if (held.length) setTimeout(() => flashToast(`🔕 While you were coding: ${held.join(" · ")}`), 400);
  if (ask && typeof friendAskCard === "function") setTimeout(() => friendAskCard(ask), held.length ? 4600 : 400);
}
function flashToast(words, now = false) {
  if (!now && focusHolding()) {
    if (!focusHeld.includes(words)) focusHeld = focusHeld.concat(words).slice(-FOCUS_KEEP);
    return;
  }
  $("toast").textContent = words;
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $("toast").hidden = true; }, 4200);
}
async function refreshState() {
  const data = await get("/pixel/state?id=" + encodeURIComponent(me)).catch(() => null);
  if (data && data.you) {
    if (S && S.hang && data.hang && !("bolt" in data.hang)) data.hang.bolt = S.hang.bolt;     // 🤖 Bolt comes with the Hang out, not with the state
    S = data; shelfList = data.drawings; showStars();
  }
}
function fillPalPick() {
  const options = S.drawings.filter(d => d.frames[0].replace(/\./g, "")).map(d => `<option value="${esc(d.key)}">${esc(d.title || "My drawing")}</option>`);
  $("palSelect").innerHTML = options.join("") + `<option value="pip">Pip</option>`;
  $("palSelect").value = S.pal;
}
function resetStage() {
  stage.setPal(currentPal());
  stage.fresh();
  setRunLine(0);
  setBand(0);
}

// ---- Opening a mission ------------------------------------------------------------------
async function openMission(key, xmas = null) {
  if (key === "free" && S.lesson && !xmas) { flashToast(lessonWords()); return; }
  if (S.check && key === S.check) { $("win").hidden = true; openCheck(); return; }     // 🔮 Pip's check opens this one
  closeSheets();
  saveCode();
  dropRun();
  const data = await get(`/pixel/level?id=${encodeURIComponent(me)}&level=${encodeURIComponent(key)}${xmas ? "&xmas=" + encodeURIComponent(xmas) : ""}`).catch(() => null);
  if (!data || data.error) return;
  mode = key;
  view = data;
  xmasOn = data.xmas || null;
  showOff = null;
  classMission = null;
  hintsShown = 0;
  missStreak = 0;
  guessAsked = false;
  guessWaiting = false;
  guessPick = null;
  remixOn = false;
  remixHint = false;
  fixOn = false;
  fixHint = false;
  deletingShow = false;
  coachWay = data.free || data.own ? "own" : null;      // 🏁 a Big Challenge starts with the guide off
  coachOops = "";
  coachEarly = false;
  memReset();
  graspReset();
  $("levelName").textContent = `${data.chapter.icon} ${data.name}`;
  const n = S.chapters.flatMap(c => c.levels).findIndex(l => l.key === key) + 1;
  $("levelWhere").textContent = data.xmas ? "🎄 Christmas mission" : data.free ? "No stars, no rules" : `Mission ${n} of ${S.max_stars / 3}`;
  $("pipSays").innerHTML = fmt(data.pip);
  $("job").innerHTML = jobFmt(data.job);
  $("job").hidden = false;
  $("goals").hidden = !!data.free && !data.xmas;
  $("hint").hidden = false;
  $("hint").textContent = data.free && !data.xmas ? "💡 Give me an idea" : "Help me";
  drawGoals(data.best);
  paintYourTurn();
  setCode(recall(codeKey(data.xmas ? "xmas:" + data.xmas : key)) ?? data.code ?? "");
  memRestore();
  buildChips(data.commands, data.new, data.python, data.fresh_python);
  verdict(null);
  $("caption").textContent = "Press Show time! to see your code run.";
  resetStage();
  coachFocus();
  if (!$("stageView").hidden) paintSteps("stage");
}
// ---- ✍️ Class missions: a classmate's goal and checks, done on the Free stage ---------------------------
let classMission = null;
async function openClassMission(mid) {
  const m = S.class_missions.list.find(x => x.mid === mid);
  await openMission("free");
  if (mode !== "free" || !m) return;
  classMission = mid;
  $("levelName").textContent = `✍️ ${m.by}'s mission`;
  $("levelWhere").textContent = "Made by a classmate";
  $("pipSays").innerHTML = fmt(`${m.by} made this mission for the class. Do it your own way: Pip only checks the things under it.`);
  $("job").innerHTML = jobFmt(m.goal);
  paintClassMission(m.done ? m.checks.map(() => true) : []);
}
function paintClassMission(got) {
  const m = S.class_missions.list.find(x => x.mid === classMission);
  $("goals").hidden = false;
  $("goals").innerHTML = m.checks.map((c, i) => `<li class="${got[i] ? "got" : ""}"><i>${got[i] ? "★" : "☆"}</i><span>${fmt(c)}</span></li>`).join("");
}
/** ✍️ The little form that turns the show in the box into a class mission. */
function openMadeForm() {
  const made = S.class_missions;
  document.querySelector(".made-sheet")?.remove();
  const sheet = document.createElement("div");
  sheet.className = "quiz-sheet made-sheet";
  sheet.innerHTML = `<div class="quiz-card" role="dialog" aria-label="Make a class mission"><button class="quiz-x" type="button" data-made-close="1" aria-label="Close">✖</button>
    <h3>✍️ Make a class mission</h3>
    <p class="quiz-job">Your show is the answer. Friends try to make a show that does the same thing, their own way.</p>
    <label class="made-goal"><b>1. What should they do?</b><input id="madeGoal" maxlength="${made.goal_max}" placeholder="Make your pal jump 3 times and say hi"></label>
    <p><b>2. What should Pip check? Pick 1, 2 or 3.</b></p>
    <div class="made-checks">${Object.entries(made.checks).map(([k, w]) => `<label><input type="checkbox" value="${k}"> ${esc(w)}</label>`).join("")}</div>
    <p class="made-said" id="madeSaid" aria-live="polite"></p>
    <button class="quiz-go" type="button" data-made-send="1">✍️ Send it to my teacher</button></div>`;
  document.body.appendChild(sheet);
  $("madeGoal").focus();
}
async function sendMade() {
  const checks = [...document.querySelectorAll(".made-checks input:checked")].map(i => i.value);
  const out = await post("/pixel/class_mission", {id: me, goal: $("madeGoal").value, checks, code: $("code").value}).catch(() => null);
  if (!out) { $("madeSaid").textContent = "The computer didn't answer. Try again."; return; }
  if (out.error) { $("madeSaid").textContent = out.error; return; }
  S.class_missions = out.class_missions;
  document.querySelector(".made-sheet")?.remove();
  flashToast("✍️ Sent! Your teacher checks it, then it's on the 📚 Class missions shelf.");
}

// ---- 🎄 Christmas missions: a special event on the stage, open to everyone while winter is on ------------
// Each opens with code that already works (press Show time!, watch, then change it). The server
// sends it shaped like the Free stage with goals on top (pixel.py XMAS_MISSIONS).
let xmasOn = null;
function paintXmasTab() { $("tabXmas").hidden = !(S && S.xmas && S.xmas.on); }
function openXmasList() {
  const x = S.xmas;
  if (!x || !x.on) return;
  document.querySelector(".xmas-sheet")?.remove();
  const next = x.prizes.find(p => p.at > x.done);
  const sheet = document.createElement("div");
  sheet.className = "quiz-sheet xmas-sheet";
  sheet.innerHTML = `<div class="quiz-card" role="dialog" aria-label="Christmas missions"><button class="quiz-x" type="button" data-xmas-close="1" aria-label="Close">✖</button>
    <h3>🎄 Christmas missions</h3>
    <p class="quiz-job">Pick any one! The code is already there. Press ▶ Show time!, watch it, then change it. Each one gives ${x.coins} 🪙.</p>
    <div class="xmas-list">${x.missions.map(m => `<button type="button" class="${m.done ? "done" : ""}" data-xmas="${m.key}"><span>${m.icon}</span><b>${esc(m.name)}</b><small>${m.done ? "✔ Done! Play again" : `+${x.coins} 🪙`}</small></button>`).join("")}</div>
    <p class="xmas-prizes">🎁 ${x.done} of ${x.missions.length} done. ${next ? `Finish ${next.at} to win the <b>${esc(next.name)}</b>!` : "You won every Christmas prize!"}
      <small>${x.prizes.map(p => `${p.at <= x.done ? "✔" : "🔒"} ${p.at}: ${esc(p.name)}`).join(" · ")}</small></p>
    <p class="xmas-prizes"><small>More Christmas things are in the 🛍️ Shop in the 🎉 Hang out, and 🎅 Santa's workshop is on the 🗺️ Map.</small></p></div>`;
  document.body.appendChild(sheet);
}
async function openXmas(key) {
  document.querySelector(".xmas-sheet")?.remove();
  $("win").hidden = true;
  if ($("stageView").hidden) await showView("stage");
  await openMission("free", key);
}
/** 🎄 What Pip says after a Christmas show: what's still missing, or the prize. */
function xmasVerdict(out) {
  const got = out.stars.map((g, i) => g || view.best[i]), won = out.rewards && out.rewards.xmas, all = out.stars.every(Boolean);
  drawGoals(got);
  view.best = got;
  const next = (S.xmas.missions.find(m => !m.done && m.key !== xmasOn) || {}).key;
  const more = `<p class="next">${next ? `<button class="btn main" data-xmas="${next}">🎄 Next Christmas mission</button> ` : ""}<button class="btn" data-xmas-open="1">🎄 All Christmas missions</button></p>`;
  if (won) {
    Joy.burst(80);
    verdict(`<p><b>🎄 Merry Christmas! You did it! +${won.coins} 🪙</b>${won.prizes.length ? ` You won the <b>${won.prizes.map(esc).join(" and the ")}</b>! Find it in 🧢 Me in the Hang out.` : ""} ${won.done} of ${won.of} done.</p>${more}`, "good");
  } else if (all) verdict(`<p><b>🎄 What a show!</b> Change anything you like and play it again.</p>${more}`, "good");
  else verdict(`<p><b>🎄 Nice! Now make it yours.</b> ${fmt(out.reply || "Look at the ☆ lines under the job. Do the first one with no ★.")}</p>`, "help");
}

// ---- 🏗️ Show it off: the Free stage with a finished chapter's open build on it -------------------------
let showOff = null;
async function openShowOff(key) {
  const ch = S.chapters.find(c => c.key === key);
  await openMission("free");
  if (mode !== "free" || !ch) return;
  showOff = key;
  $("levelName").textContent = `🏗️ Show it off: ${ch.icon} ${ch.name}`;
  $("levelWhere").textContent = "Any show, your way";
  $("pipSays").innerHTML = fmt(`Show what you learned in ${ch.icon} ${ch.name}! There's no right answer. Make it your own, and use the idea once.`);
  $("job").innerHTML = jobFmt(ch.show_off);
  paintShowOff(S.show_offs.includes(key));
}
function paintShowOff(done) {
  const ch = S.chapters.find(c => c.key === showOff);
  $("goals").hidden = false;
  $("goals").innerHTML = `<li class="${done ? "got" : ""}"><i>${done ? "★" : "☆"}</i><span>${fmt(ch.show_off)}</span></li>`;
}
function drawGoals(got) {
  $("goals").innerHTML = view.goals.map((g, i) =>
    `<li class="${got[i] ? "got" : ""}"><i>${got[i] ? "★" : "☆"}</i><span>${fmt(g)}</span></li>`).join("");
}

// ---- Guess first: before the guide's code runs the first time, what will it do? ---------------
let guessAsked = false, guessPick = null, guessWaiting = false;
function wantsGuess() {
  return !!view.guess && !guessAsked && !view.best[0] && !remixOn && !fixOn && $("code").value === coachTarget();
}
function askGuess() {
  guessAsked = true;
  guessWaiting = true;
  paintCoach();
  const g = view.guess;
  $("caption").textContent = "Guess first, then watch!";
  verdict(`<p><b>🔮 Guess first!</b> ${fmt(g.ask)}</p><p class="next">${g.choices.map((c, i) =>
    `<button class="btn main" data-guess="${i}">${esc(c)}</button>`).join(" ")} <button class="btn" data-guess="skip">Just show me</button></p>`, "ask");
}
function guessLine(g) {
  return g.right ? `<p class="guess-said">🔮 You guessed right! +${view.guess.coins} 🪙</p>`
    : `<p class="guess-said">🔮 Good try! It was: <b>${esc(g.answer)}</b>${/[.!?]$/.test(g.answer) ? "" : "."} ${slowButton()}</p>`;
}

// ---- 📼 My shows: on the Free stage, shows kept to come back to ------------------------------------
let deletingShow = false;
function showName(code) {
  const said = /say\("([^"]{1,40})"\)/.exec(code), first = code.split("\n").find(l => l.trim()) || "A show";
  const name = said ? said[1] : first.trim();
  return name.length > 18 ? name.slice(0, 17) + "…" : name;
}
function paintShows() {
  const box = $("yourTurn");
  box.hidden = false;
  box.classList.remove("fix");
  box.classList.toggle("on", deletingShow);
  const shows = view.shows.map((c, i) => `<button class="btn${deletingShow ? " danger" : ""}" data-show="${i}">${deletingShow ? "🗑" : "📼"} ${esc(showName(c))}</button>`).join(" ");
  const hangOpen = !S.hang.needs;
  box.innerHTML = `<p>📼 My shows: ${deletingShow ? "click the one to delete." : view.shows.length ? "click one to open it. The show you're making is kept." : "keep this show and start another."}</p>
    <p class="show-row">${shows} ${deletingShow ? `<button class="btn" data-show-del="0">Don't delete</button>`
      : `<button class="btn main" data-show-new="1">🆕 New show</button>${view.shows.length ? ` <button class="btn" data-show-del="1">🗑 Delete one…</button>` : ""}`}</p>
    ${hangOpen ? `<p class="show-friends"><button class="btn main" data-show-perform="1">🎤 Show my friends</button><small>Plays your show on your pal in the Hang out</small></p>` : ""}
    ${!showOff && !classMission && !(S.class_missions && S.class_missions.off) ? `<p class="show-friends"><button class="btn" data-made-open="1">✍️ Make it a class mission</button><small>Friends try to do what your show does</small></p>` : ""}`;
}
async function showsDo(action, at) {
  const out = await post("/pixel/free/shows", {id: me, action, at, code: $("code").value}).catch(() => null);
  if (!out || out.error) { verdict(`<p>${fmt(out ? out.error : "The computer didn't answer. Try again.")}</p>`, "bad"); return; }
  const had = view.shows;
  view.shows = out.shows;
  deletingShow = false;
  if (action !== "delete") { setCode(out.code); saveCode(); stopPokes(); resetStage(); }
  paintShows();
  verdict(action === "new" ? `<p>${out.shows.length > had.length ? "📼 Kept! " : ""}Here's an empty stage for a new show.</p>`
    : action === "open" ? `<p>📼 Here's <b>${esc(showName(out.code))}</b>. Press ▶ Show time! to watch it.</p>`
    : `<p>🗑 Deleted <b>${esc(showName(had[at]))}</b>.</p>`, "good");
}
// 🎤 Play this show on your pal in the Hang out, so everyone there sees it.
async function showFriends() {
  const code = $("code").value;
  if (!code.trim() && !view.shows.length) {
    verdict(`<p>Make a show first, then press 🎤 Show my friends.</p>`, "bad");
    return;
  }
  const kept = await post("/pixel/free/shows", {id: me, action: "save", code}).catch(() => null);
  if (!kept || kept.error) {
    verdict(`<p>${fmt(kept ? kept.error : "The computer didn't answer. Try again.")}</p>`, "bad");
    return;
  }
  await showView("hang");
  await tap("join");
  PalStage.SFX.wake();
  const out = await tap("perform");
  if (!out || !out.ok) {
    tipFor((out && out.error) || "Couldn't start your show. Try again.", 6000);
    return;
  }
  if (out.badges && out.badges.length) showRewards({badges: out.badges});
}

// ---- Your turn: after a mission, one change to make with the guide off ----------------------
let remixOn = false, remixHint = false;
// The same box shows Fix it once Your turn is done, or while a Fix it is on.
function paintYourTurn() {
  if (view.free && view.xmas) { $("yourTurn").hidden = true; return; }     // 🎄 a Christmas mission has its own goals, and no shows to keep
  if (view.free) { paintShows(); return; }
  const box = $("yourTurn"), t = view.remix, f = view.fix;
  const showFix = fixOn || (!remixOn && t.done && !!f && !f.done);
  box.hidden = !view.best[0] || (t.done && !showFix);
  box.classList.toggle("on", remixOn || fixOn);
  box.classList.toggle("fix", showFix);
  // The yellow box always says what to do now: kids kept reading the old job ("say two things")
  // under a Your turn that wanted 3, and asked which one was right.
  $("job").innerHTML = remixOn ? `🎨 Your turn: ${fmt(t.ask)}` : fixOn ? `🐞 Fix it: ${fmt(f.ask)}` : jobFmt(view.job);
  $("job").classList.toggle("turn", remixOn);
  $("job").classList.toggle("fix", fixOn);
  if (box.hidden) return;
  if (showFix) { box.innerHTML = fixCard(); return; }
  box.innerHTML = remixOn
    ? `<p class="turn-hint">☝️ No guide this time. Change the code yourself, then press <b>▶ Show time!</b></p>` +
      (remixHint ? `<p class="turn-hint">💡 ${fmt(t.hint)}</p>` : `<button class="btn" data-remix-hint="1">💡 Where do I change it?</button>`)
    : `<p>🎨 Your turn: ${fmt(t.ask)}</p><button class="btn main" data-remix="1">Try it! +${t.coins} 🪙</button>${gemStep()}`;
}
// ---- 💎 Mastered: all 3 stars, Your turn and Fix it on one mission --------------------------------
function masteredLevel(l) { return l.stars.every(Boolean) && l.remixed && l.fixed !== false; }
function gemCount() { return S.chapters.flatMap(c => c.levels).filter(masteredLevel).length; }
/** How far this mission is from its 💎, said next to the Your turn and Fix it buttons. */
function gemStep() {
  if (!view || view.free || !view.best[0]) return "";
  const steps = [view.best.every(Boolean), view.remix.done, !view.fix || view.fix.done], got = steps.filter(Boolean).length;
  return got === 3 ? "" : ` <span class="gem-step">💎 ${got} of 3 for this mission's gem${S.master_coins ? ` (+${S.master_coins} 🪙)` : ""}</span>`;
}
function masteredCard() {
  const name = view ? view.name : "";
  $("winTitle").textContent = "💎 Mastered! 💎";
  $("winStars").innerHTML = `<span class="on gem-big">💎</span>`;
  $("winBody").innerHTML = `<p class="win-memory">You mastered <b>${esc(name)}</b>! +${S.master_coins} 🪙</p>
    <p class="guess-said">3 stars ✓ · Your own change ✓ · Bug fixed ✓<br>That's ${gemCount()} 💎 so far. Real coders practise like this!</p>`;
  const order = S.chapters.flatMap(c => c.levels), next = order.find(l => l.open && !l.stars[0]);
  $("winDo").innerHTML = next ? `<button class="btn main" data-mission="${esc(next.key)}">Next mission →</button>` : `<button class="btn main" id="winClose2">Yay!</button>`;
  $("winClose2")?.addEventListener("click", () => { $("win").hidden = true; });
  $("win").hidden = false;
  confettiBurst();
  StageSFX.play("jackpot");
  Joy.party(120);
}
function startRemix() {
  fixOn = false;
  remixOn = true;
  missStreak = 0;
  coachWay = "own";
  if (!$("code").value.trim()) setCode(view.code || view.coach.map(c => c[0]).join("\n"));
  paintYourTurn();
  updateEditor();
  verdict(`<p>🎨 <b>Your turn!</b> ${fmt(view.remix.ask)}</p><p>Change the code on the left yourself. You can do it!</p>`);
  $("code").focus();
}
function remixButton() {
  return view.remix.done || remixOn ? "" : ` <button class="btn" data-remix="1" title="Your turn and Fix it win this mission's 💎">🎨 Your turn +${view.remix.coins} 🪙 · 💎</button>`;
}
// On the win card the button says the job itself, so it's plain how small it is. It's the quiet
// extra under Next mission → (one big thing to do at a time; ej's call, Dec 3): never main, no picture.
function winTurnButton() {
  return view.remix.done || remixOn ? "" : ` <button class="btn win-turn" data-remix="1"><b>🎨 Your turn: +${view.remix.coins} 🪙 · 💎</b><small>${fmt(view.remix.ask)}</small>${prizeLine("remixed")}</button>`;
}
// 🎯 What doing this wins next, on the button that does it.
function prizeLine(what, pic = false) {
  const p = Prizes.next(what);
  return p ? `<span class="win-prize">${pic ? `<canvas data-prizepic="${p.key}"></canvas>` : "🎁 "}${esc(p.words)}</span>` : "";
}
// One extra button after a mission: Your turn first, then Fix it.
function extraButton() {
  return remixOn || fixOn ? "" : remixButton() || fixButton();
}

// ---- Fix it: Pip's code for the mission, with one bug to find and fix ----------------------------
let fixOn = false, fixHint = false;
function fixCard() {
  const f = view.fix;
  if (!fixOn) return `<p>🐞 Fix it: ${fmt(f.ask)}</p><button class="btn main" data-fix="1">Fix Pip's code +${f.coins} 🪙${prizeLine("fixed")}</button>${gemStep()}`;
  return `<p class="turn-hint">☝️ Find the bug in the code and fix it, then press <b>▶ Show time!</b></p>` +
    (fixHint ? `<p class="turn-hint">💡 ${fmt(f.hint)}</p>` : `<button class="btn" data-fix-hint="1">💡 Where's the bug?</button>`) +
    ` <button class="btn" data-fix-reset="1">↩ Pip's code again</button>`;
}
function fixButton() {
  const f = view.fix;
  return !f || f.done || fixOn || !view.best[0] ? "" : ` <button class="btn" data-fix="1" title="Your turn and Fix it win this mission's 💎">🐞 Fix it +${f.coins} 🪙 · 💎${prizeLine("fixed")}</button>`;
}
function startFix() {
  remixOn = false;
  fixOn = true;
  fixHint = false;
  missStreak = 0;
  coachWay = "own";
  setCode(view.fix.code);
  paintYourTurn();
  updateEditor();
  verdict(`<p>🐞 <b>Fix it!</b> ${fmt(view.fix.ask)}</p><p>Press <b>▶ Show time!</b> to see what goes wrong. Then find the bug in the code and fix it.</p>`);
  $("code").focus();
}
function fixDone(out) {
  view.fix.done = true;
  fixOn = false;
  confettiBurst();
  StageSFX.play("fanfare");
  const order = S.chapters.flatMap(c => c.levels), next = order[order.findIndex(l => l.key === mode) + 1];
  $("caption").textContent = "Bug fixed!";
  doneBanner("✅ Bug fixed!");
  verdict(`${doneLine("🐞 bug fixed!")}<p>You found it and fixed it. Real coders do that every day!</p>
    <p class="next">${nextButton(next)}</p>${Quest.brickLine(out.rewards)}`, "good");
}

// 😌 Out of a Your turn or Fix it, with code that works on the page and the next thing to do.
function turnLater() {
  if (fixOn) { setCode(view.coach.map(c => c[0]).join("\n")); saveCode(); }
  remixOn = fixOn = false;
  missStreak = 0;
  paintYourTurn();
  updateEditor();
  const order = S.chapters.flatMap(c => c.levels), next = order[order.findIndex(l => l.key === mode) + 1];
  verdict(`<p><b>😌 No problem!</b> It will be here whenever you want to try again.</p><p class="next">${nextButton(next)}</p>`);
}

// ---- Chips -----------------------------------------------------------------------------
// A chip writes the whole line.
function buildChips(commands, fresh, python, freshPython) {
  const cmds = commands.filter(c => WORDS[c]);
  const card = c => CHOICES[c]
    ? `<span class="chip card pick${fresh.includes(c) ? " fresh" : ""}" title="${esc(WORDS[c])}"><b>${esc(c)}(</b>` +
      CHOICES[c].map(([w, label]) => `<button data-chip="${esc(`${c}("${w}")`)}" title="${esc(`${c}("${w}")`)}">${esc(label)}</button>`).join("") + `<b>)</b></span>`
    : `<button class="chip card${fresh.includes(c) ? " fresh" : ""}" data-chip="${esc(sample(c))}" title="${esc(WORDS[c])}"><b>${esc(sample(c))}</b><small>${esc(SHORT[c] || "")}</small></button>`;
  $("chips").innerHTML =
    cmds.map(card).join("") +
    ALL_PYTHON.filter(k => python.includes(k)).map(k =>
      `<button class="chip card py${freshPython.includes(k) ? " fresh" : ""}" data-chip="${esc(PYTHON[k][1])}" title="${esc(PYTHON[k][2])}"><b>${esc(PYTHON[k][1].split("\n")[0].trim())}</b><small>${esc(PYTHON[k][0])}</small></button>`).join("");
  const entry = (chip, label, words) =>
    `<div><dt><button class="chip" data-chip="${esc(chip)}">${esc(label)}</button></dt><dd style="margin:0">${esc(words)}</dd></div>`;
  $("book").innerHTML =
    cmds.map(c => entry(sample(c), sample(c), WORDS[c])).join("") +
    ALL_PYTHON.filter(k => python.includes(k)).map(k => entry(PYTHON[k][1], PYTHON[k][0], PYTHON[k][2])).join("");
}
function addLine(snippet) {
  const t = $("code"), pos = t.selectionStart;
  const start = t.value.lastIndexOf("\n", pos - 1) + 1;
  let end = t.value.indexOf("\n", pos);
  if (end < 0) end = t.value.length;
  const line = t.value.slice(start, end);
  let indent = (line.match(/^ */) || [""])[0];
  if (line.trimEnd().endsWith(":")) indent += "    ";
  const body = snippet.split("\n").join("\n" + indent);
  let at;
  if (!line.trim()) {
    t.setRangeText(indent + body, start, end, "end");
    at = start + indent.length;
  } else {
    t.setRangeText("\n" + indent + body, end, end, "end");
    at = end + 1 + indent.length;
  }
  const quoted = /"([^"]*)"/.exec(body);              // ready to type over the word
  if (quoted && !body.includes("\n")) t.setSelectionRange(at + quoted.index + 1, at + quoted.index + 1 + quoted[1].length);
  else if (!snippet.endsWith("    ")) t.setSelectionRange(t.selectionEnd, t.selectionEnd);
  t.focus();
  updateEditor();
}

// ---- The editor -------------------------------------------------------------------------
const KEYWORDS = new Set(["for", "in", "if", "elif", "else", "while", "def", "and", "or", "not", "True", "False", "global", "return", "break"]);
const KNOWN = new Set(Object.keys(WORDS));
let runLine = 0, errorLine = 0;

function paintCode(code) {
  const pattern = /#.*|f?"(?:[^"\\\n]|\\.)*"?|f?'(?:[^'\\\n]|\\.)*'?|\b\d+\b|\b[A-Za-z_]\w*\b/g;
  let out = "", at = 0, m;
  while ((m = pattern.exec(code))) {
    out += esc(code.slice(at, m.index));
    const t = m[0], c = t[0];
    if (c === "#") out += `<span class="hl-h">${esc(t)}</span>`;
    else if (c === '"' || c === "'" || (c === "f" && t.length > 1 && (t[1] === '"' || t[1] === "'"))) out += `<span class="hl-s">${esc(t)}</span>`;
    else if (/^\d/.test(t)) out += `<span class="hl-n">${t}</span>`;
    else if (KEYWORDS.has(t)) out += `<span class="hl-k">${t}</span>`;
    else if (KNOWN.has(t)) out += `<span class="hl-c">${t}</span>`;
    else out += esc(t);
    at = m.index + t.length;
  }
  return out + esc(code.slice(at)) + "\n";
}
function updateEditor() {
  memReopen();
  const code = $("code").value;
  $("paint").innerHTML = paintCode(code).slice(0, -1) + coachGhost() + "\n";
  const count = Math.max(1, code.split("\n").length);
  $("lines").innerHTML = Array.from({length: count}, (_, i) =>
    i + 1 === runLine ? `<span class="run">▸${i + 1}</span>`
    : i + 1 === errorLine ? `<span class="err">▸${i + 1}</span>` : i + 1).join("\n");
  syncScroll();
  paintCoach();
}
function syncScroll() {
  const t = $("code");
  $("paint").scrollTop = t.scrollTop;
  $("paint").scrollLeft = t.scrollLeft;
  $("lines").scrollTop = t.scrollTop;
  placeBand();
}
function placeBand() {
  const n = runLine || errorLine, band = $("band");
  band.hidden = !n;
  band.className = runLine ? "run" : "err";
  if (n) band.style.top = `${8 + (n - 1) * 22 - $("code").scrollTop}px`;
}
function setBand(n) { errorLine = n; updateEditor(); }
function setRunLine(n) {
  runLine = n || 0;
  if (runLine) {
    const t = $("code"), top = 8 + (runLine - 1) * 22;
    if (top < t.scrollTop || top + 22 > t.scrollTop + t.clientHeight) t.scrollTop = Math.max(0, top - t.clientHeight / 3);
  }
  updateEditor();
}
function setCode(text) {
  $("code").value = text;
  runLine = errorLine = 0;
  updateEditor();
}
function saveCode() {
  if (me && mode) store(codeKey(xmasOn ? "xmas:" + xmasOn : mode), $("code").value);
}
function editorKeys(e) {
  if (coachKey(e)) return;
  const t = $("code"), s = t.selectionStart, end = t.selectionEnd;
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
    e.preventDefault();
    runShow();
  } else if (e.key === "Tab") {
    e.preventDefault();
    const start = t.value.lastIndexOf("\n", s - 1) + 1;
    if (e.shiftKey) {
      if (t.value.startsWith("    ", start)) t.setRangeText("", start, start + 4, "end");
    } else t.setRangeText("    ", s, end, "end");
    updateEditor();
  } else if (e.key === "Enter") {
    e.preventDefault();
    const start = t.value.lastIndexOf("\n", s - 1) + 1, line = t.value.slice(start, s);
    let indent = (line.match(/^ */) || [""])[0];
    if (line.trimEnd().endsWith(":")) indent += "    ";
    t.setRangeText("\n" + indent, s, end, "end");
    updateEditor();
  } else if (e.key === "Backspace" && s === end) {
    const start = t.value.lastIndexOf("\n", s - 1) + 1, before = t.value.slice(start, s);
    if (before.length && before.length % 4 === 0 && !before.trim()) {
      e.preventDefault();
      t.setRangeText("", s - 4, s, "end");
      updateEditor();
    }
  }
}

// ---- The step-by-step guide ------------------------------------------------------------------
// It reads what's in the editor and works out what comes next, so there's nothing to
// get out of step. Only the right key goes in, and a wrong one says which to look for.
const KEY_HELP = {
  "(": "Hold Shift and press 9", ")": "Hold Shift and press 0", '"': "Hold Shift and press the ' key, next to Enter",
  ":": "Hold Shift and press the ; key", "!": "Hold Shift and press 1", " ": "Press the long space bar", "\n": "Press Enter", ".": "Press the . key",
  "+": "Hold Shift and press the = key, next to Backspace", "=": "Press the = key, next to Backspace", ",": "Press the , key, next to M",
  "-": "Press the - key, next to 0", "<": "Hold Shift and press the , key", ">": "Hold Shift and press the . key", "_": "Hold Shift and press the - key, next to 0", "[": "Press the [ key, next to P", "]": "Press the ] key, next to [", "{": "Hold Shift and press the [ key", "}": "Hold Shift and press the ] key",
  "*": "Hold Shift and press the 8 key", "?": "Hold Shift and press the / key, next to the right Shift",
  "/": "Press the / key, next to the right Shift", "'": "Press the ' key, next to Enter",
};
const ACTIONS = /^\s*(say|jump|right|left|wave|dance|cheer|spin|hearts|stars|confetti|feel)\(/gm;
let coachWay = null, coachOops = "", coachEarly = false;     // coachWay: "type", "build", or "own" for a student's own way

function coachTarget() { return view.coach.map((c, i) => memLines[i] ?? c[0]).join("\n"); }
function coachMode() {
  if (!view || !mode) return null;
  const way = coachWay || (view.build ? "build" : "type");        // every mission starts with the guide on
  return way === "own" ? null : way;
}
function coachTyping() { return coachMode() === "type" && (memAt() >= 0 || coachTarget().startsWith($("code").value)); }
function keyName(ch) { return ch === " " ? "space bar" : ch === "\n" ? "Enter" : ch; }
function keyHelp(ch) { return KEY_HELP[ch] || `Press the ${ch.toUpperCase()} key`; }
function coachShake() {
  const box = $("coach");
  box.classList.remove("shake");
  void box.offsetWidth;
  box.classList.add("shake");
}
function coachFocus() {
  if (coachMode() !== "type" || !$("code").offsetParent) return;
  const t = $("code");
  t.focus();
  t.setSelectionRange(t.value.length, t.value.length);
}
function coachPut(text) {
  const t = $("code");
  t.value = text;
  t.setSelectionRange(text.length, text.length);
  errorLine = 0;
  saveCode();
  updateEditor();
  t.scrollTop = t.scrollHeight;
}
/** One key press while being walked through. True if the guide dealt with it. */
function coachKey(e) {
  if (graspHolds(e)) return true;
  if (!coachTyping() || e.ctrlKey || e.metaKey || e.altKey) return false;
  const mi = memAt();
  if (mi >= 0) {                     // 🧠 their own typing: only Enter is the guide's, to check the line
    if (e.key !== "Enter") return false;
    e.preventDefault();
    memCheck(mi);
    return true;
  }
  const code = $("code").value, target = coachTarget();
  coachEarly = false;
  if (e.key === "Backspace") { coachOops = ""; return false; }    // rubbing out is always their own: memReopen opens the line again
  if (e.key !== "Enter" && e.key.length !== 1) { if (e.key === "Tab") e.preventDefault(); return e.key === "Tab"; }
  e.preventDefault();
  if (code === target) { coachShake(); return true; }
  const want = target[code.length], typed = e.key === "Enter" ? "\n" : e.key;
  if (typed.toLowerCase() !== want.toLowerCase()) {
    coachOops = want;
    coachShake();
    paintCoach();
    return true;
  }
  coachOops = "";
  let next = code + want;
  if (want === "\n") next += /^ */.exec(target.slice(next.length))[0];   // pushed in for them
  if (want === "\n" || next === target) easeSaid = "";
  // 🎵 Each right key rings the next note up the scale, so typing a line plays a little tune.
  if (next === target) {
    StageSFX.play("tada");
    const r = $("code").getBoundingClientRect();
    Joy.party(30, {x: r.left + r.width / 2, y: r.top + 40});
  } else if (want === "\n") StageSFX.play("ding");
  else StageSFX.plink(code.length - code.lastIndexOf("\n") - 1);
  coachPut(next);
  return true;
}
function coachGhost() {
  if (!coachTyping() || memAt() >= 0 || tryShowing() || pickShowing()) return "";
  const code = $("code").value, target = coachTarget(), end = target.indexOf("\n", code.length);
  return `<span class="hl-ghost">${esc(target.slice(code.length, end < 0 ? target.length : end))}</span>`;
}
// Show time! only goes once the typing is done, so there's one thing to do at a time.
function coachBlocks() {
  if (graspHolds()) return true;
  const mi = memAt();
  if (mi >= 0 && mi === view.coach.length - 1 && $("code").value.split("\n")[mi].trim() && memCheck(mi)) return false;
  if (!coachTyping() || $("code").value === coachTarget()) return false;
  coachOops = "";
  coachEarly = true;
  coachShake();
  paintCoach();
  coachFocus();
  return true;
}
function goodPrefix() {
  const code = $("code").value, target = coachTarget();
  let n = 0;
  while (n < code.length && code[n] === target[n]) n++;
  // The guide pushes each line's leading spaces in, so going back to a line
  // whose indent was typed over must push them in again: the next key is the
  // line's first real character, never the space bar.
  const start = target.lastIndexOf("\n", n - 1) + 1;
  let end = start;
  while (target[end] === " ") end++;
  return n >= start && n < end ? target.slice(0, end) : code.slice(0, n);
}
const coachActions = {
  back() { coachOops = ""; coachPut(goodPrefix()); coachFocus(); },
  own() { coachWay = "own"; updateEditor(); $("code").focus(); },
  steps() { showSteps(); },
  try(n) { tryTap(n); },
  tryDone() { tryEnd(); },
  pick(n) { pickTap(n); },
  hear() { readAloud([...$("coach").querySelectorAll(".coach-say, .coach-next, .coach-mem, .coach-oops")].map(p => p.textContent.replace("🔈", "")).join(". ")); },
  pickSkip() { pickEnd(""); },
};
function showSteps() {
  remixOn = false;
  fixOn = false;
  paintYourTurn();
  coachWay = "type";
  coachOops = "";
  coachEarly = false;
  updateEditor();
  coachFocus();
}
function stepList(names, now) {
  return `<ol class="coach-steps">${names.map((name, i) => `<li class="${i < now ? "done" : i === now ? "now" : ""}">${i < now ? "✓" : i + 1 + "."} ${name}</li>`).join("")}</ol>`;
}
function paintBuild(box) {
  const count = ($("code").value.match(ACTIONS) || []).length, ready = count >= 3;
  $("runButton").classList.toggle("nudge", ready);
  box.innerHTML = stepList(["Click 3 green buttons", "▶ Show time!"], ready ? 1 : 0) +
    (ready ? `<p class="coach-say">✅ You have ${count} actions. Add more if you like!</p><p class="coach-next">👇 Then press the pink <b>▶ Show time!</b> button.</p>`
      : `<p class="coach-say">👇 Click ${3 - count} more green button${3 - count === 1 ? "" : "s"} under your code. Each one adds an action to your move.</p><p class="coach-next">You have <b>${count}</b> of 3 actions.</p>`) +
    `<div class="coach-row"><button class="btn" data-coach="steps">🖐 Show me step by step, with a sparkle trail</button></div>`;
}
function paintType(box) {
  if (tryShowing()) { paintTry(box); return; }
  const code = $("code").value, target = coachTarget(), lines = view.coach;
  if (!target.startsWith(code) && memAt() < 0) {
    box.innerHTML = `<p class="coach-say">Your code is different now.</p>
      <div class="coach-row"><button class="btn main" data-coach="back">↩ Go back to where it was right</button><button class="btn" data-coach="own">✋ Keep my code</button></div>`;
    return;
  }
  const at = code.split("\n").length - 1, done = code === target;
  const names = [...lines.map((c, i) => `${EASE_ICON[easeAt(i)]}Line ${i + 1}`), "▶ Show time!"];
  if (done) {
    const won = !!view.best[0] && !guessWaiting && !running;
    if (!won && !running && !guessWaiting) $("runButton").classList.add("nudge");
    box.innerHTML = stepList(names, won ? lines.length + 1 : lines.length) + (guessWaiting
      ? `<p class="coach-say">🔮 What will happen?</p><p class="coach-next">👉 Guess on the right.</p>`
      : running ? `<p class="coach-say">👀 Watch!</p><p class="coach-next">The lit-up line is happening now.</p>`
      : won ? `<p class="coach-say">✅ You did it!</p>${coachNext()}`
      : `<p class="coach-say">🎉 You typed it all!</p><p class="coach-next">👇 Press <b>▶ Show time!</b> button.</p>`);
    return;
  }
  if (pickShowing()) { paintPick(box, names); return; }
  if (memAt() === at) { paintMemory(box, names, at); return; }
  const whole = lines[at][0], indent = /^ */.exec(whole)[0].length, line = whole.slice(indent);
  const typed = Math.max(0, code.length - (code.lastIndexOf("\n") + 1) - indent), last = at === lines.length - 1;
  const tiles = pieceKeys(line, typed, (ch, i) => `<kbd class="${i < typed ? "got" : i === typed ? "next" : ""}${ch === " " ? " gap" : ""}">${ch === " " ? "␣" : esc(ch)}</kbd>`) +
    (last ? "" : `<kbd class="enter${typed === line.length ? " next" : ""}">Enter ↵</kbd>`);
  const want = target[code.length];
  box.innerHTML = stepList(names, at) +
    (easeSaid ? `<p class="coach-mem">${fmt(easeSaid)}</p>` : "") +
    `<p class="coach-say">${esc(lines[at][1])} <button class="hear" data-coach="hear" title="Read this to me" aria-label="Read this to me">🔈</button></p>
     <div class="coach-keys">${tiles}</div>
     <p class="coach-next">👉 Next key: <b>${esc(keyName(want))}</b> ${esc(keyHelp(want))}</p>` +
    (coachEarly ? `<p class="coach-oops" role="status">Not yet! Finish typing first.</p>` : "") +
    (coachOops ? `<p class="coach-oops" role="status">Not that key. Find the ${esc(keyName(coachOops))} key.</p>` : "") +
    `<div class="coach-row"><button class="btn" data-coach="own">✋ I can type it myself</button></div>`;
}
function paintCoach() {
  const box = $("coach"), way = coachMode();
  $("orderOpen").hidden = typeof LinesOrder === "undefined" || !LinesOrder.offer();      // 🧩
  clearTimeout(easeTimer);
  document.body.classList.toggle("coaching", !!way);
  document.body.classList.toggle("building", way === "build");
  document.body.classList.toggle("one-thing", tryShowing() || pickShowing());
  document.body.classList.toggle("trying", tryShowing());
  $("runButton").classList.remove("nudge");
  box.hidden = !way;
  $("coachBack").hidden = !!way || !mode || !!view.free;
  $("code").placeholder = way === "type" ? (memAt() >= 0 && !tryShowing() && !pickShowing() ? "Type the line here" : "") : "Type your code here";
  if (way === "build") paintBuild(box);
  else if (way === "type") paintType(box);
  const typing = way === "type" && !running && $("code").value !== coachTarget();
  $("runButton").classList.toggle("wait", typing || guessWaiting);     // 🔮 the guess on the right comes first
  // The line under the stage says the same thing as the card: it said "Type your code first"
  // while 👀 Try it wanted a tap.
  // Once something is typed it says "finish", not "type": a kid who has typed was told to type.
  if ([CAPTION_START, CAPTION_TYPING, CAPTION_FINISH, CAPTION_TRY].includes($("caption").textContent))
    $("caption").textContent = tryShowing() ? CAPTION_TRY : typing ? ($("code").value.trim() ? CAPTION_FINISH : CAPTION_TYPING) : CAPTION_START;
  document.body.classList.toggle("easy-read", !!S.easy_read);
  if (S.easy_read) setTimeout(easyRead, 400);       // 🔈 once the step's words are on the screen
}
const CAPTION_START = "Press Show time! to see your code run.", CAPTION_TYPING = "👈 Type your code first.",
      CAPTION_FINISH = "👈 Finish the lines in the yellow box first.", CAPTION_TRY = "👈 Tap a choice, then watch your pal!";
function coachSpeech() {
  const code = $("code").value;
  if (tryShowing() || pickShowing()) return [...$("coach").querySelectorAll(".coach-say, .coach-mem, .coach-oops")].map(p => p.textContent).join(" ");
  if (coachMode() !== "type" || !coachTyping() || code === coachTarget()) return "";
  return `${$("job").textContent} ${view.coach[code.split("\n").length - 1][1]}`;
}

// ---- 🪜 Easing in ------------------------------------------------------------------------
// The guide takes its help away one step at a time (view.ease, from the server, says where each
// line starts): 🖐 every key, 👀 the whole line to look at, ✏️ gaps, 🧠 from memory. From 👀 on
// they type the line themselves and press Enter, and the guide checks it. The first miss gets a
// pointer, and each one after that brings back a step of help, down to 👀 the whole line. The keys
// never come back: there, each miss says what's wrong and lights the first word that isn't right yet.
const EASE_ICON = ["", "👀 ", "✏️ ", "🧠 "];
const EASE_IDLE_MS = 20000;
let memLines = {}, memOops = "", memTries = 0, easeNow = {}, easeDone = {}, easeOff = 0, easeSaid = "", easeTimer = 0;
let memCombo = 0;          // 🧠 lines typed themselves in a row this visit, across missions; needing more help starts it again (quietly)
function memReset() { memLines = {}; memOops = ""; memTries = 0; easeNow = {}; easeDone = {}; easeOff = 0; easeSaid = ""; }
function easeAt(i) {
  const start = view.ease ? view.ease[i] || 0 : 0;
  return i in easeNow ? easeNow[i] : start && Math.max(1, start - easeOff);
}
/** A step more help on this line. Down at the keys, what's right so far stays. */
function easeDown(i) {
  if (i < 0 || easeAt(i) <= 1) return;          // 👀 the whole line is as much help as the guide gives: no keys
  easeNow[i] = easeAt(i) - 1;
  memOops = "";
  memCombo = 0;
  easeSaid = ["", "👀 Here is the line.", "✏️ Here is some help."][easeNow[i]];
  paintCoach();
}
// Coming back to a half-typed mission: lines already typed from memory still count as typed
// (but aren't paid again), so the guide carries on from where they were.
function memRestore() {
  if (!view.coach || !view.ease) return;
  const lines = $("code").value.split("\n");
  for (let i = 0; i < Math.min(lines.length, view.coach.length); i++) {
    const want = view.coach[i][0], indent = /^ */.exec(want)[0], done = i < lines.length - 1 || i === view.coach.length - 1;
    if (memOn(i) && done && lines[i].startsWith(indent) && lines[i].trim() && !memMatch(lines[i].trim(), want.trim())) memLines[i] = indent + lines[i].trim();
    else if (lines[i] !== (memLines[i] ?? want) && done) break;
  }
  updateEditor();
}
function memOn(i) { return easeAt(i) > 0; }
/** Backing up into a line the guide already checked opens it again, to fix and check with Enter
 *  (before, the guide took over there and only let the right key in, one at a time). */
function memReopen() {
  if (!Object.keys(memLines).length || !view || !view.coach) return;
  const code = $("code").value, last = code.split("\n").length - 1;
  if (code === coachTarget()) return;              // every line done: nothing to open
  for (const i of Object.keys(memLines)) if (+i >= last) delete memLines[i];
}
/** The guide line the student is typing themselves right now, or -1. */
function memAt() {
  if (coachMode() !== "type") return -1;
  const lines = $("code").value.split("\n"), at = lines.length - 1;
  if (at >= view.coach.length || !memOn(at) || at in memLines) return -1;
  const want = coachTarget().split("\n").slice(0, at).join("\n");
  return lines.slice(0, at).join("\n") === want ? at : -1;
}
const MEM_PYTHON = new Set(["range", "len", "randint", "choice", "str", "int", "abs", "max", "min", "print", "hungry", "sleepy"]);
const MEM_TOKEN = /"(?:[^"\\]|\\.)*"?|'(?:[^'\\]|\\.)*'?|\d+|[A-Za-z_]\w*|\S/g;
function memTokens(line) {
  const out = [], calls = [];
  for (const t of line.match(MEM_TOKEN) || []) {
    const prev = out[out.length - 1];
    if (t === "(") calls.push(prev && prev.kind === "name" ? prev.text : "");
    if (t === ")") calls.pop();
    out.push({text: t, kind: /^["']/.test(t) ? "text" : /^\d/.test(t) ? "num" : /^[A-Za-z_]/.test(t) ? "name" : "mark",
              inSay: calls[calls.length - 1] === "say"});
  }
  return out;
}
function memWords(t) { return t.text.slice(1, /["']$/.test(t.text) && t.text.length > 1 ? -1 : undefined); }
const memFixed = word => KNOWN.has(word) || KEYWORDS.has(word) || MEM_PYTHON.has(word);
// A slip of the fingers (sya, Say, jumpp) gets "is it spelled right?". Any other word means they've
// forgotten it: the first letter, and a blank for each of the rest, to help them remember.
function memNear(a, b) {
  const x = a.toLowerCase(), y = b.toLowerCase(), letters = w => [...w].sort().join("");
  return x.length > 1 && (letters(x) === letters(y) || (x[0] === y[0] && Math.abs(x.length - y.length) <= 1));
}
function memBlanks(word) { return `The word you need looks like this:  ${word[0]}${" _".repeat(word.length - 1)}`; }
/** Is the student's line the guide's line? If not, a short pointer to what to look at. */
function memMatch(mine, want) {
  const a = memTokens(mine), b = memTokens(want);
  for (let i = 0; i < b.length; i++) {
    const x = a[i], y = b[i];
    if (!x) return y.text === ":" ? "A line that starts a loop, an if or a def ends with a  :" : y.text === ")" ? "Close the brackets with a  )"
      : y.text === "(" ? "Commands end with brackets:  ( )" : "There's more to type on this line.";
    if (y.kind === "text") {
      if (x.kind !== "text") return 'Words need a  "  at both ends.';
      if (!/^(["']).*\1$/.test(x.text)) return 'Words need a  "  at both ends. Add the one at the end.';
      if (y.inSay ? !memWords(x).trim() : memWords(x).toLowerCase() !== memWords(y).toLowerCase()) return y.inSay ? "Put some words inside the  \" \"  marks." : `Check the words inside the  " "  marks: use  ${y.text}`;
      continue;
    }
    if (x.text === y.text) continue;
    if (y.kind === "name" && x.kind === "name") return x.text.toLowerCase() === y.text.toLowerCase() ? `Python cares about big and small letters. Look at  ${x.text}`
      : memNear(x.text, y.text) ? `Check the word  ${x.text}  . Is it spelled right?`
      : memFixed(y.text) ? memBlanks(y.text) : `Use  ${y.text}  here, not  ${x.text}`;
    if (y.kind === "name" && memFixed(y.text)) return memBlanks(y.text);          // a number or a mark where the command goes
    if (y.kind === "num") return x.kind === "num" ? "Check the number." : "A number goes here.";
    if (y.text === "(" || y.text === ")") return "Check the brackets  ( )";
    if (y.text === ":") return "This line ends with a  :";
    return "Not quite. Look at the line again.";
  }
  return a.length > b.length ? (a[b.length].text === ":" ? "This line doesn't need a  :  at the end." : "There's something extra at the end of the line.") : "";
}
function memCheck(mi) {
  const lines = $("code").value.split("\n"), whole = view.coach[mi][0], indent = /^ */.exec(whole)[0];
  const mine = lines[mi].trim();
  if (!mine) { memOops = "Type the line first, then press Enter."; paintCoach(); return false; }
  const why = memMatch(mine, whole.trim());
  if (why) {
    memTries++;
    StageSFX.play("pop");
    if (memTries >= 2) easeDown(mi);
    if (easeAt(mi)) memOops = why;
    paintCoach();
    return false;
  }
  memLines[mi] = indent + mine;
  easeDone[mi] = easeAt(mi);
  easeOff = 0;
  memOops = easeSaid = "";
  memTries = 0;
  const target = coachTarget(), last = mi === view.coach.length - 1;
  const r = $("code").getBoundingClientRect(), pay = view.best[0] ? "" : ` +${easeDone[mi]}`;
  memCombo++;
  StageSFX.climb(Math.min(14, memCombo * 2));
  memPop(memCombo >= 2 ? `🧠 x${memCombo}!${pay}` : `🧠${pay || " Yes!"}`, r);
  if (memCombo % 5 === 0) {
    setTimeout(() => { memPop(`🔥 ${memCombo} in a row by yourself!`, r); StageSFX.play("jackpot"); Joy.party(60, {x: r.left + r.width / 2, y: r.top + 40}); }, 350);
  }
  if (last) {
    StageSFX.play("tada");
    Joy.party(30, {x: r.left + r.width / 2, y: r.top + 40});
    coachPut(target);
  } else {
    const upto = target.split("\n").slice(0, mi + 1).join("\n");
    coachPut(upto + "\n" + /^ */.exec(view.coach[mi + 1][0])[0]);
  }
  return true;
}
function memPop(text, r) {
  if (PalStage.calm) return;
  const el = document.createElement("div");
  el.className = "mem-pop";
  el.textContent = text;
  el.style.left = `${r.left + 40 + Math.random() * Math.max(10, r.width - 120)}px`;
  el.style.top = `${r.top + 20}px`;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 1300);
}
const SAY_CLUE = "\u0000say";      // the words in say(...) can be anything: shown as words, never as a thing to type
function memClues(line) {
  const seen = new Set(), clues = [];
  for (const t of memTokens(line.trim())) {
    const c = t.kind === "text" ? (t.inSay ? SAY_CLUE : t.text.replace(/'/g, '"'))
      : t.kind === "num" ? t.text
      : t.kind === "name" && !KNOWN.has(t.text) && !KEYWORDS.has(t.text) && !MEM_PYTHON.has(t.text) ? t.text : "";
    if (c && !seen.has(c)) { seen.add(c); clues.push(c); }
  }
  return clues;
}
/** How many of the line's pieces are right so far, so they turn green as they're typed. */
function memGot(mine, want) {
  const a = memTokens(mine), b = memTokens(want);
  let n = 0;
  while (n < b.length && a[n] && (b[n].inSay && b[n].kind === "text" ? /^(["']).*\S.*\1$/.test(a[n].text)
    : b[n].kind === "text" ? /^(["']).*\1$/.test(a[n].text) && memWords(a[n]).toLowerCase() === memWords(b[n]).toLowerCase() : a[n].text === b[n].text)) n++;
  return n;
}
/** The line to look at: all of it, or with gaps in its commands and Python words. */
function easeLine(line, mine, gaps) {
  const got = memGot(mine, line);
  let n = 0;
  return line.replace(/\s+|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\d+|[A-Za-z_]\w*|\S/g, t => {
    if (!t.trim()) return t;
    const done = n++ < got;
    return `<span class="${done ? "got" : n === got + 1 && memOops ? "fix" : ""}">${gaps && !done && memFixed(t) ? esc(t[0]) + '<i class="gap"></i>'.repeat(t.length - 1) : esc(t)}</span>`;
  });
}
function paintMemory(box, names, at) {
  const line = view.coach[at][0].trim(), clues = memClues(line), last = at === view.coach.length - 1, step = easeAt(at);
  const enter = last ? "Enter or ▶ Show time!" : "Enter ↵", mine = $("code").value.split("\n")[at].trim();
  box.innerHTML = stepList(names, at) +
    `<p class="coach-say">${esc(view.coach[at][1])} <button class="hear" data-coach="hear" title="Read this to me" aria-label="Read this to me">🔈</button></p>
     <p class="coach-mem">${easeSaid ? `${fmt(easeSaid)} Then press <b>${enter}</b>`
       : step === 1 ? `👀 <b>Copy this line</b> into the box below 👇 Then press <b>${enter}</b>`
       : step === 2 ? `✏️ <b>Copy this line</b> into the box below 👇 Type a letter in each <i class="gap"></i>. Then press <b>${enter}</b>`
       : `🧠 <b>Write this line yourself</b> in the box below 👇 Then press <b>${enter}</b>`}</p>` +
    (step < 3 ? `<div class="ease-line">${easeLine(line, mine, step === 2)}</div>`
      : clues.length ? `<p class="coach-clues">Use: ${clues.map(c => c === SAY_CLUE ? `your own words inside <kbd>" "</kbd>` : `<kbd>${esc(c)}</kbd>`).join(" · ")}</p>` : "") +
    (memOops ? `<p class="coach-oops soft" role="status">Almost! ${fmt(memOops)}</p>` : "") +
    `<div class="coach-row"><span class="mem-pay" id="easePay">${view.best[0] ? "" : `+${step} 🪙 for this line`}</span></div>`;
  // No button for more help here: they have to try. Stuck a while? The teacher comes over.
  if (step > 1) easeTimer = setTimeout(() => {
    if (!$("easePay")) return;
    $("easePay").textContent = "Stuck? Put your hand up and your teacher will help.";
    $("easePay").dataset.hand = "1";      // ✋ the next ask tells the teacher's page too (rushNews in pixel_joy.js)
  }, EASE_IDLE_MS);
}
// 💻 Passing 10, 25, 50, 100... lines of code written in missions.
function linesWin(r) {
  if (!r.lines_milestone) return "";
  return `<p class="win-lines">💻 ${r.lines_milestone} lines of code! You're a real coder!</p>`;
}
// 🔮 Today's quiz is waiting: say so on the win card too, not only by Pip in the Hang out.
function quizButton() {
  return S.quiz_left && !S.hang.needs ? ` <button class="btn" data-quiz-open="1">🔮 Pip's Quiz (${S.quiz_left})</button>` : "";
}
function playMoreWin(r) {
  return r.play_more && !S.hang.needs ? `<p class="win-more">🎮 Games in the Hang out pay +${r.play_more} more today!</p>` : "";
}
function memoryWin(r) {
  if (!r.typed) return "";
  return `<p class="win-memory">🧠 ${r.typed} line${r.typed === 1 ? "" : "s"} by yourself! +${r.typed_coins} 🪙</p>`;
}

// ---- Show time --------------------------------------------------------------------------
function captionFor(s) {
  const line = s.line ? `<b>Line ${s.line}:</b> ` : "";
  const says = {
    say: () => `your pal says "${esc(s.text)}"`, walk: () => `your pal walks to spot ${s.to}`,
    jump: () => "your pal jumps", spin: () => "your pal spins", wave: () => "your pal waves", dance: () => "your pal dances",
    cheer: () => "your pal cheers", feel: () => `your pal feels ${esc(s.mood)}`, wait: () => "your pal waits",
    note: () => s.name === "rest" ? "🎵 your pal rests" : `🎵 your pal sings ${esc(s.name)}`,
    hearts: () => "hearts float up", stars: () => "stars float up", confetti: () => "confetti falls",
    event: () => "👆 Pip clicks your pal to test it",
  };
  return says[s.do] ? line + says[s.do]() : "";
}
async function playSteps(steps) {
  await stage.play(steps, {onStep(s) {
    setRunLine(s.line);
    const text = captionFor(s);
    if (text) $("caption").innerHTML = text;
  }});
  setRunLine(0);
}
async function runShow() {
  if (running || !mode || coachBlocks()) return;
  if (wantsGuess()) { askGuess(); return; }
  if (guessWaiting) { guessWaiting = false; paintCoach(); }
  running = true;
  stopPokes();
  paintCoach();
  $("palSelect").disabled = true;           // a new pal mid-show would cut the show short
  const ticket = ++runTicket;
  saveCode();
  StageSFX.wake();
  document.activeElement.blur();
  $("doRow").classList.add("playing");
  $("runButton").disabled = true;
  verdict(null);
  setBand(0);
  $("caption").textContent = "The curtain goes up...";
  let out = null;
  try { out = await post("/pixel/run", {id: me, level: mode, show_off: mode === "free" ? showOff : null, class_mission: mode === "free" ? classMission : null, xmas: mode === "free" ? xmasOn : null, code: $("code").value, guess: guessPick, fixing: fixOn, eased: view.coach ? view.coach.map((_, i) => easeDone[i] ?? null) : null,
                                         by_order: typeof LinesOrder !== "undefined" && LinesOrder.take()}); } catch (_) {}
  if (ticket !== runTicket) return;
  if (out && classMission && mode === "free" && !out.error) {    // ✍️ a classmate's mission
    const won = out.rewards && out.rewards.class_mission, all = out.stars && out.stars.length && out.stars.every(Boolean);
    paintClassMission(out.stars || []);
    setTimeout(() => flashToast(won ? `✍️ You did it! +${won.coins} 🪙` : all ? "✍️ Done again!" : "✍️ Not yet: check the ☆ under the mission."), 1500);
  }
  if (out && showOff && mode === "free" && !out.error) {        // 🏗️ said once the show has had time to start
    const won = out.rewards && out.rewards.show_off, ask = (S.chapters.find(c => c.key === showOff) || {}).show_off;
    if (out.stars && out.stars[0]) paintShowOff(true);
    setTimeout(() => flashToast(won ? `🏗️ Shown off! +${won.coins} 🪙 Your show is on 🎬 Shows.`
      : out.stars && out.stars[0] ? "🏗️ Shown off again! Your show is on 🎬 Shows." : `🏗️ Not yet: ${ask}`), 1500);
  }
  if (!out) {
    finishRun();
    verdict(`<p>The computer didn't answer. Check the Wi-Fi, then press Show time! again.</p>`, "bad");
    return;
  }
  if (out.error && !out.steps) {
    finishRun();
    missed();
    verdict(`<p>${fmt(out.error)}</p>${Bugs.seen(out)}${stuckOffer()}`, "bad");
    return;
  }
  resetStage();
  keepShow(out);
  await playSteps(out.steps);
  if (ticket !== runTicket) return;
  finishRun();
  if (out.state) { S = out.state; showStars(); }
  if (out.error) {
    setBand(out.line || 0);
    stage.sigh();
    $("caption").textContent = out.line ? `The show stopped on line ${out.line}.` : "The show stopped.";
    missed();
    const help = stuckOffer(), turn = help && (remixOn || fixOn);       // the help says what to do, and it has to fit
    verdict(`<p>${fmt(out.error)}</p>${typoChip(out)}${Bugs.seen(out)}${turn ? "" : "<p>Fix that line, then press Show time! again.</p>"}${help}`, "bad");
    return;
  }
  if (view.free) {
    stage.cheer();
    $("caption").textContent = "What a show!";
    if (xmasOn) xmasVerdict(out);
    else verdict(`<p><b>🎬 What a show!</b> Change anything you like, then press Show time! again. Your code is saved.</p>${namesHtml(out.names)}`, "good");
    if (out.grid_pic) $("verdict").insertAdjacentHTML("beforeend", gridPicHtml(out.grid_pic));
    showRewards(out.rewards || {});
    if (out.rewards && out.rewards.bug) $("verdict").insertAdjacentHTML("afterbegin", Bugs.caught(out.rewards.bug));
    paintSteps("stage");
    listenForPokes(out);
    return;
  }
  if (out.stars[0]) easeDone = {};          // counted: each line's step moves once a finish
  drawGoals(out.stars.map((g, i) => g || view.best[i]));
  view.best = out.stars.map((g, i) => g || view.best[i]);
  if (out.rewards.fixed) { stage.cheer(); fixDone(out); }
  else if (out.rewards.remixed) { stage.cheer(); remixDone(out); }
  else if (fixOn) {
    stage.sigh();
    const looking = $("code").value === view.fix.code;        // the first look at what goes wrong isn't a miss
    $("caption").textContent = looking ? "Did you see the bug?" : "The bug is still there.";
    missed();
    if (looking) verdict(`<p>👀 Did you see it? <b>${fmt(view.fix.ask)}</b></p><p>Now find the line that does it, change it, then press Show time!</p>`);
    else verdict(stuckOffer() || `<p>The show ran, but the bug is still there: <b>${fmt(view.fix.ask)}</b></p><p>Look at the code again, fix it, then press Show time!</p>`, "bad");
  }
  else if (out.stars[0]) { if (remixOn) missed(); else missStreak = 0; stage.cheer(); missionDone(out); }
  else {
    stage.sigh();
    $("caption").textContent = "Not quite yet.";
    missed();
    verdict(`<p>${fmt(out.reply || "Not quite. Read the job again.")}</p>${stuckOffer()}${out.can_ask ? `<p class="next"><button class="btn" data-ask-friend="${esc(mode)}">🙋 Ask a friend who's done it</button></p>` : ""}`, "bad");
  }
  paintYourTurn();
  paintCoach();
  if (out.names && !view.free) $("verdict").insertAdjacentHTML("beforeend", namesHtml(out.names));     // 🔎 only after a win
  if (out.grid_pic) $("verdict").insertAdjacentHTML("beforeend", gridPicHtml(out.grid_pic));
  if (out.rewards.guess) $("verdict").insertAdjacentHTML("afterbegin", guessLine(out.rewards.guess));
  if (out.rewards.bug) $("verdict").insertAdjacentHTML("afterbegin", Bugs.caught(out.rewards.bug));
  // 👆 last, once everything else is in the box, so its "does it fit?" check sees the whole box
  if (out.stars[0] && out.rewards.first && !out.rewards.fixed && !out.rewards.remixed && !fixOn) lineAskFor(out.steps);
  guessPick = null;
  Prizes.won(out.rewards);
  Quest.won(out.rewards);
  if (out.rewards.helped_by) {         // 🙏 a thank-you, picked from the kind words
    const words = (S.hang && S.hang.kind_words) || {};
    $("verdict").insertAdjacentHTML("beforeend", `<p class="next thanks-row">🤝 You did it with <b>${esc(out.rewards.helped_by)}</b>'s help! Say thank you:
      <select data-thanks="1" aria-label="A thank-you word"><option value="">Pick a kind word…</option>${Object.entries(words).map(([k, w]) => `<option value="${esc(k)}">${esc(w)}</option>`).join("")}</select></p>`);
  }
  if (out.rewards.tabs_opened) { freshTabs(out.rewards.tabs_opened); if (!out.rewards.first) flashToast(tabsWords(out.rewards.tabs_opened)); }
  if (out.rewards.mastered) setTimeout(masteredCard, PalStage.calm ? 0 : 900);
  if (out.rewards.first) celebrate(out.rewards);
  else if (out.rewards.monster) flashToast(out.rewards.monster.left > 0 ? `💥 Your code hit the 🐲 Bug monster! ${out.rewards.monster.left} to go.` : "💥 The last hit! The class beat the 🐲 Bug monster! 🎉");
  else if (out.rewards.gained) { flyStars(out.rewards.gained); showRewards(out.rewards); }
  else showRewards(out.rewards);
  paintSteps("stage");
  listenForPokes(out);
}
// ---- Click Me!: after a show whose code has def on_click():, a click on the pal runs it ------------
// Each click runs the program again with every click so far (so clicks() counts up), and the
// stage plays only what this click does, lighting up each line as it runs.
// def on_key(key): works the same way with the arrow keys and space, when the editor isn't in use.
let poke = null;
const POKE_KEYS = {ArrowLeft: "left", ArrowRight: "right", ArrowUp: "up", ArrowDown: "down", " ": "space"};
function listenForPokes(out) {
  const hears = out.error ? [] : (out.events || []).filter(e => e === "click" || e === "key");
  poke = hears.length ? {code: $("code").value, level: mode, events: [], queue: [], ticket: 0, hears, seed: out.seed || 0} : null;     // the show's own surprises
  $("stageHost").classList.toggle("pokeable", !!poke && hears.includes("click"));
  if (!poke) return;
  if (hears.includes("key")) document.activeElement.blur();      // so the keys go to the pal, not the code
  $("caption").innerHTML = [hears.includes("click") && "👆 Now <b>click your pal</b> on the stage!",
                            hears.includes("key") && "⌨️ Press the <b>arrow keys</b> or <b>space</b>!"].filter(Boolean).join(" ");
}
function stopPokes() {
  poke = null;
  $("stageHost").classList.remove("pokeable");
}
function pokePal() { if (poke && poke.hears.includes("click")) sendPoke("click"); }
async function sendPoke(event) {
  if (!poke || running) return;
  if ($("code").value !== poke.code || mode !== poke.level) {
    stopPokes();
    $("caption").textContent = "Your code changed. Press Show time! to try it.";
    return;
  }
  const mine = poke;
  if (mine.busy) { if (mine.queue.length < 8) mine.queue.push(event); return; }      // one at a time to the server; quick presses wait in line
  const ticket = ++mine.ticket;
  mine.busy = true;
  mine.events.push(event);
  if (event === "click") StageSFX.play("click");
  const out = await post("/pixel/poke", {id: me, level: mine.level, code: mine.code, events: mine.events, seed: mine.seed}).catch(() => null);
  mine.busy = false;
  if (poke !== mine || ticket !== mine.ticket) return;          // a new show took over
  if (mine.queue.length) sendPoke(mine.queue.shift());
  if (!out || out.error) {
    stopPokes();
    if (out && out.error) { setBand(out.line || 0); verdict(`<p>${fmt(out.error)}</p><p>Fix that line, then press Show time! again.</p>`, "bad"); }
    return;
  }
  $("caption").innerHTML = event === "click" ? `👆 Click ${mine.events.filter(e => e === "click").length}!` : `⌨️ ${event.slice(4)}`;
  await stage.play(out.steps, {onStep(s) { if (poke === mine && ticket === mine.ticket) setRunLine(s.line); }});
  if (poke === mine && ticket === mine.ticket) setRunLine(0);
}
// Misses in a row. With the guide off, three bring an offer of the guide back, right where they're
// looking. In Your turn and Fix it each miss brings more help: the hint, then (Fix it) which line,
// then that line fixed, and a way to leave it for later.
let missStreak = 0;
function missed() {
  if (view.free || (fixOn && $("code").value === view.fix.code)) return;      // Pip's bug running is how a Fix it starts
  missStreak++;
  if (missStreak < 2 || !(remixOn || fixOn)) return;
  if (remixOn) remixHint = true;
  else fixHint = true;
  paintYourTurn();
}
function stuckOffer() {
  return stuckHelp() + (missStreak >= 4 ? `<p class="next br-offer">${Breather.button()} Lots of tries! A short break helps your brain.</p>` : "");
}
function stuckHelp() {
  if (remixOn || fixOn) {
    if (missStreak < 3) return "";
    const where = fixOn && view.fix.where;
    if (where) setBand(where.line);
    const later = `<button class="btn" data-turn-later="1">😌 Leave it for later</button>`;
    if (!where) return `<p>😌 A tricky one! That's OK. Look at the 💡 hint on the left, or pick one:</p>
      <p class="next">${fixOn ? "" : `<button class="btn main" data-turn-again="1">↩ Start again from code that works</button> `}${later}</p>`;
    const answer = missStreak >= 4 ? where.answer : "";
    return `<p class="fix-later">${later}</p><p>😌 A tricky one! That's OK. 🔦 The bug is on <b>line ${where.line}</b>.${!answer ? "" : answer.includes("\n") ? " Here is code that works:" : " It should be:"}</p>` +
      (answer ? `<pre class="fix-answer">${esc(answer)}</pre>` : "");
  }
  if (missStreak < 3 || coachMode() || view.build) return "";
  return `<p class="next"><button class="btn main" data-steps="1">🖐 Show me step by step</button> Stuck? That's OK. The guide shows every key.</p>`;
}
function finishRun() {
  const was = running;
  running = false;
  if (was && mode) paintCoach();
  $("palSelect").disabled = false;
  $("runButton").disabled = false;
  $("doRow").classList.remove("playing");
}
// ✅ A finish says plainly that it's done, and the next step names the next mission,
// so there's one obvious thing to press (ej, Dec 4: "it isn't obvious they completed it").
function levelOf(key) { return S.chapters.flatMap(c => c.levels).find(l => l.key === key); }
function levelIcon(key) { const ch = S.chapters.find(c => c.levels.some(l => l.key === key)); return ch ? ch.icon : ""; }
function nextLabel(next) { return `Next: ${levelIcon(next.key)} ${esc(next.name)} →`; }
function doneLine(what = "done!") {
  const l = levelOf(mode);
  return `<p class="done-big">✅ <b>${l ? `${levelIcon(l.key)} ${esc(l.name)}` : "Mission"}</b>: ${what}</p>`;
}
// The extras (🎨 Your turn, 🐞 Fix it) go on their own quieter line under the big Next button.
function extraLine(html) { return html.trim() ? `<p class="next done-extra"><span>Extra, if you like:</span>${html}</p>` : ""; }
// A short banner across the stage, gone by itself.
let doneTimer = 0;
function doneBanner(text) {
  const wrap = $("stageHost").parentElement;
  let el = wrap.querySelector(".done-banner");
  if (!el) { el = document.createElement("div"); el.className = "done-banner"; el.setAttribute("role", "status"); wrap.appendChild(el); }
  el.textContent = text;
  el.hidden = false;
  clearTimeout(doneTimer);
  doneTimer = setTimeout(() => { el.hidden = true; }, 2600);
}
// ✅ A mission that's already won (after a reload, or back from the Hang out) says what's next
// with a button right there: "Pick what's next" with nothing to pick was a dead end.
function coachNext() {
  const order = S.chapters.flatMap(c => c.levels), next = order[order.findIndex(l => l.key === mode) + 1];
  if (next && S.check === next.key) return `<p class="coach-next">👉 Next is 🔮 Pip's check.</p><div class="coach-row"><button class="btn main" data-mission="${esc(next.key)}">🔮 Pip's check →</button></div>`;
  if (next && !next.open) return `<p class="coach-next">👉 Pick a mission in <b>Missions</b>, at the top.</p>`;
  return `<p class="coach-next">👉 What's next:</p><div class="coach-row">${nextButton(next)}</div>`;
}
function nextButton(next) {
  return next ? `<button class="btn main next-big" data-mission="${esc(next.key)}">${nextLabel(next)}</button>` : firstGameButton();
}
// 🕹️ After the very last mission the next step is a real game: 📘 First game, step by step, in the Arcade.
function firstGameButton(main = true) {
  return `<button class="btn ${main ? "main next-big" : ""}" data-firstgame="1">Next: 🕹️ Your first real game →</button>`;
}
function remixDone(out) {
  view.remix.done = true;
  remixOn = false;
  confettiBurst();
  StageSFX.play("fanfare");
  const order = S.chapters.flatMap(c => c.levels), next = order[order.findIndex(l => l.key === mode) + 1];
  $("caption").textContent = "You changed the code yourself!";
  doneBanner("✅ Your turn: done!");
  verdict(`${doneLine("🎨 Your turn done!")}<p>You changed the code yourself. That's real coding!</p>
    <p class="next">${nextButton(next)}</p>${extraLine(fixButton())}${Quest.brickLine(out.rewards)}`, "good");
}
// 👆 After a first finish, one quick optional question that ties a line to what the pal did:
// "Which line made your pal wave?" Tapping a line number lights that line up in the code.
const LINE_ASK = {jump: () => "jump", wave: () => "wave", spin: () => "spin", dance: () => "dance", cheer: () => "cheer",
                  say: s => `say "${s.text}"`, feel: s => `look ${s.mood}`, walk: () => "walk"};
let lineAsk = null;
function lineAskFor(steps) {
  lineAsk = null;
  const lines = $("code").value.split("\n").length;
  if (lines < 3) return;
  const byDo = {};
  for (const s of steps || []) if (s.line && LINE_ASK[s.do]) (byDo[s.do + (s.do === "say" ? s.text : s.do === "feel" ? s.mood : "")] ||= new Set()).add(s.line);
  const pick = (steps || []).filter(s => s.line && LINE_ASK[s.do] && byDo[s.do + (s.do === "say" ? s.text : s.do === "feel" ? s.mood : "")].size === 1);
  if (!pick.length) return;
  const s = pick[Math.floor(Math.random() * pick.length)];
  lineAsk = {line: s.line, what: LINE_ASK[s.do](s)};
  $("verdict").insertAdjacentHTML("beforeend", `<p class="line-ask">👆 Quick one: which line made your pal <b>${esc(lineAsk.what)}</b>? ${
    Array.from({length: lines}, (_, i) => `<button class="btn" data-line-ask="${i + 1}">${i + 1}</button>`).join("")}</p>`);
  const v = $("verdict");
  if (v.scrollHeight > v.clientHeight + 2) { v.querySelector(".line-ask").remove(); lineAsk = null; }     // no room: skip it, never squash the buttons
}
function lineAskAnswer(n) {
  const box = $("verdict").querySelector(".line-ask");
  if (!lineAsk || !box) return;
  const right = n === lineAsk.line;
  setRunLine(lineAsk.line);
  setTimeout(() => setRunLine(0), 1800);
  if (right) { StageSFX.play("ding"); const r = box.getBoundingClientRect(); Joy.party(24, {x: r.left + r.width / 2, y: r.top}); }
  else StageSFX.play("boing");
  box.innerHTML = right ? `✅ Yes! Line ${lineAsk.line} did that. You can read code!` : `It was line ${lineAsk.line}: look, it's lit up in your code.`;
  lineAsk = null;
}
function missionDone(out) {
  if (remixOn) {
    $("caption").textContent = "The show works!";
    verdict(stuckOffer() || `<p>The show works! But Your turn wants: <b>${fmt(view.remix.ask)}</b></p><p>Change the code a bit more, then press Show time! again.</p>`, "bad");
    return;
  }
  const all = out.stars.every(Boolean), order = S.chapters.flatMap(c => c.levels), at = order.findIndex(l => l.key === mode);
  const next = order[at + 1];
  $("caption").textContent = "The crowd loves it!";
  const more = out.stars.findIndex(g => !g);
  if (!out.rewards.first) doneBanner(all ? "✅ Mission done! ★★★" : "✅ Mission done!");     // a first finish gets the big win card instead
  verdict(`${doneLine(all ? "done! ★★★ A perfect show!" : "done!")}${more >= 0 ? `<p>For the next star: ${fmt(view.goals[more])}${/[.!?]$/.test(view.goals[more]) ? "" : "."}${out.reply ? ` ${fmt(out.reply)}` : ""}</p>` : ""}
    <p class="next">${nextButton(next)}${mode === "m1" ? ` <button class="btn" data-rename="1">Rename my move</button>` : ""}</p>${extraLine(extraButton())}`, "good");
}
// The box always stays on screen, so the stage above it never jumps.
function verdict(html, kind) {
  const box = $("verdict");
  box.className = "panel" + (kind ? " " + kind : "");
  box.innerHTML = html || Quest.idle() || `<p style="color:var(--ink-soft)">Pip is watching. Your result shows up here.</p>`;
  box.querySelectorAll("[data-petpic]").forEach(cv => petPictureInto(cv, cv.dataset.petpic, 3));
  // Error messages are the longest reading on the page, so they can be heard too.
  if ((kind === "bad" || box.querySelector(".done-big")) && "speechSynthesis" in window)
    box.insertAdjacentHTML("afterbegin", `<button class="btn verdict-read" data-read="1" title="Read this to me">🔈 Read it</button>`);
}
// The stage is as big as the column lets it be. Its box is only as tall as the stage, so the
// caption and the win box sit right under it and any spare room is at the bottom of the column
// (a stage held in the middle of a tall box left empty bands above and below it).
function fitScreen() {
  const wrap = $("stageHost").parentElement, side = wrap.parentElement, room = wrap.getBoundingClientRect();
  if (!room.width) return;
  const narrow = matchMedia("(max-width: 900px)").matches;       // 📱 one column: the page scrolls, so the full width
  if (narrow) { wrap.style.height = ""; $("stageHost").style.width = Math.floor(room.width - 6) + "px"; return; }
  const gap = parseFloat(getComputedStyle(side).rowGap) || 0, others = [...side.children].filter(c => c !== wrap && c.offsetParent);
  const free = side.clientHeight - others.reduce((h, c) => h + c.getBoundingClientRect().height + gap, 0);
  const w = Math.max(160, Math.floor(Math.min(room.width - 6, (free - 6) * 16 / 9)));
  $("stageHost").style.width = w + "px";
  wrap.style.height = Math.ceil(w * 9 / 16 + 6) + "px";
}
let hintsShown = 0;
let hintCode = "";
function showHint() {
  if (!view) return;                  // the mission is still on its way
  if (view.free && !xmasOn) {         // the Free stage gives ideas, one after another
    const [title, code] = view.ideas[hintsShown++ % view.ideas.length];
    hintCode = code;
    verdict(`<p><b>💡 ${esc(title)}</b> <button class="btn main" data-copy="1">Use this idea</button> Then change it to make it yours!</p>
      <pre style="margin:2px 0 0;font:14px/18px var(--mono);white-space:pre-wrap">${esc(code)}</pre>`);
    return;
  }
  const hints = view.hints, text = hints[Math.min(hintsShown, hints.length - 1)];
  hintCode = hints[hints.length - 1];
  const isCode = hintsShown >= hints.length - 1;
  hintsShown++;
  verdict(isCode
    ? `<p><b>Here's one way to do it:</b></p><pre style="margin:2px 0 0;font:14px/18px var(--mono);white-space:pre-wrap">${esc(text)}</pre><p class="next"><button class="btn" data-copy="1">Use this code</button></p>`
    : `<p>💡 ${fmt(text)}</p>`, "help");
  $("verdict").scrollIntoView({block: "nearest"});     // 📱 one column: the help is further down the page
}

let toastTimer = 0;
function showRewards(r) {
  const lines = [];
  if (r.gained) lines.push(`+${r.gained} ★`);
  if (r.coins) lines.push(`+${r.coins} 🪙`);
  for (const b of r.badges || []) lines.push(`${b.icon} ${b.name}`);
  if (!lines.length) return;
  $("toast").textContent = lines.join("   ");
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $("toast").hidden = true; }, 4200);
}

// ---- The big win ---------------------------------------------------------------------------
// A first finish gets the whole thing: stars, confetti and a gift box to tap open.
function flyStars(n) {
  const to = $("starCount").getBoundingClientRect();
  if (PalStage.calm || !to.width) { showStars(); return; }
  for (let i = 0; i < Math.min(n, 3); i++) {
    const el = document.createElement("div");
    el.className = "fly-star";
    el.textContent = "★";
    el.style.setProperty("--dx", `${to.left + to.width / 2 - innerWidth / 2}px`);
    el.style.setProperty("--dy", `${to.top + to.height / 2 - innerHeight / 2}px`);
    el.style.animationDelay = `${i * 140}ms`;
    document.body.appendChild(el);
    setTimeout(() => { StageSFX.climb(i * 3); el.remove(); $("starCount").classList.remove("bump"); void $("starCount").offsetWidth; $("starCount").classList.add("bump"); }, 800 + i * 140);
  }
}
function confettiBurst() {
  if (PalStage.calm) return;
  const box = $("winBits"), colours = ["#ff5fa2", "#ffd93b", "#35d0bd", "#7ab8ff", "#c5a3ff"];
  box.innerHTML = Array.from({length: 46}, (_, i) =>
    `<i style="left:${Math.random() * 100}%;background:${colours[i % 5]};animation-delay:${Math.random() * .5}s;animation-duration:${1.3 + Math.random()}s"></i>`).join("");
}
function showWinButtons(r) {
  $("winDo").innerHTML = winButtons(r);
  Prizes.paint($("winDo"));
}
function winButtons(r) {
  const order = S.chapters.flatMap(c => c.levels), next = order[order.findIndex(l => l.key === mode) + 1];
  if (next && S.check === next.key) return `<button class="btn main" data-mission="${esc(next.key)}">🔮 Pip's check →</button>${winTurnButton()}`;
  const hang = !S.hang.needs;
  if (S.lesson) return `${next ? `<button class="btn main" data-mission="${esc(next.key)}">${nextLabel(next)}</button>` : firstGameButton()}${winTurnButton()}`;
  if (r.hang_opened) return `<button class="btn main" data-view="hang">🎉 Go to the Hang out!</button>${next ? ` <button class="btn" data-mission="${esc(next.key)}">${nextLabel(next)}</button>` : ""}`;
  if (mode === "m1") return `<button class="btn main" data-view="hang">🎉 Go show everyone!</button>${next ? ` <button class="btn" data-mission="${esc(next.key)}">${nextLabel(next)}</button>` : ""}${S.free_open && extraOn("free") ? ` <button class="btn" data-mission="free">🎬 Free stage</button>` : ""}`;
  return `${next ? `<button class="btn main" data-mission="${esc(next.key)}">${nextLabel(next)}</button>` : firstGameButton()}${winTurnButton()}${quizButton()}${hang && !quizButton() ? ` <button class="btn" data-view="hang">🎉 Hang out</button>` : ""}`;
}
// 🔥 Missions finished one after another in this sitting. It only ever counts up, and
// says nothing when it starts again, so nobody is told they broke a streak.
let winRow = 0;
function streakLine() {
  if (winRow < 2) return "";
  const fire = winRow >= 8 ? "🔥🔥🔥" : winRow >= 5 ? "🔥🔥" : "🔥";
  return `<p class="win-streak">${fire} ${winRow} missions in a row! ${fire}</p>`;
}
// 🍀 Now and then the server says a mission paid double.
// ⚡ And while the teacher's Double coins is on, every mission does. Both at once is x4!
function luckyLine(r) {
  if (r.lucky && r.rush) return `<p class="win-lucky">🍀⚡ LUCKY + DOUBLE COINS: x4! +${r.coins} 🪙</p>`;
  if (r.rush) return `<p class="win-lucky">⚡ DOUBLE COINS! +${r.coins} 🪙 ⚡</p>`;
  return r.lucky ? `<p class="win-lucky">🍀 LUCKY! Double coins: +${r.coins} 🪙 🍀</p>` : "";
}
// 🔓 Coding just opened more of the Hang out.
const tabsWords = panes => `🔓 You opened ${panes.map(p => TAB_NAMES[p]).join(" and ")} in the Hang out!`;
function tabsLine(r) {
  if (r.tabs_opened && !r.hang_opened) return `<p class="guess-said win-tabs">${tabsWords(r.tabs_opened)}</p>`;
  const shut = S.hang.shut || {}, soon = r.hang_opened && Object.keys(shut).length ? Math.min(...Object.values(shut)) : 0;
  if (!soon) return "";            // 🎉 the Hang out just opened: say what a bit more coding opens in it
  const panes = Object.keys(shut).filter(p => shut[p] === soon);
  return `<p class="guess-said win-tabs">🔓 Code ${missionsWord(soon)} to open ${panes.map(p => TAB_NAMES[p]).join(" and ")} in it too!</p>`;
}
// 🫙 A bug fixed on the way to this win: one short line, so the win card doesn't hide it.
function bugWin(r) {
  return r.bug ? `<p class="guess-said">${r.bug.emoji} ${r.bug.new ? "NEW for your 🫙 jar: " : "Caught on the way: "}<b>${esc(r.bug.name)}</b>!</p>` : "";
}
// 🐲 The Bug monster (the teacher lets it in): every mission, Your turn or Fix it is one hit from the whole class.
function monsterWin(r) {
  if (!r.monster) return "";
  const left = r.monster.left;
  return `<p class="guess-said">💥 Your code hit the 🐲 Bug monster! ${left > 0 ? `<b>${left}</b> more ${left === 1 ? "hit" : "hits"} from the class to beat it.` : "<b>That was the last hit. The class beat it!</b> 🎉"}</p>`;
}
// What every ask says about it: tell them once when it comes, and once when it falls.
function monsterNews(m) {
  if (!m) return;
  const tag = m.mid + (m.beaten ? "!" : "");
  if (sessionStorage.getItem("pixelMonster") === tag) return;
  sessionStorage.setItem("pixelMonster", tag);
  if (!m.beaten) flashToast("🐲 A Bug monster is here! Every mission you finish hits it. Beat it with your class!");
  else if (m.mine) { flashToast(`🎉 Your class beat the Bug monster! You helped: +${m.prize} 🪙 and a 🎟️ golden ticket`); refreshState(); }
  else flashToast("🎉 Your class beat the Bug monster!");
}
function celebrate(r) {
  const n = view.best.filter(Boolean).length, lvLine = Joy.levelLine();
  winRow++;
  $("winTitle").textContent = mode === "m1" ? "Your own move!" : r.hang_opened ? "The Hang out is open!" : "✅ Mission done!";
  const l = levelOf(mode), named = l ? `<p class="win-name">${levelIcon(l.key)} ${esc(l.name)}: done!</p>` : "";
  $("winStars").innerHTML = [0, 1, 2].map(i => `<span class="${i < n ? "on" : ""}" style="animation-delay:${i * 180}ms">★</span>`).join("");
  $("winBody").innerHTML = named + luckyLine(r) + lvLine + tabsLine(r) + linesWin(r) + memoryWin(r) + bugWin(r) + monsterWin(r) + streakLine() + (r.guess ? guessLine(r.guess) : "") + playMoreWin(r);
  $("winDo").innerHTML = "";
  $("win").hidden = false;
  confettiBurst();
  StageSFX.play("fanfare");
  if (winRow >= 2) setTimeout(() => StageSFX.climb(Math.min(14, winRow * 2)), 900);
  if (r.lucky || r.rush) setTimeout(() => StageSFX.play("jackpot"), 600);
  if (r.lines_milestone) setTimeout(() => { StageSFX.play("levelup"); Joy.party(90); }, 1200);
  if (r.gained) flyStars(r.gained);
  if ((r.badges && r.badges.length) || r.coins) showRewards({badges: r.badges, coins: r.coins});
  if (r.eggs) S.hang.eggs = r.eggs;
  const questNote = () => { const said = $("winBody").querySelector(".win-quest"); if (!said) $("winBody").insertAdjacentHTML("beforeend", Quest.winLines(r)); };
  const eggNote = () => { if (r.egg && !$("winBody").querySelector(".win-egg")) $("winBody").insertAdjacentHTML("beforeend",
    `<p class="guess-said win-egg">🥚 You finished the whole chapter! A ${esc(r.egg_name.toLowerCase())} for you. Hatch it in the Hang out: 🐾 Pets.</p>`); };
  const cardNote = () => {      // 🗂️ Pet card opens My card in the Hang out
    if (mode !== "f1" || !S.hang || S.hang.card || $("winBody").querySelector(".win-mycard")) return;
    S.hang.card_open = true;
    $("winBody").insertAdjacentHTML("beforeend", `<p class="guess-said win-mycard">🗂️ Now code a card about you! Friends see it when they high-five you: 🎉 Hang out → 🧢 Me.</p>`);
  };
  const after = () => { eggNote(); questNote(); cardNote(); return r.move ? showMoveNames(r) : showWinButtons(r); };
  if (!r.gift) { after(); return; }
  $("winBody").innerHTML = named + luckyLine(r) + lvLine + tabsLine(r) + linesWin(r) + memoryWin(r) + bugWin(r) + monsterWin(r) + streakLine() + (r.guess ? guessLine(r.guess) : "") + playMoreWin(r) + `<button class="gift-box" id="giftOpen" aria-label="Open your gift"><span>🎁</span>Tap to open!</button>`;
  $("winDo").innerHTML = `<button class="btn" id="giftLater">Open it later</button>`;
  $("giftLater").addEventListener("click", after);
  $("giftOpen").addEventListener("click", () => {
    const gift = S.hang.catalog[r.gift];
    StageSFX.play("gift");
    confettiBurst();
    $("winBody").innerHTML = `<div class="gift-open"><canvas id="giftPic"></canvas><b>${esc(gift.name)}!</b><small>Wear it in the Hang out: press 🧢 Me.</small></div>`;
    wearInto($("giftPic"), r.gift, 9);
    $("winDo").innerHTML = "";
    if (r.move) setTimeout(after, PalStage.calm ? 0 : 1100); else after();
  });
}
function moveMeaning(move) {
  return `<ul class="move-perks">
    <li class="${move.loop ? "on" : ""}">${move.loop ? "✅" : "⬜"} A for loop gives it a <b>sparkle trail</b></li>
    <li class="${move.big ? "on" : ""}">${move.big ? "✅" : "⬜"} 8 actions gives it a <b>big finish</b>: you have ${move.actions}</li></ul>`;
}
function nameTiles() {
  return `<div class="name-tiles">${S.hang.names.map(n => `<button class="btn" data-move-name="${esc(n)}">${esc(n)}</button>`).join("")}</div>`;
}
function showMoveNames(r) {
  const unlocked = r.free_opened && extraOn("free") ? `<p class="guess-said">🔓 New: 🎬 Free stage, with stage toys like  scene("beach")  and  friend("cat")!</p>` : "";
  $("winBody").insertAdjacentHTML("beforeend", `${unlocked}${moveMeaning(r.move)}<p class="win-ask">Pick a name for your move:</p>${nameTiles()}`);
  $("winDo").innerHTML = "";
  nameThen(() => showWinButtons(r));
}
function askMoveName() {
  $("winTitle").textContent = "Rename your move";
  $("winStars").innerHTML = "";
  $("winBody").innerHTML = nameTiles();
  $("winDo").innerHTML = "";
  $("win").hidden = false;
  nameThen(() => { $("win").hidden = true; });
}
function nameThen(done) {
  $("winBody").querySelectorAll("[data-move-name]").forEach(b => b.addEventListener("click", async () => {
    const out = await post("/pixel/move/name", {id: me, name: b.dataset.moveName}).catch(() => null);
    if (out && out.state) S = out.state;
    StageSFX.play("ding");
    $("winBody").querySelector(".win-ask")?.remove();
    $("winBody").querySelector(".name-tiles").innerHTML = `<p class="named">✨ ${esc(b.dataset.moveName)} ✨</p>`;
    done();
  }));
}

// ---- Missions and trophies ---------------------------------------------------------------------
function openMissions() {
  const hereKey = (S.chapters.find(ch => ch.levels.some(l => l.key === (mode === "free" ? S.current : mode))) || {}).key;
  $("missionList").innerHTML = Quest.mapTop() + S.chapters.map(ch => `<section class="map-ch${S.magic.won[ch.key] ? " done" : ""}${ch.key === hereKey ? " here-ch" : ""}"><h3>${ch.icon} ${esc(ch.name)}${
    ch.key === hereKey ? ` <span class="you-here">📍 You are here</span>` : ""}</h3>${mapAbout(ch)}<div class="lvls">${
    ch.levels.map(l => {
      const n = l.stars.filter(Boolean).length;
      // 🪙 what's still to earn here: the first finish and each star not got yet
      const pay = S.pay && l.open ? (l.stars[0] ? 0 : S.pay[0]) + (3 - n) * S.pay[1] : 0;
      return `<button class="lvl${l.key === mode ? " here" : ""}" data-mission="${esc(l.key)}" ${l.open || S.check === l.key ? "" : "disabled"}>${l.open ? "" : S.check === l.key ? "🔮 " : "🔒 "}${esc(l.name)}${masteredLevel(l) ? " 💎" : `${l.remixed ? " 🎨" : ""}${l.fixed ? " 🐞" : ""}`}<span class="${n ? "" : "none"}">${"★".repeat(n)}${"☆".repeat(3 - n)}${pay ? ` <b class="lvl-pay">🪙 ${pay}</b>` : ""}</span></button>`;
    }).join("")}</div>${Quest.treasure(ch.key)}</section>`).join("") +
    madeShelf() +
    `<section class="map-ch"><h3>🕹️ Mini Arcade</h3><p class="map-about">Your first real game, one step at a time: move with the arrow keys, a star falls, catch it, game over.</p>` +
    `<div class="lvls"><button class="lvl" data-firstgame="1" ${S.arcade && S.arcade.play ? "" : "disabled"}>${S.arcade && S.arcade.play ? "" : "🔒 "}📘 First game, step by step` +
    `<span class="none">${S.arcade && S.arcade.play ? "A real game!" : "Opens with the Arcade"}</span></button></div></section>` +
    (!extraOn("free") ? "" : `<h3>🎬 Free stage</h3><div class="lvls"><button class="lvl${mode === "free" ? " here" : ""}" data-mission="free" ${S.free_open ? "" : "disabled"}>${S.free_open ? "" : "🔒 "}Free stage<span class="none">${S.free_open ? "Any show you like" : "Finish My Move"}</span></button></div>`);
  $("trophies").innerHTML = S.badges.map(b =>
    `<div class="trophy${b.got ? " got" : ""}"><i>${b.icon}</i><span><b>${esc(b.name)}</b>${esc(b.how)}</span></div>`).join("");
  $("missions").hidden = false;
  const here = $("missionList").querySelector(".here");
  if (here) here.scrollIntoView({block: "center"});         // eighteen chapters: start where they are
}
/** 📚 Class missions on the Missions map: friends' approved ones to do, and your own with how they're doing. */
function madeShelf() {
  const list = (S.class_missions && S.class_missions.list) || [], theirs = list.filter(m => !m.mine), mine = list.filter(m => m.mine);
  if (!list.length) return "";
  return `<h3>📚 Class missions</h3><p class="map-about"><small>Made by your classmates. Do one your own way for ${S.class_missions.coins} 🪙.</small></p><div class="lvls">${
    theirs.map(m => `<button class="lvl" data-class-mission="${esc(m.mid)}" ${S.free_open ? "" : "disabled"}>✍️ ${esc(m.goal)}<span class="${m.done ? "" : "none"}">${m.done ? "✔ Done" : "by " + esc(m.by)}</span></button>`).join("")}${
    mine.map(m => `<button class="lvl" disabled>✍️ ${esc(m.goal)}<span class="none">${m.ok ? `Yours · ${m.solvers} finished it` : "Yours · ⏳ your teacher is checking it"}</span></button>`).join("")}</div>`;
}
/** 🗺️ Under a chapter's name: what it teaches, what finishing it wins, and which friends are there. */
function mapAbout(ch) {
  const s = S.magic.spells[ch.key] || {}, f = (S.friends || {})[ch.key];
  const wins = [`${s.icon} ${esc(s.name)} magic`, `🏷️ the title ${esc(s.title)}`]
    .concat(ch.egg ? [ch.egg === "golden" ? "🌟 a golden egg" : "🥚 a pet egg"] : [], ch.arcade ? ["🕹️ the Arcade, to make your own games"] : []);
  const finished = ch.levels.every(l => l.stars[0]), built = (S.show_offs || []).includes(ch.key);
  return `<p class="map-about">${esc(ch.learn || "")}<small>Finish it to win: ${wins.join(", ")}.</small>${finished && S.free_open && (built || extraOn("show_off")) ? `<span class="map-build">
    <button class="btn${built ? "" : " main"}" data-show-off="${ch.key}">🏗️ Show it off${built ? " ✔" : ` +${S.show_off_coins} 🪙`}</button><small>${esc(ch.show_off)}</small></span>` : ""}${f ? `<span class="map-friends">${
    f.names.map(n => `<i>🚩 ${esc(n)}</i>`).join("")}${f.more ? `<i>+ ${f.more} more</i>` : ""}</span>` : ""}</p>`;
}
function closeSheets() {
  for (const id of ["missions", "bookSheet"]) $(id).hidden = true;
}

// ---- Wiring -------------------------------------------------------------------------------------
document.addEventListener("click", e => {
  const b = e.target.closest("button");
  if (!b) return;
  const d = b.dataset;
  if (d.view) {
    const to = d.mission;                  // read now: showing the view repaints the button
    $("win").hidden = true;
    showView(d.view).then(() => { if (to) openMission(to); });
  }
  else if (d.chip !== undefined) {         // 🎵 each line added rings a note higher than the last
    StageSFX.plink(2 + ($("code").value.match(/\n/g) || []).length * 2);
    $("bookSheet").hidden = true;
    addLine(d.chip);
  }
  else if (d.mission) { $("win").hidden = true; openMission(d.mission); }
  else if (d.firstgame) {                   // 🕹️ fresh state first, so the Arcade tab shows the moment it opens
    $("win").hidden = true; closeSheets();
    refreshState().then(() => showView("arcade")).then(() => { if (Arcade.isOpen()) Arcade.firstGame(); });
  }
  else if (d.showOff) { $("win").hidden = true; openShowOff(d.showOff); }
  else if (d.xmas) openXmas(d.xmas);
  else if (d.xmasOpen) openXmasList();
  else if (d.xmasClose) document.querySelector(".xmas-sheet")?.remove();
  else if (d.classMission) { $("win").hidden = true; openClassMission(d.classMission); }
  else if (d.madeOpen) openMadeForm();
  else if (d.madeClose) document.querySelector(".made-sheet")?.remove();
  else if (d.madeSend) sendMade();
  else if (d.quizOpen) { $("win").hidden = true; openQuiz(); }
  else if (d.lineAsk) lineAskAnswer(Number(d.lineAsk));
  else if (d.rename) askMoveName();
  else if (d.copy) {
    const mine = $("code").value.trimEnd();       // on the Free stage an idea goes under their own show, never over it
    setCode(view.free && mine ? `${mine}\n${hintCode}` : hintCode);
    saveCode();
  }
  else if (d.guess) { guessPick = d.guess === "skip" ? null : Number(d.guess); runShow(); }
  else if (d.remix) { $("win").hidden = true; startRemix(); }
  else if (d.whySlow) showSlowly();
  else if (d.remixHint) { remixHint = true; paintYourTurn(); }
  else if (d.fix) { $("win").hidden = true; startFix(); }
  else if (d.fixHint) { fixHint = true; paintYourTurn(); }
  else if (d.showNew) showsDo("new");
  else if (d.showPerform) showFriends();
  else if (d.show !== undefined) showsDo(deletingShow ? "delete" : "open", Number(d.show));
  else if (d.showDel !== undefined) { deletingShow = d.showDel === "1"; paintShows(); }
  else if (d.read) readAloud([...$("verdict").querySelectorAll("p")].map(p => p.textContent).join(" "));
  else if (d.steps) { missStreak = 0; verdict(null); showSteps(); }
  else if (d.turnAgain) { setCode(view.coach.map(c => c[0]).join("\n")); saveCode(); verdict(null); $("code").focus(); }
  else if (d.turnLater) turnLater();
  else if (d.fixReset) { setCode(view.fix.code); $("code").focus(); }
});
{ const fit = new ResizeObserver(fitScreen), side = $("stageHost").parentElement.parentElement;
  fit.observe(side); for (const c of side.children) if (c !== $("stageHost").parentElement) fit.observe(c); }     // the win box growing makes the stage a bit smaller
$("runButton").addEventListener("click", runShow);
$("stageHost").addEventListener("click", pokePal);
$("skip").addEventListener("click", () => stage.hurry());
// 🐢 Slow: shows at half speed, to follow the lit-up line. Remembered on each computer.
function paintSlow(on) {
  $("slow").setAttribute("aria-pressed", on);
  if (stage) stage.slow(on);
  try { localStorage.setItem("pixelSlow", on ? "1" : "0"); } catch (_) {}
}
$("slow").addEventListener("click", () => paintSlow($("slow").getAttribute("aria-pressed") !== "true"));
try { paintSlow(localStorage.getItem("pixelSlow") === "1"); } catch (_) {}
// Esc, or a click on the dark part around a sheet, closes it.
const SHEETS = {gallerySheet: "closeGallery", bugSheet: "closeBugs", missions: "closeMissions", bookSheet: "closeBook", artSheet: "closeArt", thingSheet: "closeThing", beads: "closeBeads", win: "winClose"};
function closeTopSheet() {
  for (const [sheet, button] of Object.entries(SHEETS)) if (!$(sheet).hidden) $(button).click();
}
addEventListener("keydown", e => { if (e.key === "Escape") closeTopSheet(); });
document.addEventListener("click", e => { if (e.target.classList.contains("sheet")) closeTopSheet(); });
// Reads the mission aloud with the computer's own voice, for anyone who'd rather
// hear it. A second press stops it.
const CODE_WORDS = {"()": " ", "(": " ", ")": " ", '"': " "};
const SYMBOL_NAMES = {"(": "open bracket", ")": "close bracket", '"': "quote mark", ":": "colon", "+": "plus", "=": "equals", "==": "two equals", "[": "open square bracket", "]": "close square bracket"};
$("tipRead").addEventListener("click", () => readAloud($("tip").textContent));
function readAloud(text) {
  if (!("speechSynthesis" in window)) return;
  if (speechSynthesis.speaking) { speechSynthesis.cancel(); return; }
  const said = text.replace(/"\s+marks/g, "quote marks").replace(/(^|\s)(==|[()":+=\[\]])(?=[\s.,]|$)/g, (_, gap, c) => `${gap}${SYMBOL_NAMES[c]}`)   // a symbol on its own is said by name
    .replace(/[()"]/g, c => CODE_WORDS[c]).replace(/\s+/g, " ");
  const line = new SpeechSynthesisUtterance(said);
  line.rate = .92;
  speechSynthesis.speak(line);
}
// 🔈 Easy reading (the teacher's switch): each new step and each new mission is read out once, by itself.
let easySaid = "";
function easyRead() {
  if (!S.easy_read || !("speechSynthesis" in window) || !mode) return;
  const text = coachMode() === "type" ? coachSpeech() : `${$("pipSays").textContent} ${$("job").textContent}`;     // with the typing guide on, only its steps
  if (!text || !text.trim() || text === easySaid) return;
  easySaid = text;
  speechSynthesis.cancel();
  setTimeout(() => readAloud(text), 120);
}
// 🔈 Easy reading also reads the cards that pop up by themselves (🙋 asks, 🐛 Bug of the day, ⌨️ key hints).
function easyReadCard(text) {
  if (!S || !S.easy_read || !("speechSynthesis" in window) || !text) return;
  speechSynthesis.cancel();
  setTimeout(() => readAloud(text), 80);
}
$("readOut").addEventListener("click", () => readAloud(coachWay && coachSpeech() || `${$("pipSays").textContent} ${$("job").textContent}`));
$("hint").addEventListener("click", showHint);
// 🔤 A nearly-right command name: one tap changes that word on that line (they still press Show time!).
function typoChip(out) {
  const m = /I don't know '(\w+)'\. Did you mean\s+(\w+)\(/.exec(out.error || "");
  if (!m || !out.line) return "";
  return `<p class="next"><button class="btn" data-typo="${esc(m[1])}" data-typo-to="${esc(m[2])}" data-typo-line="${out.line}">🔧 Change <code>${esc(m[1])}</code> to <code>${esc(m[2])}</code></button></p>`;
}
$("verdict").addEventListener("click", e => {
  const b = e.target.closest("[data-typo]");
  if (!b) return;
  const lines = $("code").value.split("\n"), at = +b.dataset.typoLine - 1;
  const was = lines[at] || "", now = was.replace(new RegExp(`\\b${b.dataset.typo}\\b`), b.dataset.typoTo);
  if (now === was) { flashToast("That line has changed. Fix it by hand!"); return; }
  lines[at] = now;
  setCode(lines.join("\n"));
  b.closest("p").textContent = `🔧 Fixed line ${at + 1}! Now press ▶ Show time!`;
  setBand(at + 1);
});
// 🙋 Ask a friend: the stuck student asks; a classmate who finished it gets a card.
$("verdict").addEventListener("change", async e => {
  const pick = e.target.closest("[data-thanks]");
  if (!pick || !pick.value) return;
  pick.disabled = true;
  const out = await post("/pixel/thanks", {id: me, word: pick.value}).catch(() => null);
  pick.closest(".thanks-row").textContent = out && out.ok ? `🙏 Sent to ${out.to}! They'll see it on their Me page.` : (out && out.error) || "That didn't send.";
});
$("verdict").addEventListener("click", e => { if (e.target.closest("[data-grid-paint]") && lastGridPic) paintGridInDraw(lastGridPic); });
$("verdict").addEventListener("click", async e => {
  const b = e.target.closest("[data-ask-friend]");
  if (!b) return;
  b.disabled = true;
  const out = await post("/pixel/ask", {id: me, action: "ask", key: b.dataset.askFriend}).catch(() => null);
  b.textContent = out && out.ok ? "🙋 Asked! Keep trying while you wait." : (out && out.error) || "That didn't send. Try again?";
});
function friendAskCard(ask) {
  if (focusHolding()) { focusAsk = ask; return; }      // 🔕 a friend's ask waits until they leave Code
  let el = $("friendAsk");
  if (!el) {
    el = document.createElement("div");
    el.id = "friendAsk";
    el.className = "panel friend-ask";
    el.setAttribute("role", "status");
    document.body.appendChild(el);
    el.addEventListener("click", async e => {
      const b = e.target.closest("[data-ask-answer]");
      if (!b) return;
      el.hidden = true;
      const out = await post("/pixel/ask", {id: me, action: b.dataset.askAnswer, aid: el.dataset.aid}).catch(() => null);
      if (out && out.error) flashToast(out.error);
      else if (b.dataset.askAnswer === "yes") flashToast("🤝 Thank you! Go to them and show them, but let them do the typing.");
    });
  }
  if (el.dataset.aid === ask.aid && !el.hidden) return;
  el.dataset.aid = ask.aid;
  el.innerHTML = `<p>🙋 <b>${esc(ask.name)}</b> is stuck on <b>${esc(ask.mission)}</b>. You finished it! Can you help?</p>
    <p><button class="btn main" data-ask-answer="yes">🤝 Yes, I'll go</button> <button class="btn" data-ask-answer="no">Not now</button></p>`;
  el.hidden = false;
  easyReadCard(`${ask.name} is stuck on ${ask.mission}. You finished it! Can you help?`);
}
// 🐛 Bug of the day: the teacher puts a Fix it on the projector; everyone taps the line with the bug here.
let bugDaySeen = "";
async function bugDaySync(sig) {
  const el = $("bugDay");
  if (!sig) { bugDaySeen = ""; if (el) el.hidden = true; return; }
  if (sig.join() === bugDaySeen) return;
  bugDaySeen = sig.join();
  const out = await get("/pixel/bugday?id=" + encodeURIComponent(me)).catch(() => null);
  if (out && out.bug_day) bugDayCard(out.bug_day);
}
function bugDayCard(day) {
  let el = $("bugDay");
  if (!el) {
    el = document.createElement("section");
    el.id = "bugDay";
    el.className = "panel bug-day";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-label", "Bug of the day");
    document.body.appendChild(el);
    el.addEventListener("click", async e => {
      if (e.target.closest("[data-bd-close]")) { el.hidden = true; return; }
      const b = e.target.closest("[data-bd-line]");
      if (!b || b.disabled) return;
      const out = await post("/pixel/bugvote", {id: me, bid: el.dataset.bid, line: +b.dataset.bdLine}).catch(() => null);
      if (out && out.bug_day) bugDayCard(out.bug_day);
      else if (out && out.error) flashToast(out.error);
    });
  }
  el.dataset.bid = day.bid;
  const rows = day.code.split("\n").map((text, i) => {
    const n = i + 1, cls = [day.mine === n ? "mine" : "", day.reveal && day.line === n ? "bug" : ""].join(" ");
    return `<button class="bd-line ${cls}" data-bd-line="${n}" ${day.reveal ? "disabled" : ""}><i>${n}</i><code>${esc(text) || " "}</code></button>`;
  }).join("");
  const after = !day.reveal ? `<p class="bd-note">${day.mine ? `You picked line ${day.mine}. You can change it until your teacher shows the answer.` : "👆 Read it, then tap the line with the bug."}</p>`
    : `<p class="bd-note"><b>${day.mine === day.line ? `✅ Yes! Line ${day.line}. You found it!` : `🐛 It was line ${day.line}.`}</b> The fix: <code>${esc(day.answer)}</code></p>
       <p class="bd-note">💡 ${esc(day.tip)}</p><p><button class="btn" data-bd-close="1">OK</button></p>`;
  const fresh = el.hidden || el.dataset.read !== `${day.bid}${day.reveal}`;
  el.dataset.read = `${day.bid}${day.reveal}`;
  el.innerHTML = `<h2>🐛 Bug of the day: ${esc(day.title)}</h2><div class="bd-code">${rows}</div>${after}`;
  el.hidden = false;
  if (fresh) easyReadCard(day.reveal ? `It was line ${day.line}. ${day.mine === day.line ? "You found it!" : ""} ${day.tip}`
                                     : `Bug of the day. ${day.title} Which line has the bug? Tap it.`);
}
// 🧩 Class puzzle: the teacher put one mission's lines on the projector; everyone picks the next line here.
let classPuzzleSeen = "";
async function classPuzzleSync(sig) {
  const el = $("classPuzzle");
  if (!sig) { classPuzzleSeen = ""; if (el) el.hidden = true; return; }
  if (sig.join() === classPuzzleSeen) return;
  classPuzzleSeen = sig.join();
  const out = await get("/pixel/cpuzzle?id=" + encodeURIComponent(me)).catch(() => null);
  if (out && out.class_puzzle) classPuzzleCard(out.class_puzzle);
}
function classPuzzleCard(cp) {
  let el = $("classPuzzle");
  if (!el) {
    el = document.createElement("section");
    el.id = "classPuzzle";
    el.className = "panel bug-day";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-label", "Class puzzle");
    document.body.appendChild(el);
    el.addEventListener("click", async e => {
      if (e.target.closest("[data-cp-close]")) { el.hidden = true; return; }
      const b = e.target.closest("[data-cp-pick]");
      if (!b) return;
      const out = await post("/pixel/cpvote", {id: me, cid: el.dataset.cid, round: +el.dataset.round, pick: +b.dataset.cpPick}).catch(() => null);
      if (out && out.class_puzzle) classPuzzleCard(out.class_puzzle);
      else if (out && out.error) flashToast(out.error);
    });
  }
  const fresh = el.hidden || el.dataset.cid !== cp.cid || el.dataset.round !== String(cp.round);
  el.dataset.cid = cp.cid;
  el.dataset.round = cp.round;
  const placed = cp.placed.length ? `<pre class="cp-placed">${cp.placed.map(esc).join("\n")}</pre>` : "";
  el.innerHTML = cp.done ? `<h2>🧩 We did it together!</h2><p class="bd-note">${esc(cp.job)}</p>${placed}<p><button class="btn" data-cp-close="1">OK</button></p>`
    : `<h2>🧩 Class puzzle: ${esc(cp.name)}</h2><p class="bd-note"><b>${esc(cp.job)}</b></p>${placed}
      ${cp.wrong ? `<p class="bd-note">❌ Not <code>${esc(cp.wrong)}</code> yet! Pick again.</p>` : ""}
      <p class="bd-note">👆 ${cp.placed.length ? "Which line comes next?" : "Which line comes first?"}</p>
      <div class="bd-code">${cp.tiles.map(t => `<button class="bd-line ${cp.mine === t.i ? "mine" : ""}" data-cp-pick="${t.i}"><code>${esc(t.text)}</code></button>`).join("")}</div>
      <p class="bd-note">${cp.mine != null ? "✅ Your pick is in. You can change it. Look at the board!" : "Everyone picks on their own screen, then your teacher places the line most picked."}</p>`;
  el.hidden = false;
  if (fresh) easyReadCard(cp.done ? "We did it together!" : `Class puzzle. ${cp.job} ${cp.wrong ? "Not that one. Pick again." : "Which line comes next? Tap it."}`);
}
$("symbolsOpen").addEventListener("click", () => Symbols.open());       // ⌨️
$("orderOpen").addEventListener("click", () => LinesOrder.open());      // 🧩
$("readCodeOpen").addEventListener("click", () => ReadCode.open());     // 📖
$("journeyOpen").addEventListener("click", () => Journey.open());       // 🎞️
// 🔎 What each name held when the Free stage show ended.
function namesHtml(names) {
  if (!names || !names.length) return "";
  return `<div class="names-box"><p>🔎 <b>What your names hold</b> at the end of the show:</p>
    ${names.map(([n, v]) => `<code><b>${esc(n)}</b> = ${esc(v)}</code>`).join("")}</div>`;
}
// 🖼️ A grid of colour numbers in the code, shown as the picture it is.
let lastGridPic = null;
function gridPicHtml(pic) {
  lastGridPic = pic;
  const cols = pic.rows[0].length, px = Math.max(4, Math.min(22, Math.floor(104 / Math.max(cols, pic.rows.length))));
  const cells = pic.rows.flat().map(n => `<i style="background:${n ? pic.ink[n] : "transparent"}"></i>`).join("");
  const used = [...new Set(pic.rows.flat())].filter(n => n).sort((a, b) => a - b);
  return `<div class="grid-pic"><div class="gp-cells" style="grid-template-columns:repeat(${cols},${px}px);grid-auto-rows:${px}px">${cells}</div>
    <p>🖼️ Your <code>${esc(pic.name)}</code> is a picture! To a computer, every picture is rows of numbers.<br>
    ${used.map(n => `<span class="gp-key"><i style="background:${pic.ink[n]}"></i>${n}</span>`).join(" ")} <span class="gp-key"><i></i>0 is empty</span>
    <br><small>Try other numbers from 0 to 9 for other colours.</small>
    <br><button class="btn" data-grid-paint="1">🎨 Paint it in Draw</button></p></div>`;
}
// 🎨 The grid becomes a new drawing: scaled up to fill it, each number the nearest Studio colour.
async function paintGridInDraw(pic) {
  if (shelfList.length >= limits.max_drawings) { flashToast("Your drawing shelf is full. Delete one in Draw first."); return; }
  const rows = pic.rows.length, cols = pic.rows[0].length, size = Math.max(rows, cols) <= 16 ? 16 : 24;
  const k = Math.floor(size / Math.max(rows, cols)), ox = Math.floor((size - cols * k) / 2), oy = Math.floor((size - rows * k) / 2);
  const rgb = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
  const nearest = hex => {
    const want = rgb(hex);
    return A.PALETTE.reduce((best, h, i) => { const d = rgb(h).reduce((s, v, j) => s + (v - want[j]) ** 2, 0); return d < best[1] ? [i, d] : best; }, [0, Infinity])[0];
  };
  const pixels = A.blank(size);
  pic.rows.forEach((row, y) => row.forEach((n, x) => {
    if (!n) return;
    const c = nearest(pic.ink[n]);
    for (let dy = 0; dy < k; dy++) for (let dx = 0; dx < k; dx++) pixels[(oy + y * k + dy) * size + ox + x * k + dx] = c;
  }));
  await showView("draw");
  startDrawing(size, pixels, pic.name);
  flashToast("🎨 Your grid is a drawing now! Keep painting, then save it.");
}
// 🧪 Try a line: one line of Python on its own, answered straight away.
$("tryOpen").addEventListener("click", () => { $("tryLine").hidden = !$("tryLine").hidden; if (!$("tryLine").hidden) $("tryText").focus(); });
$("tryLine").addEventListener("submit", async e => {
  e.preventDefault();
  const line = $("tryText").value;
  if (!line.trim()) return;
  tryHistory = [...tryHistory.filter(l => l !== line), line].slice(-20);
  tryBack = tryHistory.length;
  const out = await post("/pixel/tryline", {id: me, line, code: $("code").value}).catch(() => null), box = $("tryOut");
  box.className = out && (out.error) ? "bad" : "";
  box.textContent = !out ? "The computer didn't answer. Try again."
    : out.error ? `🐞 ${out.error}` : out.value ? `= ${out.said}${out.after ? "  (after your code runs)" : ""}` : out.said;
});
let tryHistory = [], tryBack = 0;           // ↑ and ↓ bring back lines tried before
$("tryText").addEventListener("keydown", e => {
  if ((e.key !== "ArrowUp" && e.key !== "ArrowDown") || !tryHistory.length) return;
  e.preventDefault();
  tryBack = Math.max(0, Math.min(tryHistory.length, tryBack + (e.key === "ArrowUp" ? -1 : 1)));
  $("tryText").value = tryHistory[tryBack] || "";
});
$("openBook").addEventListener("click", () => { $("bookSheet").hidden = false; });
$("closeBook").addEventListener("click", closeSheets);
$("openMissions").addEventListener("click", async () => { await refreshState(); openMissions(); });
$("closeMissions").addEventListener("click", closeSheets);
$("mute").addEventListener("click", () => { $("mute").innerHTML = StageSFX.toggle() ? "🔇<span class=\"w\"> Muted</span>" : "🔊<span class=\"w\"> Sound</span>"; });
$("calm").addEventListener("click", () => { PalStage.calm = !PalStage.calm; paintCalm(); });
$("focus").addEventListener("click", () => {
  focusOn = !focusOn;
  try { localStorage.setItem("pixelFocus:" + me, focusOn ? "1" : "0"); } catch (_) {}
  paintFocus();
  if (!focusOn) focusRelease();
  else flashToast("🔕 Focus is on. News waits until you leave Code. Your teacher's messages still come.", true);
});
$("tags").addEventListener("click", () => {
  hideTags = !hideTags;
  try { localStorage.setItem("pixelHideTags", hideTags ? "1" : "0"); } catch (_) {}
  paintTags();
});
$("winClose").addEventListener("click", () => { $("win").hidden = true; });
$("palSelect").addEventListener("change", async e => {
  const out = await post("/pixel/pal", {id: me, key: e.target.value}).catch(() => null);
  if (out && out.state) { S = out.state; resetStage(); }
});
$("code").addEventListener("input", () => { errorLine = 0; updateEditor(); saveCode(); });
$("code").addEventListener("scroll", syncScroll);
$("code").addEventListener("keydown", editorKeys);
$("code").addEventListener("paste", e => { if (coachTyping()) e.preventDefault(); });
// A click somewhere else shouldn't stop the keys from working.
addEventListener("keydown", e => {
  if (poke && poke.hears.includes("key") && POKE_KEYS[e.key] && document.activeElement === document.body && !$("stageView").hidden
      && !document.querySelector(".sheet:not([hidden]), .shelf:not([hidden])") && !e.ctrlKey && !e.metaKey && !e.altKey) {
    e.preventDefault();
    if (!e.repeat) sendPoke("key:" + POKE_KEYS[e.key]);       // holding a key down doesn't flood the server
    return;
  }
  if (document.activeElement !== document.body || $("stageView").hidden || running || !mode) return;
  if (document.querySelector(".sheet:not([hidden]), .shelf:not([hidden])") || (e.key.length !== 1 && e.key !== "Enter" && e.key !== "Backspace")) return;
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (!coachTyping()) { if (!coachMode()) $("code").focus(); return; }    // their own way: the key goes back where they were typing
  coachFocus();
  coachKey(e);
});
$("coachBack").addEventListener("click", () => showSteps());
$("coach").addEventListener("click", e => {
  const b = e.target.closest("button");
  if (b && b.dataset.coach) coachActions[b.dataset.coach](Number(b.dataset.n));     // the Next button is the page's own (data-mission)
});

boot();
