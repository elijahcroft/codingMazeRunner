// Pixel Pals: 🎡 the Fun Park. How its rides look, and where the pals on them are.
// Everything moves by the clock (Date.now), so every screen shows about the same thing.
// The rides and how many bricks each takes are in pixel_magic.py.
"use strict";

const PalPark = (() => {
  const W = 320, GROUND = 104;
  const ease = u => u * u * (3 - 2 * u);
  // 🌟 While a gold ride is painted, every colour but the dark lines and the seats turns to gold, as light as it was.
  let golden = false, goldSet = [];
  const GOLDS = ["#7a5212", "#b07a1c", "#dfa52e", "#ffcf45", "#ffe58a", "#fffae0"], asGold = new Map();
  function ink(c) {
    if (!golden || c.startsWith("#1b1530") || c.startsWith("#27324f") || HUES.includes(c)) return c;
    if (!asGold.has(c)) {
      const [r, gr, b] = [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
      asGold.set(c, GOLDS[Math.min(5, Math.floor((r * .3 + gr * .59 + b * .11) / 43))] + c.slice(7));
    }
    return asGold.get(c);
  }
  const inGold = (key, draw) => { golden = goldSet.includes(key); try { draw(); } finally { golden = false; } };
  const box = (g, x, y, w, h, c) => { g.fillStyle = ink(c); g.fillRect(x, y, w, h); };
  function oval(g, x, y, rx, ry, c) { g.fillStyle = ink(c); g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, 7); g.fill(); }
  function line(g, pts, c, w = 1) {
    g.strokeStyle = ink(c); g.lineWidth = w; g.lineCap = g.lineJoin = "round";
    g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke();
  }
  function shape(g, pts, c) { g.fillStyle = ink(c); g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); g.fill(); }
  const HUES = ["#ff5f7a", "#ffb03a", "#ffe14a", "#4fd08a", "#4aa8f0", "#a06ff0", "#ff7fc8", "#4fd8d0"];
  const calm = () => typeof PalStage !== "undefined" && PalStage.calm;
  const clock = () => Date.now() / 1000 * (calm() ? .5 : 1);

  // ---- 🎢 The roller coaster's track, walked once into points an even step apart --------------
  const TRACK = (() => {
    const pts = [], add = (x, y) => pts.push([x, y]);
    const curve = list => {          // smooth through the points
      for (let i = 1; i < list.length - 2; i++) for (let k = 0; k < 24; k++) {
        const t = k / 24, [a, b, c, d] = [list[i - 1], list[i], list[i + 1], list[i + 2]];
        const f = j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t);
        add(f(0), f(1));
      }
    };
    curve([[4, 92], [20, 96], [46, 96], [70, 84], [104, 34], [120, 26], [134, 34], [152, 78], [172, 92], [190, 92]]);
    for (let k = 0; k <= 60; k++) { const a = k / 60 * Math.PI * 2; add(190 + Math.sin(a) * 19, 72 + Math.cos(a) * 20); }       // the loop
    curve([[170, 92], [190, 92], [210, 88], [232, 52], [246, 46], [260, 56], [282, 84], [296, 78], [306, 58], [308, 46], [302, 36], [290, 34], [262, 38], [230, 30], [190, 34], [160, 30], [128, 44], [88, 60], [52, 62], [26, 66], [12, 78], [12, 90], [20, 96], [46, 96]]);
    const out = [];
    let left = 0;
    for (let i = 1; i < pts.length; i++) {
      const [ax, ay] = pts[i - 1], [bx, by] = pts[i], len = Math.hypot(bx - ax, by - ay);
      while (left <= len && len > 0) { const t = left / len; out.push([ax + (bx - ax) * t, ay + (by - ay) * t, Math.atan2(by - ay, bx - ax)]); left += 1; }
      left -= len;
    }
    // how long each step takes: slow at the top, fast at the bottom, like a real one
    const times = [0];
    for (const p of out) times.push(times[times.length - 1] + 1 / (34 + Math.sqrt(Math.max(0, p[1] - 22)) * 16));
    return {pts: out, times, all: times[times.length - 1]};
  })();
  function onTrack(t) {               // seconds since the train left -> a point
    t = ((t % TRACK.all) + TRACK.all) % TRACK.all;
    let lo = 0, hi = TRACK.pts.length - 1;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (TRACK.times[mid + 1] < t) lo = mid + 1; else hi = mid; }
    return TRACK.pts[lo];
  }
  // The track doesn't move, so it's painted once.
  const trackArt = {};
  function trackPicture() {
    if (trackArt[golden]) return trackArt[golden];
    const cv = document.createElement("canvas"), k = 2;
    cv.width = W * k; cv.height = 112 * k;
    const g = cv.getContext("2d");
    g.scale(k, k);
    for (let i = 6; i < TRACK.pts.length; i += 15) {          // posts down to the ground, except under the loop
      const [x, y] = TRACK.pts[i];
      if (Math.abs(x - 190) < 24 && y < 93 && y > 50) continue;
      line(g, [[x, y + 2], [x, 104]], "#c9d3ea66", 1.2);
    }
    line(g, TRACK.pts.map(([x, y]) => [x, y + 1.5]), "#8a3a5a", 3.4);
    line(g, TRACK.pts.map(([x, y]) => [x, y]), "#ff6f8f", 2.4);
    line(g, TRACK.pts.map(([x, y]) => [x, y - .8]), "#ffc0cd", .8);
    for (let i = 0; i < TRACK.pts.length; i += 7) { const [x, y, a] = TRACK.pts[i]; line(g, [[x + Math.sin(a) * 1.8, y - Math.cos(a) * 1.8], [x - Math.sin(a) * 2.4, y + Math.cos(a) * 2.4]], "#8a3a5a88", 1); }
    // the station
    box(g, 22, 98, 40, 7, "#7a5fd0"); box(g, 22, 98, 40, 2, "#a08af0");
    for (const x of [24, 58]) box(g, x, 82, 2, 16, "#5a4a94");
    shape(g, [[18, 84], [42, 72], [66, 84]], "#ffd93b"); shape(g, [[18, 84], [66, 84], [63, 87], [21, 87]], "#e0a82e");
    return trackArt[golden] = cv;
  }
  const CARS = 8;
  const carAt = i => onTrack(clock() - (i % 4) * .2 - (i > 3 ? TRACK.all / 2 : 0));      // two trains of four, half a lap apart

  // ---- 🎡 wheel, 🎠 carousel, 🗼 tower: where seat `i` is now ----------------------------------
  const WHEEL = {x: 78, y: 60, r: 38}, RING = {x: 176, y: 110, rx: 30, ry: 7}, TOWER = {x: 262, top: 26, low: 92};
  const wheelTurn = () => clock() * Math.PI * 2 / 22, ringTurn = () => clock() * Math.PI * 2 / 11;
  function towerY(t = clock()) {
    const u = t % 9;
    const h = u < 1.2 ? 0 : u < 5 ? ease((u - 1.2) / 3.8) : u < 6.2 ? 1 : u < 6.9 ? 1 - Math.pow((u - 6.2) / .7, 2) * .97
      : u < 7.6 ? .03 + Math.sin((u - 6.9) / .7 * Math.PI) * .16 : .03 * (1 - Math.min(1, u - 7.6));
    return TOWER.low - (TOWER.low - TOWER.top) * h;
  }
  /** {x, y, size, tilt, back} for a pal on a ride: where its feet go in the place, and how big it is. */
  function seat(key, i) {
    if (key === "coaster") { const [x, y, a] = carAt(i % CARS); return {x: x + Math.sin(a) * 2, y: y - Math.cos(a) * 2 + 1, size: .46, tilt: a}; }
    if (key === "wheel") { const a = wheelTurn() + i * Math.PI / 4; return {x: WHEEL.x + Math.sin(a) * WHEEL.r, y: WHEEL.y - Math.cos(a) * WHEEL.r + 9, size: .42, tilt: 0}; }
    if (key === "carousel") {
      const a = ringTurn() + i * Math.PI / 3, near = (Math.sin(a) + 1) / 2;
      return {x: RING.x + Math.cos(a) * RING.rx, y: RING.y - 9 + Math.sin(a) * RING.ry - (calm() ? 0 : Math.sin(clock() * 4 + i * 2) * 2.5), size: .4 + near * .12, tilt: 0, back: near < .5, flip: Math.sin(a) < 0};
    }
    return {x: TOWER.x + [-13, 13, -5, 5][i % 4], y: towerY() + 7, size: i % 4 > 1 ? .46 : .42, tilt: 0};
  }
  const THRILL = {coaster: "Wheee!", tower: "Aaaah!", carousel: "Giddy up!", wheel: "I can see it all!"};

  // ---- How each one looks. `under` goes behind the pals on it, and `over` in front of them. --------
  const RIDES = {
    coaster: {
      top: 18, bottom: 106,
      under(g) { g.drawImage(trackPicture(), 0, 0, W, 112); },
      over(g, i) {
        const [x, y, a] = carAt(i);
        g.save(); g.translate(x, y); g.rotate(a);
        box(g, -5.5, -5, 11, 5, "#1b1530"); box(g, -5, -4.6, 10, 4, HUES[i % 8]); box(g, -5, -4.6, 10, 1.2, "#ffffff88");
        oval(g, -3, 0, 1.4, 1.4, "#1b1530"); oval(g, 3, 0, 1.4, 1.4, "#1b1530");
        g.restore();
      },
    },
    wheel: {
      top: 16, bottom: 106,
      under(g) {
        const turn = wheelTurn(), {x, y, r} = WHEEL;
        line(g, [[x - 22, 105], [x, y], [x + 22, 105]], "#5a6fa8", 3.4); line(g, [[x - 22, 105], [x, y], [x + 22, 105]], "#8ea6e0", 1.4);
        for (const [rad, c, w] of [[r + 2, "#5a6fa8", 2.6], [r + 2, "#b9cdf8", 1.2], [r - 5, "#8ea6e0", 1]]) { g.strokeStyle = ink(c); g.lineWidth = w; g.beginPath(); g.arc(x, y, rad, 0, 7); g.stroke(); }
        for (let i = 0; i < 8; i++) {
          const a = turn + i * Math.PI / 4, b = a + Math.PI / 8;
          line(g, [[x, y], [x + Math.sin(a) * (r + 2), y - Math.cos(a) * (r + 2)]], "#b9cdf8", 1);
          oval(g, x + Math.sin(b) * (r + 2), y - Math.cos(b) * (r + 2), 1.5, 1.5, calm() || Math.floor(clock() * 3 + i) % 2 ? "#fff6a8" : "#ffb03a");
        }
        oval(g, x, y, 5, 5, "#5a6fa8"); oval(g, x, y, 3.4, 3.4, "#ffd93b");
      },
      over(g, i) {
        const a = wheelTurn() + i * Math.PI / 4, x = WHEEL.x + Math.sin(a) * WHEEL.r, y = WHEEL.y - Math.cos(a) * WHEEL.r, c = HUES[i];
        line(g, [[x, y - 3], [x - 7, y + 3]], "#1b1530", 1); line(g, [[x, y - 3], [x + 7, y + 3]], "#1b1530", 1);
        box(g, x - 8, y + 3, 16, 8, "#1b1530"); box(g, x - 7, y + 4, 14, 6, c); box(g, x - 7, y + 4, 14, 1.4, "#ffffff88");
        shape(g, [[x - 9, y - 8], [x, y - 13], [x + 9, y - 8]], c); box(g, x - 9, y - 8.4, 18, 1.4, "#1b1530");
        line(g, [[x - 7.4, y - 8], [x - 7.4, y + 4]], "#1b1530", .8); line(g, [[x + 7.4, y - 8], [x + 7.4, y + 4]], "#1b1530", .8);
      },
    },
    carousel: {
      top: 52, bottom: 124,
      under(g) {
        const {x, y, rx} = RING, t = ringTurn();
        oval(g, x, y + 8, rx + 14, 8.5, "#27324f33");
        oval(g, x, y + 5, rx + 12, 8, "#b0467a"); oval(g, x, y + 3, rx + 12, 8, "#ffd1e6"); oval(g, x, y + 3, rx + 5, 5.4, "#fff0f7");
        box(g, x - 5, 70, 10, y - 68, "#ffd93b"); for (let k = 0; k < 4; k++) box(g, x - 5, 74 + k * 9 + (t * 4) % 9, 10, 2.4, "#ff8fb8");
        for (let i = 0; i < 6; i++) if (Math.sin(t + i * Math.PI / 3) < 0) RIDES.carousel.horse(g, i);
      },
      horse(g, i) {
        const s = seat("carousel", i), k = s.size * 2, f = s.flip ? -1 : 1, c = ["#ffffff", "#ffd9ec", "#d9ecff", "#fff0b8", "#dff7e2", "#eadfff"][i];
        line(g, [[s.x, 72], [s.x, s.y + 8]], "#e0a82e", 1.2);
        g.save(); g.translate(s.x, s.y); g.scale(k * f, k);
        box(g, -7, -1, 13, 5.5, "#1b1530"); box(g, -6.4, -.6, 12, 4.6, c);
        box(g, 4.4, -7, 5, 7.6, "#1b1530"); box(g, 5, -6.4, 3.8, 6.6, c); box(g, 7, -5, 3.8, 3.4, c);
        box(g, 4, -7, 1.6, 6, HUES[i]); box(g, -8.4, 0, 2, 5, HUES[i]); box(g, 7, -4.8, 1, 1, "#1b1530");
        for (const x of [-5, 3]) { box(g, x, 4, 1.8, 4, "#1b1530"); }
        box(g, -2.4, -1.6, 5, 2.4, HUES[(i + 3) % 8]);
        g.restore();
      },
      over(g, i) { if (Math.sin(ringTurn() + i * Math.PI / 3) >= 0) RIDES.carousel.horse(g, i); },
      roof(g) {
        const {x, rx} = RING, t = ringTurn();
        const edge = n => x + Math.cos(Math.PI - n / 10 * Math.PI) * (rx + 15);
        for (let n = 0; n < 10; n++) shape(g, [[x, 54], [edge(n), 73], [edge(n + 1), 73]], (n + Math.floor(t * 2)) % 2 ? "#ff7fa8" : "#fff6fa");
        for (let n = 0; n < 10; n++) oval(g, (edge(n) + edge(n + 1)) / 2, 74, Math.max(1.2, (edge(n + 1) - edge(n)) / 2), 3, (n + Math.floor(t * 2)) % 2 ? "#ffd93b" : "#4aa8f0");
        line(g, [[x - rx - 15, 73], [x, 54], [x + rx + 15, 73]], "#1b153088", 1);
        oval(g, x, 53, 3, 3, "#ffd93b");
      },
    },
    tower: {
      top: 10, bottom: 108,
      under(g) {
        const {x} = TOWER;
        box(g, x - 8, 14, 16, 92, "#3a3f6a"); box(g, x - 6, 14, 12, 92, "#5a63a0");
        for (let k = 0; k < 9; k++) { line(g, [[x - 6, 18 + k * 10], [x + 6, 28 + k * 10]], "#8a93d0", 1); line(g, [[x + 6, 18 + k * 10], [x - 6, 28 + k * 10]], "#8a93d0", 1); }
        shape(g, [[x - 11, 15], [x, 6], [x + 11, 15]], "#ff5f7a"); oval(g, x, 6, 2, 2, "#ffd93b");
        for (let k = 0; k < 8; k++) { const on = calm() || Math.floor(clock() * 5) % 8 === k; for (const d of [-7, 7]) oval(g, x + d, 96 - k * 10, 1.4, 1.4, on ? "#fff6a8" : "#ffb03a88"); }
        box(g, x - 20, 100, 40, 6, "#5a4a94"); box(g, x - 20, 100, 40, 2, "#8a78c8");
        box(g, x - 19, towerY() - 6, 38, 7, "#1b1530"); box(g, x - 18, towerY() - 5, 36, 5, "#ff8f3f");
      },
      over(g, i) {
        const s = seat("tower", i);
        box(g, s.x - 5, s.y - 5, 10, 6, "#1b1530"); box(g, s.x - 4.4, s.y - 4.4, 8.8, 4.8, HUES[(i * 2 + 1) % 8]); box(g, s.x - 4.4, s.y - 4.4, 8.8, 1.2, "#ffffff77");
      },
    },
    fireworks: {
      top: 118, bottom: 156,
      under(g) {
        const x = 226;
        oval(g, x, 152, 20, 4, "#27324f33");
        box(g, x - 16, 142, 32, 10, "#1b1530"); box(g, x - 15, 143, 30, 8, "#7a4fd0"); box(g, x - 15, 143, 30, 2, "#a98af0");
        [["#ff5f7a", -9], ["#ffd93b", 0], ["#4aa8f0", 9]].forEach(([c, d], n) => {
          box(g, x + d - 3, 126 - n % 2 * 3, 6, 17 + n % 2 * 3, "#1b1530"); box(g, x + d - 2.2, 127 - n % 2 * 3, 4.4, 15 + n % 2 * 3, c);
          shape(g, [[x + d - 4, 127 - n % 2 * 3], [x + d, 120 - n % 2 * 3], [x + d + 4, 127 - n % 2 * 3]], "#fffdf6");
        });
      },
    },
  };
  const SEATS = {coaster: 8, wheel: 8, carousel: 6, tower: 4, fireworks: 0};
  function whole(g, key) {
    const r = RIDES[key];
    r.under(g);
    for (let i = 0; i < SEATS[key]; i++) r.over(g, i);
    if (r.roof) r.roof(g);
  }

  // ---- The place ----------------------------------------------------------------------------------
  const ORDER = ["coaster", "wheel", "tower", "carousel", "fireworks"];       // from the back to the front
  /** What's behind the pals: the rides that are open, and the next one going up brick by brick. */
  function live(g, park) {
    if (!park) return;
    goldSet = park.gold || [];
    for (const key of ORDER) {
      const r = RIDES[key];
      if (park.open.includes(key)) {
        inGold(key, () => whole(g, key));
        if (goldSet.includes(key)) glitter(g, key);
      } else if (park.next === key) {
        const line = r.bottom - (r.bottom - r.top) * park.have / park.need;
        g.save(); g.globalAlpha = .22; whole(g, key); g.restore();
        g.save(); g.beginPath(); g.rect(0, line, W, 200); g.clip(); whole(g, key); g.restore();
        const ride = park.rides[key], x = key === "coaster" ? 150 : ride.x;
        site(g, x, key === "fireworks" ? 160 : key === "carousel" ? 126 : 112, park.have / park.need);
      }
    }
  }
  /** Little twinkles all over a gold ride. */
  function glitter(g, key) {
    const [l, t, w, h] = AREA[key], now = clock();
    for (let i = 0; i < 7; i++) {
      const beat = (now * .7 + i * .37) % 1, n = Math.floor(now * .7 + i * .37) * 7 + i * 13, size = Math.sin(beat * Math.PI) * 3.2;
      let [x, y] = [l + n * 37 % w, t + n * 53 % h];
      if (key === "coaster") [x, y] = TRACK.pts[n * 97 % TRACK.pts.length];
      if (size < .6) continue;
      g.fillStyle = "#ffffff"; g.fillRect(x - size, y - .5, size * 2, 1); g.fillRect(x - .5, y - size, 1, size * 2);
    }
  }
  function cone(g, x, y) { shape(g, [[x - 4, y], [x, y - 10], [x + 4, y]], "#ff8f3f"); box(g, x - 2.6, y - 5, 5.2, 2, "#ffffff"); box(g, x - 5, y - 1, 10, 1.6, "#c9602a"); }
  function site(g, x, y) {
    cone(g, x - 26, y); cone(g, x + 26, y);
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3 - r; c++) { const bx = x + 34 + c * 8 + r * 4, by = y - 4 - r * 4; box(g, bx, by, 7.4, 3.6, "#8a3f2e"); box(g, bx + .5, by + .4, 6.4, 2.4, "#d9694a"); }
  }
  const AREA = {wheel: [34, 14, 88, 92], carousel: [130, 50, 92, 76], tower: [240, 6, 44, 102], fireworks: [206, 112, 40, 44], coaster: [14, 66, 56, 40]};
  /** The ride under a click at (x, y) in the place. The coaster is its station, or its track where nothing else is. */
  function at(x, y, park) {
    for (const key of ["fireworks", "carousel", "tower", "coaster", "wheel"]) { const [l, t, w, h] = AREA[key]; if (x >= l && x <= l + w && y >= t && y <= t + h) return key; }
    return y < 100 && y > 20 && TRACK.pts.some(p => Math.abs(p[0] - x) < 6 && Math.abs(p[1] - y) < 8) ? "coaster" : null;
  }
  /** One ride on its own, for a card. */
  function picture(g, key, w, h, gold) {
    const [l, t, aw, ah] = key === "coaster" ? [84, 20, 150, 90] : AREA[key], k = Math.min(w / (aw + 8), h / (ah + 8));
    g.save(); g.translate(w / 2, h / 2); g.scale(k, k); g.translate(-(l + aw / 2), -(t + ah / 2));
    golden = !!gold;
    whole(g, key);
    golden = false;
    g.restore();
  }
  /** The sign over each ride: [x, words, top]. */
  function signs(park) {
    const spot = {coaster: [150, 8], wheel: [78, 108], carousel: [176, 126], tower: [262, 108], fireworks: [226, 157]};
    return Object.keys(park.rides).filter(k => park.open.includes(k) || k === park.next).map(k => {
      const r = park.rides[k], building = k === park.next;
      return [spot[k][0], building ? `🧱 ${park.name}: ${park.have} of ${park.need}` : `${r.icon} ${(park.gold || []).includes(k) ? "Gold " : ""}${r.name}`, spot[k][1]];
    });
  }
  return {seat, seats: SEATS, live, at, picture, signs, THRILL, over: (g, key, i) => RIDES[key].over && inGold(key, () => RIDES[key].over(g, i)), roof: (g, key) => RIDES[key].roof && RIDES[key].roof(g), W};
})();

if (typeof module !== "undefined") module.exports = PalPark;
