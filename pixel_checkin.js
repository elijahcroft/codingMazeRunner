// 💛 Check-in: once a day, a returning student taps how they feel. Only the teacher sees it.
// Each choice shows the code it is (feel("happy")), and a hard feeling offers a 🫧 Breather first.
const CheckIn = (() => {
  const FEELS = [["happy", "😀", "Happy"], ["calm", "😌", "Calm"], ["silly", "🤪", "Silly"],
                 ["sleepy", "😴", "Sleepy"], ["sad", "😢", "Sad"], ["angry", "😠", "Cross"]];
  const HARD = ["sad", "angry"];
  const card = document.createElement("section");
  card.id = "checkIn";
  card.className = "sheet";
  card.setAttribute("role", "dialog");
  card.setAttribute("aria-modal", "true");
  card.setAttribute("aria-label", "How are you feeling?");
  card.hidden = true;
  document.body.appendChild(card);
  function ask() {
    const name = S && S.you ? S.you.name : "";
    card.innerHTML = `<div class="panel sheet-card ci-card">
      <h2>💛 Hi${name ? " " + esc(name) : ""}! How are you feeling today?</h2>
      <p class="ci-note">Tap one. Only your teacher sees it.</p>
      <div class="ci-grid">${FEELS.map(([key, icon, word]) => `<button class="ci-feel" data-feel="${key}"><i>${icon}</i><b>${word}</b><code>feel("${key}")</code></button>`).join("")}</div>
      <p class="ci-note"><button class="btn" data-feel-skip="1">Skip</button></p></div>`;
    card.hidden = false;
  }
  function maybe() {
    // Not for the admin, not when the teacher has it off, and not under the browser tests (a card over the page on every reload).
    if (!S || S.you.admin || S.checkin || S.checkin_off || navigator.webdriver || card.dataset.asked) return;
    card.dataset.asked = "1";
    setTimeout(ask, 700);
  }
  async function pick(key) {
    const [, icon, word] = FEELS.find(f => f[0] === key);
    S.checkin = key;
    post("/pixel/checkin", {id: me, feel: key}).catch(() => {});
    if (typeof stage !== "undefined" && stage && !$("stageView").hidden && !running) stage.play([{do: "feel", mood: key, line: 0}]).catch(() => {});      // the pal shows it too
    if (HARD.includes(key)) {
      card.innerHTML = `<div class="panel sheet-card ci-card"><h2>${icon} Thanks for telling me.</h2>
        <p>Feeling ${word.toLowerCase()} is OK. Your teacher can see it, so they can help.</p>
        <p>Want a calm half-minute with your pal first?</p>
        <p class="ci-note"><button class="btn main" data-ci-breathe="1">🫧 Yes, a breather</button> <button class="btn" data-feel-skip="1">Not now</button></p></div>`;
    } else {
      card.hidden = true;
      if (typeof flashToast === "function") flashToast(`${icon} Thanks! Your pal feels ${word.toLowerCase()} too.`);
    }
  }
  card.addEventListener("click", e => {
    const f = e.target.closest("[data-feel]");
    if (f) return pick(f.dataset.feel);
    if (e.target.closest("[data-ci-breathe]")) { card.hidden = true; Breather.open(); return; }
    if (e.target.closest("[data-feel-skip]") || e.target === card) card.hidden = true;
  });
  addEventListener("keydown", e => { if (e.key === "Escape" && !card.hidden) card.hidden = true; });
  return {maybe, ask};
})();
