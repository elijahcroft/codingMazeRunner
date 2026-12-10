// 💌 Code postcards (pixel_postcards.py): a tiny program for a friend. Written from 🧢 Me in the
// Hang out, tried on your own pal, then sent. The friend gets a 💌 on the Me button, opens it and
// watches the sender's pal do it on a small stage, with the code next to it.
let postcardStage = null, postcardShown = null, postcardBusy = false;      // postcardShown: the card that's open to read, or null while writing
const postcardNew = () => ((S && S.postcards && S.postcards.got) || []).filter(c => !c.seen).length;

/** 💌 on the Hang out's Me button while a postcard is waiting. */
function postcardsPaint() {
  const tab = document.querySelector('#roomTabs [data-pane="me"]');
  if (tab) tab.classList.toggle("postcard-new", !!(S.postcards && S.postcards.on && postcardNew()));
}
/** The postcards part of the Me pane: the ones that came, and the button to write one. */
function postcardMeHtml(friends) {
  const c = S.postcards;
  if (!c || !c.on) return "";
  const got = c.got.map(card => `<button class="wide postcard-row${card.seen ? "" : " new"}" data-postcard-open="${card.id}"><span>💌</span>From ${esc(card.by)}` +
    `<small>${card.seen ? "Tap to watch it again" : "New! Tap to open it"}</small></button>`).join("");
  const write = !friends.length ? `<p class="me-note">High-five a friend in the Hang out first. Then you can send them a code postcard.</p>`
    : `<button class="wide" data-postcard-write=""><span>💌</span>Send a code postcard<small>${c.left > 0 ? `A tiny program for a friend · ${c.left} left today` : "You've sent 3 today. More tomorrow!"}</small></button>`;
  return `<h4>💌 Code postcards</h4>` + got + write;
}
function postcardSay(text, bad = false) {
  $("postcardNote").textContent = text;
  $("postcardNote").classList.toggle("bad", bad);
}
function postcardSheet(reading) {
  $("postcardSheet").hidden = false;
  $("postcardWrite").hidden = reading;
  $("postcardRead").hidden = !reading;
  if (!postcardStage) postcardStage = PalStage.create($("postcardCanvas"), $("postcardHost"));
  postcardStage.fresh();
}
async function postcardPlay(pal, steps) {
  PalStage.SFX.wake();
  postcardStage.fresh();
  postcardStage.setPal(pal);
  await postcardStage.play(steps, {});
}
function postcardWriteTo(name) {
  const c = S.postcards, friends = S.hang.friends;
  postcardShown = null;
  $("postcardTitle").textContent = "💌 Send a code postcard";
  $("postcardTo").innerHTML = friends.map(f => `<option${f === name ? " selected" : ""}>${esc(f)}</option>`).join("");
  if (!$("postcardCode").value.trim()) $("postcardCode").value = c.starter;
  $("postcardChips").innerHTML = c.chips.map(u => `<button type="button" class="chip" data-postcard-chip="${esc(u)}">${esc(u)}</button>`).join("");
  postcardSay(`Write up to ${c.lines} lines. Press ▶ Try it to see your pal do it, then 💌 Send.`);
  postcardSheet(false);
  postcardStage.setPal(currentPal());
  $("postcardCode").focus();
}
async function postcardOpen(id) {
  const out = await post("/pixel/postcard", {id: me, do: "open", card: id}).catch(() => null);
  if (!out || out.error) { tipFor(out ? out.error : "The computer didn't answer. Try again."); return; }
  S.postcards = out.postcards;
  postcardShown = out;
  $("postcardTitle").textContent = `💌 A postcard from ${out.by}`;
  $("postcardShow").textContent = out.code;
  $("postcardReply").hidden = !out.reply;
  postcardSay(`${out.by}'s pal does what the code says. Read the code, then watch!`);
  postcardSheet(true);
  postcardsPaint();
  if (roomPane === "me") buildRoomButtons();
  postcardPlay(out.pal, out.steps);
}
async function postcardTry(send) {
  if (postcardBusy) return;
  postcardBusy = true;
  const code = $("postcardCode").value, to = $("postcardTo").value;
  const out = await post("/pixel/postcard", send ? {id: me, do: "send", code, to} : {id: me, do: "try", code}).catch(() => null);
  postcardBusy = false;
  if (!out) { postcardSay("The computer didn't answer. Press the button again.", true); return; }
  if (out.error) { postcardSay(out.error, true); return; }
  if (!send) { postcardSay("That's what your friend will see. Change it, or press 💌 Send."); postcardPlay(currentPal(), out.steps); return; }
  S.postcards = out.postcards;
  $("postcardCode").value = "";
  $("postcardSheet").hidden = true;
  PalStage.SFX.play("ding");
  tipFor(`💌 Sent to ${out.to}!${out.coins ? ` +${out.coins} 🪙 for your first postcard today.` : ""} They'll see a 💌 on their 🧢 Me button.`, 8000);
  if (roomPane === "me") buildRoomButtons();
}
/** A room event: a postcard just came for somebody. */
function postcardEvent(e) {
  if (!roomStage || e.for_seat !== roomStage.state.you) return;
  refreshState().then(() => { postcardsPaint(); if (roomPane === "me") buildRoomButtons(); });
  tipFor(`💌 ${e.by} sent you a code postcard! Open 🧢 Me to see it.`, 8000);
  PalStage.SFX.play("ding");
}
$("roomButtons").addEventListener("click", e => {
  const open = e.target.closest("[data-postcard-open]"), write = e.target.closest("[data-postcard-write]");
  if (open) postcardOpen(Number(open.dataset.postcardOpen));
  else if (write) {
    if (S.postcards.left > 0) postcardWriteTo(write.dataset.postcardWrite);
    else tipFor("💌 You've sent 3 postcards today. That's the most for one day. Send more tomorrow!", 6000);
  }
});
$("postcardSheet").addEventListener("click", e => {
  const chip = e.target.closest("[data-postcard-chip]");
  if (chip) {            // a chip goes on a new line at the end
    const box = $("postcardCode");
    box.value = (box.value.trimEnd() ? box.value.trimEnd() + "\n" : "") + chip.dataset.postcardChip;
    box.focus();
  } else if (e.target === $("postcardSheet") || e.target.closest("#postcardClose")) $("postcardSheet").hidden = true;
  else if (e.target.closest("#postcardTry")) postcardTry(false);
  else if (e.target.closest("#postcardSend")) postcardTry(true);
  else if (e.target.closest("#postcardAgain") && postcardShown) postcardPlay(postcardShown.pal, postcardShown.steps);
  else if (e.target.closest("#postcardReply") && postcardShown) postcardWriteTo(postcardShown.reply);
});
addEventListener("keydown", e => { if (e.key === "Escape" && !$("postcardSheet").hidden) $("postcardSheet").hidden = true; });
