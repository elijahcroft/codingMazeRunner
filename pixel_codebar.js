// ⌨️ The code bar: one line of Python under the Hang out picture. Enter, and your pal does it
// for everyone in the same place (server.py room_codebar, pixel_codebar.py). It sits folded
// behind the ⌨️ Code button next to the tip, so it never covers the picture.
(() => {
  const openButton = $("codeBarOpen"), form = $("codeBar"), line = $("codeBarLine");
  let said = [], back = 0, busy = false;       // ↑ and ↓ bring back lines typed before
  function knows() {
    const c = S && S.hang && S.hang.codebar;
    if (!c || !c.hints.length) return "⌨️ Type  jump()  and press Enter. Your pal does it, and friends here see it!";
    return `⌨️ Your pal knows:  ${c.hints.join("   ")}${c.loops ? "   and loops, like  for i in range(3): jump()" : ""}.  Type one and press Enter!`;
  }
  function show(on) {
    form.hidden = !on;
    openButton.setAttribute("aria-expanded", on ? "true" : "false");
    fitRoomScreen();          // the picture makes room: the bar is never on top of it
    if (on) { line.focus(); tipFor(knows(), 15000); }
  }
  openButton.addEventListener("click", () => show(form.hidden));
  form.addEventListener("submit", async e => {
    e.preventDefault();
    const code = line.value.trim();
    if (busy) return;
    if (!code) { tipFor(knows(), 15000); return; }
    busy = true;
    const out = await tap("codebar", {code});
    busy = false;
    if (!out) tipFor("The computer didn't answer. Press Enter to try again.", 6000);
    else if (out.error) {
      tipFor(out.error === "join" ? "You left the Hang out. Open it again first." : out.error, 10000);
      if (!out.wait) PalStage.SFX.play("boing");
    } else {
      said = [...said.filter(l => l !== code), code].slice(-20);
      back = said.length;
      line.select();
      const names = (out.new || []).map(n => n === "for" ? "a for loop" : n + "()").join(", ");
      tipFor(out.coins ? `⌨️ First time you used ${names}! +${out.coins} 🪙  What else does your pal know?`
        : "⌨️ Your pal did it! Change a word or a number and press Enter again.", 7000);
      if (out.coins) PalStage.SFX.play("ding");
    }
  });
  line.addEventListener("keydown", e => {
    if (e.key === "Escape") { show(false); return; }
    if ((e.key !== "ArrowUp" && e.key !== "ArrowDown") || !said.length) return;
    e.preventDefault();
    back = Math.max(0, Math.min(said.length, back + (e.key === "ArrowUp" ? -1 : 1)));
    line.value = said[back] || "";
  });
})();
