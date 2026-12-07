// 🖼️ The class gallery: every classmate's pal and every Museum painting, and ⭐ stars to give.
// Each student has a few stars (server.py VOTE_STARS) for friends' drawings, never their own, and
// can take one back to move it. Nobody sees how many stars anything has: the projector only marks
// a few 🌟 Class favourites, so it stays kind.
const ClassGallery = (() => {
  const LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
  let data = null;
  function paintWork(cv, w, kit) {
    const g = cv.getContext("2d");
    if (w.kind === "pal") {
      const pic = w.pic;
      cv.width = cv.height = pic.size;
      Array.from(pic.frame).forEach((ch, i) => {
        if (ch === ".") return;
        g.fillStyle = pic.palette[LETTERS.indexOf(ch)];
        g.fillRect(i % pic.size, Math.floor(i / pic.size), 1, 1);
      });
      return;
    }
    const art = w.art, [aw, ah] = (kit.sizes || []).find(([sw, sh]) => sw * sh === art.length) || [kit.w, kit.h];
    cv.width = aw; cv.height = ah;
    for (let i = 0; i < art.length; i++) {
      const at = kit.inks.indexOf(art[i]);
      g.fillStyle = at >= 0 ? kit.colours[at] : kit.paper;
      g.fillRect(i % aw, Math.floor(i / aw), 1, 1);
    }
  }
  function words() {
    if (!data) return "";
    return data.left ? `You have <b>${data.left}</b> ⭐ to give. Tap ⭐ on a friend's drawing you like.`
      : `You gave all your ⭐. Tap one of your ⭐ again to take it back and give it to another.`;
  }
  function paint() {
    const list = $("galleryList");
    $("galleryLeft").innerHTML = words();
    const works = data.works.slice().sort((a, b) => (a.mine - b.mine) || (a.kind === b.kind ? 0 : a.kind === "art" ? -1 : 1));
    list.innerHTML = works.length ? works.map((w, i) => `<figure class="gal-card${w.kind === "art" ? " art" : ""}${w.starred ? " starred" : ""}">
      <canvas data-work="${i}" aria-label="${esc(w.title || (w.kind === "pal" ? "A pal" : "A painting"))}"></canvas>
      <figcaption><b>${esc(w.title || (w.kind === "pal" ? "Pal" : "Painting"))}</b><small>by ${esc(w.by)}</small></figcaption>
      ${w.mine ? `<span class="gal-mine">✨ Yours</span>` : `<button class="btn gal-star" data-vote="${esc(w.id)}" aria-pressed="${w.starred}" title="${w.starred ? "Take your star back" : "Give a star"}">${w.starred ? "⭐ Starred" : "☆ Give a star"}</button>`}
    </figure>`).join("") : `<p>No drawings yet. Draw your pal first!</p>`;
    list.querySelectorAll("canvas[data-work]").forEach(cv => paintWork(cv, works[+cv.dataset.work], data.paint));
  }
  async function load() {
    data = await fetch(`/pixel/gallery?id=${encodeURIComponent(me)}`).then(r => r.json()).catch(() => null);
    if (!data || !data.works) { $("galleryLeft").textContent = "Couldn't load the gallery. Try again in a moment."; return; }
    paint();
  }
  function open() {
    $("gallerySheet").hidden = false;
    $("galleryLeft").textContent = "Loading…";
    $("galleryList").innerHTML = "";
    load();
  }
  $("openGallery").addEventListener("click", open);
  $("closeGallery").addEventListener("click", () => { $("gallerySheet").hidden = true; });
  $("galleryList").addEventListener("click", async e => {
    const b = e.target.closest("[data-vote]");
    if (!b || !data) return;
    const w = data.works.find(x => x.id === b.dataset.vote);
    b.disabled = true;
    const out = await fetch("/pixel/vote", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({id: me, work: w.id, on: !w.starred})}).then(r => r.json()).catch(() => null);
    if (out && out.ok) {
      w.starred = !w.starred;
      data.left = out.left;
      if (w.starred && typeof StageSFX !== "undefined") StageSFX.play("ding");
      paint();
    } else {
      b.disabled = false;
      $("galleryLeft").textContent = out && out.error ? out.error : "Couldn't reach the server.";
    }
  });
  return {open, paintWork};
})();
