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
  function backdrop(g, i, size, t, calm) {
    const sky = g.createLinearGradient(0, 0, 0, SEA_TOP + 6);
    sky.addColorStop(0, "#7cc8ef"); sky.addColorStop(1, "#d8f1f6");
    g.fillStyle = sky; g.fillRect(0, 0, W, SEA_TOP + 6);
    if (i === 0) { glow(g, 262, 24, 34, "#fff3c0aa"); oval(g, 262, 24, 10, 10, "#fff0b8"); }
    const drift = calm ? 0 : t * 3;
    [[40, 22, .8], [170, 14, .6], [290, 34, .5]].forEach(([x, y, s], n) => cloud(g, (x + drift * (1 + n * .3) + i * 97) % (W + 60) - 30, y, s));
    // far islands, then the sea
    oval(g, 70 + i * 40 % 120, SEA_TOP + 1, 34, 7, "#8cc5b4"); oval(g, 230 - i * 30 % 90, SEA_TOP + 2, 22, 5, "#9fcfc0");
    const sea = g.createLinearGradient(0, SEA_TOP, 0, H);
    sea.addColorStop(0, "#5ab9de"); sea.addColorStop(.5, "#3fa3d2"); sea.addColorStop(1, "#2f8cc0");
    g.fillStyle = sea; g.fillRect(0, SEA_TOP, W, H - SEA_TOP);
    for (let r = 0; r < 4; r++) {       // little waves on the sea
      const y = SEA_TOP + 6 + r * 8;
      for (let x = (r * 37) % 46; x < W; x += 46) line(g, [[x, y + (calm ? 0 : wave(t, x + i * W) * 1)], [x + 10, y + (calm ? 0 : wave(t, x + 10 + i * W))]], "#bfe9f6", 1);
    }
    // the sand: from the back edge to the bottom, curving into the sea at the island's two ends
    const leftEnd = i === 0 ? 46 : 0, rightEnd = i === size - 1 ? W - 26 : W;
    g.fillStyle = "#f3dfa6";
    g.beginPath();
    g.moveTo(leftEnd - (i === 0 ? 14 : 0), H);
    if (i === 0) g.quadraticCurveTo(leftEnd - 18, shoreY(leftEnd) + 30, leftEnd, shoreY(leftEnd));
    else g.lineTo(0, shoreY(i * W));
    for (let x = leftEnd; x <= rightEnd; x += 8) g.lineTo(x, shoreY(x + i * W));
    if (i === size - 1) g.quadraticCurveTo(W - 4, shoreY(W) + 30, W - 10, H);
    else g.lineTo(W, H);
    g.closePath(); g.fill();
    // wet sand and foam at the ends, and grass along the back
    if (i === 0) for (let k = 0; k < 3; k++) line(g, [[leftEnd - 4 - k * 5, shoreY(leftEnd) + 6 + k * 16], [leftEnd - 14 - k * 4, shoreY(leftEnd) + 22 + k * 18]], "#ffffffcc", 1.4);
    if (i === size - 1) for (let k = 0; k < 3; k++) line(g, [[rightEnd + 4 + k * 3, shoreY(W) + 6 + k * 18], [rightEnd + 10 + k * 2, shoreY(W) + 22 + k * 18]], "#ffffffcc", 1.4);
    g.fillStyle = "#9ed48a";
    g.beginPath(); g.moveTo(leftEnd, shoreY(leftEnd + i * W));
    for (let x = leftEnd; x <= rightEnd; x += 8) g.lineTo(x, shoreY(x + i * W) - 1);
    for (let x = rightEnd; x >= leftEnd; x -= 8) g.lineTo(x, shoreY(x + i * W) + 7 + Math.sin(x * .3) * 1.5);
    g.closePath(); g.fill();
    for (let n = 0; n < 34; n++) {       // specks in the sand
      const x = (n * 67 + i * 31) % W, y = BACK + 6 + (n * 29) % (H - BACK - 8);
      if (x > leftEnd && x < rightEnd) oval(g, x, y, .9, .7, n % 3 ? "#e5c987" : "#fff6d8");
    }
    const shade = g.createLinearGradient(0, BACK, 0, BACK + 18);
    shade.addColorStop(0, "#1b153018"); shade.addColorStop(1, "#1b153000");
    g.fillStyle = shade; g.fillRect(leftEnd, BACK - 2, rightEnd - leftEnd, 20);
  }
  // 🛶 The dock at the far left of the first screen: a boat waits there to sail to the Hang out.
  function dock(g, t, calm) {
    for (let x = 2; x < 50; x += 6) box(g, x, BACK + 2, 5.4, 6, 1, "#b98552");
    [6, 22, 40].forEach(x => box(g, x, BACK + 6, 2.4, 14, 1, "#7a5434"));
    const bob = calm ? 0 : Math.sin(t * 2) * 1.2;
    shape(g, [[2, BACK + 22 + bob], [36, BACK + 22 + bob], [30, BACK + 31 + bob], [8, BACK + 31 + bob]], "#c2523f");
    box(g, 4, BACK + 20 + bob, 30, 3, 1, "#e8735c");
    line(g, [[19, BACK + 20 + bob], [19, BACK - 6 + bob]], "#7a5434", 1.4);
    shape(g, [[20, BACK - 6 + bob], [32, BACK + 12 + bob], [20, BACK + 12 + bob]], "#fffdf6");
  }
  // 🏠 The house, with its door at HOUSE_X.
  function house(g, x) {
    const y = BACK - 2;
    oval(g, x, y + 2, 44, 4, "#1b153022");
    box(g, x - 36, y - 46, 72, 46, 2, "#fff4dc");
    for (let r = 0; r < 6; r++) box(g, x - 36, y - 44 + r * 8, 72, 1, 0, "#ecdcbc");
    shape(g, [[x - 44, y - 44], [x, y - 74], [x + 44, y - 44]], "#e8735c");
    shape(g, [[x - 44, y - 44], [x, y - 74], [x, y - 68], [x - 36, y - 44]], "#f08a72");
    box(g, x + 18, y - 70, 8, 14, 1, "#a9744f");
    box(g, x - 9, y - 28, 18, 28, 3, "#8a5f3c"); box(g, x - 7, y - 26, 14, 26, 2, "#b5794a"); oval(g, x + 4, y - 13, 1.4, 1.4, "#ffd93b");
    [x - 26, x + 16].forEach(wx => { box(g, wx, y - 36, 12, 12, 1, "#fffdf6"); box(g, wx + 1.5, y - 34.5, 9, 9, 1, "#a9dcec"); line(g, [[wx + 6, y - 34], [wx + 6, y - 26]], "#fffdf6", 1); });
    [x - 30, x + 30].forEach(bx => { oval(g, bx, y - 4, 7, 5, "#62b083"); oval(g, bx - 2, y - 6, 1.4, 1.4, "#ff8fb3"); });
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
  function creature(g, c, n, t, calm, feet) {
    const sky = c.habitat === "sky", sea = c.habitat === "sea";
    const spread = sea ? 14 : 34, phase = n * 1.7 + c.key.length;
    const dx = calm ? (n % 3 - 1) * spread * .6 : Math.sin(t * .35 + phase) * spread;
    const x = c.x + (n % 2 ? 1 : -1) * (6 + n * 5) * (sea ? .3 : 1) + dx;
    const y = sky ? feet - 40 - (n % 3) * 9 + (calm ? 0 : Math.sin(t * 2 + phase) * 3) : sea ? feet - 6 : feet + 8 + (n % 3) * 7;
    const hop = calm || sky || sea ? 0 : Math.max(0, Math.sin(t * 3 + phase)) * 2;
    if (!sky) oval(g, x, y + 1, 4, 1.4, "#1b153026");
    if (c.gold) glow(g, x, y - 7, 15, "#ffd93b88");
    g.save();
    g.font = `${sea ? 12 : 15}px serif`; g.textAlign = "center"; g.textBaseline = "bottom"; g.fillStyle = "#000";
    if (c.gold) g.filter = "sepia(1) saturate(5) hue-rotate(-12deg) brightness(1.15)";
    g.translate(x, y - hop);
    if (!calm && Math.cos(t * .35 + phase) < 0) g.scale(-1, 1);     // they face the way they're going
    g.fillText(c.emoji, 0, 0);
    g.restore();
    if (c.gold && !calm) twinkle(g, x + 5, y - 11 + Math.sin(t * 3 + n) * 2, 1.6, "#fff6c8");
  }
  // 🐚 Shells waiting on the beach.
  function shells(g, count, x0, t, calm, spotsX) {
    for (let n = 0; n < count; n++) {
      const x = spotsX[n % spotsX.length], y = BACK + 46 + (n % 2) * 8;
      oval(g, x, y + 1, 5, 1.6, "#1b153022");
      if (!calm) glow(g, x, y - 3, 9, "#fff6c8" + Math.round((.4 + Math.sin(t * 3 + n) * .3) * 255).toString(16).padStart(2, "0"));     // glow() wants #rrggbbaa
      g.font = "13px serif"; g.textAlign = "center"; g.textBaseline = "bottom"; g.fillStyle = "#000"; g.fillText("🐚", x, y);
    }
  }

  /** One screen (i) of an island, drawn into g at its own left (0). `moving`: a piece being
      moved, so the spots it could go to are marked. */
  function screen(g, isle, i, now, calm, moving, info) {
    const t = now / 1000, size = isle.size || 1, left = i * W;
    backdrop(g, i, size, t, calm);
    if (i === 0) { dock(g, t, calm); house(g, info.house_x); }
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
      art(g, p.x - left, BACK - 2, t, calm, isle);
      g.restore();
    }
  }
  /** What's drawn sharp on top of screen i (emoji keep their detail): the creatures, the
      shells and the badges on the trophy pier. Same place and size as screen(). */
  function live(g, isle, i, now, calm, info) {
    const t = now / 1000, left = i * W;
    for (const p of isle.parts || []) if (p.key === "trophies" && p.x >= left && p.x < left + W) (isle.show || []).forEach((b, n) => {
      g.font = "10px serif"; g.textAlign = "center"; g.textBaseline = "bottom"; g.fillStyle = "#000";
      g.fillText(b.icon, p.x - left - 30 + n * 12, BACK - 16);
    });
    (isle.creatures || []).forEach((c, n) => {
      if (c.x < left - 40 || c.x >= left + W + 40) return;
      creature(g, Object.assign({}, c, {x: c.x - left}), n, t, calm, BACK);
    });
    if (i === 0) shells(g, isle.shells || 0, 0, t, calm, info.shell_x);
  }

  // ---- Where clicks land (x along the island, y on the 180 high picture) ----------------
  const onDoor = (info, x, y) => Math.abs(x - info.house_x) < 14 && y > BACK - 34 && y < BACK + 6;
  const onDock = (info, x, y) => x < 48 && y > BACK - 12 && y < BACK + 36;
  function shellAt(isle, info, x, y) {
    for (let n = 0; n < Math.min(isle.shells || 0, info.shell_x.length); n++) {
      const sx = info.shell_x[n], sy = BACK + 46 + (n % 2) * 8;
      if (Math.abs(x - sx) < 10 && y > sy - 14 && y < sy + 6) return true;
    }
    return false;
  }
  const partAt = (isle, x, y) => (isle.parts || []).find(p => Math.abs(x - p.x) < (PARTS_ART[p.key] ? 30 : 0) && y > BACK - 70 && y < BACK + 4) || null;
  function spotNear(isle, x, kind) {
    let best = -1, far = 60;
    (isle.spots || []).forEach(([sx, k], n) => { if (k === kind && Math.abs(sx - x) < far) { far = Math.abs(sx - x); best = n; } });
    return best;
  }

  return {screen, live, onDoor, onDock, shellAt, partAt, spotNear, PARTS: Object.keys(PARTS_ART)};
})();
