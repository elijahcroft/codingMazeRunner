// 🎟️ Golden tickets (pixel_tickets.py): one for each new mission finished beyond what the lesson
// asks for. The count sits by the coins, the win card says when one is coming or won, and the
// 🎟️ Ticket booth at the top of the Hang out's Shop sells golden things only tickets can buy.
let ticketArmed = null;          // the booth thing clicked once: a second click gets it
const ticketsHave = () => (S && S.tickets && S.tickets.have) || 0;
const ticketsWord = n => `${n} more new mission${n === 1 ? "" : "s"}`;

/** The win card's line: a ticket won, or how many new missions until one. */
function ticketLine(r) {
  const t = r && r.ticket;
  if (!t) return "";
  return t.won ? `<p class="win-quest got">🎟️ You won a golden ticket! You have ${t.have}. Each new mission now wins one more.</p>`
    : `<p class="win-quest">${ticketsWord(t.to_go)} = 🎟️ a golden ticket</p>`;
}

/** The count by the coins: in the top bar and in the Hang out. Nothing shows until there's one. */
function ticketsPaint() {
  const have = ticketsHave();
  if (have && !$("starCount").querySelector(".star-tickets")) $("starCount").insertAdjacentHTML("beforeend", ` · 🎟️ <span class="star-tickets">${have}</span>`);
  if (have) $("starCount").title += ` · 🎟️ ${have} golden ticket${have === 1 ? "" : "s"}`;
  $("ticketBar").hidden = !have;
  $("ticketCount").textContent = have;
}

/** The booth, for the top of the Shop: what's left to get, dearest last. */
function ticketBoothHtml() {
  const t = S.tickets;
  if (!t) return "";
  const left = Object.entries(t.shop).filter(([key]) => !S.hang.gifts.includes(key)).sort(([, a], [, b]) => a - b);
  if (!left.length) return "";
  return `<h4 class="ticket-head" data-shopsec="tickets">🎟️ Ticket booth · you have ${t.have} 🎟️</h4>` +
    `<p class="me-note">Golden things that coins can't buy. To win a 🎟️ golden ticket, finish ${ticketsWord(t.to_go)} in 💻 Code.</p>` +
    left.map(([key, price]) => `<button class="ticket-tile${t.have < price ? " dear" : ""}" data-ticketbuy="${key}" aria-pressed="${ticketArmed === key}">` +
      `<canvas data-pic="${key}"></canvas>${esc(S.hang.catalog[key].name)}<small>${ticketArmed === key ? "Click again to get it!" : `🎟️ ${price}`}</small></button>`).join("");
}

$("roomButtons").addEventListener("click", async e => {
  const tile = e.target.closest("[data-ticketbuy]");
  if (!tile) return;
  const key = tile.dataset.ticketbuy, price = S.tickets.shop[key], name = S.hang.catalog[key].name;
  if (S.tickets.have < price) {
    const more = price - S.tickets.have;
    tryItOn(key);
    tipFor(`🎟️ The ${name} costs ${price} golden tickets. You need ${more} more. Finish ${ticketsWord(S.tickets.to_go)} in 💻 Code to win one!`, 8000);
    return;
  }
  if (ticketArmed !== key) { ticketArmed = key; tryItOn(key); buildRoomButtons(); return; }
  ticketArmed = null;
  const out = await tap("ticketbuy", {key});
  if (!out || out.error) { tipFor(out ? out.error : "The computer didn't answer. Try again.", 8000); buildRoomButtons(); return; }
  S.tickets.have = out.tickets;
  S.hang.gifts = out.gifts;
  PalStage.SFX.play("fanfare");
  tipFor(`🎟️ The ${name} is yours! Put it on in 🧢 Me.`, 8000);
  showStars();
  buildRoomButtons();
});
