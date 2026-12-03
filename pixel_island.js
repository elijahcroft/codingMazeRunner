// 🏝️ Pixel Pals: a student's island (pixel_island.py). Each screen is 320 by 180, like the
// rest of the Hang out: sky and sea at the back, the sand the pals walk on at the front.
// The first screen has the house and the 🛶 dock; pieces stand on their spots along the
// back of the island, and the creatures live around their homes.
"use strict";

const PalIsle = (() => {
  const W = 320, H = 180, BACK = 104;       // BACK: where the back of the sand is (PalStage.GROUND_TOP)
  const SEA_TOP = 66;

  // ---- Small shapes (the same as pixel_hangout.js) -------------------------------------
  function oval(g, x, y, rx, ry, c) { g.fillStyle = c; g.beginPath(); g.ellipse(x, y, Math.max(.75, rx), Math.max(.75, ry), 0, 0, 7); g.fill(); }
  function line(g, points, c, width = 1) {
    g.strokeStyle = c; g.lineWidth = Math.max(1, width); g.lineCap = g.lineJoin = "round";
    g.beginPath(); points.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke();
  }
  function shape(g, points, c) { g.fillStyle = c; g.beginPath(); points.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); g.fill(); }
  function box(g, x, y, w, h, r, c) { g.fillStyle = c; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); }
  function glow(g, x, y, r, c) {
    const fill = g.createRadialGradient(x, y, 0, x, y, r);
    fill.addColorStop(0, c); fill.addColorStop(1, c.slice(0, 7) + "00");
    g.fillStyle = fill; g.fillRect(x - r, y - r, r * 2, r * 2);
  }
  function twinkle(g, x, y, r, c) { box(g, x - r, y - .5, r * 2, 1, 0, c); box(g, x - .5, y - r, 1, r * 2, 0, c); }
  function cloud(g, x, y, s) {
    [[0, 0, 15, 6], [-8, 1, 8, 4.5], [8, 1, 9, 4.5], [1, -4, 7.5, 6]].forEach(([dx, dy, rx, ry]) => oval(g, x + dx * s, y + (dy + 1.6) * s, rx * s, ry * s, "#d5e6f0"));
    [[0, 0, 15, 6], [-8, 1, 8, 4.5], [8, 1, 9, 4.5], [1, -4, 7.5, 6]].forEach(([dx, dy, rx, ry]) => oval(g, x + dx * s, y + dy * s, rx * s, ry * s, "#fffdf6"));
  }
  const wave = (t, x, k = 1) => Math.sin(t * 1.4 + x * .06 * k);

  // ---- The island itself ----------------------------------------------------------------
  // The sand's top edge: a gentle wobble, the same on every screen so screens join up.
  const shoreY = x => BACK - 8 + Math.sin(x * .045) * 2.4 + Math.sin(x * .013 + 1) * 1.6;
  // The outline of the sand on screen i: the back edge, then down and round the island's two ends.
  function sandPath(g, i, size, grow = 0) {
    const leftEnd = i === 0 ? 46 : 0, rightEnd = i === size - 1 ? W - 26 : W;
    g.beginPath();
    g.moveTo(leftEnd - (i === 0 ? 14 + grow : 0), H + 2);
    if (i === 0) g.quadraticCurveTo(leftEnd - 18 - grow, shoreY(leftEnd) + 30, leftEnd - grow * .6, shoreY(leftEnd) - grow * .5);
    else g.lineTo(0, shoreY(i * W) - grow * .5);
    for (let x = leftEnd; x <= rightEnd; x += 8) g.lineTo(x, shoreY(x + i * W) - grow * .5);
    if (i === size - 1) g.quadraticCurveTo(W - 4 + grow, shoreY(W) + 30, W - 10 + grow, H + 2);
    else g.lineTo(W, H + 2);
    g.closePath();
    return [leftEnd, rightEnd];
  }
  // The parts of a screen that never move are painted once and kept (LAYERS): the sky and sea at
  // the back, the shallows, and the land. What moves is drawn over them each frame.
  const LAYERS = new Map();
  function layer(key, paint) {
    if (!LAYERS.has(key)) {
      const cv = document.createElement("canvas");
      cv.width = W; cv.height = H;
      paint(cv.getContext("2d"));
      if (LAYERS.size > 40) LAYERS.clear();
      LAYERS.set(key, cv);
    }
    return LAYERS.get(key);
  }
  function backdrop(g, i, size, t, calm) {
    g.drawImage(layer(`back${i}`, g => {
    const sky = g.createLinearGradient(0, 0, 0, SEA_TOP + 6);
    sky.addColorStop(0, "#5fb6ea"); sky.addColorStop(.6, "#9fd8f2"); sky.addColorStop(1, "#e4f6f6");
    g.fillStyle = sky; g.fillRect(0, 0, W, SEA_TOP + 6);
      if (i === 0) { glow(g, 262, 24, 34, "#fff3c0aa"); oval(g, 262, 24, 10, 10, "#fff0b8"); oval(g, 260, 22, 6, 6, "#fffbe6"); }
    // far islands, a sailboat on the edge of the sea, and the sea
    oval(g, 70 + i * 40 % 120, SEA_TOP + 1, 34, 7, "#8cc5b4"); oval(g, 62 + i * 40 % 120, SEA_TOP - 2, 14, 5, "#7fbba8");
    oval(g, 230 - i * 30 % 90, SEA_TOP + 2, 22, 5, "#9fcfc0");
    const sea = g.createLinearGradient(0, SEA_TOP, 0, H);
    sea.addColorStop(0, "#6cc6e6"); sea.addColorStop(.35, "#45abd8"); sea.addColorStop(1, "#2a7fb8");
    g.fillStyle = sea; g.fillRect(0, SEA_TOP, W, H - SEA_TOP);
    box(g, 0, SEA_TOP, W, 1, 0, "#e8fbff");
    }), 0, 0);
    if (i === 0) {
      g.save(); g.translate(262, 24); g.rotate(calm ? 0 : t * .05); g.globalAlpha = .18;
      for (let k = 0; k < 10; k++) { g.rotate(Math.PI / 5); shape(g, [[0, 0], [-4, -40], [4, -40]], "#fff6c8"); }
      g.restore();
    }
    const drift = calm ? 0 : t * 3;
    [[40, 22, .8], [170, 14, .6], [290, 34, .5]].forEach(([x, y, s], n) => cloud(g, (x + drift * (1 + n * .3) + i * 97) % (W + 60) - 30, y, s));
    const bx = ((i * 140 + (calm ? 0 : t * 2.2)) % (W + 40)) - 20;      // ⛵
    shape(g, [[bx - 6, SEA_TOP + 2], [bx + 6, SEA_TOP + 2], [bx + 4, SEA_TOP + 4], [bx - 4, SEA_TOP + 4]], "#c2523f");
    shape(g, [[bx, SEA_TOP + 1], [bx, SEA_TOP - 9], [bx + 6, SEA_TOP + 1]], "#fffdf6"); shape(g, [[bx - 1, SEA_TOP + 1], [bx - 1, SEA_TOP - 6], [bx - 5, SEA_TOP + 1]], "#ffe4b0");
    for (let r = 0; r < 4; r++) {       // little waves on the sea
      const y = SEA_TOP + 6 + r * 8;
      for (let x = (r * 37) % 46; x < W; x += 46) line(g, [[x, y + (calm ? 0 : wave(t, x + i * W) * 1)], [x + 10, y + (calm ? 0 : wave(t, x + 10 + i * W))]], "#bfe9f6", 1);
    }
    if (!calm) for (let k = 0; k < 6; k++) {       // ✨ sun on the water
      const on = Math.sin(t * 2.3 + k * 1.9 + i);
      if (on > .55) twinkle(g, (k * 53 + i * 29) % W, SEA_TOP + 4 + (k * 13) % 30, 1.5, "#ffffff");
    }
    if (!calm) [[0, 60], [1, 130]].forEach(([n, y0]) => {       // 🕊️ two gulls
      const gx = ((t * (9 + n * 3) + n * 150 + i * 70) % (W + 40)) - 20, gy = y0 / 5 + Math.sin(t * 1.3 + n) * 3, flap = Math.sin(t * 7 + n) * 1.5;
      line(g, [[gx - 4, gy - flap], [gx, gy], [gx + 4, gy - flap]], "#3d4a5c", 1);
    });
    g.drawImage(layer(`shallow${i}/${size}`, g => {
    // the shallows round the island: turquoise, a ring of foam, then wet sand under the dry
    g.fillStyle = "#7fdbe0"; sandPath(g, i, size, 10); g.fill();
    }), 0, 0);
    g.save(); g.strokeStyle = "#ffffff"; g.globalAlpha = calm ? .7 : .55 + Math.sin(t * 2) * .25; g.lineWidth = 1.6; sandPath(g, i, size, 4 + (calm ? 0 : Math.sin(t * 1.6) * 1.2)); g.stroke(); g.restore();
    g.drawImage(layer(`land${i}/${size}`, g => {
    g.fillStyle = "#e3c482"; sandPath(g, i, size, 2.5); g.fill();
    const sand = g.createLinearGradient(0, BACK - 10, 0, H);
    sand.addColorStop(0, "#f7e6b4"); sand.addColorStop(1, "#ecd193");
    g.fillStyle = sand; const [leftEnd, rightEnd] = sandPath(g, i, size); g.fill();
    // grass along the back, with tufts and little flowers
    g.fillStyle = "#8cc97a";
    g.beginPath(); g.moveTo(leftEnd, shoreY(leftEnd + i * W));
    for (let x = leftEnd; x <= rightEnd; x += 8) g.lineTo(x, shoreY(x + i * W) - 1);
    for (let x = rightEnd; x >= leftEnd; x -= 8) g.lineTo(x, shoreY(x + i * W) + 8 + Math.sin(x * .3) * 1.5);
    g.closePath(); g.fill();
    g.fillStyle = "#a8dc8e";
    g.beginPath(); g.moveTo(leftEnd, shoreY(leftEnd + i * W));
    for (let x = leftEnd; x <= rightEnd; x += 8) g.lineTo(x, shoreY(x + i * W) - 1);
    for (let x = rightEnd; x >= leftEnd; x -= 8) g.lineTo(x, shoreY(x + i * W) + 4 + Math.sin(x * .5) * 1);
    g.closePath(); g.fill();
    for (let x = leftEnd + 6; x < rightEnd - 4; x += 11) {
      const y = shoreY(x + i * W) + 7 + Math.sin(x * .3) * 1.5, k = (x * 7 + i * 3) % 5;
      line(g, [[x, y], [x - 1.5, y + 3.5]], "#6fb362", 1); line(g, [[x + 2, y - .5], [x + 3, y + 3]], "#6fb362", 1);
      if (k === 0) oval(g, x + 1, y - 1, 1.2, 1.2, ["#ff8fb3", "#fff6d8", "#ffd93b"][(x + i) % 3]);
    }
    for (let n = 0; n < 34; n++) {       // specks in the sand
      const x = (n * 67 + i * 31) % W, y = BACK + 10 + (n * 29) % (H - BACK - 12);
      if (x > leftEnd + 4 && x < rightEnd - 4) oval(g, x, y, .9, .7, n % 3 ? "#dfc07c" : "#fff8e0");
    }
    // 🪨 rocks and a ⭐ starfish at the island's ends, driftwood in the middle screens
    if (i === size - 1) { oval(g, W - 34, H - 22, 7, 4.5, "#9a94a6"); oval(g, W - 36, H - 24, 5, 3, "#b4aec0"); oval(g, W - 24, H - 14, 4, 3, "#8d8798"); starfish(g, W - 52, H - 10, "#ff8a5c"); }
    if (i === 0) { oval(g, 30, H - 16, 6, 4, "#9a94a6"); oval(g, 29, H - 18, 4, 2.5, "#b4aec0"); }
    if (i > 0) { line(g, [[150, H - 18], [178, H - 22]], "#b59a7a", 3); line(g, [[168, H - 21], [173, H - 26]], "#b59a7a", 1.6); starfish(g, 60, H - 12, "#ffb44a"); }
    const shade = g.createLinearGradient(0, BACK, 0, BACK + 18);
    shade.addColorStop(0, "#1b153018"); shade.addColorStop(1, "#1b153000");
    g.fillStyle = shade; g.fillRect(leftEnd, BACK - 2, rightEnd - leftEnd, 20);
    if (i === 0) {       // stepping stones from the front door down to the beach
      [[92, BACK + 4], [88, BACK + 12], [94, BACK + 21], [89, BACK + 31]].forEach(([x, y], n) => { oval(g, x, y + .8, 5 - n * .2, 2.4, "#c9ad78"); oval(g, x, y, 5 - n * .2, 2.2, "#e9dcc0"); });
    }
    }), 0, 0);
  }
  function starfish(g, x, y, c) {
    for (let k = 0; k < 5; k++) { const a = k * Math.PI * 2 / 5 - Math.PI / 2; line(g, [[x, y], [x + Math.cos(a) * 4, y + Math.sin(a) * 3]], c, 2); }
    oval(g, x, y, 1.4, 1.2, "#fff0c8");
  }
  // 🛶 The dock at the far left of the first screen: a boat waits there to sail to the Hang out.
  function dock(g, t, calm) {
    for (let x = 2; x < 50; x += 6) { box(g, x, BACK + 2, 5.4, 6, 1, "#b98552"); box(g, x, BACK + 2, 5.4, 1.4, 0, "#d3a06a"); }
    [6, 22, 40].forEach(x => { box(g, x, BACK + 6, 2.4, 14, 1, "#7a5434"); oval(g, x + 1.2, BACK + 20, 3, 1, "#ffffff99"); });
    const bob = calm ? 0 : Math.sin(t * 2) * 1.2;
    oval(g, 19, BACK + 32 + bob * .3, 20, 2, "#1b153022");
    shape(g, [[2, BACK + 22 + bob], [36, BACK + 22 + bob], [30, BACK + 31 + bob], [8, BACK + 31 + bob]], "#c2523f");
    box(g, 4, BACK + 20 + bob, 30, 3, 1, "#e8735c"); box(g, 6, BACK + 26 + bob, 26, 1.4, 0, "#fffdf6");
    line(g, [[19, BACK + 20 + bob], [19, BACK - 6 + bob]], "#7a5434", 1.4);
    shape(g, [[20, BACK - 6 + bob], [32, BACK + 12 + bob], [20, BACK + 12 + bob]], "#fffdf6");
    shape(g, [[20, BACK - 6 + bob], [26, BACK + 3 + bob], [20, BACK + 3 + bob]], "#ff8fb3");
    shape(g, [[19, BACK - 9 + bob], [25, BACK - 7 + bob + (calm ? 0 : Math.sin(t * 5))], [19, BACK - 5 + bob]], "#ffd93b");      // a flag
  }
  // 🏠 The house, with its door at x. It grows with the home inside it (house.tier, pixel_island.py
  // HOUSE_TIERS) and wears its owner's paint. The door stays the same size and place.
  function house(g, x, h, colours, t, calm) {
    const y = BACK - 2, tier = (h && h.tier) || 0;
    const [wall, wallShade] = (colours.walls || {})[h && h.wall] || ["#fff4dc", "#ecdcbc"];
    const [roof, roofLight] = (colours.roofs || {})[h && h.roof] || ["#e8735c", "#f08a72"];
    const tall = tier >= 2 ? 70 : 46, left = x - 36, right = x + 36 + (tier >= 1 ? 26 : 0);
    oval(g, (left + right) / 2, y + 2, (right - left) / 2 + 10, 4, "#1b153022");
    if (h && h.tree) {       // 🌳 the Treehouse, in a tree behind the house's left side
      box(g, x - 48, y - 70, 6, 70, 2, "#8f6a47");
      [[-45, -76, 16, 11], [-36, -84, 13, 9], [-54, -82, 11, 8]].forEach(([dx, dy, rx, ry]) => oval(g, x + dx, y + dy, rx, ry, "#4f9a6a"));
      box(g, x - 54, y - 78, 16, 11, 1, "#b98552"); shape(g, [[x - 56, y - 78], [x - 46, y - 86], [x - 36, y - 78]], "#a9744f");
    }
    // 🗼 a tower at the right, behind the rest
    if (tier >= 3) {
      const tx = right - 6, tt = y - 72;
      box(g, tx - 11, tt, 22, 72, 2, wallShade); box(g, tx - 9, tt, 18, 72, 1, wall);
      box(g, tx - 4, tt + 8, 8, 10, 4, "#a9dcec"); line(g, [[tx, tt + 8], [tx, tt + 18]], wall, 1);
      shape(g, [[tx - 14, tt + 1], [tx, tt - 21], [tx + 14, tt + 1]], roof);
      shape(g, [[tx - 14, tt + 1], [tx, tt - 21], [tx, tt - 16], [tx - 9, tt + 1]], roofLight);
      line(g, [[tx, tt - 21], [tx, tt - 29]], "#7a5434", 1);
      shape(g, [[tx, tt - 29], [tx + 8, tt - 26 + (calm ? 0 : Math.sin(t * 4))], [tx, tt - 23]], "#ffd93b");
    }
    // the wing at the right
    if (tier >= 1) {
      const wx = x + 36, wy = y - 34;
      box(g, wx - 2, wy, 28, 34, 1, wall); for (let r = 0; r < 4; r++) box(g, wx - 2, wy + 2 + r * 8, 28, 1, 0, wallShade);
      shape(g, [[wx - 4, wy], [wx + 12, wy - 14], [wx + 28, wy]], roof); shape(g, [[wx - 4, wy], [wx + 12, wy - 14], [wx + 12, wy - 10], [wx + 1, wy]], roofLight);
      box(g, wx + 5, wy + 10, 12, 11, 1, "#fffdf6"); box(g, wx + 6.5, wy + 11.5, 9, 8, 1, "#a9dcec"); box(g, wx + 4, wy + 21, 14, 2.4, 1, "#c98a55");
      [wx + 7, wx + 11, wx + 15].forEach((fx, n) => oval(g, fx, wy + 20.5, 1.6, 1.4, ["#ff8fb3", "#ffd93b", "#ff7a5c"][n]));
    }
    // the main house
    box(g, x - 36, y - tall, 72, tall, 2, wall);
    for (let r = 0; r < tall / 8 - 1; r++) box(g, x - 36, y - tall + 2 + r * 8, 72, 1, 0, wallShade);
    if (tier >= 2) box(g, x - 37, y - 46, 74, 3, 1, wallShade);      // between the floors
    const top = y - tall;
    shape(g, [[x - 44, top + 2], [x, top - 28], [x + 44, top + 2]], roof);
    shape(g, [[x - 44, top + 2], [x, top - 28], [x, top - 22], [x - 36, top + 2]], roofLight);
    for (let r = 0; r < 3; r++) line(g, [[x - 34 + r * 6, top - 2 - r * 5], [x + 34 - r * 6, top - 2 - r * 5]], roof, 1);
    box(g, x + 18, top - 24, 8, 14, 1, "#a9744f"); box(g, x + 17, top - 26, 10, 3, 1, "#8a5f3c");
    if (!calm) for (let k = 0; k < 3; k++) {       // 💨 smoke from the chimney
      const age = (t * .4 + k / 3) % 1;
      oval(g, x + 22 + Math.sin(age * 5 + k) * 3, top - 28 - age * 22, 2.5 + age * 3, 2 + age * 2.4, `rgba(255,255,255,${(.7 - age * .7).toFixed(2)})`);
    }
    // the door, with a step, a lamp and a round window over it
    box(g, x - 12, y - 1, 24, 3, 1, "#c9ad78");
    box(g, x - 9, y - 28, 18, 28, 3, "#8a5f3c"); box(g, x - 7, y - 26, 14, 26, 2, "#b5794a"); oval(g, x + 4, y - 13, 1.4, 1.4, "#ffd93b");
    box(g, x - 5, y - 23, 4, 8, 1, "#c98f5e"); box(g, x + 1, y - 23, 4, 8, 1, "#c98f5e");
    glow(g, x + 13, y - 22, 7, "#fff3c088"); box(g, x + 11.5, y - 24, 3, 4, 1, "#ffe98a");
    const windows = (wy) => [x - 26, x + 16].forEach(wx => {
      box(g, wx, wy, 12, 12, 1, "#fffdf6"); box(g, wx + 1.5, wy + 1.5, 9, 9, 1, "#a9dcec"); box(g, wx + 2.5, wy + 2.5, 3, 3, 0, "#d8f2fa");
      line(g, [[wx + 6, wy + 2], [wx + 6, wy + 10]], "#fffdf6", 1); box(g, wx - 1, wy + 12, 14, 2.4, 1, "#c98a55");
      [wx + 2, wx + 6, wx + 10].forEach((fx, n) => oval(g, fx, wy + 11.5, 1.6, 1.4, ["#ff8fb3", "#ffd93b", "#c5a3ff"][n]));
    });
    windows(y - 38);
    if (tier >= 2) windows(y - 66);
    [x - 30, x + 30].forEach(bx => { oval(g, bx, y - 4, 7, 5, "#62b083"); oval(g, bx + 1, y - 6, 4, 3, "#7cc497"); oval(g, bx - 2, y - 6, 1.4, 1.4, "#ff8fb3"); oval(g, bx + 3, y - 4, 1.2, 1.2, "#fff6d8"); });
    // 📬 the mailbox, where the owner's name goes (drawn sharp in live())
    box(g, x - 54, y - 16, 2, 16, 0, "#7a5434"); box(g, x - 59, y - 22, 12, 7, 3, "#4d84d8"); box(g, x - 47, y - 22, 1.4, 5, 0, "#ff5f7a");
  }

  // ---- The pieces, drawn standing on their spot: x is the middle, y the feet. t for what moves.
  const PARTS_ART = {
    palm(g, x, y, t, calm) {
      [[-10, 1], [9, -1]].forEach(([dx, lean], n) => {
        const top = y - 44 + n * 8, sway = calm ? 0 : Math.sin(t * 1.2 + n) * 1.5;
        line(g, [[x + dx, y], [x + dx + lean * 4, y - 20], [x + dx + lean * 6 + sway, top]], "#a8794f", 3);
        [[-14, 4], [14, 4], [-10, -4], [10, -4], [0, -7]].forEach(([lx, ly]) => line(g, [[x + dx + lean * 6 + sway, top], [x + dx + lean * 6 + sway + lx, top + ly + 6]], "#4fa86a", 3));
        oval(g, x + dx + lean * 6 + sway, top + 3, 2.4, 2.4, "#7a5434");
      });
    },
    flowers(g, x, y) {
      for (let n = 0; n < 9; n++) {
        const fx = x - 20 + (n * 7) % 40, fy = y - 3 - (n * 5) % 9;
        line(g, [[fx, y], [fx, fy]], "#4f9a5a", 1);
        oval(g, fx, fy, 2.6, 2.6, ["#ff8fb3", "#ffd93b", "#c5a3ff", "#ff7a5c"][n % 4]); oval(g, fx, fy, 1, 1, "#fff6d8");
      }
    },
    trophies(g, x, y, t, calm, isle) {      // 🏆 a little pier with a plinth for each badge on show
      box(g, x - 36, y - 6, 72, 6, 1, "#b98552"); for (let k = -30; k <= 30; k += 12) box(g, k + x - 1, y - 6, 2, 6, 0, "#8a5f3c");
      const show = (isle && isle.show) || [];
      for (let n = 0; n < 6; n++) {
        const px = x - 30 + n * 12;
        box(g, px - 4.5, y - 16, 9, 10, 1, n < show.length ? "#fff4dc" : "#e6d6b8");
        if (n < show.length) glow(g, px, y - 22, 9, "#fff3c088");
      }
      if (!show.length) { g.font = "7px serif"; g.textAlign = "center"; g.fillText("🏆", x, y - 20); }
    },
    sandcastle(g, x, y) {
      box(g, x - 18, y - 14, 36, 14, 1, "#e9c27e");
      [-14, 0, 14].forEach(dx => { box(g, x + dx - 6, y - 26 + (dx ? 4 : 0), 12, 14, 1, "#f0cc8a"); for (let k = 0; k < 3; k++) box(g, x + dx - 6 + k * 4.5, y - 29 + (dx ? 4 : 0), 3, 3, 0, "#f0cc8a"); });
      box(g, x - 3, y - 8, 6, 8, 3, "#b98552");
      line(g, [[x, y - 26], [x, y - 36]], "#7a5434", 1); shape(g, [[x, y - 36], [x + 7, y - 33], [x, y - 30]], "#ff5f7a");
    },
    campfire(g, x, y, t, calm) {
      [-8, 8].forEach(dx => line(g, [[x - dx, y], [x + dx, y - 4]], "#7a5434", 3));
      const f = calm ? 0 : Math.sin(t * 9) * 1.5;
      glow(g, x, y - 8, 20, "#ffb44a66");
      shape(g, [[x - 7, y - 2], [x, y - 18 - f], [x + 7, y - 2]], "#ff7a3a");
      shape(g, [[x - 4, y - 2], [x + 1, y - 12 + f], [x + 4, y - 2]], "#ffd93b");
      [[-12, -2], [12, -2], [-14, 2], [14, 2]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, 3, 2, "#8d8798"));
    },
    hammock(g, x, y, t, calm) {
      [-22, 22].forEach(dx => { line(g, [[x + dx, y], [x + dx + dx * .1, y - 36]], "#a8794f", 2.4); [[-6, 3], [6, 3], [0, -4]].forEach(([lx, ly]) => line(g, [[x + dx * 1.1, y - 36], [x + dx * 1.1 + lx, y - 30 + ly]], "#4fa86a", 2.4)); });
      const sway = calm ? 0 : Math.sin(t * 1.5) * 2;
      g.strokeStyle = "#ff8fb3"; g.lineWidth = 4; g.beginPath(); g.moveTo(x - 21, y - 24); g.quadraticCurveTo(x + sway, y - 8, x + 21, y - 24); g.stroke();
      g.strokeStyle = "#fffdf6"; g.lineWidth = 1; g.beginPath(); g.moveTo(x - 21, y - 22); g.quadraticCurveTo(x + sway, y - 6, x + 21, y - 22); g.stroke();
    },
    forest(g, x, y) {
      [[-24, 30, "#3f8f63"], [22, 34, "#3d7d5e"], [-6, 42, "#4f9a6a"], [10, 28, "#58a070"]].forEach(([dx, tall, c]) => {
        box(g, x + dx - 1.5, y - 8, 3, 8, 1, "#7a5434");
        for (let k = 0; k < 3; k++) shape(g, [[x + dx - 11 + k * 2, y - 6 - k * tall / 4], [x + dx, y - tall - 4 - k * 2], [x + dx + 11 - k * 2, y - 6 - k * tall / 4]], c);
      });
    },
    waterfall(g, x, y, t, calm) {
      shape(g, [[x - 32, y], [x - 26, y - 46], [x - 8, y - 56], [x + 14, y - 54], [x + 30, y - 40], [x + 34, y]], "#8d8798");
      shape(g, [[x - 26, y], [x - 20, y - 40], [x - 4, y - 48], [x + 10, y - 46], [x + 26, y - 34], [x + 28, y]], "#a6a0b2");
      [[-22, -38], [20, -42]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, 8, 5, "#62b083"));
      box(g, x - 7, y - 48, 14, 44, 2, "#7ccdf0");
      for (let k = 0; k < 5; k++) { const yy = y - 46 + ((calm ? 0 : t * 30) + k * 10) % 44; line(g, [[x - 4 + k % 3 * 3, yy], [x - 4 + k % 3 * 3, yy + 5]], "#e8f8ff", 1.2); }
      oval(g, x, y - 3, 16, 4, "#7ccdf0"); [[-10, -5], [8, -6], [0, -7]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, 2.4, 2, "#ffffffdd"));
    },
    balloon(g, x, y, t, calm) {
      const bob = calm ? 0 : Math.sin(t * 1.1) * 3, top = y - 56 + bob;
      box(g, x - 7, top + 26, 14, 9, 2, "#a9744f");
      [[-6, 26], [6, 26]].forEach(([dx, dy]) => line(g, [[x + dx, top + dy], [x + dx * 1.6, top + 14]], "#7a5434", 1));
      oval(g, x, top, 16, 18, "#ff6f7f");
      [[-10, "#ffd93b"], [0, "#7ab8ff"], [10, "#ffd93b"]].forEach(([dx, c]) => shape(g, [[x + dx - 3, top - 16], [x + dx + 3, top - 16], [x + dx * 1.2 + 2, top + 14], [x + dx * 1.2 - 2, top + 14]], c));
      oval(g, x - 6, top - 7, 3, 5, "#ffffff66");
      line(g, [[x, top + 35], [x, y]], "#7a545466", 1);
    },
    windmill(g, x, y, t, calm) {
      shape(g, [[x - 16, y], [x - 9, y - 50], [x + 9, y - 50], [x + 16, y]], "#fff4dc");
      shape(g, [[x - 12, y - 50], [x, y - 62], [x + 12, y - 50]], "#c2523f");
      box(g, x - 5, y - 14, 10, 14, 4, "#8a5f3c"); box(g, x - 4, y - 36, 8, 8, 1, "#a9dcec");
      const a = calm ? .4 : t * 1.4;
      for (let k = 0; k < 4; k++) {
        const ang = a + k * Math.PI / 2, cx = x, cy = y - 50;
        const ex = cx + Math.cos(ang) * 26, ey = cy + Math.sin(ang) * 26, px = Math.cos(ang + Math.PI / 2) * 4, py = Math.sin(ang + Math.PI / 2) * 4;
        shape(g, [[cx + Math.cos(ang) * 5, cy + Math.sin(ang) * 5], [ex, ey], [ex + px, ey + py], [cx + Math.cos(ang) * 5 + px, cy + Math.sin(ang) * 5 + py]], "#fffdf6");
        line(g, [[cx, cy], [ex, ey]], "#a9744f", 1);
      }
      oval(g, x, y - 50, 3, 3, "#7a5434");
    },
    lighthouse(g, x, y, t, calm) {
      shape(g, [[x - 13, y], [x - 8, y - 58], [x + 8, y - 58], [x + 13, y]], "#fffdf6");
      [y - 12, y - 30, y - 48].forEach(yy => shape(g, [[x - 12 + (y - yy) * .085, yy], [x + 12 - (y - yy) * .085, yy], [x + 11.4 - (y - yy) * .085, yy - 8], [x - 11.4 + (y - yy) * .085, yy - 8]], "#e8533f"));
      box(g, x - 10, y - 62, 20, 4, 1, "#3d4a5c"); box(g, x - 7, y - 72, 14, 10, 2, "#ffe98a"); shape(g, [[x - 9, y - 72], [x, y - 80], [x + 9, y - 72]], "#e8533f");
      box(g, x - 3, y - 10, 6, 10, 2, "#8a5f3c");
      if (!calm) {
        const sweep = Math.sin(t * .9), to = x + sweep * 80;
        g.save(); g.globalAlpha = .28; shape(g, [[x, y - 67], [to, y - 80], [to, y - 54]], "#fff6a8"); g.restore();
      }
      glow(g, x, y - 67, 14, "#fff6a8aa");
    },
    volcano(g, x, y, t, calm) {
      shape(g, [[x - 38, y], [x - 10, y - 50], [x + 10, y - 50], [x + 38, y]], "#7a5a48");
      shape(g, [[x - 30, y], [x - 8, y - 44], [x + 4, y - 44], [x + 18, y]], "#8d6a54");
      shape(g, [[x - 10, y - 50], [x - 4, y - 38], [x + 2, y - 46], [x + 6, y - 34], [x + 10, y - 50]], "#ff7a3a");
      glow(g, x, y - 50, 18, "#ff7a3a66");
      for (let k = 0; k < 4; k++) {
        const age = calm ? k * .25 : ((t * .35 + k * .25) % 1), sx = x + Math.sin(k * 2 + t * .5) * 6 * age;
        oval(g, sx, y - 54 - age * 30, 5 + age * 7, 4 + age * 5, `rgba(185,180,200,${(.75 - age * .6).toFixed(2)})`);
      }
    },
    rainbow(g, x, y, t, calm) {
      ["#ff6f7f", "#ffb44a", "#ffe14a", "#7fd08a", "#7ab8ff", "#b9a4e8"].forEach((c, k) => {
        g.strokeStyle = c; g.lineWidth = 4; g.beginPath(); g.arc(x, y, 40 - k * 4, Math.PI, 0); g.stroke();
      });
      [[-38, 0], [38, 0]].forEach(([dx]) => { oval(g, x + dx, y - 2, 10, 5, "#fffdf6"); oval(g, x + dx + 4, y - 5, 7, 4, "#fffdf6"); });
      if (!calm) for (let k = 0; k < 4; k++) twinkle(g, x - 30 + k * 20, y - 30 - (k % 2) * 14 + Math.sin(t * 2 + k) * 2, 2, "#ffffff");
    },
    // 🐾 Homes for creatures
    pool(g, x, y, t, calm) {
      oval(g, x, y - 4, 26, 9, "#8d8798"); oval(g, x, y - 5, 23, 7.5, "#5ac0e0"); oval(g, x - 6, y - 7, 8, 2, "#bfe9f6");
      [[-16, -6, "#ff8fb3"], [14, -8, "#ff7a5c"]].forEach(([dx, dy, c]) => { line(g, [[x + dx, y + dy + 4], [x + dx - 3, y + dy - 2]], c, 1.6); line(g, [[x + dx, y + dy + 4], [x + dx + 3, y + dy - 3]], c, 1.6); });
      if (!calm) oval(g, x + 8 + Math.sin(t * 2) * 6, y - 6, 1.4, 1.4, "#ffffffcc");
    },
    meadow(g, x, y) {
      for (let k = -34; k <= 34; k += 9) { box(g, x + k - 1, y - 14, 2, 14, 0, "#c08a56"); }
      box(g, x - 36, y - 12, 72, 2, 1, "#a9744f"); box(g, x - 36, y - 6, 72, 2, 1, "#a9744f");
      for (let n = 0; n < 7; n++) oval(g, x - 28 + n * 9, y - 1, 4, 2, "#7fc46b");
      box(g, x + 20, y - 26, 14, 10, 2, "#c98a55"); shape(g, [[x + 18, y - 26], [x + 27, y - 33], [x + 36, y - 26]], "#e8735c");      // a hutch
    },
    nest(g, x, y) {
      box(g, x - 4, y - 40, 8, 40, 2, "#8f6a47"); line(g, [[x, y - 30], [x + 16, y - 42]], "#8f6a47", 3); line(g, [[x, y - 26], [x - 15, y - 36]], "#8f6a47", 3);
      [[-16, -48, 16, 12], [14, -52, 17, 12], [0, -60, 18, 13]].forEach(([dx, dy, rx, ry]) => oval(g, x + dx, y + dy, rx, ry, "#4f9a6a"));
      [[-10, -55, 10, 6], [12, -58, 9, 5]].forEach(([dx, dy, rx, ry]) => oval(g, x + dx, y + dy, rx, ry, "#62b083"));
      oval(g, x + 16, y - 41, 7, 3.4, "#a9744f"); oval(g, x + 16, y - 43, 5, 2, "#7a5434");
      oval(g, x - 15, y - 35, 6, 3, "#a9744f");
    },
    lava(g, x, y, t, calm) {
      oval(g, x, y - 4, 24, 8, "#5a4a52"); oval(g, x, y - 5, 20, 6, "#ff7a3a"); oval(g, x - 4, y - 6, 9, 2.4, "#ffd93b");
      glow(g, x, y - 6, 22, "#ff7a3a55");
      for (let k = 0; k < 3; k++) { const age = calm ? .3 : (t * .7 + k / 3) % 1; oval(g, x - 8 + k * 8, y - 8 - age * 12, 1.6 + age, 1.6 + age, `rgba(255,217,59,${(1 - age).toFixed(2)})`); }
    },
  };

  // ---- Creatures: they wander about near their home. Emoji, drawn small, with a shadow. -----
  // Where creature n is at time t (also what a click is checked against).
  function creaturePos(c, n, t, calm, feet) {
    const sky = c.habitat === "sky", sea = c.habitat === "sea";
    const spread = sea ? 14 : 34, phase = n * 1.7 + c.key.length;
    const dx = calm ? (n % 3 - 1) * spread * .6 : Math.sin(t * .35 + phase) * spread;
    const x = c.x + (n % 2 ? 1 : -1) * (6 + n * 5) * (sea ? .3 : 1) + dx;
    const y = sky ? feet - 40 - (n % 3) * 9 + (calm ? 0 : Math.sin(t * 2 + phase) * 3) : sea ? feet - 6 : feet + 8 + (n % 3) * 7;
    const hop = calm || sky || sea ? 0 : Math.max(0, Math.sin(t * 3 + phase)) * 2;
    return {x, y, hop, sky, sea, phase};
  }
  function creature(g, c, n, t, calm, feet, poked) {
    const at = creaturePos(c, n, t, calm, feet), {x, y, sky, sea, phase} = at;
    let hop = at.hop, grow = 1;
    if (poked) {       // 👆 a jump and a wiggle when it's clicked
      const k = poked / 1000;
      hop += Math.max(0, Math.sin(k * Math.PI * 2.5)) * 9 * (1 - k);
      grow = 1 + Math.sin(Math.min(1, k * 2) * Math.PI) * .35;
    }
    if (!sky) oval(g, x, y + 1, 4, 1.4, "#1b153026");
    if (c.gold) glow(g, x, y - 7, 15, "#ffd93b88");
    g.save();
    g.font = `${Math.round((sea ? 12 : 15) * grow)}px serif`; g.textAlign = "center"; g.textBaseline = "bottom"; g.fillStyle = "#000";
    if (c.gold) g.filter = "sepia(1) saturate(5) hue-rotate(-12deg) brightness(1.15)";
    g.translate(x, y - hop);
    if (!calm && Math.cos(t * .35 + phase) < 0) g.scale(-1, 1);     // they face the way they're going
    g.fillText(c.emoji, 0, 0);
    g.restore();
    if (c.gold && !calm) twinkle(g, x + 5, y - 11 + Math.sin(t * 3 + n) * 2, 1.6, "#fff6c8");
    return {x, y: y - hop};
  }
  // 🐚 Shells waiting on the beach. The one being opened (opening) is drawn by reveal() instead.
  const shellY = n => BACK + 46 + (n % 2) * 8;
  function shells(g, which, t, calm, spotsX) {
    for (const n of which) {
      const x = spotsX[n % spotsX.length], y = shellY(n), bob = calm ? 0 : Math.max(0, Math.sin(t * 2.2 + n * 1.3)) * 1.5;
      oval(g, x, y + 1, 5, 1.6, "#1b153022");
      if (!calm) glow(g, x, y - 3, 10, "#fff6c8" + Math.round((.45 + Math.sin(t * 3 + n) * .3) * 255).toString(16).padStart(2, "0"));     // glow() wants #rrggbbaa
      g.font = "13px serif"; g.textAlign = "center"; g.textBaseline = "bottom"; g.fillStyle = "#000"; g.fillText("🐚", x, y - bob);
      if (!calm && Math.sin(t * 1.7 + n * 2) > .8) twinkle(g, x + 5, y - 11, 1.8, "#ffffff");
    }
  }
  // 🐚 ➜ 🦊 A shell opening: it wobbles, bursts, and the creature jumps out and up, with its name.
  const REVEAL_MS = 3200;
  function reveal(g, r, t, now) {
    const age = now - r.at;
    if (age < 0 || age > REVEAL_MS) return false;
    const x = r.x, y = r.y, k = age / REVEAL_MS;
    if (age < 600) {
      const wob = Math.sin(age / 30) * (age / 600) * .35;
      g.save(); g.translate(x, y); g.rotate(wob); g.font = `${13 + age / 100}px serif`; g.textAlign = "center"; g.textBaseline = "bottom"; g.fillStyle = "#000"; g.fillText("🐚", 0, 0); g.restore();
      return true;
    }
    const out = Math.min(1, (age - 600) / 500), rise = 34 * (1 - Math.pow(1 - out, 3)), fade = k > .85 ? (1 - k) / .15 : 1;
    g.save(); g.globalAlpha = fade;
    glow(g, x, y - 8 - rise, 26 + out * 8, r.gold ? "#ffd93bcc" : "#fff6c8cc");
    for (let n = 0; n < 10; n++) {       // a ring of sparkles
      const a = n / 10 * Math.PI * 2 + age / 900, d = 8 + out * 22;
      twinkle(g, x + Math.cos(a) * d, y - 8 - rise + Math.sin(a) * d * .7, 2, n % 2 ? "#ffffff" : r.gold ? "#ffd93b" : "#ffe98a");
    }
    g.font = `${Math.round(14 + out * 14)}px serif`; g.textAlign = "center"; g.textBaseline = "bottom"; g.fillStyle = "#000";
    if (r.gold) g.filter = "sepia(1) saturate(5) hue-rotate(-12deg) brightness(1.15)";
    g.fillText(r.emoji, x, y - rise + Math.sin(age / 140) * 1.5 * out);
    g.filter = "none";
    if (out >= 1) label(g, x, y - rise - 34, `${r.gold ? "🌟 GOLDEN " : r.new ? "✨ New: " : ""}${r.name}!`, r.gold ? "#fff1b8" : "#fffdf6");
    g.restore();
    return true;
  }
  // A small sign with words, drawn sharp: a paper box with a dark edge.
  function label(g, x, y, words, paper = "#fffdf6", size = 6) {
    g.save();
    g.font = `800 ${size}px ui-rounded, Nunito, system-ui, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle";
    const wide = Math.ceil(g.measureText(words).width) + 8, tall = size + 5, left = Math.round(Math.max(2, Math.min(W - wide - 2, x - wide / 2)));
    g.fillStyle = "#1b1530"; g.fillRect(left + 1, y + 1, wide, tall); g.fillRect(left, y, wide, tall);
    g.fillStyle = paper; g.fillRect(left + 1, y + 1, wide - 2, tall - 2);
    g.fillStyle = "#1b1530"; g.fillText(words, left + wide / 2, y + tall / 2 + .5);
    g.restore();
  }
  // 👆 What a piece does when it's clicked: a word, and what flies up out of it.
  const POKE = {palm: ["🥥", "Bonk!"], flowers: ["🌸", "Smells nice!"], trophies: ["✨", "Shiny!"], sandcastle: ["🦀", "A crab lives here!"], campfire: ["🔥", "Crackle!"],
                hammock: ["💤", "So comfy..."], forest: ["🍃", "Rustle!"], waterfall: ["💧", "Splash!"], balloon: ["🎈", "Up, up!"], windmill: ["🍃", "Whoosh!"],
                lighthouse: ["💡", "Flash!"], volcano: ["🌋", "RUMBLE!"], rainbow: ["🌈", "Ooooh!"], pool: ["🫧", "Bubbles!"], meadow: ["🌼", "Boing!"],
                nest: ["🪶", "Tweet!"], lava: ["♨️", "Bloop!"]};
  const POKE_MS = 1300;
  function pokeFx(g, x, y, key, age, t) {
    const [icon, word] = POKE[key] || ["✨", "!"], k = age / POKE_MS;
    g.save(); g.globalAlpha = Math.min(1, (1 - k) * 2.5);
    g.font = "11px serif"; g.textAlign = "center"; g.textBaseline = "bottom"; g.fillStyle = "#000";
    for (let n = 0; n < 5; n++) {
      const a = -Math.PI / 2 + (n - 2) * .45, d = 10 + k * 34;
      g.fillText(icon, x + Math.cos(a) * d * .8, y - 30 + Math.sin(a) * d + k * k * 18);
    }
    g.restore();
    if (k < .8) label(g, x, y - 82 - k * 6, word, "#fff1b8");
  }

  /** One screen (i) of an island, drawn into g at its own left (0). `moving`: a piece being
      moved, so the spots it could go to are marked. `info` is S.hang.isle, with poke: {key, at}. */
  function screen(g, isle, i, now, calm, moving, info) {
    const t = now / 1000, size = isle.size || 1, left = i * W, poke = info.poke;
    backdrop(g, i, size, t, calm);
    if (i === 0) { dock(g, t, calm); house(g, info.house_x, isle.house, info, t, calm); }
    const parts = (isle.parts || []).filter(p => p.x >= left && p.x < left + W).sort((a, b) => a.x - b.x);
    if (moving) for (const [x, kind] of isle.spots || []) {
      if (x < left || x >= left + W || kind !== moving.spot) continue;
      g.save(); g.setLineDash([3, 3]); g.strokeStyle = "#1b1530aa"; g.lineWidth = 1.2;
      g.beginPath(); g.ellipse(x - left, BACK - 3, kind === "big" ? 30 : 18, 5, 0, 0, 7); g.stroke(); g.restore();
    }
    for (const p of parts) {
      const art = PARTS_ART[p.key];
      if (!art) continue;
      oval(g, p.x - left, BACK - 1, 22, 3, "#1b153018");
      g.save();
      if (moving && moving.key === p.key) g.globalAlpha = .5 + Math.sin(t * 6) * .2;
      const age = poke && poke.key === p.key ? now - poke.at : -1;
      if (age >= 0 && age < POKE_MS && !calm) {       // 👆 a squash and a stretch, from its feet
        const k = age / POKE_MS, s = Math.sin(k * Math.PI * 3) * (1 - k) * .14;
        g.translate(p.x - left, BACK - 2); g.scale(1 - s, 1 + s); g.translate(-(p.x - left), -(BACK - 2));
      }
      art(g, p.x - left, BACK - 2, age >= 0 && age < POKE_MS && p.key === "windmill" ? t * 5 : t, calm, isle);
      g.restore();
    }
  }
  /** The spots on the owner's island with nothing on them yet: [x along the island, kind]. */
  const freeSpots = isle => isle.mine ? (isle.spots || []).filter((_, n) => !(isle.parts || []).some(p => p.at === n)) : [];
  /** What's drawn sharp on top of screen i (emoji keep their detail): the creatures, the
      shells, the badges on the trophy pier, the name on the mailbox, the ＋ on empty spots,
      and a shell opening. Same place and size as screen(). */
  function live(g, isle, i, now, calm, info) {
    const t = now / 1000, left = i * W, poke = info.poke;
    if (i === 0) {       // 📬 the name on the mailbox
      const who = isle.name.length > 10 ? isle.name.slice(0, 9) + "…" : isle.name;
      label(g, info.house_x - 53, BACK - 36, `${isle.mine ? "🏠 My house" : `🏠 ${who}'s`}${isle.hearts ? ` ❤️${isle.hearts}` : ""}`, "#fff4dc", 5);
    }
    for (const p of isle.parts || []) if (p.key === "trophies" && p.x >= left && p.x < left + W) (isle.show || []).forEach((b, n) => {
      g.font = "10px serif"; g.textAlign = "center"; g.textBaseline = "bottom"; g.fillStyle = "#000";
      g.fillText(b.icon, p.x - left - 30 + n * 12, BACK - 16);
    });
    if (!info.moving) for (const [x, kind] of freeSpots(isle)) {      // ＋ a free spot: click it to build there
      if (x < left || x >= left + W) continue;
      const bob = calm ? 0 : Math.sin(t * 2.4 + x) * 1.5, sx = x - left, sy = BACK - 14 + bob;
      g.save(); g.globalAlpha = .85;
      g.setLineDash([2, 2]); g.strokeStyle = "#ffffff"; g.lineWidth = 1;
      g.beginPath(); g.ellipse(sx, BACK - 3, kind === "big" ? 26 : 16, 4, 0, 0, 7); g.stroke(); g.setLineDash([]);
      g.fillStyle = "#1b1530"; g.beginPath(); g.arc(sx + .6, sy + .6, 6, 0, 7); g.fill();
      g.fillStyle = "#ffd93b"; g.beginPath(); g.arc(sx, sy, 6, 0, 7); g.fill();
      g.fillStyle = "#1b1530"; g.fillRect(sx - 3.5, sy - .8, 7, 1.6); g.fillRect(sx - .8, sy - 3.5, 1.6, 7);
      g.restore();
    }
    if (!calm) {       // 🌟 a bigger island level brings more life: 🦋 from level 1, 🐬 from level 3
      const lv = isle.level || 0;
      g.save(); g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#000";
      if (lv >= 1) for (let n = 0; n < Math.min(3, lv); n++) {
        const bx = (n * 97 + 60 + Math.sin(t * .4 + n * 2) * 50 + i * 31) % W, by = BACK - 24 + Math.sin(t * 1.1 + n) * 10;
        g.font = "8px serif"; g.save(); g.translate(bx, by); g.scale(.6 + Math.abs(Math.sin(t * 9 + n)) * .4, 1); g.fillText("🦋", 0, 0); g.restore();
      }
      if (lv >= 3) {
        const cycle = (t + i * 3.3) % 9, k = cycle / 1.6;      // a jump every 9 seconds, 1.6 seconds long
        const near = x => (isle.parts || []).some(p => Math.abs(p.x - left - x) < 40);
        if (k < 1) {
          const from = i === 0 ? 170 : 40, dx = from + (i * 113 + Math.floor((t + i * 3.3) / 9) * 71) % (W - 40 - from);     // never over the house
          if (!near(dx) && !near(dx + 34)) { g.font = "13px serif"; g.save(); g.translate(dx + k * 34, SEA_TOP + 14 - Math.sin(k * Math.PI) * 16); g.rotate(-.9 + k * 1.8); g.scale(-1, 1); g.fillText("🐬", 0, 0); g.restore();
          if (k > .85 || k < .12) [[-4, 0], [0, -3], [4, 0]].forEach(([sx, sy]) => oval(g, dx + (k < .5 ? 0 : 34) + sx, SEA_TOP + 15 + sy, 1.2, 1.2, "#ffffff")); }
        }
      }
      g.restore();
    }
    const said = [];
    (isle.creatures || []).forEach((c, n) => {
      if (c.x < left - 40 || c.x >= left + W + 40) return;
      const age = poke && poke.creature === n ? now - poke.at : -1, poked = age >= 0 && age < POKE_MS ? age : 0;
      const at = creature(g, Object.assign({}, c, {x: c.x - left}), n, t, calm, BACK, poked);
      if (poked) said.push([at, c, poked]);
    });
    for (const [at, c, age] of said) {       // ❤️ and its name, over a creature that was clicked
      g.save(); g.globalAlpha = 1 - age / POKE_MS; g.font = "9px serif"; g.textAlign = "center"; g.textBaseline = "bottom"; g.fillStyle = "#000";
      g.fillText("❤️", at.x - 5, at.y - 16 - age / 60); g.fillText("💕", at.x + 6, at.y - 12 - age / 80); g.restore();
      const name = (info.creatures && info.creatures[c.key] || [])[1];
      if (name) label(g, at.x, at.y - 38, `${c.gold ? "🌟 " : ""}${name}`, c.gold ? "#fff1b8" : "#fffdf6");
    }
    if (i === 0 && isle.bottle && info.bottle) {       // 🍾 the day's message in a bottle, bobbing at the water's edge
      const [bx, by] = info.bottle, bob = calm ? 0 : Math.sin(t * 2) * 1.5, tilt = calm ? .4 : .4 + Math.sin(t * 1.6) * .12;
      if (!calm) glow(g, bx, by - 5, 12, "#fff6c8aa");
      oval(g, bx, by + 1, 6, 1.6, "#1b153022");
      g.save(); g.translate(bx, by + bob); g.rotate(tilt); g.font = "16px serif"; g.textAlign = "center"; g.textBaseline = "bottom"; g.fillStyle = "#000"; g.fillText("🍾", 0, 0); g.restore();
      if (!calm && Math.sin(t * 2.5) > .7) twinkle(g, bx + 6, by - 12, 1.8, "#ffffff");
    }
    const opening = info.reveal && now - info.reveal.at < REVEAL_MS ? info.reveal : null;
    if (i === 0) {       // while one opens, the others stay where they were
      const count = Math.min(isle.shells || 0, info.shell_x.length), all = [...Array(opening ? opening.count : count).keys()];
      shells(g, opening ? all.filter(n => n !== opening.shell) : all, t, calm, info.shell_x);
    }
    if (opening && i === 0) reveal(g, opening, t, now);
    for (const p of isle.parts || []) {
      const age = poke && poke.key === p.key ? now - poke.at : -1;
      if (age >= 0 && age < POKE_MS && p.x >= left - 40 && p.x < left + W + 40) pokeFx(g, p.x - left, BACK - 2, p.key, age, t);
    }
  }

  // ---- Where clicks land (x along the island, y on the 180 high picture) ----------------
  const onDoor = (info, x, y) => Math.abs(x - info.house_x) < 14 && y > BACK - 34 && y < BACK + 6;
  const onDock = (info, x, y) => x < 48 && y > BACK - 12 && y < BACK + 36;
  /** Which waiting shell a click is on, or -1. */
  function shellAt(isle, info, x, y) {
    for (let n = Math.min(isle.shells || 0, info.shell_x.length) - 1; n >= 0; n--) {
      const sx = info.shell_x[n], sy = shellY(n);
      if (Math.abs(x - sx) < 11 && y > sy - 15 && y < sy + 6) return n;
    }
    return -1;
  }
  const bottleAt = (isle, info, x, y) => !!(isle.bottle && info.bottle) && Math.abs(x - info.bottle[0]) < 11 && y > info.bottle[1] - 16 && y < info.bottle[1] + 5;
  const partAt = (isle, x, y) => (isle.parts || []).find(p => Math.abs(x - p.x) < (PARTS_ART[p.key] ? 30 : 0) && y > BACK - 70 && y < BACK + 4) || null;
  /** Which creature (its number in isle.creatures) a click at time `now` is on, or -1. */
  function creatureAt(isle, x, y, now, calm) {
    const t = now / 1000;
    let best = -1, far = 12;
    (isle.creatures || []).forEach((c, n) => {
      const at = creaturePos(c, n, t, calm, BACK), d = Math.hypot(x - at.x, y - (at.y - at.hop - 7));
      if (d < far) { far = d; best = n; }
    });
    return best;
  }
  /** A free spot (on the owner's island) a click is on: its number in isle.spots, or -1. */
  function freeSpotAt(isle, x, y) {
    if (y < BACK - 30 || y > BACK + 6) return -1;
    const hit = freeSpots(isle).find(([sx, kind]) => Math.abs(x - sx) < (kind === "big" ? 26 : 16));
    return hit ? (isle.spots || []).indexOf(hit) : -1;
  }
  function spotNear(isle, x, kind) {
    let best = -1, far = 60;
    (isle.spots || []).forEach(([sx, k], n) => { if (k === kind && Math.abs(sx - x) < far) { far = Math.abs(sx - x); best = n; } });
    return best;
  }

  return {screen, live, onDoor, onDock, shellAt, bottleAt, shellY, partAt, creatureAt, freeSpotAt, spotNear, POKE, REVEAL_MS, PARTS: Object.keys(PARTS_ART)};
})();
