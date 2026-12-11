// Pixel Pals: the world behind the Hang out. Everything is drawn on a 320 by 180 map,
// the same one the pals walk on, so a tree's feet and a pal's feet agree, and it comes
// out in the same chunky pixels as the pals. The shapes are painted three times too big
// and only the middle of every 3 by 3 block is kept, which gives hard pixel edges with
// no blur. Only the words on the signs are drawn at the screen's own sharpness.
"use strict";

const PalHang = (() => {
  const W = 320, H = 180;

  // How far across a picture is being painted: a place's far-off back is painted wider than
  // the screen (see BACK_MARGIN), so the sky and hills reach past its edges.
  const SPAN = [0, W];
  // Scattered, but the same on every screen.
  const starX = i => SPAN[0] + (i * i * 37 + i * 71 + 5) % (SPAN[1] - SPAN[0]);
  const starY = (i, tall) => (i * i * 19 + i * 53 + 11) % tall;

  // ---- Small shapes -----------------------------------------------------------------
  function oval(g, x, y, rx, ry, colour) {
    g.fillStyle = colour;
    g.beginPath();
    g.ellipse(x, y, Math.max(.75, rx), Math.max(.75, ry), 0, 0, 7);     // never thinner than a pixel
    g.fill();
  }
  function line(g, points, colour, width = 1) {
    g.strokeStyle = colour;
    g.lineWidth = Math.max(1, width);     // a thinner line would break up into dots
    g.lineCap = g.lineJoin = "round";
    g.beginPath();
    points.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
    g.stroke();
  }
  function shape(g, points, colour) {
    g.fillStyle = colour;
    g.beginPath();
    points.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
    g.closePath();
    g.fill();
  }
  function box(g, x, y, w, h, r, colour) {
    g.fillStyle = colour;
    g.beginPath();
    g.roundRect(x, y, w, h, r);
    g.fill();
  }
  function sky(g, top, bottom, to = 118) {
    const fill = g.createLinearGradient(0, 0, 0, to);
    fill.addColorStop(0, top);
    fill.addColorStop(1, bottom);
    g.fillStyle = fill;
    g.fillRect(SPAN[0], 0, SPAN[1] - SPAN[0], H);
  }
  function glow(g, x, y, r, colour) {
    const fill = g.createRadialGradient(x, y, 0, x, y, r);
    fill.addColorStop(0, colour);
    fill.addColorStop(1, colour.slice(0, 7) + "00");
    g.fillStyle = fill;
    g.fillRect(x - r, y - r, r * 2, r * 2);
  }
  function hills(g, y, colour, bumps) {
    g.fillStyle = colour;
    g.beginPath();
    g.moveTo(SPAN[0], H);
    g.lineTo(SPAN[0], y);
    if (SPAN[0] < 0) {     // past the edges, the hills go on as a lower roll
      const last = bumps[bumps.length - 1];
      g.quadraticCurveTo(SPAN[0] / 2, last[1] + (y - last[1]) * .4, 0, y);
    }
    bumps.forEach(([cx, top, x]) => g.quadraticCurveTo(cx, top, x, y));
    if (SPAN[1] > W) g.quadraticCurveTo((W + SPAN[1]) / 2, bumps[0][1] + (y - bumps[0][1]) * .4, SPAN[1], y);
    g.lineTo(SPAN[1], y);
    g.lineTo(SPAN[1], H);
    g.closePath();
    g.fill();
  }
  function ground(g, y, top, bottom) {
    const fill = g.createLinearGradient(0, y, 0, H);
    fill.addColorStop(0, top);
    fill.addColorStop(1, bottom);
    g.fillStyle = fill;
    g.fillRect(SPAN[0], y, SPAN[1] - SPAN[0], H - y);
  }
  // Lighter patches, so a field isn't one flat colour. The numbers are fixed so a
  // place looks the same on every screen.
  function patches(g, colour, y0, spots = 11) {
    for (let i = 0; i < spots; i++) {
      oval(g, (i * 67 + 21) % W, y0 + (i * 37) % (H - y0), 18 + (i * 13) % 20, 3 + (i * 5) % 5, colour);
    }
  }
  function cloud(g, x, y, s, colour = "#fffdf6", shade = "#d5e6f0") {
    const puffs = [[0, 0, 15, 6], [-8, 1, 8, 4.5], [8, 1, 9, 4.5], [1, -4, 7.5, 6]];
    puffs.forEach(([dx, dy, rx, ry]) => oval(g, x + dx * s, y + (dy + 1.6) * s, rx * s, ry * s, shade));
    puffs.forEach(([dx, dy, rx, ry]) => oval(g, x + dx * s, y + dy * s, rx * s, ry * s, colour));
  }
  function sun(g, x, y, r, core = "#fff0b8", halo = "#fff3c0") {
    glow(g, x, y, r * 3.4, halo + "aa");
    oval(g, x, y, r + 3, r + 3, halo + "88");
    oval(g, x, y, r, r, core);
    oval(g, x - r * .3, y - r * .3, r * .45, r * .4, "#fffbe6");
  }
  // A far-off peak, with snow or light on its tip.
  function mountain(g, x, y, half, tall, colour, cap) {
    shape(g, [[x - half, y], [x, y - tall], [x + half, y]], colour);
    shape(g, [[x, y - tall], [x + half, y], [x + half * .25, y]], "#1b153014");
    if (cap) shape(g, [[x - half * .3, y - tall * .7], [x, y - tall], [x + half * .3, y - tall * .7], [x + half * .14, y - tall * .6], [x, y - tall * .72], [x - half * .15, y - tall * .58]], cap);
  }
  function twinkle(g, x, y, r, colour) {
    box(g, x - r, y - .5, r * 2, 1, 0, colour);
    box(g, x - .5, y - r, 1, r * 2, 0, colour);
  }
  function heart(g, x, y, s, colour) {
    oval(g, x - 1.6 * s, y - 1.2 * s, 2 * s, 2 * s, colour);
    oval(g, x + 1.6 * s, y - 1.2 * s, 2 * s, 2 * s, colour);
    shape(g, [[x - 3.5 * s, y - .5 * s], [x + 3.5 * s, y - .5 * s], [x, y + 4 * s]], colour);
  }
  // Little tufts, so the ground has something growing on it.
  function tufts(g, y0, colour, count = 14) {
    for (let i = 0; i < count; i++) {
      const x = (i * 97 + 31) % W, y = y0 + (i * 43) % (H - y0 - 3);
      line(g, [[x - 2, y - 2], [x - 1, y]], colour);
      line(g, [[x, y - 3], [x, y]], colour);
      line(g, [[x + 2, y - 2], [x + 1, y]], colour);
    }
  }
  function shrub(g, x, y, s, leaf = ["#3f8f63", "#569f70", "#7fbd8c"], berry = "#ff9fb5") {
    oval(g, x, y, 12 * s, 2.4 * s, "#2f6b5022");
    oval(g, x - 6 * s, y - 4 * s, 7 * s, 5 * s, leaf[0]);
    oval(g, x + 6 * s, y - 4 * s, 7 * s, 5 * s, leaf[0]);
    oval(g, x, y - 7 * s, 8 * s, 6 * s, leaf[1]);
    oval(g, x - 2 * s, y - 10 * s, 4 * s, 2.2 * s, leaf[2]);
    if (berry) [[-7, -5], [5, -3], [1, -9], [-2, -3]].forEach(([dx, dy]) => oval(g, x + dx * s, y + dy * s, 1.1, 1.1, berry));
  }
  function rock(g, x, y, s, colour = "#b9b4a6", light = "#d9d4c6") {
    oval(g, x, y, 6 * s, 1.6 * s, "#1b15301c");
    oval(g, x, y - 2.5 * s, 5 * s, 3.2 * s, colour);
    oval(g, x - 1.2 * s, y - 3.6 * s, 2.6 * s, 1.3 * s, light);
  }
  function mushroom(g, x, y) {
    box(g, x - 1, y - 3, 2, 3, .5, "#fff6e6");
    g.fillStyle = "#e8576b";
    g.beginPath(); g.arc(x, y - 3, 3.4, Math.PI, 0); g.fill();
    oval(g, x - 1.4, y - 4.6, .8, .8, "#fff6e6");
    oval(g, x + 1.4, y - 4, .8, .8, "#fff6e6");
  }
  // A coral fan: a few branches with round tips, for the sea floor.
  function coral(g, x, y, s, colour, light) {
    oval(g, x, y, 10 * s, 2 * s, "#2b5a4a33");
    [[-9, -9], [-4, -16], [2, -20], [8, -13], [12, -6]].forEach(([dx, dy], i) => {
      line(g, [[x, y], [x + dx * s * .7, y + dy * s * .7]], colour, 2.2 * s);
      oval(g, x + dx * s, y + dy * s, (2.6 + (i % 2) * .8) * s, (2.6 + (i % 2) * .8) * s, light);
    });
  }
  // A little pink bubble vent: the "play" spot on the sea floor.
  function bubbleVent(g, x, y, s = 1) {
    oval(g, x, y + 2 * s, 14 * s, 2.6 * s, "#a98a5a33");
    rock(g, x, y, .8 * s, "#8aa6a0", "#c3d4c8");
    shape(g, [[x - 7 * s, y - 2 * s], [x, y - 12 * s], [x + 7 * s, y - 2 * s]], "#ff8fa8");
    shape(g, [[x - 4.5 * s, y - 3 * s], [x, y - 9 * s], [x + 4.5 * s, y - 3 * s]], "#ffd0e2");
    box(g, x - 2 * s, y - 8 * s, 4 * s, 5 * s, 1, "#e8709a");
    oval(g, x, y - 6 * s, 2.4 * s, 2.4 * s, "#d6f4ff"); oval(g, x - .8 * s, y - 7 * s, .9 * s, .9 * s, "#ffffff");
  }
  function balloon(g, x, y, colour, tieX, tieY) {
    line(g, [[x, y + 6], [tieX, tieY]], "#fffdf6", .6);
    ink(g, g => {
      oval(g, x, y, 4.6, 5.6, colour);
      shape(g, [[x - 1.5, y + 7], [x + 1.5, y + 7], [x, y + 5]], colour);
      oval(g, x - 1.6, y - 2, 1.2, 1.8, "#ffffffaa");
    });
  }
  function cottage(g, x, y, wall, roof, lit = "#ffe39a") {
    box(g, x + 4, y - 22, 3.4, 8, 0, roof);
    box(g, x - 9, y - 11, 18, 11, 1, wall);
    shape(g, [[x - 12, y - 10], [x, y - 21], [x + 12, y - 10]], roof);
    box(g, x - 2, y - 7, 4, 7, 1, "#8a6a4a");
    box(g, x - 7.5, y - 8, 4, 4, .5, lit);
    box(g, x + 3.5, y - 8, 4, 4, .5, lit);
  }
  function tree(g, x, y, s, leaf = ["#3f8f63", "#569f70", "#6fb583"], fruit = "#f2b56b", dark = "#2f7a58") {
    oval(g, x, y, 11 * s, 3 * s, "#2f6b5022");
    line(g, [[x, y], [x, y - 17 * s]], "#8a6a4a", 3.4 * s);
    if (s > .6) line(g, [[x - .9 * s, y - 1], [x - .9 * s, y - 13 * s]], "#a8845e", 1);
    line(g, [[x, y - 10 * s], [x + 5 * s, y - 15 * s]], "#8a6a4a", 1.6 * s);
    oval(g, x - 7 * s, y - 18.6 * s, 9 * s, 8 * s, dark);
    oval(g, x + 7 * s, y - 19.6 * s, 9 * s, 8 * s, dark);
    oval(g, x - 7 * s, y - 20.6 * s, 9 * s, 7.2 * s, leaf[0]);
    oval(g, x + 7 * s, y - 21.6 * s, 9 * s, 7.2 * s, leaf[0]);
    oval(g, x, y - 27 * s, 11 * s, 9 * s, leaf[1]);
    oval(g, x - 3 * s, y - 30 * s, 6 * s, 4.5 * s, leaf[2]);
    oval(g, x + 6 * s, y - 25 * s, 3 * s, 2 * s, leaf[2]);
    if (fruit) [[-8, -19], [7, -24], [1, -20], [-3, -31], [11, -18]].forEach(([dx, dy]) => oval(g, x + dx * s, y + dy * s, 1.1 * s, 1.1 * s, fruit));
  }
  function pine(g, x, y, s, leaf = "#4c8a72", snow = "#f5fbff", dark = "#3b7461") {
    oval(g, x, y, 9 * s, 2.4 * s, "#2c4a5522");
    box(g, x - 1.5 * s, y - 7 * s, 3 * s, 7 * s, 1, "#7d6250");
    [[0, 16], [10, 13], [19, 10]].forEach(([up, half]) => {
      shape(g, [[x - half * s, y - 5 * s - up * s], [x, y - 25 * s - up * s], [x + half * s, y - 5 * s - up * s]], leaf);
      shape(g, [[x, y - 25 * s - up * s], [x + half * s, y - 5 * s - up * s], [x + half * .2 * s, y - 5 * s - up * s]], dark);
      if (snow) shape(g, [[x - half * .55 * s, y - 14 * s - up * s], [x, y - 25 * s - up * s], [x + half * .55 * s, y - 14 * s - up * s], [x + half * .25 * s, y - 12 * s - up * s], [x, y - 15 * s - up * s], [x - half * .28 * s, y - 11.5 * s - up * s]], snow);
    });
  }
  function flowers(g, y0, colours, count = 16) {
    for (let i = 0; i < count; i++) {
      const x = (i * 83 + 13) % W, y = y0 + (i * 29) % (H - y0 - 4);
      line(g, [[x, y], [x, y - 3]], "#4f8f5f", .7);
      oval(g, x + 1.6, y - 1.4, 1.2, .8, "#5fa56c");
      for (let a = 0; a < 5; a++) oval(g, x + Math.cos(a * 1.26) * 1.5, y - 4 + Math.sin(a * 1.26) * 1.5, 1.1, 1.1, colours[i % colours.length]);
      oval(g, x, y - 4, .8, .8, "#ffe39a");
    }
  }
  function lamp(g, x, y, on = false) {
    if (on) glow(g, x, y - 26, 26, "#ffe7a0aa");
    oval(g, x, y, 5, 1.6, "#2f6b5033");
    box(g, x - 2.5, y - 2, 5, 2, .8, "#355e60");
    line(g, [[x, y], [x, y - 24]], "#355e60", 1.6);
    box(g, x - 3.5, y - 31, 7, 8, 1.5, on ? "#ffeaa6" : "#ffe9b0");
    box(g, x - 2.2, y - 30, 2, 5, .8, "#fffbe6");
    shape(g, [[x - 5, y - 31], [x, y - 35], [x + 5, y - 31]], "#355e60");
    oval(g, x, y - 36, 1, 1, "#355e60");
  }
  function bench(g, x, y) {
    oval(g, x, y + 1, 16, 2.4, "#2f6b5026");
    [-11, 11].forEach(dx => line(g, [[x + dx, y], [x + dx, y - 6]], "#3f6a68", 1.6));
    [-14, 14].forEach(dx => line(g, [[x + dx, y - 7], [x + dx, y - 15]], "#3f6a68", 1.2));
    box(g, x - 15, y - 8, 30, 3, 1.2, "#e8ad6c");
    box(g, x - 15, y - 6, 30, 1, .5, "#c88a4c");
    box(g, x - 15, y - 14, 30, 3, 1.2, "#d99a5c");
    box(g, x - 14, y - 14, 28, 1, .5, "#f0c088");
  }
  function trampoline(g, x, y) {
    oval(g, x, y + 2, 22, 4, "#2f6b5026");
    [-15, 15].forEach(dx => line(g, [[x + dx, y - 5], [x + dx, y + 1]], "#3f6a68", 2));
    oval(g, x, y - 5, 20, 6, "#e56d8c");
    oval(g, x, y - 6, 20, 6, "#ff8fa8");
    oval(g, x, y - 6, 16, 4, "#5a6fb0");
    oval(g, x - 4, y - 7, 8, 1.4, "#7388c8");
    for (let a = 0; a < 8; a++) oval(g, x + Math.cos(a * .785 + .39) * 18, y - 6 + Math.sin(a * .785 + .39) * 5, .9, .9, "#fff6fb");
  }
  function sandcastle(g, x, y) {
    oval(g, x, y + 1, 20, 3, "#a98a5a33");
    box(g, x - 16, y - 12, 32, 12, 1, "#e9cf95");
    box(g, x + 6, y - 12, 10, 12, 1, "#dcc083");
    [-16, -3, 10].forEach(dx => {
      box(g, x + dx, y - 20, 7, 9, 1, "#dfc083");
      box(g, x + dx, y - 22, 2, 3, 0, "#dfc083"); box(g, x + dx + 5, y - 22, 2, 3, 0, "#dfc083");
      box(g, x + dx + 2.5, y - 17, 2, 3, 1, "#b89a62");
    });
    g.fillStyle = "#a98756";
    g.beginPath(); g.arc(x + .5, y - 1, 4, Math.PI, 0); g.fill();
    box(g, x - 3.5, y - 2, 8, 2, 0, "#a98756");
    line(g, [[x, y - 20], [x, y - 31]], "#8a6a4a", 1);
    shape(g, [[x, y - 31], [x + 8, y - 28], [x, y - 25]], "#ff8fa8");
  }
  function beachball(g, x, y) {
    oval(g, x, y + 1, 9, 2, "#a98a5a33");
    oval(g, x, y - 8, 9, 9, "#fffdf6");
    shape(g, [[x, y - 17], [x + 8, y - 11], [x, y - 8]], "#ff8fa8");
    shape(g, [[x, y - 8], [x - 8, y - 12], [x - 3, y - 16]], "#7ab8ff");
    shape(g, [[x, y - 8], [x + 7, y - 3], [x - 4, y]], "#ffd27a");
    oval(g, x - 3, y - 12, 2, 1.4, "#ffffffcc");
  }
  function cakeTable(g, x, y) {
    oval(g, x, y + 1, 18, 3, "#3f6a6822");
    box(g, x - 16, y - 14, 32, 14, 2, "#fffdf6");
    box(g, x - 16, y - 4, 32, 4, 1, "#f1e6dc");
    for (let i = 0; i < 6; i++) oval(g, x - 13.5 + i * 5.4, y - 13, 2.7, 2.2, "#ffd6e3");
    box(g, x - 9, y - 22, 18, 8, 1, "#ffc9dc");
    box(g, x - 6, y - 29, 12, 7, 1, "#fff0f6");
    box(g, x - 9, y - 22, 18, 2, 1, "#fff6fb");
    [-6, -1, 4].forEach(dx => box(g, x + dx, y - 21, 2, 3.4, 1, "#fff6fb"));
    [-7, 0, 7].forEach(dx => oval(g, x + dx, y - 16, 1, 1, "#ff8fa8"));
    box(g, x - 6, y - 29, 12, 1.6, .8, "#ffd6e3");
    heart(g, x, y - 32, .8, "#ff6f95");
  }
  // 🎂 The birthday cake table in the Park, with three candles and party balloons.
  // It only appears while a birthday party is on, so the Park stays its usual self.
  function partyBalloon(g, x, y, colour, tieX, tieY) {
    line(g, [[x, y + 5], [tieX, tieY]], "#fffdf6", .7);
    oval(g, x, y, 5.2, 6.4, colour);
    shape(g, [[x - 1.6, y + 7.8], [x + 1.6, y + 7.8], [x, y + 5.8]], colour);
    oval(g, x - 1.6, y - 2.1, 1.3, 2, "#ffffffaa");
  }
  function birthdayTable(g, x, y, t, calm) {
    oval(g, x, y + 1, 22, 3, "#2f6b5026");
    [-15, 15].forEach(dx => line(g, [[x + dx, y], [x + dx, y - 7]], "#8a6a4a", 2));
    box(g, x - 18, y - 13, 36, 13, 2, "#fffdf6");
    box(g, x - 18, y - 5, 36, 3, 1, "#f1e6dc");
    for (let i = 0; i < 6; i++) oval(g, x - 14 + i * 5.6, y - 12, 2.5, 2.1, "#ffd6e3");
    box(g, x - 10, y - 22, 20, 9, 1, "#ffc9dc");
    box(g, x - 10, y - 22, 20, 2, 1, "#fff6fb");
    [-7, 0, 7].forEach(dx => {
      box(g, x + dx - 1, y - 28, 2, 6, .5, "#fff6fb");
      const flame = calm ? 0 : Math.sin(t * 4 + dx) * .7;
      oval(g, x + dx, y - 30 + flame, 1.5, 2.2, "#ffb03a");
      oval(g, x + dx, y - 30.4 + flame, .7, 1, "#fff3a0");
    });
    [[-30, -66, "#ff8fa8"], [-16, -80, "#ffd27a"], [18, -72, "#8fd0c8"], [34, -84, "#b9a4e8"]].forEach(([dx, dy, colour], i) => {
      const bob = calm ? 0 : Math.sin(t * 1.6 + i) * 2;
      partyBalloon(g, x + dx, y + dy + bob, colour, x + dx * .55, y - 26);
    });
  }
  function telescope(g, x, y) {
    oval(g, x, y + 1, 12, 2.4, "#23474a");
    line(g, [[x, y - 14], [x - 7, y]], "#c7b4f0", 1.6); line(g, [[x, y - 14], [x + 7, y]], "#c7b4f0", 1.6);
    line(g, [[x, y - 14], [x, y - 1]], "#a995d8", 1.2);
    line(g, [[x - 9, y - 10], [x + 11, y - 24]], "#f5f2ff", 5);
    line(g, [[x + 7, y - 21], [x + 11, y - 24]], "#ffd27a", 5.6);
    oval(g, x - 9, y - 10, 1.6, 1.6, "#6f5bc4");
  }
  function snowballs(g, x, y) {
    oval(g, x, y + 1, 18, 3, "#9ab4c84a");
    [[-8, 0, 7], [7, 0, 7], [0, -9, 7]].forEach(([dx, dy, r]) => {
      oval(g, x + dx, y + dy - r, r, r, "#d3e2ef");
      oval(g, x + dx - .6, y + dy - r - .8, r - .8, r - 1, "#fffefb");
    });
  }
  function bunting(g, x0, y0, x1, y1, sag = 10) {
    const colours = ["#ff8fa8", "#ffd27a", "#8fd0c8", "#b9a4e8"], at = t => [x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + Math.sin(t * Math.PI) * sag];
    const pts = Array.from({length: 21}, (_, i) => at(i / 20));
    line(g, pts, "#6d8b86", .6);
    for (let i = 1; i < 12; i++) {
      const [x, y] = at(i / 12);
      shape(g, [[x - 3, y], [x + 3, y], [x, y + 6]], colours[i % 4]);
    }
  }
  function fountain(g, x, y) {
    oval(g, x, y + 1, 30, 7, "#2f6b5026");
    oval(g, x, y - 2.4, 28, 8, "#b7a88e");
    oval(g, x, y - 3.6, 28, 7.4, "#d9ccb4");
    oval(g, x, y - 5, 24, 6, "#5fb6c8");
    oval(g, x, y - 4.4, 22, 4.6, "#79c9d6");
    oval(g, x - 8, y - 6, 8, 1.2, "#d9f4f7");
    oval(g, x + 9, y - 3.4, 5, .9, "#b9e7ee");
    box(g, x - 3.5, y - 18, 7, 13, 2, "#d9ccb4");
    box(g, x + 1, y - 18, 2.5, 13, 1, "#b7a88e");
    oval(g, x, y - 17.4, 11, 3.4, "#b7a88e");
    oval(g, x, y - 18, 11, 3.4, "#d9ccb4");
    oval(g, x, y - 19, 8.6, 2.2, "#8ed6e0");
    g.strokeStyle = "#d9f4f7"; g.lineWidth = 1.2;
    for (const d of [-1, 1]) { g.beginPath(); g.moveTo(x, y - 25); g.quadraticCurveTo(x + d * 10, y - 28, x + d * 13, y - 7); g.stroke(); }
    oval(g, x, y - 24, 2.2, 3.6, "#eafafc");
  }

  // ---- Chunky pixels ------------------------------------------------------------------
  const FINE = 3;
  // What moves is painted every frame, so it's painted only twice as big: it's cheaper for a
  // slow laptop to turn into pixels, and small moving things don't need the edges finer.
  const LIVE_FINE = 2;
  // How the layers of a place move. The far-off back slides at BACK_SLIDE of the ground's
  // speed and is painted BACK_MARGIN wider each side so it always fills the screen; the
  // front strip slides at FRONT_SLIDE. Places fade into each other over BLEND each side.
  const BACK_SLIDE = .3, BACK_MARGIN = 64, FLOOR_MARGIN = 28, FRONT_SLIDE = 1.15, BLEND = 26;
  const FRONT_W = Math.ceil(W * FRONT_SLIDE) + 2 * BLEND;
  /** Something standing in a place, cut down to just its picture, with a solid copy of its
      shape for the stage to hide the pals behind it with. */
  function standing(cv, feet) {
    const d = cv.getContext("2d", {willReadFrequently: true}).getImageData(0, 0, cv.width, cv.height).data;
    let x0 = cv.width, y0 = cv.height, x1 = -1, y1 = -1;
    for (let y = 0; y < cv.height; y++) for (let x = 0; x < cv.width; x++) if (d[(y * cv.width + x) * 4 + 3] > 20) {
      if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
    }
    if (x1 < 0) { x0 = y0 = 0; x1 = y1 = 0; }
    const w = x1 - x0 + 1, h = y1 - y0 + 1, out = document.createElement("canvas"), mask = document.createElement("canvas");
    out.width = mask.width = w; out.height = mask.height = h;
    out.getContext("2d").drawImage(cv, -x0, -y0);
    const mg = mask.getContext("2d"), img = mg.createImageData(w, h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const from = ((y + y0) * cv.width + x + x0) * 4, to = (y * w + x) * 4;
      if (d[from + 3] >= 150) { img.data[to + 3] = 255; }
    }
    mg.putImageData(img, 0, 0);
    return {cv: out, mask, left: x0, top: y0, feet, full: feet > H ? cv : null};
  }
  /** A `w` by `h` picture in hard pixels of whatever `draw` paints. */
  function crisp(w, h, draw) {
    const big = document.createElement("canvas");
    big.width = w * FINE; big.height = h * FINE;
    const ink = big.getContext("2d");
    ink.scale(FINE, FINE);
    draw(ink);
    const cv = document.createElement("canvas");
    cv.width = w; cv.height = h;
    const out = cv.getContext("2d");
    out.imageSmoothingEnabled = false;
    out.drawImage(big, 0, 0, w, h);
    return cv;
  }
  // Fewer shades, so a sky fades in bands like pixel art instead of a smooth blur.
  const RICH = 1.22;     // how much stronger the colours come out than they were painted
  function bands(cv, step = 8) {
    const g = cv.getContext("2d"), img = g.getImageData(0, 0, cv.width, cv.height), d = img.data;
    for (let i = 0; i < d.length; i += 4) {
      const grey = (d[i] + d[i + 1] + d[i + 2]) / 3;
      for (let k = 0; k < 3; k++) d[i + k] = Math.max(0, Math.min(255, Math.round((grey + (d[i + k] - grey) * RICH) / step) * step));
    }
    g.putImageData(img, 0, 0);
    return cv;
  }

  // ---- Ink ----------------------------------------------------------------------------
  // Everything a pal could walk up to gets an edge one pixel wide, in a deep shade of its
  // own colour, so it stands out like the buttons on the page. Far-off things are left
  // soft, which keeps them far off. Shadows and glows are too faint to count as an edge.
  let inking = false;
  const sheetBig = document.createElement("canvas"), sheetSmall = document.createElement("canvas");
  function ink(g, draw) {
    if (inking) return draw(g);
    const w = g.canvas.width, h = g.canvas.height, lw = Math.round(w / FINE), lh = Math.round(h / FINE);
    sheetBig.width = w; sheetBig.height = h; sheetSmall.width = lw; sheetSmall.height = lh;     // setting the size wipes them
    const big = sheetBig.getContext("2d"), small = sheetSmall.getContext("2d", {willReadFrequently: true});
    big.setTransform(g.getTransform());
    inking = true;
    try { draw(big); } finally { inking = false; }
    small.imageSmoothingEnabled = false;
    small.drawImage(sheetBig, 0, 0, lw, lh);
    const img = small.getImageData(0, 0, lw, lh), d = img.data, from = new Uint8ClampedArray(d);
    const solid = i => from[i * 4 + 3] >= 200;
    for (let y = 0, i = 0; y < lh; y++) for (let x = 0; x < lw; x++, i++) {
      if (solid(i)) continue;
      const n = y + 1 < lh && solid(i + lw) ? i + lw : y && solid(i - lw) ? i - lw : x && solid(i - 1) ? i - 1 : x + 1 < lw && solid(i + 1) ? i + 1 : -1;
      if (n < 0) continue;
      d[i * 4] = from[n * 4] * .36 + 10; d[i * 4 + 1] = from[n * 4 + 1] * .28 + 6; d[i * 4 + 2] = from[n * 4 + 2] * .42 + 26; d[i * 4 + 3] = 255;
    }
    small.putImageData(img, 0, 0);
    g.save();
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.imageSmoothingEnabled = false;
    g.drawImage(sheetSmall, 0, 0, w, h);
    g.restore();
  }
  const inked = draw => (g, ...rest) => ink(g, g => draw(g, ...rest));
  /** Draws something without its edge, for things that are far away. */
  function soft(draw) { inking = true; try { draw(); } finally { inking = false; } }
  tree = inked(tree); pine = inked(pine); shrub = inked(shrub); rock = inked(rock); mushroom = inked(mushroom); cottage = inked(cottage);
  lamp = inked(lamp); bench = inked(bench); trampoline = inked(trampoline); sandcastle = inked(sandcastle); beachball = inked(beachball);
  cakeTable = inked(cakeTable); telescope = inked(telescope); snowballs = inked(snowballs); fountain = inked(fountain); coral = inked(coral);

  // ---- 🎨 Paintings, and 🏛️ the Museum they hang in ------------------------------------------
  // A painting is PAINT_W x PAINT_H squares, one letter each: "." is the bare canvas, the rest
  // are PAINT_COLOURS (pixel.py PAINT_COLOURS and PAINT_INKS). In the world one square is one
  // pixel, so a painting sits on a wall at the same size as everything else.
  const PAINT_W = 32, PAINT_H = 24, FRAME_W = 3;
  const PAINT_COLOURS = ["#1b1530", "#5a5470", "#a9a3bd", "#ffffff", "#6b3f2a", "#a8693f", "#e0a878", "#ffd9bd",
                         "#b3123a", "#e8294f", "#ff8f3f", "#ffd23f", "#fff3a8", "#ff8fc7", "#ffc9e0", "#a05ce8",
                         "#1f8a4c", "#4cc35a", "#b6ec7a", "#1fb5a8", "#2f6fe4", "#7ab8ff", "#c6e6ff", "#2a2f7a",
                         "#fda5a5", "#fdd1a5", "#fdfda5", "#d1fda5", "#a5fda5", "#a5fdd1", "#a5fdfd", "#a5d1fd", "#a5a5fd", "#d1a5fd", "#fda5fd", "#fda5d1",
                         "#f42525", "#f48c25", "#f4f425", "#8cf425", "#25f425", "#25f48c", "#25f4f4", "#258cf4", "#2525f4", "#8c25f4", "#f425f4", "#f4258c",
                         "#861313", "#864c13", "#868613", "#4d8613", "#138613", "#13864d", "#138686", "#134c86", "#131386", "#4c1386", "#861386", "#86134d"];
  const PAINT_INKS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWX", PAINT_PAPER = "#fffdf6";
  // Each frame (pixel.py PAINT_FRAMES) is three rings of squares: its edge, its face and its inner lip.
  const FRAME_INK = [["#3b2212", "#8a5a33", "#c48a55"], ["#6b4a0c", "#e0a62a", "#fff0a0"], ["#a59d8c", "#fffdf6", "#e2dbcb"],
                     ["#000000", "#2a2440", "#5a5474"], ["#2a2440", null, "#fffdf6"]];
  const RAINBOW = ["#e8294f", "#ff8f3f", "#ffd23f", "#4cc35a", "#2f6fe4", "#a05ce8"];
  const paintPics = new Map();
  /** A painting in its frame, `cell` screen pixels a square, as a canvas. */
  function paintingPicture(pic, cell = 1) {
    const art = (pic && pic.art) || "", frame = (pic && pic.frame) || 0, key = cell + ":" + frame + ":" + art;
    if (paintPics.has(key)) return paintPics.get(key);
    // a bigger painting (48 x 36 or 64 x 48) says so by its length; the frame stays 3 squares wide
    const big = {[48 * 36]: [48, 36], [64 * 48]: [64, 48]}[art.length] || [PAINT_W, PAINT_H], PW = big[0], PH = big[1];
    const w = PW + FRAME_W * 2, h = PH + FRAME_W * 2, cv = document.createElement("canvas");
    cv.width = w * cell; cv.height = h * cell;
    const g = cv.getContext("2d"), dot = (x, y, c) => { g.fillStyle = c; g.fillRect(x * cell, y * cell, cell, cell); };
    const [edge, face, lip] = FRAME_INK[frame] || FRAME_INK[0];
    g.fillStyle = edge; g.fillRect(0, 0, w * cell, h * cell);
    for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
      const ring = Math.min(x, y, w - 1 - x, h - 1 - y);
      if (ring === 1) {
        // the face of the frame: a rainbow goes round, gold shines at the corners, wood has grain
        const corner = (x <= 2 || x >= w - 3) && (y <= 2 || y >= h - 3);
        dot(x, y, face === null ? RAINBOW[Math.floor((x + y) / 3) % RAINBOW.length]
          : frame === 1 && corner ? "#fff6c8" : frame === 0 && (x * 7 + y * 3) % 11 === 0 ? "#74472a" : face);
      } else if (ring === 2) dot(x, y, y === 2 || x === 2 ? lip : edge + "");
    }
    for (let i = 0; i < PW * PH; i++) {
      const ink = art[i], at = ink ? PAINT_INKS.indexOf(ink) : -1;
      dot(FRAME_W + i % PW, FRAME_W + Math.floor(i / PW), at >= 0 ? PAINT_COLOURS[at] || PAINT_PAPER : PAINT_PAPER);
    }
    if (paintPics.size > 300) paintPics.clear();
    paintPics.set(key, cv);
    return cv;
  }
  // The six frames on the Museum's wall (pixel.py MUSEUM_WALL), by the middle of each, with a
  // column between each two. A frame is 38 x 30 with its top at MUSEUM_FRAME_TOP.
  const MUSEUM_SPOTS = [42, 89, 136, 184, 231, 278], MUSEUM_PILLARS = [18, 66, 113, 160, 207, 254, 302], MUSEUM_FRAME_TOP = 34;     // clear of the signposts at the seams (SIGN_TOP)
  const EASEL_X = 296, EASEL_DEEP = .7, MUSEUM_SEAT_DEEP = .55;
  const MUSEUM_SEAT_FEET = PalStage.groundOf({y: MUSEUM_SEAT_DEEP}), EASEL_FEET = PalStage.groundOf({y: EASEL_DEEP});
  function museumHall(g) {
    // the roof: a long low gable, with the name across it
    shape(g, [[0, 27], [160, 3], [320, 27]], "#e9dcc3");
    shape(g, [[12, 25], [160, 7], [308, 25]], "#f6eedd");
    box(g, 0, 24, W, 5, 1, "#fbf4e6"); box(g, 0, 28, W, 2, 0, "#d2c09e");
    // the wall, a darker strip along the bottom, and its skirting
    box(g, 4, 30, 312, 74, 0, "#fbf3e3");
    box(g, 4, 84, 312, 20, 0, "#ecdfc8");
    line(g, [[4, 84], [316, 84]], "#cdb994", 1);
    box(g, 4, 100, 312, 4, 0, "#b9a27c");
    // spotlights over each frame, with their warm light on the wall, and a gold plaque below
    for (const x of MUSEUM_SPOTS) {
      glow(g, x, MUSEUM_FRAME_TOP + 15, 28, "#fff1c466");
      box(g, x - 3, 30, 6, 3, 1, "#3a3450"); box(g, x - 1.5, 32.5, 3, 1.6, .5, "#ffe9a8");
      box(g, x - 6, MUSEUM_FRAME_TOP + 32, 12, 3, .6, "#c9962c"); box(g, x - 5, MUSEUM_FRAME_TOP + 32.5, 10, 1, .3, "#f2c14e");
    }
    for (const x of MUSEUM_PILLARS) {
      box(g, x - 3, 30, 6, 72, 0, "#f6ecda"); box(g, x + 1.2, 30, 1.8, 72, 0, "#e3d4b8");
      box(g, x - 4.5, 29, 9, 3, .6, "#efe2c9"); box(g, x - 4.5, 98, 9, 4, .6, "#e3d4b8");
    }
  }
  function ottoman(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 17, 2.4, "#5a463026");
      [-12, 12].forEach(dx => box(g, x + dx - 1, y - 4, 2, 4, .5, "#6b4426"));
      box(g, x - 16, y - 6, 32, 2.4, .8, "#c9962c");
      box(g, x - 16, y - 12, 32, 7, 3, "#7c3a8f");
      box(g, x - 15, y - 12, 30, 2.4, 1.2, "#9b5cb0");
      [-8, 0, 8].forEach(dx => oval(g, x + dx, y - 8.6, .9, .7, "#5a2a6a"));
    });
  }
  function paintEasel(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 15, 2.6, "#5a463026");
      line(g, [[x, y - 3], [x, y - 40]], "#6b4426", 1.6);
      line(g, [[x - 10, y], [x - 2, y - 44]], "#a8723f", 2);
      line(g, [[x + 10, y], [x + 2, y - 44]], "#a8723f", 2);
      // the canvas, with a picture started on it
      box(g, x - 14, y - 47, 28, 21, 1, "#fffdf6");
      box(g, x - 14, y - 34, 28, 8, 0, "#8fd08a");
      oval(g, x + 6, y - 41, 3.4, 3.4, "#ffd23f");
      shape(g, [[x - 13, y - 33], [x - 6, y - 41], [x + 1, y - 33]], "#7ab8ff");
      box(g, x - 15, y - 26, 30, 2.6, .8, "#8a5a33");
      // a palette leaning on a leg, and pots of paint
      oval(g, x + 14, y - 8, 6, 4.4, "#e0b27a"); oval(g, x + 16, y - 7, 1.4, 1.2, "#fffdf6");
      [["#e8294f", -2], ["#2f6fe4", 2], ["#ffd23f", 5]].forEach(([c, dx]) => oval(g, x + 11 + dx, y - 10 + Math.abs(dx) * .4, 1.2, 1, c));
      [["#e8294f", -20], ["#4cc35a", -14]].forEach(([c, dx]) => { box(g, x + dx - 2.6, y - 5, 5.2, 5, 1, "#fffdf6"); box(g, x + dx - 2.6, y - 5, 5.2, 2, 1, c); });
    });
  }
  function potPlant(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 7, 1.6, "#5a463026");
      [[-4, -14, -20], [0, -19, -22], [4, -14, -18], [-2, -10, -16], [3, -9, -12]].forEach(([dx, top, dy]) => {
        line(g, [[x, y - 8], [x + dx, y + top]], "#3f8f63", 1.2);
        oval(g, x + dx, y + top, 2.6, 4, dy % 2 ? "#4f9f6c" : "#6fb583");
      });
      box(g, x - 5, y - 9, 10, 9, 1.5, "#c96f4a"); box(g, x - 6, y - 10, 12, 2.6, 1, "#e08a62");
    });
  }

  // ---- 🛒 The Market: a stall for each seller --------------------------------------------------
  // Four stalls in the Market and four more on 🛍️ Market Street (pixel.py MARKET_STALLS), by the
  // middle of each, clear of the signposts at the seams. The stalls themselves are scenery; who
  // sells there, and what's on each counter, is drawn on top as it changes (marketWares).
  const MARKET_SPOTS = [80, 133, 187, 240], STALL_HALF = 24, STALL_TOP = 46, COUNTER_TOP = 86, STALL_FEET = 104;
  const AWNINGS = [["#e8294f", "#fffdf6"], ["#2f6fe4", "#fffdf6"], ["#1f8a4c", "#fffdf6"], ["#ff8f3f", "#fff3a8"]];
  const STREET_AWNINGS = [["#a05ce8", "#fffdf6"], ["#ffd23f", "#e8294f"], ["#1fb5a8", "#fffdf6"], ["#ff8fc7", "#fffdf6"]];
  const MARKET_FIRST = {market: 0, street: MARKET_SPOTS.length};     // the first stall in each place
  // 🎨 Art Park: easels on the grass, each one a place to paint.
  const ART_EASELS = [[52, .5], [124, .74], [196, .74], [268, .5]];
  function stall(g, x, [a, b]) {
    ink(g, g => {
      const left = x - STALL_HALF, wide = STALL_HALF * 2, stripe = wide / 6;
      oval(g, x, STALL_FEET + 1, STALL_HALF + 4, 2.4, "#5a463026");
      box(g, left + 2, STALL_TOP + 6, wide - 4, COUNTER_TOP - STALL_TOP - 6, 0, "#d9ad7a");     // the back board
      box(g, left + 2, STALL_TOP + 22, wide - 4, 2, 0, "#b98a58");                             // a shelf on it
      [-1, 1].forEach(side => box(g, x + side * (STALL_HALF - 2) - 1.5, STALL_TOP, 3, STALL_FEET - STALL_TOP, .6, "#8a5a33"));
      box(g, left - 3, STALL_TOP - 5, wide + 6, 3, 1, a);                                      // the awning, striped,
      for (let i = 0; i < 6; i++) box(g, left + i * stripe, STALL_TOP - 2, stripe, 7, 0, i % 2 ? b : a);
      for (let i = 0; i < 6; i++) oval(g, left + i * stripe + stripe / 2, STALL_TOP + 5, stripe / 2, 2.6, i % 2 ? b : a);     // with a scalloped edge
      box(g, left, COUNTER_TOP, wide, 3, .8, "#f0c088");                                       // the counter
      box(g, left + 1, COUNTER_TOP + 3, wide - 2, STALL_FEET - COUNTER_TOP - 3, 0, "#c88a4c");
      for (let i = 1; i < 4; i++) box(g, left + 1, COUNTER_TOP + 3 + i * 4, wide - 2, .8, 0, "#a86f3c");
    });
  }
  function crate(g, x, y, colour = "#c88a4c") {
    ink(g, g => {
      oval(g, x, y + 1, 9, 1.8, "#5a463026");
      box(g, x - 7, y - 11, 14, 11, 1, colour);
      line(g, [[x - 6, y - 10], [x + 6, y - 1]], "#a86f3c", 1); line(g, [[x + 6, y - 10], [x - 6, y - 1]], "#a86f3c", 1);
      [[-3, "#e8294f"], [1, "#ffd23f"], [4, "#4cc35a"]].forEach(([dx, c]) => oval(g, x + dx, y - 12, 2.2, 2, c));     // fruit on top
    });
  }

  // ---- ⚖️ The Court room ---------------------------------------------------------------------
  // A courthouse with its front wall taken off, like a doll's house: a judge's bench in the middle,
  // a witness stand on its left, a jury box on the right and two lawyers' tables at the front.
  // Pals sit at all of them (SEATS); the gavel and the case board on the wall are toys (TOYS).
  const COURT_WINDOWS = [228], CASE_BOARD = 74, GAVEL_X = 194, COURT_JUDGE = 150, COURT_WITNESS = 84, COURT_TABLES = [96, 224];
  // How deep each thing stands, from 0 to 1 (SEATS has where pals sit): a chair just behind its seat, the desk in front of it.
  const COURT_DEEP = {judgeChair: .01, judge: .04, bench: .2, witnessChair: .1, witnessSeat: .14, witness: .2,
                      juryChairs: .16, jurySeat: .2, jury: .28, lawyerChairs: .55, lawyerSeat: .59, tables: .67};
  const COURT_FEET = Object.fromEntries(Object.entries(COURT_DEEP).map(([k, d]) => [k, PalStage.groundOf({y: d})]));
  function scales(g, x, y, s, colour) {      // ⚖️ a little pair of scales
    line(g, [[x, y - 7 * s], [x, y + 5 * s]], colour, 1.2 * s);
    line(g, [[x - 7 * s, y - 5 * s], [x + 7 * s, y - 5 * s]], colour, 1.1 * s);
    box(g, x - 3 * s, y + 5 * s, 6 * s, 1.4 * s, .5, colour);
    oval(g, x, y - 7.6 * s, 1.3 * s, 1.3 * s, colour);
    for (const d of [-1, 1]) {
      line(g, [[x + d * 7 * s, y - 5 * s], [x + d * 4.5 * s, y + 1 * s]], colour, .8);
      line(g, [[x + d * 7 * s, y - 5 * s], [x + d * 9.5 * s, y + 1 * s]], colour, .8);
      shape(g, [[x + d * 4 * s, y + 1 * s], [x + d * 10 * s, y + 1 * s], [x + d * 7 * s, y + 3.4 * s]], colour);
    }
  }
  function courtHall(g) {
    // the roof: a stone pediment over columns, with the name across it (TITLE_SIGNS)
    shape(g, [[0, 28], [160, 2], [320, 28]], "#d9cfbd");
    shape(g, [[14, 25], [160, 7], [306, 25]], "#f3ede1");
    for (let x = 6; x < 316; x += 6) box(g, x, 26, 3, 2.4, 0, "#e6dccb");      // a row of little stone blocks under it
    box(g, 0, 28, W, 3, 0, "#c9bca4");
    // the wall: warm plaster up top, dark wood panels below
    box(g, 4, 31, 312, 73, 0, "#f3e1bf");
    box(g, 4, 31, 312, 3, 0, "#e3cda4");
    box(g, 4, 74, 312, 30, 0, "#8a5a33");
    box(g, 4, 74, 312, 2.4, 0, "#c48a55");
    for (let x = 10; x < 310; x += 22) { box(g, x, 79, 17, 20, .8, "#7a4e2b"); box(g, x + 1, 80, 15, 1, 0, "#9c6a3e"); }
    box(g, 4, 101, 312, 3, 0, "#5e3a1f");
    // tall arched windows with the sky in them
    for (const x of COURT_WINDOWS) {
      glow(g, x, 54, 30, "#fff4d066");
      box(g, x - 11, 38, 22, 34, 11, "#c9a36a");
      box(g, x - 9, 40, 18, 30, 9, "#bfe3f6");
      box(g, x - 9, 54, 18, 16, 0, "#d6eefa");
      oval(g, x - 3, 47, 5, 2.4, "#ffffff");
      line(g, [[x, 40], [x, 70]], "#c9a36a", 1.2); line(g, [[x - 9, 55], [x + 9, 55]], "#c9a36a", 1.2);
      box(g, x - 13, 70, 26, 3, 1, "#e9d2a6");
    }
    // red curtains behind the judge, tied back with gold rope, and the court's seal between them
    box(g, 118, 34, 84, 3, 1, "#c9962c");
    for (const [x, d] of [[120, 1], [200, -1]]) {
      shape(g, [[x, 36], [x + d * 22, 36], [x + d * 9, 62], [x + d * 13, 104], [x, 104]], "#9a1f35");
      shape(g, [[x + d * 3, 36], [x + d * 9, 36], [x + d * 4, 62], [x + d * 6, 104], [x + d * 2, 104]], "#c23250");
      oval(g, x + d * 9, 62, 3, 2, "#f2c14e");
    }
    for (let x = 118; x < 202; x += 7) oval(g, x + 3.5, 37, 3.6, 2.2, "#b0263f");      // the frill along the top
    oval(g, 160, 54, 15, 15, "#c9962c"); oval(g, 160, 54, 13, 13, "#f2c14e"); oval(g, 160, 54, 10.5, 10.5, "#2a4a94");
    scales(g, 160, 55, .9, "#ffd23f");
    // a flag on a pole each side of the bench
    for (const [x, d, a, b] of [[110, -1, "#2f6fe4", "#ffd23f"], [210, 1, "#1f8a4c", "#ffd23f"]]) {
      line(g, [[x, 40], [x, 103]], "#6b4426", 1.4); oval(g, x, 39, 1.6, 1.6, "#f2c14e");
      shape(g, [[x, 42], [x + d * 14, 43], [x + d * 13, 50], [x + d * 15, 57], [x, 57]], a);
      oval(g, x + d * 7, 49.5, 2.2, 2.2, b);
    }
    // 📜 the case board on the left wall: a chalkboard with a scroll pinned on it
    box(g, CASE_BOARD - 22, 40, 44, 32, 1.5, "#8a5a33");
    box(g, CASE_BOARD - 19, 43, 38, 26, .5, "#2f5a48");
    [[47, 16], [52, 22], [57, 12], [62, 18]].forEach(([y, w]) => line(g, [[CASE_BOARD - 15, y], [CASE_BOARD - 15 + w, y]], "#cfe3d6", .7));
    box(g, CASE_BOARD + 4, 46, 12, 15, .8, "#fff3d0");
    box(g, CASE_BOARD + 3, 45, 14, 2.4, 1, "#e0c88e"); box(g, CASE_BOARD + 3, 60, 14, 2.4, 1, "#e0c88e");
    [49, 52, 55].forEach(y => line(g, [[CASE_BOARD + 6, y], [CASE_BOARD + 14, y]], "#a8875a", .6));
    oval(g, CASE_BOARD + 10, 44, 1.4, 1.4, "#e8294f");
    box(g, CASE_BOARD - 18, 69, 36, 2, .5, "#6b4426");
    // pendant lamps in the corners
    for (const x of [30, 290]) {
      line(g, [[x, 31], [x, 38]], "#3a3450", .8);
      glow(g, x, 42, 16, "#fff1c466");
      shape(g, [[x - 5, 43], [x, 37], [x + 5, 43]], "#2f6b50"); oval(g, x, 43.5, 2, 1, "#ffe9a8");
    }
  }
  function highChair(g, x, y, tall, leather = "#7a1f2e") {     // a chair seen from in front, its back standing up
    ink(g, g => {
      oval(g, x, y + 1, 10, 1.8, "#5a463026");
      box(g, x - 9, y - tall, 18, tall - 6, 4, leather);
      box(g, x - 7, y - tall + 2, 14, tall - 10, 3, "#a3304a");
      [-5, 0, 5].forEach(dx => oval(g, x + dx, y - tall + 4, .8, .8, "#f2c14e"));
      box(g, x - 10, y - 7, 20, 4, 1.5, leather);
      [-7, 7].forEach(dx => box(g, x + dx - 1, y - 3, 2, 3, .4, "#3b2212"));
    });
  }
  function judgeBench(g, y) {
    ink(g, g => {
      oval(g, 160, y + 1, 52, 3, "#3b221233");
      // low enough that a judge sitting behind it shows over the top
      box(g, 108, y - 5, 104, 5, 1, "#6b4426");                // the step up to it
      box(g, 108, y - 5, 104, 1.4, 0, "#8a5a33");
      box(g, 114, y - 20, 92, 15, 1, "#7a4e2b");               // the front
      [[118, 26], [147, 26], [176, 26]].forEach(([x, w]) => { box(g, x, y - 17, w, 10, 1, "#6b4426"); box(g, x + 1, y - 16, w - 2, 1, 0, "#8a5a33"); });
      box(g, 111, y - 23, 98, 4, 1.2, "#a8723f");              // the top, with gold along it
      box(g, 111, y - 19.6, 98, 1.2, 0, "#c9962c");
      oval(g, 160, y - 12, 6.4, 6.4, "#c9962c"); oval(g, 160, y - 12, 5.2, 5.2, "#f2c14e");
      scales(g, 160, y - 11.6, .48, "#6b4426");
      // a name plate, and the gavel on its block
      box(g, 120, y - 26.4, 16, 4, .6, "#c9962c"); box(g, 121, y - 25.8, 14, 1.4, .3, "#fff0a0");
      oval(g, GAVEL_X, y - 23.6, 6, 1.6, "#4a2c18"); box(g, GAVEL_X - 5, y - 26, 10, 2.6, .8, "#6b4426");
      line(g, [[GAVEL_X - 8, y - 27], [GAVEL_X + 2, y - 31]], "#a8723f", 1.3);
      box(g, GAVEL_X + 1, y - 35, 5, 8, 1.5, "#5a3820"); box(g, GAVEL_X + 1, y - 32.4, 5, 1.2, 0, "#c9962c");
    });
  }
  function witnessStand(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 18, 2, "#3b221233");
      box(g, x - 16, y - 15, 32, 15, 1, "#7a4e2b");
      box(g, x - 13, y - 12, 26, 9, 1, "#6b4426");
      box(g, x - 18, y - 18, 36, 4, 1.2, "#a8723f");
      line(g, [[x + 10, y - 18], [x + 10, y - 26], [x + 6, y - 30]], "#3a3450", 1);      // a microphone on a bendy stem
      oval(g, x + 5, y - 31, 2.2, 2.6, "#3a3450"); oval(g, x + 4.4, y - 31.8, .8, .8, "#9a94b0");
    });
  }
  function juryBox(g, y) {
    ink(g, g => {
      oval(g, 274, y + 1, 42, 2.4, "#3b221233");
      box(g, 234, y - 14, 80, 14, 1, "#7a4e2b");
      for (let x = 238; x < 310; x += 18) box(g, x, y - 11, 14, 8, 1, "#6b4426");
      box(g, 232, y - 17, 84, 4, 1.2, "#a8723f");
      box(g, 232, y - 13.4, 84, 1, 0, "#c9962c");
    });
  }
  function lawyerTable(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 28, 2.4, "#3b221233");
      box(g, x - 24, y - 13, 48, 13, 1, "#8a5a33");             // the front panel
      box(g, x - 21, y - 10, 42, 7, 1, "#7a4e2b");
      box(g, x - 27, y - 16, 54, 4, 1.2, "#b97a45");            // the top
      // papers, a pile of books and a glass of water
      box(g, x - 18, y - 18, 10, 2.6, .4, "#fffdf6"); box(g, x - 16, y - 19.4, 9, 2, .4, "#f3ede1");
      [["#2a4a94", 0], ["#9a1f35", 2.4], ["#1f8a4c", 4.8]].forEach(([c, dy]) => box(g, x + 4, y - 18.6 - dy, 12, 2.6, .5, c));
      box(g, x - 3, y - 22, 4, 6, .8, "#d6eefa"); box(g, x - 3, y - 19, 4, 3, .5, "#9fd2ef");
    });
  }

  // ---- 🎭 Play-pretend places: 🍕 Pizza place, 🏫 School, 🩺 Pal doctor, 🎅 Santa's workshop ------
  // Rooms with the front wall off, like the Court room. Every seat gives a pal a part to play
  // (SEATS, the third thing in each row), a board on the wall hands out a card to act out
  // (pixel.py PLACE_CARDS) and one more thing makes a noise (TOYS).
  const feetAt = deep => PalStage.groundOf({y: deep});
  function playWall(g, {roof, edge, wall, shade, low, trim, panel}) {
    box(g, 0, 20, W, 11, 0, roof); box(g, 0, 29, W, 3, 0, edge);
    box(g, 4, 31, 312, 73, 0, wall); box(g, 4, 31, 312, 3, 0, shade);
    box(g, 4, 76, 312, 28, 0, low); box(g, 4, 76, 312, 2.4, 0, trim);
    if (panel) for (let x = 10; x < 310; x += 22) box(g, x, 81, 17, 18, .8, panel);
    box(g, 4, 101, 312, 3, 0, shade);
  }
  function wallWindow(g, x, y, w, h, frame, glass = "#bfe3f6") {
    box(g, x - w / 2 - 2, y - 2, w + 4, h + 4, 2, frame);
    box(g, x - w / 2, y, w, h, 1, glass);
    oval(g, x - w / 5, y + h / 3, w / 5, 2, "#ffffff");
    line(g, [[x, y], [x, y + h]], frame, 1.2); line(g, [[x - w / 2, y + h / 2], [x + w / 2, y + h / 2]], frame, 1.2);
    box(g, x - w / 2 - 4, y + h + 1, w + 8, 3, 1, frame);
  }
  function wallBoard(g, x, y, w, h, frame, face) {
    box(g, x - w / 2, y, w, h, 1.5, frame); box(g, x - w / 2 + 3, y + 3, w - 6, h - 6, .5, face);
    box(g, x - w / 2 + 4, y + h - 1, w - 8, 2, .5, frame);
  }
  function stool(g, x, y, top, leg = "#6b4426") {
    ink(g, g => {
      oval(g, x, y + 1, 9, 1.8, "#3b221226");
      [-5, 5].forEach(dx => box(g, x + dx - 1, y - 8, 2, 8, .4, leg));
      box(g, x - 8, y - 11, 16, 4, 1.5, top);
    });
  }
  const tilesFloor = (g, a, b, size = 20) => {       // squares that get bigger towards the front
    ground(g, 104, a, a);
    let y = 104, row = 0;
    while (y < H) {
      const tall = 5 + row * 2.4, half = size * (.62 + row * .1);
      for (let i = -14; i < 14; i++) if ((i + row) & 1) shape(g, [[160 + i * half, y], [160 + (i + 1) * half, y], [160 + (i + 1) * (half + size * .1), y + tall], [160 + i * (half + size * .1), y + tall]], b);
      y += tall; row++;
    }
  };
  const boardsFloor = (g, top, bottom, seam, shine) => {
    ground(g, 104, top, bottom);
    [4, 10, 18, 28, 41, 57].forEach((dy, i) => box(g, SPAN[0], 104 + dy, SPAN[1] - SPAN[0], 1.4 + i * .3, 0, seam));
    for (let x = -220; x <= 540; x += 24) line(g, [[160 + (x - 160) * .5, 104], [x, H]], seam, .7);
    [[40, 128], [250, 116], [70, 166], [276, 160], [170, 150]].forEach(([x, y]) => oval(g, x, y, 16, 1.6, shine));
  };
  const townBack = g => {
    sky(g, "#a9d8f2", "#fdf0dc");
    sun(g, 290, 14, 9);
    [[40, 12, .8], [150, 8, .7], [250, 14, .8], [-40, 10, .7], [360, 12, .7]].forEach(([x, y, s]) => cloud(g, x, y, s));
    hills(g, 96, "#c6e2c4", [[-20, 70, 90], [130, 74, 200], [270, 68, 360]]);
  };

  // 🍕 The Pizza place
  const PIZZA_OVEN = 48, PIZZA_BOARD = 264, PIZZA_CHEFS = [136, 184], PIZZA_TABLES = [92, 220];
  const PIZZA_DEEP = {chef: .05, counter: .2, chairs: .55, seat: .59, tables: .68, scooter: .3};
  function pizzaPie(g, x, y, r) {
    oval(g, x, y, r, r * .46, "#c98a3e"); oval(g, x, y, r - 1.2, r * .46 - .7, "#f6cf5a");
    [[-.45, -.05], [.3, .12], [0, .2], [-.1, -.22], [.5, -.12]].forEach(([dx, dy]) => oval(g, x + dx * r, y + dy * r, 1, .8, "#d0334f"));
  }
  function pizzaHall(g) {
    playWall(g, {roof: "#d0334f", edge: "#8f1d3a", wall: "#fff1d6", shade: "#ecd7ac", low: "#b5543a", trim: "#e08a62"});
    for (let x = 0; x < W; x += 16) { box(g, x, 20, 8, 11, 0, "#fffdf6"); oval(g, x + 4, 31, 4, 2.6, "#fffdf6"); oval(g, x + 12, 31, 4, 2.6, "#d0334f"); }     // the awning
    for (let y = 80; y < 100; y += 6) for (let x = 6 + (y % 12 ? 0 : 7); x < 310; x += 14) box(g, x, y, 12, 4.4, .6, "#c4654a");     // bricks
    // the oven: a brick dome with a fire in it, and its chimney
    box(g, PIZZA_OVEN - 7, 31, 14, 18, 0, "#9c4f3a");
    glow(g, PIZZA_OVEN, 86, 44, "#ffb05c66");
    box(g, PIZZA_OVEN - 28, 46, 56, 58, [28, 28, 2, 2], "#b5604a");
    for (let i = 0; i < 9; i++) { const a = Math.PI * (i + .5) / 9; box(g, PIZZA_OVEN - Math.cos(a) * 23 - 3, 74 - Math.sin(a) * 23 - 2, 6, 4, 1, "#d98a6a"); }
    box(g, PIZZA_OVEN - 16, 70, 32, 28, [16, 16, 0, 0], "#3a2018");
    glow(g, PIZZA_OVEN, 94, 16, "#ffb05ccc");
    shape(g, [[PIZZA_OVEN - 11, 98], [PIZZA_OVEN - 8, 86], [PIZZA_OVEN - 4, 92], [PIZZA_OVEN, 80], [PIZZA_OVEN + 4, 91], [PIZZA_OVEN + 8, 85], [PIZZA_OVEN + 11, 98]], "#ff8a2a");
    shape(g, [[PIZZA_OVEN - 6, 98], [PIZZA_OVEN - 3, 90], [PIZZA_OVEN, 86], [PIZZA_OVEN + 3, 91], [PIZZA_OVEN + 6, 98]], "#ffd93b");
    box(g, PIZZA_OVEN - 20, 98, 40, 4, 1, "#8a4632");
    line(g, [[PIZZA_OVEN + 34, 102], [PIZZA_OVEN + 30, 58]], "#c9a36a", 1.6); oval(g, PIZZA_OVEN + 30, 54, 6, 7, "#e3c08a");     // the pizza peel
    // a window with a checked curtain, and flags along the top
    wallWindow(g, 160, 42, 46, 26, "#c9a36a");
    for (let x = 138; x < 182; x += 6) box(g, x, 42, 3, 5, 0, (x / 6) & 1 ? "#d0334f" : "#fffdf6");
    for (let x = 96; x < 232; x += 10) shape(g, [[x, 34], [x + 8, 34], [x + 4, 40]], ["#2fa84f", "#fffdf6", "#d0334f"][(x / 10 | 0) % 3]);
    // 🍕 the order board: a menu in chalk
    wallBoard(g, PIZZA_BOARD, 38, 50, 34, "#6b4426", "#2f3a4a");
    pizzaPie(g, PIZZA_BOARD - 11, 52, 7);
    [[46, 16], [51, 12], [56, 16], [61, 10]].forEach(([y, w]) => line(g, [[PIZZA_BOARD + 2, y], [PIZZA_BOARD + 2 + w, y]], "#e6edf3", .7));
    line(g, [[PIZZA_BOARD - 19, 63], [PIZZA_BOARD + 18, 63]], "#ffd27a", .7);
  }
  function pizzaCounter(g, y) {
    ink(g, g => {
      oval(g, 160, y + 1, 58, 3, "#3b221233");
      box(g, 106, y - 18, 108, 18, 1, "#f3e6c8");
      for (let x = 106; x < 214; x += 12) box(g, x, y - 18, 6, 18, 0, "#d0334f");
      box(g, 102, y - 22, 116, 5, 1.5, "#8a5a33"); box(g, 102, y - 18.4, 116, 1.2, 0, "#c48a55");
      pizzaPie(g, 160, y - 24, 9); pizzaPie(g, 124, y - 24, 6);
      box(g, 192, y - 31, 14, 9, 1.5, "#3a3450"); box(g, 194, y - 29.6, 10, 3.4, .6, "#9fe3c0"); box(g, 190, y - 23.4, 18, 2, .6, "#55506e");     // the till
    });
  }
  function dinerTable(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 20, 2.4, "#3b221233");
      box(g, x - 2, y - 12, 4, 12, .6, "#6b4426"); box(g, x - 8, y - 2, 16, 2.4, 1, "#6b4426");
      oval(g, x, y - 13, 19, 5, "#fffdf6");
      for (let i = -3; i <= 3; i++) if (i & 1) box(g, x + i * 5 - 2.5, y - 16.4, 5, 7, 0, "#e8556e");
      oval(g, x, y - 14.6, 19, 3.6, "#fffdf666");
      pizzaPie(g, x, y - 15.4, 8);
    });
  }
  function scooter(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 16, 2, "#3b221233");
      [-10, 10].forEach(dx => { oval(g, x + dx, y - 4, 4.4, 4.4, "#3a3450"); oval(g, x + dx, y - 4, 1.8, 1.8, "#c9c9e8"); });
      box(g, x - 11, y - 10, 20, 5, 2, "#e8294f"); box(g, x - 13, y - 14, 10, 5, 2, "#3a3450");
      line(g, [[x + 9, y - 8], [x + 12, y - 22]], "#c9c9e8", 1.6); box(g, x + 8, y - 24, 8, 2.4, 1, "#3a3450");
      box(g, x - 16, y - 24, 12, 10, 1.2, "#fff1d6"); pizzaPie(g, x - 10, y - 19, 4);
    });
  }

  // 🏫 The School
  const SCHOOL_BOARD = 168, SCHOOL_BELL = 292, SCHOOL_TEACHER = 60, SCHOOL_BACK = [130, 190, 250], SCHOOL_FRONT = [100, 160, 220];
  const SCHOOL_DEEP = {teacher: .06, teacherDesk: .2, backSeat: .36, backDesk: .45, frontSeat: .68, frontDesk: .77};
  function schoolHall(g) {
    playWall(g, {roof: "#c2543d", edge: "#8a3525", wall: "#fff3c4", shade: "#ead89a", low: "#7fb7a4", trim: "#a9d6c6"});
    for (let x = 0; x < W; x += 10) box(g, x, 20, 5, 9, [0, 0, 2, 2], "#d46a52");
    // the alphabet along the top, on cards
    "ABCDEFGHIJKL".split("").forEach((c, i) => { const x = 14 + i * 25; box(g, x, 34, 9, 7, 1, ["#ff8fa8", "#ffd27a", "#8fd0c8", "#b9a4e8"][i % 4]); line(g, [[x + 3, 39], [x + 4.5, 36], [x + 6, 39]], "#ffffff", .7); });
    // 📚 the blackboard, with a sum in chalk, and its ledge
    wallBoard(g, SCHOOL_BOARD, 44, 78, 34, "#8a5a33", "#2f5a48");
    [[50, 22], [56, 30], [62, 16]].forEach(([y, w]) => line(g, [[SCHOOL_BOARD - 32, y], [SCHOOL_BOARD - 32 + w, y]], "#e6f2ea", .8));
    line(g, [[SCHOOL_BOARD + 12, 52], [SCHOOL_BOARD + 20, 52]], "#ffe39a", .9); line(g, [[SCHOOL_BOARD + 16, 48], [SCHOOL_BOARD + 16, 56]], "#ffe39a", .9);
    oval(g, SCHOOL_BOARD + 26, 66, 3, 3, "#ffd93b"); line(g, [[SCHOOL_BOARD + 24, 66], [SCHOOL_BOARD + 26, 68], [SCHOOL_BOARD + 28, 64]], "#2f5a48", .7);
    box(g, SCHOOL_BOARD - 20, 76, 8, 2, .5, "#ffffff"); box(g, SCHOOL_BOARD + 10, 76, 10, 2.4, .5, "#d9a066");
    // a window and a clock on the left
    wallWindow(g, 96, 46, 28, 26, "#c9a36a");
    oval(g, 28, 52, 9, 9, "#3a3450"); oval(g, 28, 52, 7.4, 7.4, "#fffdf6"); line(g, [[28, 52], [28, 47]], "#3a3450", .9); line(g, [[28, 52], [32, 54]], "#e8294f", .9);
    // 🔔 the school bell, on the right
    box(g, SCHOOL_BELL - 9, 40, 18, 4, 1.5, "#6b4426"); line(g, [[SCHOOL_BELL, 44], [SCHOOL_BELL, 48]], "#6b4426", 1.4);
    box(g, SCHOOL_BELL - 8, 48, 16, 13, [8, 8, 1, 1], "#f2c14e"); box(g, SCHOOL_BELL - 10, 60, 20, 3, 1.2, "#c9962c"); oval(g, SCHOOL_BELL, 65, 2, 2, "#8a5a00");
    oval(g, SCHOOL_BELL - 3, 52, 1.6, 3, "#fff0a0");
    // coat pegs with bags under the bell, and a bookshelf by the door
    box(g, 228, 48, 34, 28, 1, "#8a5a33");
    [52, 61, 70].forEach((y, r) => { box(g, 230, y, 30, 1.4, 0, "#6b4426"); for (let i = 0; i < 9; i++) box(g, 231 + i * 3.2, y - 6 + (i * 7 + r) % 3, 2.6, 6 - (i * 7 + r) % 3, .3, ["#e8556e", "#2a4a94", "#ffd27a", "#2fa84f", "#b9a4e8"][(i + r * 2) % 5]); });
  }
  function schoolDesk(g, x, y, top = "#d9a066") {
    ink(g, g => {
      oval(g, x, y + 1, 15, 2, "#3b221233");
      [-11, 11].forEach(dx => box(g, x + dx - 1, y - 10, 2, 10, .4, "#55506e"));
      box(g, x - 14, y - 14, 28, 5, 1.2, top); box(g, x - 13, y - 9.4, 26, 3, .6, "#b97a45");
      box(g, x - 9, y - 16, 8, 2, .4, "#fffdf6"); line(g, [[x + 3, y - 15], [x + 9, y - 16.4]], "#ffd93b", 1.1);
    });
  }
  function teacherDesk(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 26, 2.6, "#3b221233");
      box(g, x - 23, y - 15, 46, 15, 1, "#8a5a33"); box(g, x - 20, y - 12, 40, 9, 1, "#7a4e2b");
      box(g, x - 26, y - 19, 52, 5, 1.2, "#b97a45");
      oval(g, x - 14, y - 22, 3.4, 3.2, "#e8294f"); line(g, [[x - 14, y - 25], [x - 13, y - 27]], "#2fa84f", 1);      // an apple for the teacher
      [["#2a4a94", 0], ["#ffd27a", 2.4]].forEach(([c, dy]) => box(g, x + 4, y - 21.6 - dy, 13, 2.6, .5, c));
    });
  }

  // 🩺 The Pal doctor
  const DOC_CHART = 62, DOC_BOX = 288, DOC_DESK = 232, DOC_BED = 138;
  const DOC_DEEP = {doctor: .08, desk: .22, bed: .3, bedFront: .4, nurse: .5, waitChairs: .64, wait: .68};
  function redCross(g, x, y, s, colour = "#e8294f") { box(g, x - s, y - s * 3, s * 2, s * 6, .5, colour); box(g, x - s * 3, y - s, s * 6, s * 2, .5, colour); }
  function doctorHall(g) {
    playWall(g, {roof: "#4fb0a5", edge: "#2f8478", wall: "#f4fbfb", shade: "#d3e8ea", low: "#bfe3e6", trim: "#8fd0c8"});
    for (let x = 6; x < 312; x += 13) for (let y = 80; y < 100; y += 11) box(g, x, y, 11.6, 9.6, .8, (x + y) % 2 ? "#cdeaec" : "#d9f1f2");     // tiles
    box(g, 138, 20, 44, 11, 2, "#fffdf6"); redCross(g, 160, 25.5, 1.4);
    // 🩺 the check-up chart: a big clipboard
    wallBoard(g, DOC_CHART, 38, 40, 36, "#b97a45", "#fffdf6");
    box(g, DOC_CHART - 7, 36, 14, 5, 1.5, "#9a94b0");
    line(g, [[DOC_CHART - 14, 56], [DOC_CHART - 8, 56], [DOC_CHART - 5, 48], [DOC_CHART - 1, 62], [DOC_CHART + 3, 52], [DOC_CHART + 6, 56], [DOC_CHART + 14, 56]], "#e8294f", 1);
    [[64, 20], [68, 14]].forEach(([y, w]) => line(g, [[DOC_CHART - 14, y], [DOC_CHART - 14 + w, y]], "#9a94b0", .7));
    // an eye chart, a height chart with a giraffe's neck, and a window
    box(g, 104, 40, 20, 30, 1, "#fffdf6"); [[44, 5, 3], [50, 4, 2.2], [56, 3, 1.6], [62, 2.4, 1.2]].forEach(([y, n, s]) => { for (let i = 0; i < n; i++) box(g, 114 - n * s + i * s * 2 + s * .3, y, s * 1.3, s * 1.3, .2, "#3a3450"); });
    wallWindow(g, 180, 44, 30, 26, "#8fd0c8");
    box(g, 206, 36, 7, 66, 1, "#ffd27a"); for (let y = 40; y < 100; y += 6) line(g, [[206, y], [y % 12 ? 209 : 211, y]], "#a8723f", .7);
    [[44, 1.6], [58, 2], [72, 1.6], [88, 2]].forEach(([y, r]) => oval(g, 210.4, y, r, r, "#d98a3a"));
    // 🩹 the first aid box
    box(g, DOC_BOX - 15, 42, 30, 26, 2, "#fffdf6"); box(g, DOC_BOX - 15, 42, 30, 4, [2, 2, 0, 0], "#e8294f"); redCross(g, DOC_BOX, 57, 2);
    box(g, DOC_BOX - 17, 68, 34, 3, 1, "#9a94b0");
  }
  function examBed(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 34, 2.6, "#3b221233");
      [-26, 26].forEach(dx => box(g, x + dx - 1.2, y - 10, 2.4, 10, .4, "#9a94b0"));
      box(g, x - 31, y - 15, 62, 6, 2, "#7fc4d8"); box(g, x - 31, y - 10.4, 62, 2, 0, "#5aa4bc");
      box(g, x - 31, y - 22, 16, 8, 3, "#fffdf6");       // the pillow
      box(g, x + 4, y - 16.4, 27, 3, 1, "#fffdf6");      // a folded blanket at the foot
    });
  }
  function doctorDesk(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 26, 2.6, "#3b221233");
      box(g, x - 23, y - 15, 46, 15, 1, "#f4fbfb"); box(g, x - 20, y - 12, 18, 9, 1, "#d3e8ea"); box(g, x + 2, y - 12, 18, 9, 1, "#d3e8ea");
      box(g, x - 26, y - 19, 52, 5, 1.2, "#8fd0c8");
      box(g, x - 18, y - 30, 16, 10, 1.5, "#3a3450"); box(g, x - 16.4, y - 28.6, 12.8, 7, .6, "#9fe3c0"); box(g, x - 12, y - 20.4, 4, 1.6, 0, "#55506e");     // the computer
      box(g, x + 6, y - 25, 9, 6, 1.5, "#fffdf6"); redCross(g, x + 10.5, y - 22, .7);        // a jar of plasters
      line(g, [[x + 17, y - 20], [x + 21, y - 26]], "#ff8fa8", 1.6); oval(g, x + 21.4, y - 27, 2.4, 2.4, "#ff5fa2");     // a lollipop for after
    });
  }

  // 🎅 Santa's workshop (only while the Snow Village is open)
  const SANTA_X = 160, WISH_BOARD = 262, FIRE_X = 56, ELF_SEATS = [70, 110], SLEIGH_X = 236, SLEIGH_BELLS = 292;
  const SANTA_DEEP = {chair: .03, santa: .07, tree: .16, stools: .44, elf: .48, bench: .58, sleighSeat: .62, sleigh: .72};
  function workshopHall(g) {
    playWall(g, {roof: "#f7f9ff", edge: "#c9d3ee", wall: "#b0794a", shade: "#8f5d36", low: "#9a6539", trim: "#c48a55"});
    for (let x = 6; x < W; x += 22) oval(g, x, 30, 12, 4, "#f7f9ff");      // snow on the roof
    for (let y = 40; y < 102; y += 9) box(g, 4, y, 312, 1.4, 0, "#8f5d36");      // logs
    // a garland with lights all the way along
    for (let x = 4; x < 316; x += 4) oval(g, x, 37 + Math.sin(x / 13) * 2.4, 3, 2.4, x % 8 ? "#2f7a52" : "#3c8f62");
    for (let x = 10, i = 0; x < 316; x += 13, i++) { const c = ["#ff5f7a", "#ffd93b", "#7ab8ff", "#ffffff"][i % 4], y = 39.6 + Math.sin(x / 13) * 2.4; glow(g, x, y, 4, c + "88"); oval(g, x, y, 1.2, 1.2, c); }
    // the fireplace, with stockings
    glow(g, FIRE_X, 90, 44, "#ffb05c66");
    box(g, FIRE_X - 26, 58, 52, 46, 2, "#b9b2c6"); box(g, FIRE_X - 30, 54, 60, 6, 1.5, "#8a5a33");
    for (let y = 62; y < 100; y += 7) for (let x = FIRE_X - 24 + (y % 14 ? 0 : 5); x < FIRE_X + 20; x += 11) box(g, x, y, 9.6, 5.4, .8, "#cfc8da");
    box(g, FIRE_X - 15, 72, 30, 30, [12, 12, 0, 0], "#2a1c22");
    shape(g, [[FIRE_X - 10, 101], [FIRE_X - 7, 90], [FIRE_X - 3, 95], [FIRE_X, 84], [FIRE_X + 4, 94], [FIRE_X + 8, 89], [FIRE_X + 10, 101]], "#ff8a2a");
    shape(g, [[FIRE_X - 5, 101], [FIRE_X - 2, 93], [FIRE_X, 90], [FIRE_X + 3, 94], [FIRE_X + 5, 101]], "#ffd93b");
    [[-20, "#e8294f"], [-7, "#2fa84f"], [7, "#e8294f"], [20, "#2fa84f"]].forEach(([dx, c]) => { box(g, FIRE_X + dx - 2.4, 60, 5, 8, 1, c); box(g, FIRE_X + dx - 2.4, 66, 8, 4, 1.5, c); box(g, FIRE_X + dx - 3, 59, 6, 2.4, .8, "#fffdf6"); });
    // a window with snow falling outside, and a wreath
    wallWindow(g, 112, 48, 26, 24, "#6b4426", "#39457e");
    [[105, 54], [116, 58], [110, 66], [120, 50]].forEach(([x, y]) => oval(g, x, y, .9, .9, "#ffffff"));
    oval(g, 208, 58, 9, 9, "#2f7a52"); oval(g, 208, 58, 4.6, 4.6, "#b0794a"); [[202, 53], [214, 55], [205, 64], [212, 63]].forEach(([x, y]) => oval(g, x, y, 1.2, 1.2, "#e8294f")); box(g, 205, 65, 6, 3, 1, "#e8294f");
    // 🎁 the wish list: a long scroll of names
    box(g, WISH_BOARD - 14, 42, 28, 44, 1, "#fff3d0"); box(g, WISH_BOARD - 17, 40, 34, 4, 2, "#e0c88e"); box(g, WISH_BOARD - 17, 84, 34, 4, 2, "#e0c88e");
    for (let y = 49; y < 82; y += 5) { oval(g, WISH_BOARD - 10, y, 1.1, 1.1, y % 10 ? "#2fa84f" : "#e8294f"); line(g, [[WISH_BOARD - 7, y], [WISH_BOARD + 4 + (y * 7) % 7, y]], "#a8875a", .7); }
  }
  function santaChair(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 18, 2.6, "#3b221233");
      box(g, x - 14, y - 44, 28, 40, [12, 12, 2, 2], "#b01e33"); box(g, x - 11, y - 41, 22, 30, [10, 10, 2, 2], "#d0334f");
      oval(g, x, y - 44, 4, 4, "#f2c14e"); [-14, 14].forEach(dx => oval(g, x + dx, y - 30, 2.6, 2.6, "#f2c14e"));
      box(g, x - 17, y - 14, 6, 12, 2, "#b01e33"); box(g, x + 11, y - 14, 6, 12, 2, "#b01e33");
      box(g, x - 14, y - 8, 28, 5, 1.5, "#b01e33"); box(g, x - 14, y - 8, 28, 1.6, 0, "#fffdf6");
      [-11, 11].forEach(dx => box(g, x + dx - 1.5, y - 3, 3, 3, .4, "#3b2212"));
    });
  }
  function xmasTree(g, x, y) {
    ink(g, g => {
      pine(g, x, y, 1.5, "#2f7a52", null, "#25604f");
      [[-8, -14, "#ff5f7a"], [7, -20, "#ffd93b"], [-3, -28, "#7ab8ff"], [4, -36, "#ff5f7a"], [-12, -8, "#ffd93b"], [12, -10, "#7ab8ff"], [0, -46, "#ffffff"]].forEach(([dx, dy, c]) => oval(g, x + dx, y + dy, 1.5, 1.5, c));
      shape(g, [[x, y - 62], [x + 2, y - 57], [x + 6, y - 57], [x + 3, y - 54], [x + 4, y - 50], [x, y - 52.6], [x - 4, y - 50], [x - 3, y - 54], [x - 6, y - 57], [x - 2, y - 57]], "#ffd93b");
    });
    ink(g, g => { present(g, x - 15, y + 3, 0); present(g, x + 14, y + 4, 1); present(g, x + 2, y + 6, 2); });
  }
  function elfBench(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 40, 2.6, "#3b221233");
      [-32, 32].forEach(dx => box(g, x + dx - 2, y - 12, 4, 12, .5, "#6b4426"));
      box(g, x - 38, y - 16, 76, 5, 1.2, "#c48a55"); box(g, x - 36, y - 11.4, 72, 2, 0, "#9a6539");
      // toys being made: a teddy, a train, a ball and a hammer
      oval(g, x - 26, y - 21, 4, 4.4, "#b9824e"); oval(g, x - 26, y - 26.4, 3, 3, "#b9824e"); [-2.6, 2.6].forEach(dx => oval(g, x - 26 + dx, y - 29, 1.2, 1.2, "#b9824e"));
      box(g, x - 12, y - 22, 9, 6, 1, "#e8294f"); box(g, x - 3, y - 20, 7, 4, 1, "#2a4a94"); [-9, -5, 0].forEach(dx => oval(g, x + dx, y - 16.4, 1.4, 1.4, "#3a3450")); box(g, x - 11, y - 25, 2.4, 3, .4, "#3a3450");
      oval(g, x + 14, y - 20, 4, 4, "#ffd93b"); line(g, [[x + 10, y - 20], [x + 18, y - 20]], "#e8294f", 1);
      line(g, [[x + 24, y - 17], [x + 32, y - 24]], "#a8723f", 1.4); box(g, x + 29, y - 28, 7, 4, 1, "#9a94b0");
    });
  }
  function sleigh(g, x, y) {
    ink(g, g => {
      oval(g, x, y + 1, 34, 3, "#3b221233");
      line(g, [[x - 30, y - 1], [x + 30, y - 1], [x + 36, y - 6], [x + 34, y - 12]], "#f2c14e", 1.8);        // the runner
      [-18, 16].forEach(dx => line(g, [[x + dx, y - 1], [x + dx, y - 8]], "#f2c14e", 1.6));
      shape(g, [[x - 30, y - 8], [x + 26, y - 8], [x + 32, y - 22], [x + 22, y - 20], [x + 12, y - 14], [x - 18, y - 14], [x - 26, y - 30], [x - 34, y - 28]], "#c41f3a");
      line(g, [[x - 28, y - 9], [x + 25, y - 9]], "#f2c14e", 1.2); line(g, [[x - 33, y - 28], [x - 26, y - 30]], "#f2c14e", 1.4);
      box(g, x - 30, y - 38, 13, 12, 5, "#b9824e"); line(g, [[x - 27, y - 37], [x - 20, y - 37]], "#e8294f", 1.2);       // the sack of toys
      present(g, x - 20, y - 22, 3);
      // 🔔 a string of bells at the front
      [[x + 44, y - 18], [x + 50, y - 13], [x + 56, y - 9], [x + 62, y - 13]].forEach(([bx, by]) => { oval(g, bx, by, 2.6, 2.6, "#ffd93b"); oval(g, bx - .8, by - .8, .8, .8, "#fff6c8"); });
      line(g, [[x + 34, y - 20], [x + 44, y - 20], [x + 56, y - 11], [x + 64, y - 15]], "#a8723f", .8);
    });
  }

  // ---- The places ---------------------------------------------------------------------
  // Each place is a little stage set, in layers:
  //   back:  the sky and everything far away. It is painted wider than the screen and slides
  //          past slower than the ground, so walking feels like moving through a real place.
  //   floor: the ground pals walk on, and the flat things lying on it.
  //   props: things that stand on the ground: [where their feet are, how to draw them]. A
  //          pal behind one is hidden by it and a pal in front of it is not.
  //   front: a strip along the very bottom that slides past a little faster than the ground.
  const prop = (feet, draw) => ({feet, draw});
  // 🪨 The cave door at Night (pixel_bolt.py CAVE_X), and the crystals in the cave, left to right, as CAVE_NOTES.
  const CAVE_DOOR = 240, CAVE_BIG = 160;
  const CAVE_CRYSTALS = [[34, "#ff5f7a", "#ffc3d0"], [64, "#ff9a3c", "#ffd9b0"], [92, "#e8c02e", "#fff6c2"], [118, "#3ddc84", "#c9f8da"],
                         [202, "#35c8e8", "#d0f4fb"], [228, "#5a8ff0", "#d3e0ff"], [256, "#9a6ff0", "#e6dcff"], [286, "#ff6fd0", "#ffd6f2"]];
  const CAVE_WEEKS = [["#e8294f", "#ff9fb0"], ["#ff9a3c", "#ffe0b0"], ["#2fa84f", "#a9f0bd"], ["#2f6fe4", "#a9ccff"], ["#8a4fe0", "#d9c0ff"], ["#8fdcf0", "#ffffff"]];     // pixel_bolt.py CRYSTALS
  const PLACES = {
    park: {
      back(g) {
        sky(g, "#9fd8ee", "#e6f6ee");
        sun(g, 262, 26, 13);
        mountain(g, 118, 100, 62, 46, "#c2e2d8", "#f0f9f4");
        mountain(g, 196, 100, 50, 34, "#cbe7dc", "#f3faf6");
        mountain(g, -40, 100, 54, 38, "#c8e5da", "#f3faf6");
        mountain(g, 360, 100, 58, 42, "#c2e2d8", "#f0f9f4");
        hills(g, 100, "#b5dcb0", [[45, 66, 110], [165, 72, 215], [275, 60, 320]]);
        soft(() => [[150, 88, .3], [176, 90, .36], [226, 87, .3], [-30, 90, .32], [350, 89, .3]].forEach(([x, y, s]) => tree(g, x, y, s, ["#7fbf8c", "#8fca98", "#a4d6a8"], null, "#6fb080")));
        hills(g, 106, "#9fd09a", [[70, 84, 150], [235, 80, 320]]);
        cottage(g, 70, 98, "#fff3dc", "#e8728a");
      },
      floor(g) {
        ground(g, 104, "#a4d48d", "#86c279");
        patches(g, "#b6df9f", 108);
        tufts(g, 108, "#6fb06a", 20);
        // a soft path that sweeps through the middle, with a darker edge and pebbles
        const path = (dy, colour) => {
          g.fillStyle = colour;
          g.beginPath();
          g.moveTo(0, 150 + dy); g.bezierCurveTo(90, 128 + dy, 210, 168 + dy, 320, 136 + dy);
          g.lineTo(320, 158 + dy); g.bezierCurveTo(210, 188 + dy, 90, 150 + dy, 0, 174 + dy);
          g.closePath(); g.fill();
        };
        path(2, "#d9c594"); path(0, "#f4e4c1");
        for (let i = 0; i < 14; i++) {
          const t = (i + .5) / 14, u = 1 - t;
          const x = 3 * u * u * t * 90 + 3 * u * t * t * 210 + t * t * t * 320;
          const y = u * u * u * 150 + 3 * u * u * t * 128 + 3 * u * t * t * 168 + t * t * t * 136 + 5 + (i * 7) % 13;
          oval(g, x, y, 2.2 - (i % 2) * .8, 1, i % 3 ? "#e3cfa0" : "#fff6dc");
        }
        mushroom(g, 26, 124); mushroom(g, 32, 126);
        rock(g, 236, 124, .8); rock(g, 88, 136, .6);
        flowers(g, 112, ["#ff9fb5", "#fff0a8", "#c7b4f0", "#fff"], 26);
      },
      props: [
        prop(101, g => tree(g, 246, 101, .72)),
        prop(106, g => tree(g, 34, 106, .9)),
        prop(107, g => tree(g, 286, 107, 1)),
        prop(113, g => {
          lamp(g, 128, 113);
          lamp(g, 193, 113);
          bunting(g, 128, 83, 193, 83, 7);
        }),
        prop(116, g => shrub(g, 66, 116, .9)),
        prop(118, g => tree(g, 14, 118, 1.15)),
        prop(118, g => fountain(g, 160, 118)),
        prop(118, g => bench(g, 104, 118)),
        prop(118, g => {
          bench(g, 218, 118);
          // a kite, tied to the bench
          line(g, [[212, 48], [216, 70], [222, 104]], "#ffffffcc", .6);
          ink(g, g => {
            shape(g, [[212, 28], [219, 38], [212, 50], [205, 38]], "#ff8fa8");
            shape(g, [[212, 28], [219, 38], [212, 38]], "#ffd27a");
            shape(g, [[212, 38], [212, 50], [205, 38]], "#8fd0c8");
            [[214, 55, "#b9a4e8"], [215, 61, "#ffd27a"]].forEach(([x, y, c]) => shape(g, [[x - 2.5, y - 1.5], [x + 2.5, y + 1.5], [x + 2.5, y - 1.5], [x - 2.5, y + 1.5]], c));
          });
        }),
        prop(124, g => tree(g, 310, 124, 1.2)),
        prop(132, g => shrub(g, 296, 132, .8, undefined, "#fff0a8")),
        prop(136, g => trampoline(g, 262, 136)),
      ],
      front: {grass: ["#5fa25a", "#79b86e"], bloom: ["#ff9fb5", "#fff0a8", "#c7b4f0"]},
    },
    wedding: {
      back(g) {
        sky(g, "#f9d5e5", "#fdf3e2");
        sun(g, 58, 30, 12, "#fff6cf", "#fff3d0");
        mountain(g, 100, 102, 60, 42, "#ecd0e4", "#fff6fa");
        mountain(g, 226, 102, 66, 50, "#e6cbe4", "#fff6fa");
        mountain(g, -36, 102, 50, 36, "#ecd0e4", "#fff6fa");
        mountain(g, 360, 102, 54, 40, "#e6cbe4", "#fff6fa");
        hills(g, 102, "#cfe4b8", [[70, 74, 170], [250, 70, 320]]);
        // a little chapel up the hill
        box(g, 236.5, 70, 7, 12, 0, "#fffdf6");
        shape(g, [[234.5, 71], [240, 62], [245.5, 71]], "#f29bb5");
        oval(g, 240, 75.5, 1.4, 1.7, "#ffd27a");
        box(g, 229, 88, 22, 15, 1, "#fffdf6");
        box(g, 246, 88, 5, 15, 1, "#f1e6dc");
        shape(g, [[226, 90], [240, 78], [254, 90]], "#f29bb5");
        box(g, 237.5, 95, 5, 8, 2, "#c98aa6");
        oval(g, 233, 95, 1.6, 2.2, "#ffe39a"); oval(g, 247, 95, 1.6, 2.2, "#ffe39a");
      },
      floor(g) {
        ground(g, 104, "#b4dc9c", "#98cd87");
        patches(g, "#c6e6ae", 108);
        tufts(g, 108, "#7fbd78", 14);
        shape(g, [[143, 104], [177, 104], [204, 180], [116, 180]], "#fffdf6");
        shape(g, [[146, 104], [174, 104], [200, 180], [120, 180]], "#fbd3e0");
        shape(g, [[153, 104], [167, 104], [186, 180], [134, 180]], "#fde4ec");
        for (let i = 0; i < 14; i++) oval(g, 160 + ((i * 37) % 31 - 15) * (1 + i / 14), 112 + i * 4.8, 1.6, 1, ["#ff9fb5", "#fff", "#ffd27a"][i % 3]);
        flowers(g, 114, ["#ff9fb5", "#fff", "#ffd27a"], 20);
      },
      props: [
        ...[[52, 108, .85], [268, 108, .85], [18, 118, 1.1], [304, 118, 1.1]].map(([x, y, s]) =>
          prop(y, g => tree(g, x, y, s, ["#4f9a72", "#68ad82", "#83c096"], "#ffc3d6", "#3f8763"))),
        prop(112, g => shrub(g, 84, 112, .8, ["#4f9a72", "#68ad82", "#83c096"])),
        prop(132, g => shrub(g, 290, 132, .8, ["#4f9a72", "#68ad82", "#83c096"], "#fff")),
        // the guests' chairs, two rows each side of the aisle
        ...[-1, 1].flatMap(dx => [0, 1].flatMap(row => [0, 1].map(c => {
          const y = 119 + row * 11, cx = 160 + dx * (46 + row * 4) + dx * c * 16;
          return prop(y, g => ink(g, g => {
            oval(g, cx, y + 1, 7, 1.6, "#3f6a6833");
            box(g, cx - 5, y - 10, 10, 11, 2, "#fffdf6");
            box(g, cx + 2, y - 10, 3, 11, 1, "#efe6dc");
            box(g, cx - 5.5, y - 4, 11, 3, 1, "#f6d4e0");
            oval(g, cx, y - 8, 1.5, 1.5, "#ff9fb5");
          }));
        }))),
        // the arch, with balloons tied to it
        prop(110, g => {
          for (const d of [-1, 1]) {
            balloon(g, 160 + d * 46, 66, "#ff9fb5", 160 + d * 32, 86);
            balloon(g, 160 + d * 39, 58, "#ffd27a", 160 + d * 32, 86);
            balloon(g, 160 + d * 51, 55, "#c7b4f0", 160 + d * 32, 86);
          }
          ink(g, g => {
            line(g, [[128, 110], [128, 78], [133, 60], [147, 48], [160, 45], [173, 48], [187, 60], [192, 78], [192, 110]], "#e6dccb", 6);
            line(g, [[128, 110], [128, 78], [133, 60], [147, 48], [160, 45], [173, 48], [187, 60], [192, 78], [192, 110]], "#f7f0e2", 4);
            const blooms = ["#ff9fb5", "#ffd27a", "#fff", "#d6b8f0"];
            [[128, 108], [127, 98], [128, 88], [129, 78], [132, 68], [138, 58], [146, 51], [155, 47], [165, 47], [174, 51], [182, 58], [188, 68], [191, 78], [192, 88], [193, 98], [192, 108]]
              .forEach(([x, y], i) => { oval(g, x + 3, y + 2, 2.2, 2.2, "#7fbf8c"); oval(g, x, y, 4, 4, blooms[i % 4]); oval(g, x - 1, y - 1, 1.4, 1.4, "#ffffff99"); });
            heart(g, 160, 62, 2.2, "#ff6f95");
            oval(g, 157.6, 58.6, 1.4, 1.2, "#ffc3d4");
          });
        }),
        prop(130, g => cakeTable(g, 44, 130)),
      ],
      front: {grass: ["#74b56a", "#8fca82"], bloom: ["#ff9fb5", "#fffdf6", "#ffd27a"]},
    },
    beach: {
      back(g) {
        sky(g, "#86d2ec", "#e4f6f0", 92);
        sun(g, 256, 28, 14, "#fff0b0");
        // an island far out
        oval(g, 108, 85, 26, 5, "#7fbf9a"); oval(g, 102, 83, 12, 4, "#93cfa8");
        line(g, [[118, 83], [120, 73]], "#a9835a", 1);
        [[-5, 1], [5, 1], [-4, -3], [4, -3]].forEach(([dx, dy]) => line(g, [[120, 73], [120 + dx, 73 + dy]], "#4f9f74", 1));
        const sea = g.createLinearGradient(0, 84, 0, 112);
        sea.addColorStop(0, "#4fb3d0");
        sea.addColorStop(1, "#a7e3df");
        g.fillStyle = sea;
        g.fillRect(SPAN[0], 84, SPAN[1] - SPAN[0], H - 84);
        box(g, SPAN[0], 84, SPAN[1] - SPAN[0], 1, 0, "#9fdcea");
        for (let i = 0; i < 6; i++) oval(g, 256 + ((i * 7) % 9 - 4), 87 + i * 3, 10 - i, .7, "#fff6c8");
        for (let i = 0; i < 12; i++) oval(g, (i * 53 + 18) % (W + 120) - 60, 89 + (i * 11) % 18, 14, 1, "#d6f4f2");
        // a sailing boat
        shape(g, [[167, 93], [187, 93], [183, 97.5], [171, 97.5]], "#fffdf6");
        box(g, 169, 94.5, 16, 1.2, 0, "#ff8fa8");
        line(g, [[177, 93], [177, 77]], "#8a6a4a", 1);
        shape(g, [[178, 78], [178, 91], [188, 91]], "#fffdf6");
        shape(g, [[176, 81], [176, 91], [169, 91]], "#ffd27a");
        oval(g, 177, 98.5, 11, .8, "#d6f4f2");
      },
      floor(g) {
        // the sea comes right up to the sand, so the back of the beach is for paddling
        const shore = (dy, colour) => {
          g.fillStyle = colour;
          g.beginPath();
          g.moveTo(0, 110 + dy); g.bezierCurveTo(80, 102 + dy, 220, 116 + dy, 320, 106 + dy);
          g.lineTo(320, H); g.lineTo(0, H);
          g.closePath(); g.fill();
        };
        shore(-3, "#f4fdfc"); shore(0, "#e6d3a0"); shore(3, "#f8ecc9");
        ground(g, 130, "#f8ecc900", "#efdcaf");
        patches(g, "#fdf4da", 118);
        for (let i = 0; i < 30; i++) oval(g, (i * 71 + 9) % W, 118 + (i * 31) % 58, .8, .8, "#dcc48e");
        // a towel
        ink(g, g => {
          box(g, 104, 126, 30, 12, 2, "#8fd0c8"); box(g, 110, 126, 6, 12, 0, "#fffdf6"); box(g, 122, 126, 6, 12, 0, "#fffdf6");
        });
        [[160, 148, "#ffb37a"], [262, 160, "#ff9fb5"], [82, 164, "#c7b4f0"]].forEach(([x, y, c]) => {
          ink(g, g => {
            for (let a = 0; a < 5; a++) oval(g, x + Math.cos(a * 1.26 - 1.57) * 3, y + Math.sin(a * 1.26 - 1.57) * 3, 1.6, 1.6, c);
            oval(g, x, y, 2, 2, c);
            oval(g, x, y, .8, .8, "#ffffffaa");
          });
        });
        // shells and a little crab
        ink(g, g => {
          [[40, 148], [250, 146], [140, 171], [302, 168]].forEach(([x, y], i) => { oval(g, x, y, 2.6, 2, i % 2 ? "#ffd6e3" : "#fffdf6"); line(g, [[x - 1.5, y + 1], [x, y - 1.4], [x + 1.5, y + 1]], "#e2b8a8", .6); });
        });
      },
      props: [
        // a little pier to fish from, out over the water
        prop(104, g => {
          [133, 147].forEach(x => line(g, [[x, 92], [x, 121]], "#7d573f", 2.4));
          box(g, 131, 94, 18, 25, 1, "#c79a66");
          for (let y = 99; y < 118; y += 5) line(g, [[132, y], [148, y]], "#a87c4e", .8);
        }),
        prop(114, g => palm(g, 64, 114, .75, 1)),
        prop(124, g => palm(g, 30, 124, 1.15, 1)),
        prop(126, g => palm(g, 292, 126, 1.2, -1)),
        // a surfboard stuck in the sand
        prop(125, g => ink(g, g => {
          oval(g, 148, 125, 7, 1.6, "#a98a5a33");
          oval(g, 148, 110, 4.6, 15, "#8fd0c8");
          box(g, 147, 96, 2, 28, 1, "#fffdf6");
          oval(g, 148, 104, 2.4, 2.4, "#ff8fa8");
        })),
        // an umbrella
        prop(126, g => ink(g, g => {
          oval(g, 232, 126, 18, 3, "#a98a5a2e");
          line(g, [[232, 126], [232, 92]], "#fffdf6", 1.6);
          g.fillStyle = "#ff8fa8"; g.beginPath(); g.moveTo(208, 100); g.quadraticCurveTo(232, 72, 256, 100); g.closePath(); g.fill();
          g.fillStyle = "#fff2c0"; g.beginPath(); g.moveTo(224, 100); g.quadraticCurveTo(232, 76, 240, 100); g.closePath(); g.fill();
          for (let i = 0; i < 6; i++) oval(g, 212 + i * 8, 100, 4, 1.8, i % 2 ? "#fff2c0" : "#ff8fa8");
          oval(g, 232, 85.5, 1.4, 1.4, "#fffdf6");
        })),
        prop(137, g => sandcastle(g, 176, 137)),
        // a bucket and spade
        prop(139, g => ink(g, g => {
          shape(g, [[197, 130], [207, 130], [205.5, 139], [198.5, 139]], "#7ab8ff");
          box(g, 196.5, 129, 11, 2, 1, "#a9d2ff");
          line(g, [[211, 139], [215, 128]], "#ff8fa8", 1.2); oval(g, 211, 139, 2, 1.4, "#ff8fa8");
        })),
        prop(153, g => beachball(g, 72, 153)),
      ],
      front: {sand: ["#f3e2b6", "#e9d29a"], shells: ["#fffdf6", "#ffd6e3"]},
    },
    night: {
      back(g) {
        sky(g, "#18214f", "#5b5a92");
        glow(g, 210, 34, 80, "#8f8ad855");
        for (let i = 0; i < 64; i++) oval(g, starX(i), starY(i, 84), .4 + (i % 3) * .28, .4 + (i % 3) * .28, "#f4f0ff");
        [[120, 18], [176, 44], [250, 22], [296, 52], [22, 60], [-40, 30], [360, 26]].forEach(([x, y]) => twinkle(g, x, y, 2, "#fff8d8"));
        glow(g, 62, 34, 44, "#fff3c866");
        g.save();     // a crescent: the moon with a bite out of it
        g.beginPath(); g.rect(SPAN[0], 0, SPAN[1] - SPAN[0], H); g.arc(72, 28, 14, 0, Math.PI * 2, true); g.clip();
        oval(g, 66, 32, 15, 15, "#fff4cf");
        oval(g, 61, 38, 3, 2.4, "#f3e4b4"); oval(g, 56, 29, 1.6, 1.6, "#f3e4b4");
        g.restore();
        mountain(g, 112, 100, 72, 48, "#2c3a6c", "#4d5c94");
        mountain(g, 228, 100, 80, 54, "#283565", "#4d5c94");
        mountain(g, -40, 100, 60, 40, "#2c3a6c", "#4d5c94");
        mountain(g, 370, 100, 64, 44, "#283565", "#4d5c94");
        hills(g, 100, "#3a4f7a", [[60, 66, 150], [235, 62, 320]]);
        hills(g, 106, "#2f5f6e", [[90, 84, 190], [270, 88, 320]]);
      },
      floor(g) {
        ground(g, 104, "#3f7a72", "#2e6060");
        patches(g, "#4a8a7e", 108);
        tufts(g, 108, "#57988a", 18);
        glow(g, 62, 110, 26, "#ffcf7a55");
        glow(g, 160, 118, 54, "#ffb26a88");
        rock(g, 232, 150, .8, "#5d7f88", "#7b9da2"); rock(g, 96, 160, .7, "#5d7f88", "#7b9da2");
        [[26, 132], [300, 140], [120, 168]].forEach(([x, y]) => { mushroom(g, x, y); glow(g, x, y - 3, 7, "#ff9fb555"); });
      },
      props: [
        ...[[70, 102, .75], [252, 102, .72], [30, 106, 1], [10, 120, 1.15], [314, 120, 1.15]].map(([x, y, s]) =>
          prop(y, g => tree(g, x, y, s, ["#2a5f5c", "#35716a", "#44847a"], null, "#1f4b4c"))),
        prop(106, g => {
          tree(g, 292, 106, 1, ["#2a5f5c", "#35716a", "#44847a"], null, "#1f4b4c");
          ink(g, g => {     // an owl up in the tree
            oval(g, 292, 84, 3.2, 3.8, "#7d6a58");
            oval(g, 290.8, 83, 1.1, 1.1, "#ffe39a"); oval(g, 293.4, 83, 1.1, 1.1, "#ffe39a");
          });
        }),
        // a tent with a light on inside
        prop(117, g => ink(g, g => {
          oval(g, 62, 117, 19, 2.6, "#1d3f4466");
          shape(g, [[45, 116], [62, 95], [79, 116]], "#d85f7c");
          shape(g, [[45, 116], [62, 95], [57, 116]], "#f08aa2");
          shape(g, [[56, 116], [62, 103], [68, 116]], "#ffd98a");
          line(g, [[62, 95], [62, 90]], "#c7b4f0", 1); shape(g, [[62, 90], [67, 92], [62, 94]], "#ffd27a");
        })),
        // fairy lights from lamp to lamp
        prop(113, g => {
          const hang = t => [104 + 112 * t, 83 + Math.sin(t * Math.PI) * 6];
          line(g, Array.from({length: 21}, (_, i) => hang(i / 20)), "#141a40", .6);
          for (let i = 1; i < 12; i++) {
            const [x, y] = hang(i / 12), colour = ["#ffe39a", "#ff9fb5", "#8fd0c8"][i % 3];
            glow(g, x, y + 1.4, 5, colour + "77");
            oval(g, x, y + 1.4, 1.2, 1.2, colour);
          }
          lamp(g, 104, 113, true); lamp(g, 216, 113, true);
        }),
        // a campfire in a ring of stones
        prop(121, g => ink(g, g => {
          oval(g, 160, 120, 16, 4, "#23474a");
          for (let a = 0; a < 9; a++) oval(g, 160 + Math.cos(a * .7) * 15, 121 + Math.sin(a * .7) * 3.6, 2.4, 1.6, a % 2 ? "#8f9bb0" : "#a9b4c6");
          shape(g, [[150, 119], [153, 104], [157, 110], [160, 98], [164, 110], [167, 104], [170, 119]], "#ffa95c");
          shape(g, [[155, 119], [158, 108], [160, 112], [163, 106], [165, 119]], "#ffe39a");
          line(g, [[148, 120], [172, 116]], "#6d4a35", 3); line(g, [[148, 116], [172, 120]], "#7d573f", 3);
        })),
        // the cave door: a big old rock. Its three stones are painted over it as they light up.
        prop(117, g => ink(g, g => {
          oval(g, CAVE_DOOR, 117, 25, 3, "#1d3f4466");
          shape(g, [[216, 117], [219, 98], [227, 84], [238, 78], [250, 82], [260, 95], [264, 117]], "#4b5570");
          shape(g, [[216, 117], [219, 98], [227, 84], [238, 78], [233, 92], [226, 117]], "#66718f");
          shape(g, [[240, 80], [250, 82], [258, 95], [250, 92]], "#59647f");
          shape(g, [[228, 117], [229, 103], [235, 95], [245, 95], [251, 103], [252, 117]], "#39415a");
        })),
        prop(130, g => bench(g, 128, 130)),
        prop(130, g => bench(g, 194, 130)),
        prop(134, g => telescope(g, 262, 134)),
      ],
      front: {grass: ["#2c5a58", "#3a6d68"], bloom: ["#8fd0c8", "#c7b4f0"]},
    },
    snowy: {
      back(g) {
        sky(g, "#b0d2ee", "#eaf4fa");
        sun(g, 60, 30, 10, "#fffbe8", "#ffffff");
        mountain(g, 96, 100, 72, 58, "#c3d8ea", "#ffffff");
        mountain(g, 204, 100, 60, 44, "#cfe1ef", "#ffffff");
        mountain(g, 292, 100, 58, 52, "#c0d6e9", "#ffffff");
        mountain(g, -30, 100, 50, 40, "#cfe1ef", "#ffffff");
        mountain(g, 380, 100, 56, 48, "#c3d8ea", "#ffffff");
        hills(g, 98, "#e5f0f8", [[60, 62, 160], [245, 56, 320]]);
        hills(g, 104, "#f3f8fc", [[85, 84, 180], [260, 82, 320]]);
        // a log cabin with the lights on
        ink(g, g => {
          box(g, 269, 77, 5, 12, 0, "#8f6b5a"); box(g, 268, 76, 7, 2, 1, "#fffefb");
          box(g, 247, 93, 30, 14, 1, "#a9744f");
          for (let i = 1; i < 4; i++) line(g, [[248, 93 + i * 3.5], [276, 93 + i * 3.5]], "#8f5f40", .7);
          shape(g, [[243, 94], [262, 79], [281, 94]], "#8a5a44");
          line(g, [[244, 93], [262, 79], [280, 93]], "#fffefb", 3.4);
          box(g, 259, 98, 6, 9, 1, "#6d4a35");
          glow(g, 253, 100, 8, "#ffe39a88"); glow(g, 271, 100, 8, "#ffe39a88");
          box(g, 250, 97, 6, 5, .5, "#ffe39a"); box(g, 268, 97, 6, 5, .5, "#ffe39a");
        });
      },
      floor(g) {
        ground(g, 104, "#f8fbfe", "#dbe8f4");
        patches(g, "#e3edf7", 108);
        // a frozen pond
        oval(g, 70, 152.6, 37, 8.6, "#b9d4e8");
        oval(g, 70, 152, 36, 8, "#cfe6f4");
        oval(g, 70, 151.4, 32, 6.2, "#dff1fa");
        line(g, [[50, 150], [64, 148]], "#ffffff", 1); line(g, [[72, 155], [90, 152]], "#ffffff", 1);
        for (let i = 0; i < 12; i++) twinkle(g, (i * 89 + 40) % W, 112 + (i * 37) % 64, 1.5, "#ffffff");
      },
      props: [
        ...[[78, 104, .72], [240, 104, .72], [28, 110, 1], [290, 110, 1.05], [8, 126, 1.2], [314, 128, 1.2]].map(([x, y, s]) => prop(y, g => pine(g, x, y, s))),
        // a snowman
        prop(122, g => ink(g, g => {
          oval(g, 160, 122, 16, 3.4, "#9ab4c84a");
          oval(g, 160, 113, 13, 12, "#d3e2ef");
          oval(g, 159, 112, 12, 11, "#fffefb");
          oval(g, 160, 96, 9.5, 9, "#d3e2ef");
          oval(g, 159.4, 95.4, 8.6, 8.2, "#fffefb");
          box(g, 151, 84, 18, 2.4, 1, "#3e4a6a"); box(g, 154, 74, 12, 11, 1, "#3e4a6a"); box(g, 154, 81, 12, 2.2, 0, "#e8728a");
          oval(g, 156.5, 94, 1, 1, "#27324f"); oval(g, 163.5, 94, 1, 1, "#27324f");
          shape(g, [[160, 96], [171, 98], [160, 99]], "#f2a15c");
          [[156, 100], [158.5, 101.2], [161.5, 101.2], [164, 100]].forEach(([x, y]) => oval(g, x, y, .6, .6, "#27324f"));
          box(g, 151, 103, 18, 3, 1, "#e8728a"); box(g, 164, 103, 4, 9, 1, "#e8728a");
          [108, 114].forEach(y => oval(g, 160, y, 1.2, 1.2, "#3e4a6a"));
          line(g, [[150, 108], [138, 100]], "#7d6250", 1.2); line(g, [[170, 108], [182, 100]], "#7d6250", 1.2);
          oval(g, 137, 99, 2.4, 2.4, "#e8728a"); oval(g, 183, 99, 2.4, 2.4, "#e8728a");
        })),
        ...[104, 220].map(x => prop(122, g => { bench(g, x, 122); box(g, x - 15, 107.4, 30, 1.6, .8, "#fffefb"); })),
        // a sledge
        prop(137, g => ink(g, g => {
          oval(g, 192, 137, 11, 1.8, "#9ab4c84a");
          line(g, [[183, 136], [201, 136], [203, 133]], "#7d6250", 1.2);
          box(g, 184, 130, 16, 3, 1, "#e8728a");
          [187, 197].forEach(x => line(g, [[x, 133], [x, 136]], "#7d6250", 1));
        })),
        prop(140, g => snowballs(g, 268, 140)),
      ],
      front: {snow: ["#ffffff", "#e3eef8"]},
    },
    // ❄️ The Snow Village, open in winter: a starry evening, cottages with their lights on, and the class
    // tree. The ornaments, the snowman and the presents change, so they're painted on top as they happen.
    village: {
      back(g) {
        sky(g, "#545aa8", "#f7cbdc");
        for (let i = 0; i < 22; i++) twinkle(g, (i * 71 + 23) % (W + 160) - 80, 6 + (i * 37) % 52, i % 3 ? .8 : 1.3, "#fff6d8");
        glow(g, 262, 24, 16, "#fff6d855");
        oval(g, 262, 24, 8, 8, "#fff6d8"); oval(g, 259, 22, 2, 1.6, "#f3e6bf"); oval(g, 265, 27, 1.4, 1.2, "#f3e6bf");
        mountain(g, 60, 100, 70, 46, "#8d8fd0", "#f2f0ff");
        mountain(g, 250, 100, 80, 52, "#9b9ad6", "#f2f0ff");
        mountain(g, 380, 100, 60, 40, "#8d8fd0", "#f2f0ff");
        hills(g, 98, "#d9def4", [[40, 60, 150], [230, 60, 320]]);
      },
      floor(g) {
        ground(g, 104, "#f8fbfe", "#dbe3f4");
        patches(g, "#e6ebf7", 108);
      },
      props: [
        prop(104, g => cottage(g, 214, 104, "#b9c7e8", "#f7f9ff")),
        prop(106, g => cottage(g, 172, 106, "#e8b5a0", "#f7f9ff")),
        prop(106, g => cottage(g, 300, 106, "#c9e3c2", "#f7f9ff")),
        prop(124, g => { lamp(g, 142, 124, true); }),
        prop(124, g => { lamp(g, 314, 124, true); }),
        // the class tree, with lights. The star on top lights up when it has lots of ornaments.
        prop(124, g => {
          pine(g, VILLAGE_TREE_X, 124, 2.1, "#2f7a62", "#f5fbff", "#25604f");
          [[-14, 70, "#ff5fa2"], [12, 82, "#ffd93b"], [-22, 96, "#7ab8ff"], [24, 104, "#ff5fa2"], [-4, 58, "#7ab8ff"], [6, 92, "#ff9a3c"], [-26, 116, "#ffd93b"], [30, 118, "#7ab8ff"]]
            .forEach(([dx, y, c]) => { glow(g, VILLAGE_TREE_X + dx, y, 3, c + "66"); oval(g, VILLAGE_TREE_X + dx, y, .9, .9, c); });
        }),
      ],
      front: {snow: ["#ffffff", "#e6e9f7"]},
    },
    // 🎡 The Fun Park the class builds (pixel_park.js paints its rides on top).
    funpark: {
      back(g) {
        sky(g, "#7a6fd0", "#ffd9c0");
        glow(g, 160, 96, 110, "#fff0c877");
        for (let i = 0; i < 16; i++) twinkle(g, (i * 71 + 23) % (W + 160) - 80, 6 + (i * 37) % 40, i % 3 ? .8 : 1.2, "#fff6d8");
        cloud(g, 40, 30, 1.1, "#ffeaf0", "#e0b8d8"); cloud(g, 220, 22, 1.2, "#ffeaf0", "#e0b8d8"); cloud(g, 330, 38, 1, "#ffeaf0", "#e0b8d8");
        // hot air balloons far off
        [[104, 40, "#ff8fa8", "#ffe08a"], [296, 30, "#8fd0c8", "#fff0b0"]].forEach(([x, y, a, b]) => {
          oval(g, x, y, 8, 9, a); oval(g, x, y, 4, 9, b); oval(g, x, y, 1.6, 9, a);
          line(g, [[x - 4, y + 7], [x - 2, y + 13]], "#8a5a3a", 1); line(g, [[x + 4, y + 7], [x + 2, y + 13]], "#8a5a3a", 1); box(g, x - 3, y + 13, 6, 4, 1, "#b47a48");
        });
        hills(g, 100, "#c9a4d8", [[50, 66, 140], [220, 60, 320]]);
        hills(g, 106, "#e0b4cc", [[90, 84, 170], [280, 82, 320]]);
        [[-20, 1], [30, .8], [370, 1]].forEach(([x, s]) => { shape(g, [[x - 22 * s, 106], [x, 80 - 4 * s], [x + 22 * s, 106]], "#f2d0e0"); shape(g, [[x - 8 * s, 106], [x, 80 - 4 * s], [x + 8 * s, 106]], "#d98ab0"); });
      },
      floor(g) {
        ground(g, 104, "#f3dfb6", "#e4c690");
        patches(g, "#ead2a0", 110);
        for (let r = 0; r < 4; r++) for (let i = 0; i < 12; i++) oval(g, (i * 29 + r * 13 + 8) % W, 118 + r * 16, 8, 2.2, "#dcbf8a");
        for (let i = 0; i < 40; i++) box(g, (i * 61 + 7) % W, 110 + (i * 23) % 66, 2.6, 1.2, .5, ["#ff8fa8", "#ffd27a", "#8fd0c8", "#b9a4e8"][i % 4]);
      },
      props: [
        ...[[18, "#ff8fa8"], [124, "#8fd0c8"], [228, "#ffd27a"]].map(([x]) => prop(120, g => lamp(g, x, 120, true))),
        // the popcorn cart
        prop(146, g => ink(g, g => {
          oval(g, 112, 146, 16, 3, "#8a5a3a3a");
          box(g, 100, 130, 24, 12, 1, "#e8294f"); for (let i = 0; i < 4; i++) box(g, 102 + i * 6, 130, 3, 12, 0, "#fff6fa");
          box(g, 101, 117, 22, 13, 1, "#dff1fa"); for (let i = 0; i < 9; i++) oval(g, 104 + i * 2.2, 127 - (i * 5) % 7, 2, 1.8, i % 2 ? "#fff6d8" : "#ffe39a");
          shape(g, [[97, 118], [112, 108], [127, 118]], "#ffd93b"); oval(g, 104, 144, 3, 3, "#27324f"); oval(g, 120, 144, 3, 3, "#27324f");
        })),
        // 🧱 the board that says how the building goes
        prop(150, g => ink(g, g => {
          oval(g, 40, 150, 18, 3, "#8a5a3a3a");
          box(g, 27, 126, 3, 24, 1, "#8a5a3a"); box(g, 50, 126, 3, 24, 1, "#8a5a3a");
          box(g, 20, 116, 40, 22, 2, "#6a4428"); box(g, 22, 118, 36, 18, 1, "#fff3dc");
          [[26, 121], [34, 121], [42, 121], [30, 127], [38, 127], [46, 127]].forEach(([x, y]) => { box(g, x, y, 7, 4, .6, "#b9543a"); box(g, x + .6, y + .5, 5.6, 2.6, .5, "#d9694a"); });
        })),
      ],
      front: {grass: ["#b98a5a", "#d9a86a"], bloom: ["#ff8fa8", "#ffd27a"]},
    },
    // 💎 The Crystal cave, behind the cave door: crystals that sing, and this week's big one (caveLive).
    cavern: {
      back(g) {
        sky(g, "#1b1440", "#43307a", 120);
        glow(g, 160, 70, 90, "#8f6fe055");
        for (let i = 0; i < 9; i++) oval(g, SPAN[0] + i * 62, 112, 46, 34 + i * 17 % 22, i % 2 ? "#2c2160" : "#352870");
        // the roof, and what hangs from it
        for (let x = SPAN[0], i = 0; x < SPAN[1]; x += 15, i++) shape(g, [[x - 11, 0], [x + 11, 0], [x, 14 + i * 29 % 30]], i % 2 ? "#120d2e" : "#1a133c");
        for (let i = 0; i < 40; i++) oval(g, starX(i), 34 + i * 23 % 62, .7, .7, ["#8ff0ff", "#ff9fe0", "#ffe39a"][i % 3]);
      },
      floor(g) {
        ground(g, 104, "#5a4a94", "#3a2d6c");
        patches(g, "#6656a4", 110, 10);
        oval(g, 160, 124, 46, 9, "#2f2560"); oval(g, 160, 123, 42, 7.5, "#4a3c8a");
        [[60, 160, 26], [250, 156, 30]].forEach(([x, y, r]) => { oval(g, x, y, r, r * .22, "#35509a"); oval(g, x - 4, y - 1, r * .6, r * .1, "#6f9fe0"); });
        [[24, 140], [118, 168], [212, 170], [304, 138]].forEach(([x, y]) => { mushroom(g, x, y); glow(g, x, y - 3, 9, "#8ff0ff66"); });
      },
      props: [
        prop(108, g => rock(g, 16, 108, 2.4, "#2c2160", "#4a3c8a")), prop(108, g => rock(g, 306, 108, 2.4, "#2c2160", "#4a3c8a")),
        ...CAVE_CRYSTALS.map(([x, c, light]) => prop(116, g => crystal(g, x, 116, 1.25, c, light))),
      ],
      front: {rocks: ["#2c2160", "#4a3c8a"]},
    },
    candy: {
      back(g) {
        sky(g, "#ffcfe6", "#fff0d8");
        // a rainbow from cloud to cloud
        ["#ff8fa8", "#ffb37a", "#ffe08a", "#8fd0c8", "#b9a4e8"].forEach((colour, i) => {
          g.strokeStyle = colour; g.lineWidth = 2.6;
          g.beginPath(); g.ellipse(158, 44, 90 - i * 2.5, 34 - i * 2.5, 0, Math.PI, 0); g.stroke();
        });
        cloud(g, 70, 38, 1.4, "#fff6fb", "#ffd9ea"); cloud(g, 246, 36, 1.3, "#fff6fb", "#ffd9ea");
        // two scoops of ice cream for mountains
        oval(g, 112, 92, 31, 28, "#f3dfa6"); oval(g, 110, 90, 29, 26, "#fff0c2"); oval(g, 100, 78, 9, 5, "#fff8dc");
        oval(g, 112, 62, 3.6, 3.6, "#e8576b"); oval(g, 111, 61, 1.2, 1.2, "#ffc3d4"); line(g, [[113, 59], [117, 53]], "#8a6a4a", .8);
        oval(g, 212, 96, 27, 25, "#a9dcca"); oval(g, 210, 94, 25, 23, "#c9f0e4"); oval(g, 201, 84, 8, 4.4, "#e2f8f0");
        [[204, 96], [218, 86], [222, 99], [210, 78]].forEach(([x, y]) => box(g, x, y, 2.4, 1.6, .5, "#7d573f"));
        oval(g, 352, 96, 24, 22, "#f6c7dc"); oval(g, 350, 94, 22, 20, "#ffe0ee");
        oval(g, -30, 96, 22, 20, "#c9e6f6"); oval(g, -32, 94, 20, 18, "#e2f3fc");
        hills(g, 100, "#ffbcd6", [[62, 64, 165], [248, 58, 320]]);
        hills(g, 106, "#d9c2f4", [[92, 82, 190], [268, 84, 320]]);
        // a gingerbread house
        ink(g, g => {
          box(g, 144, 83, 32, 18, 1, "#c98a55");
          box(g, 170, 83, 6, 18, 1, "#b47a48");
          shape(g, [[139, 86], [160, 66], [181, 86]], "#a86a3d");
          line(g, [[140, 86], [160, 67], [180, 86]], "#fffafc", 3);
          for (let i = 0; i < 7; i++) oval(g, 143 + i * 5.7, 87, 2.4, 2, "#fffafc");
          [[153, 80, "#ff8fa8"], [160, 75, "#8fd0c8"], [167, 80, "#ffd27a"]].forEach(([x, y, c]) => oval(g, x, y, 1.6, 1.6, c));
          box(g, 156.5, 91, 7, 10, 3, "#8a4f2d"); oval(g, 161.6, 96.5, .7, .7, "#ffd27a");
          box(g, 146.5, 91, 6, 6, 1, "#ffe39a"); box(g, 167.5, 91, 6, 6, 1, "#ffe39a");
        });
      },
      floor(g) {
        ground(g, 104, "#ffe0ec", "#ffcfe2");
        // icing along the top of the ground
        box(g, 0, 102.6, W, 3, 0, "#fffafc");
        for (let i = 0; i < 23; i++) oval(g, i * 15 + 4, 106, 5, 2 + (i * 7) % 4, "#fffafc");
        for (let i = 0; i < 46; i++) {
          const x = (i * 61 + 7) % W, y = 112 + (i * 23) % 66;
          box(g, x, y, 3.4, 1.2, .6, ["#ff8fa8", "#ffd27a", "#8fd0c8", "#b9a4e8"][i % 4]);
        }
        // sweets lying about
        [[60, 152], [212, 164], [282, 144], [140, 170]].forEach(([x, y]) => {
          ink(g, g => {
            oval(g, x, y + .8, 4, 2.6, "#c76a9a33");
            oval(g, x, y, 3.6, 2.4, "#fffafc");
            shape(g, [[x, y], [x - 3.4, y - 1.4], [x - 1.6, y - 2.4]], "#ff6f95"); shape(g, [[x, y], [x + 3.4, y + 1.4], [x + 1.6, y + 2.4]], "#ff6f95");
            shape(g, [[x, y], [x + 2.4, y - 2], [x + 3.6, y - .4]], "#ff6f95"); shape(g, [[x, y], [x - 2.4, y + 2], [x - 3.6, y + .4]], "#ff6f95");
          });
        });
        ink(g, g => {
          [[104, 146], [250, 170], [22, 168], [182, 150]].forEach(([x, y], i) => heart(g, x, y, .9, ["#ff8fa8", "#b9a4e8", "#8fd0c8", "#ffb37a"][i]));
        });
      },
      props: [
        prop(106, g => candyLolly(g, 82, 106, .7, "#ffd27a", "#fff6da")),
        prop(106, g => candyLolly(g, 238, 106, .7, "#b9a4e8", "#f3ecff")),
        prop(112, g => candyLolly(g, 34, 112, 1, "#ff8fa8", "#fff0f6")),
        prop(114, g => candyLolly(g, 286, 114, 1.05, "#8fd0c8", "#eafffa")),
        prop(116, g => cupcake(g, 104, 116, "#8fd0c8", "#ff9fb5")),
        prop(117, g => cupcake(g, 220, 117, "#ffd27a", "#b9a4e8")),
        ...[[160, 112, "#ffd27a", "#eab858"], [126, 118, "#ff8fa8", "#e56d8c"], [196, 120, "#8fd0c8", "#6fb8b0"]].map(([x, y, c, low]) => prop(y, g => ink(g, g => {
          oval(g, x, y, 14, 2.4, "#c76a9a2e");
          g.fillStyle = low;
          g.beginPath(); g.moveTo(x - 13, y); g.quadraticCurveTo(x, y - 27, x + 13, y); g.closePath(); g.fill();
          g.fillStyle = c;
          g.beginPath(); g.moveTo(x - 13, y - 1.6); g.quadraticCurveTo(x, y - 28, x + 11, y - 2.6); g.closePath(); g.fill();
          oval(g, x - 4, y - 10, 2.4, 3.4, "#ffffff77");
          [[-7, -4], [3, -6], [7, -3], [-1, -3]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, .7, .7, "#ffffffcc"));
        }))),
        ...[14, 306].map(x => prop(138, g => ink(g, g => {
          g.lineCap = "round";
          g.strokeStyle = "#fffdf6"; g.lineWidth = 6; g.beginPath(); g.moveTo(x, 138); g.lineTo(x, 110); g.arc(x + 7, 110, 7, Math.PI, 0); g.stroke();
          g.strokeStyle = "#ff8fa8"; g.lineWidth = 6; g.setLineDash([3, 6]); g.beginPath(); g.moveTo(x, 138); g.lineTo(x, 110); g.arc(x + 7, 110, 7, Math.PI, 0); g.stroke(); g.setLineDash([]);
        }))),
      ],
      front: {sprinkles: ["#ff8fa8", "#ffd27a", "#8fd0c8", "#b9a4e8"], icing: "#fffafc"},
    },
    space: {
      back(g) {
        sky(g, "#10163e", "#4a3a86", 130);
        glow(g, 124, 52, 76, "#e36fb83c"); glow(g, 296, 92, 62, "#5fd0d03c"); glow(g, 20, 86, 50, "#7f8cff33");
        for (let i = 0; i < 96; i++) oval(g, starX(i), starY(i, 112), .4 + (i % 3) * .3, .4 + (i % 3) * .3, i % 7 ? "#f4f0ff" : "#ffe6a8");
        [[100, 22], [168, 58], [300, 18], [18, 52], [196, 14], [-50, 30], [370, 40]].forEach(([x, y]) => twinkle(g, x, y, 2.4, "#ffffff"));
        // a ringed planet
        glow(g, 240, 40, 62, "#b08cf066");
        g.save(); g.translate(240, 40); g.rotate(-.3); g.strokeStyle = "#ffe0a8"; g.lineWidth = 3; g.beginPath(); g.ellipse(0, 0, 34, 8, 0, Math.PI + .1, -.1); g.stroke(); g.restore();
        oval(g, 240, 40, 21, 21, "#c984b4");
        oval(g, 238, 38, 19.4, 19.4, "#e3a0c8");
        g.save(); g.beginPath(); g.arc(240, 40, 21, 0, 7); g.clip();
        box(g, 216, 44, 48, 3.4, 0, "#d38ebc"); box(g, 216, 52, 48, 2.4, 0, "#c984b4"); box(g, 216, 29, 48, 2, 0, "#f0bcdc");
        g.restore();
        oval(g, 232, 31, 7, 4.4, "#f6cfe6");
        g.save(); g.translate(240, 40); g.rotate(-.3); g.strokeStyle = "#ffe0a8"; g.lineWidth = 3; g.beginPath(); g.ellipse(0, 0, 34, 8, 0, .1, Math.PI - .1); g.stroke();
        g.strokeStyle = "#fff3d0"; g.lineWidth = 1; g.beginPath(); g.ellipse(0, 0, 34, 8, 0, .3, Math.PI - .3); g.stroke(); g.restore();
        // a little blue world
        oval(g, 56, 32, 10.6, 10.6, "#4f8fd0"); oval(g, 55, 31, 9.6, 9.6, "#6fb8e8");
        oval(g, 52, 29, 4.4, 3, "#8fd9a0"); oval(g, 59, 35, 3.4, 2.4, "#8fd9a0"); oval(g, 60, 27, 2, 1.2, "#f4fbff");
        shape(g, [[SPAN[0], 108], [SPAN[0], 96], [-60, 90], [-30, 100], [0, 100], [16, 92], [30, 102], [52, 86], [72, 101], [96, 94], [120, 104], [150, 90], [176, 102], [204, 88], [230, 103],
                  [258, 91], [284, 102], [304, 93], [320, 100], [344, 88], [370, 100], [SPAN[1], 94], [SPAN[1], 108]], "#4f4290");
        hills(g, 106, "#6a5aa8", [[80, 88, 170], [250, 84, 320]]);
      },
      floor(g) {
        ground(g, 104, "#8c7cc4", "#6f5fa8");
        patches(g, "#9888cc", 110, 10);
        // craters
        [[50, 128, 18], [118, 150, 14], [204, 134, 20], [278, 158, 16], [152, 172, 12], [300, 126, 9], [84, 168, 8]].forEach(([x, y, r]) => {
          oval(g, x, y - .8, r, r * .3, "#a798dc");
          oval(g, x, y, r, r * .3, "#5f4f96");
          oval(g, x, y + .8, r * .8, r * .2, "#4f4088");
        });
        glow(g, 150, 98, 34, "#9fe8f055");
        rock(g, 180, 154, .8, "#5f4f96", "#a798dc"); rock(g, 236, 168, .7, "#5f4f96", "#a798dc"); rock(g, 30, 166, .6, "#5f4f96", "#a798dc");
      },
      props: [
        // a glass house to live in
        prop(112, g => ink(g, g => {
          g.fillStyle = "#8fcfe6"; g.beginPath(); g.arc(150, 110, 21, Math.PI, 0); g.fill();
          g.fillStyle = "#b5e6f4"; g.beginPath(); g.arc(149, 110, 19, Math.PI, 0); g.fill();
          box(g, 141, 100, 18, 10, 1, "#f5f2ff"); shape(g, [[139, 101], [150, 94], [161, 101]], "#ff8fa8");
          box(g, 148, 104, 4, 6, 1, "#6f5bc4"); box(g, 143, 103, 3, 3, .5, "#ffe39a"); box(g, 154, 103, 3, 3, .5, "#ffe39a");
          g.strokeStyle = "#ffffffcc"; g.lineWidth = 1.2; g.beginPath(); g.arc(150, 110, 16, Math.PI * 1.15, Math.PI * 1.45); g.stroke();
          box(g, 127, 108, 46, 4, 1.5, "#d9d4f0"); box(g, 127, 110.5, 46, 1.5, .7, "#b5aee0");
          line(g, [[150, 89], [150, 82]], "#d9d4f0", 1); oval(g, 150, 81, 1.6, 1.6, "#ff8fa8");
        })),
        prop(114, g => crystal(g, 238, 114, .8, "#5fd0d0", "#b5f2ee")),
        prop(116, g => ink(g, g => {     // a little rocket, parked
          oval(g, 40, 116, 15, 3, "#3f2f7455");
          line(g, [[32, 108], [27, 116]], "#b5aee0", 1.4); line(g, [[48, 108], [53, 116]], "#b5aee0", 1.4);
          g.fillStyle = "#f5f2ff"; g.beginPath(); g.moveTo(40, 66); g.quadraticCurveTo(54, 88, 50, 112); g.lineTo(30, 112); g.quadraticCurveTo(26, 88, 40, 66); g.fill();
          g.fillStyle = "#d9d4f0"; g.beginPath(); g.moveTo(40, 66); g.quadraticCurveTo(54, 88, 50, 112); g.lineTo(45, 112); g.quadraticCurveTo(48, 88, 40, 66); g.fill();
          shape(g, [[40, 66], [46, 75], [34, 75]], "#ff8fa8");
          box(g, 30, 101, 20, 2.4, 0, "#ff8fa8");
          oval(g, 40, 88, 6.4, 6.4, "#6f5bc4"); oval(g, 40, 88, 5, 5, "#7fc8dc"); oval(g, 38.4, 86.4, 2, 2, "#d6f4f8");
          shape(g, [[30, 100], [21, 116], [31, 112]], "#ff8fa8"); shape(g, [[50, 100], [59, 116], [49, 112]], "#ff8fa8");
        })),
        prop(118, g => crystal(g, 304, 118, 1.1, "#ff8fc8", "#ffd0ea")),
        prop(118, g => ink(g, g => {     // a flag
          line(g, [[70, 118], [70, 98]], "#f5f2ff", 1.2);
          shape(g, [[70.5, 98], [82, 101.5], [70.5, 105]], "#ffd27a");
          twinkle(g, 74.5, 101.5, 1.5, "#ff8fa8");
        })),
        prop(120, g => crystal(g, 92, 120, 1, "#5fd0d0", "#b5f2ee")),
        prop(122, g => ink(g, g => {     // a moon buggy
          oval(g, 270, 122, 13, 2, "#3f2f7455");
          box(g, 259, 112, 22, 6, 2, "#f5f2ff"); box(g, 259, 115.5, 22, 2.5, 1, "#d9d4f0");
          box(g, 263, 107, 9, 6, 2, "#7fc8dc"); oval(g, 265.5, 109, 1.4, 1, "#d6f4f8");
          line(g, [[277, 112], [279, 104]], "#d9d4f0", 1); oval(g, 279, 103, 2.2, 1.4, "#ffd27a");
          [262, 270, 278].forEach(x => { oval(g, x, 120, 3, 3, "#3a2f66"); oval(g, x, 120, 1.2, 1.2, "#a798dc"); });
        })),
        prop(136, g => trampoline(g, 204, 136)),
        prop(150, g => crystal(g, 12, 150, .9, "#b9a4e8", "#e6dcff")),
      ],
      front: {rocks: ["#5f4f96", "#a798dc"]},
    },
    // 🐾 Pet Park: a fenced lawn with an agility track. Click the hoop and your pet hops through it,
    // the ball pile for fetch, the water bowl for a splash. The class party meter opens it.
    petpark: {
      back(g) {
        sky(g, "#a8dcf0", "#ecf8ef");
        sun(g, 60, 26, 12);
        [[200, 34, 1.1], [272, 22, .8], [118, 18, .7]].forEach(([x, y, s]) => cloud(g, x, y, s));
        hills(g, 98, "#bfe2b4", [[40, 70, 120], [180, 64, 260], [300, 72, 340]]);
        soft(() => [[20, 90, .34], [96, 88, .3], [236, 89, .36], [318, 90, .32]].forEach(([x, y, s]) => tree(g, x, y, s, ["#7fbf8c", "#8fca98", "#a4d6a8"], null, "#6fb080")));
        hills(g, 104, "#a8d79c", [[90, 90, 190], [260, 88, 340]]);
        // a white picket fence along the back, with a gate and the park's sign
        for (let x = 2; x < W; x += 8) {
          if (x > 150 && x < 172) continue;
          box(g, x, 92, 5, 13, 1, "#fffdf6");
          shape(g, [[x, 92], [x + 2.5, 89], [x + 5, 92]], "#fffdf6");
          box(g, x + 4, 93, 1, 12, .3, "#d8d2c4");
        }
        box(g, 0, 96, W, 2, .5, "#efe9db"); box(g, 0, 101, W, 2, .5, "#efe9db");
        [150, 172].forEach(x => box(g, x - 2, 84, 5, 21, 1, "#e8ad6c"));
      },
      floor(g) {
        ground(g, 104, "#a8d890", "#8cc77c");
        patches(g, "#b9e0a2", 108);
        tufts(g, 108, "#6fb06a", 18);
        // the agility track: a sandy loop round the middle of the lawn
        oval(g, 168, 138, 132, 26, "#d9c594");
        oval(g, 168, 137, 130, 24, "#f2e2bd");
        oval(g, 168, 137, 104, 13, "#a8d890");
        oval(g, 168, 138, 100, 11, "#b6df9f");
        [[44, 140], [62, 152], [88, 158], [250, 158], [276, 150], [292, 138], [120, 121], [218, 120]].forEach(([x, y], i) => paw(g, x, y, i % 2 ? "#d6bf8e" : "#e3cfa0"));
        // the water bowl and the ball pile
        oval(g, 160, 150, 9, 3, "#2f6b5026"); oval(g, 160, 147, 9, 4, "#5a8fd0"); oval(g, 160, 146, 7, 2.6, "#9fd6f2"); oval(g, 158, 145.6, 3, .8, "#ffffffaa");
        oval(g, 232, 147, 12, 3, "#2f6b5026");
        [[226, 144, "#ff8fa8"], [234, 145, "#7ab8ff"], [240, 143, "#ffd27a"], [230, 139, "#8ee06b"], [237, 138, "#ff8fa8"]].forEach(([x, y, c]) => {
          oval(g, x, y, 3.6, 3.6, c); oval(g, x - 1, y - 1.2, 1.2, 1, "#ffffffaa");
        });
        flowers(g, 112, ["#ff9fb5", "#fff0a8", "#c7b4f0", "#fff"], 20);
      },
      props: [
        prop(106, g => {        // a little red dog house
          oval(g, 40, 107, 19, 3, "#2f6b5026");
          box(g, 25, 84, 30, 22, 1, "#ffe1b8");
          box(g, 25, 84, 30, 2, .5, "#f0c690");
          shape(g, [[21, 86], [40, 70], [59, 86]], "#e8556b");
          shape(g, [[23, 86], [40, 72], [40, 75], [25, 86]], "#ff7f8f");
          oval(g, 40, 101, 7, 9, "#5a4030"); box(g, 33, 101, 14, 5, 0, "#5a4030");
          box(g, 34, 77, 12, 5, 1, "#fffdf6"); paw(g, 40, 81.5, "#e8556b");
        }),
        prop(107, g => tree(g, 300, 107, .95)),
        prop(115, g => {        // the agility hoop
          oval(g, 122, 116, 14, 2.4, "#2f6b5026");
          [-12, 12].forEach(dx => { line(g, [[122 + dx, 116], [122 + dx, 92]], "#3f6a68", 2); oval(g, 122 + dx, 116, 2.4, 1, "#3f6a68"); });
          for (let a = 0; a < 16; a++) {
            const t = a / 16 * Math.PI * 2, n = (a + 1) / 16 * Math.PI * 2;
            line(g, [[122 + Math.cos(t) * 11, 96 + Math.sin(t) * 11], [122 + Math.cos(n) * 11, 96 + Math.sin(n) * 11]], a % 2 ? "#ffd27a" : "#ff5fa2", 2.4);
          }
        }),
        prop(117, g => {        // weave poles
          for (let i = 0; i < 6; i++) {
            const x = 192 + i * 9;
            line(g, [[x, 117], [x, 96]], i % 2 ? "#7ab8ff" : "#fffdf6", 2);
            oval(g, x, 117, 1.6, .7, "#3f6a6855");
          }
        }),
        prop(122, g => {        // an A-frame ramp
          oval(g, 286, 123, 20, 3, "#2f6b5026");
          shape(g, [[268, 122], [286, 100], [304, 122], [300, 122], [286, 106], [272, 122]], "#3f6a68");
          shape(g, [[268, 122], [286, 100], [290, 104], [273, 123]], "#ffd27a");
          shape(g, [[286, 100], [304, 122], [299, 123], [283, 104]], "#ff8fa8");
          [[272, 117], [277, 111], [295, 111], [300, 117]].forEach(([x, y]) => box(g, x - 1.5, y, 3, 1, .3, "#fffdf6"));
        }),
        prop(130, g => bench(g, 70, 130)),
      ],
      front: {grass: ["#5fa25a", "#79b86e"], bloom: ["#ff9fb5", "#fff0a8", "#c7b4f0"]},
    },
    // 🛒 The Market: a town square with four striped stalls under bunting. Each stall has a
    // seller's name over it and the things they're selling on its counter (marketWares).
    market: {
      back(g) {
        sky(g, "#9fd8ee", "#fdeedd");
        sun(g, 280, 16, 9);
        [[60, 12, .9], [190, 8, .7], [350, 14, .8], [-40, 10, .7]].forEach(([x, y, s]) => cloud(g, x, y, s));
        hills(g, 92, "#bfe0c0", [[-20, 66, 110], [150, 70, 230], [300, 64, 380]]);
        soft(() => [[18, 98, "#f2c6a0", "#c96f4a"], [52, 96, "#c9e3c2", "#7c5a9e"], [270, 97, "#b9c7e8", "#c96f4a"], [304, 98, "#ffe0a8", "#3f6a68"]]
          .forEach(([x, y, wall, roof]) => cottage(g, x, y, wall, roof)));
      },
      floor(g) {
        ground(g, 104, "#eadcc0", "#d6c3a0");
        // cobbles, in rows that get bigger as they come closer
        for (let row = 0, y = 107; y < H; row++, y += 4 + row * 1.6) {
          const r = 1.6 + row * .6;
          for (let x = (row % 2) * r * 1.8 - 10; x < 330; x += r * 3.6) oval(g, x, y, r * 1.5, r * .55, "#d2bd96");
        }
      },
      props: [
        prop(STALL_FEET, g => {
          bunting(g, 20, 20, 160, 20, 9); bunting(g, 160, 20, 320, 20, 9);      // on into Market Street
          MARKET_SPOTS.forEach((x, i) => stall(g, x, AWNINGS[i]));
        }),
        prop(116, g => { crate(g, 40, 116); crate(g, 286, 116, "#b97a45"); }),
        prop(126, g => { lamp(g, 18, 126, false); lamp(g, 302, 126, false); }),
      ],
      front: {grass: ["#6aa863", "#83bd77"], bloom: ["#ff9fb5", "#fff0a8", "#c7b4f0"]},
    },
    // 🛍️ Market Street: four more stalls down the road from the Market, under lanterns.
    street: {
      back(g) {
        sky(g, "#9fd8ee", "#fde6ee");
        sun(g, 40, 18, 9);
        [[120, 10, .8], [260, 14, .9], [-30, 12, .7], [360, 8, .7]].forEach(([x, y, s]) => cloud(g, x, y, s));
        hills(g, 92, "#c4e0c8", [[-20, 66, 110], [160, 72, 240], [300, 64, 380]]);
        soft(() => [[16, 98, "#ffe0a8", "#8a4fe0"], [50, 96, "#f2c6a0", "#1f8a4c"], [272, 97, "#c9e3c2", "#e8294f"], [306, 98, "#b9c7e8", "#ff8f3f"]]
          .forEach(([x, y, wall, roof]) => cottage(g, x, y, wall, roof)));
      },
      floor(g) {
        ground(g, 104, "#eadcc0", "#d6c3a0");
        for (let row = 0, y = 107; y < H; row++, y += 4 + row * 1.6) {
          const r = 1.6 + row * .6;
          for (let x = (row % 2) * r * 1.8 - 10; x < 330; x += r * 3.6) oval(g, x, y, r * 1.5, r * .55, "#d2bd96");
        }
      },
      props: [
        prop(STALL_FEET, g => {
          bunting(g, 0, 20, 160, 20, 9); bunting(g, 160, 20, 300, 20, 9);        // on from the Market
          MARKET_SPOTS.forEach((x, i) => stall(g, x, STREET_AWNINGS[i]));
        }),
        prop(116, g => { crate(g, 34, 116, "#b97a45"); crate(g, 290, 116); }),
        prop(126, g => { lamp(g, 18, 126, false); lamp(g, 302, 126, false); }),
      ],
      front: {grass: ["#6aa863", "#83bd77"], bloom: ["#ff9fb5", "#fff0a8", "#c7b4f0"]},
    },
    // 🎨 Art Park: a sunny lawn with four easels to paint at. Click one to paint.
    artpark: {
      back(g) {
        sky(g, "#a9dcf2", "#f3f9e6");
        sun(g, 270, 20, 11);
        [[60, 12, .8], [180, 8, .7], [340, 14, .8], [-40, 10, .7]].forEach(([x, y, s]) => cloud(g, x, y, s));
        hills(g, 96, "#bfe2b8", [[-20, 70, 100], [140, 74, 220], [290, 66, 380]]);
        soft(() => [[-30, 94, .34], [100, 92, .3], [232, 93, .32], [350, 94, .32]].forEach(([x, y, s]) => tree(g, x, y, s, ["#7fbf8c", "#8fca98", "#a4d6a8"], null, "#6fb080")));
      },
      floor(g) {
        ground(g, 104, "#a8d890", "#8cc477");
        patches(g, "#9bd085", 108);
        flowers(g, 106, ["#ff9fb5", "#fff0a8", "#c7b4f0", "#7ab8ff"]);
      },
      props: [
        ...ART_EASELS.map(([x, deep]) => prop(PalStage.groundOf({y: deep}), g => paintEasel(g, x, PalStage.groundOf({y: deep})))),
      ],
      front: {grass: ["#5fa25a", "#79b86e"], bloom: ["#ff9fb5", "#fff0a8", "#c7b4f0"]},
    },
    // ⚖️ The Court room: a courthouse with its front off. Sit at the judge's bench, the witness
    // stand, in the jury box or at a lawyer's table; bang the gavel; the case board gives a case.
    court: {
      back(g) {
        sky(g, "#a9d8f2", "#fdf0dc");
        sun(g, 290, 14, 9);
        [[40, 12, .8], [150, 8, .7], [250, 14, .8], [-40, 10, .7], [360, 12, .7]].forEach(([x, y, s]) => cloud(g, x, y, s));
        hills(g, 96, "#c6e2c4", [[-20, 70, 90], [130, 74, 200], [270, 68, 360]]);
        soft(() => [[-40, 92, .34], [-6, 94, .3], [326, 92, .34], [360, 94, .3]].forEach(([x, y, s]) => tree(g, x, y, s, ["#8cc59a", "#9cd0a6", "#b0dab4"], null, "#7ab88a")));
      },
      floor(g) {
        ground(g, 104, "#c08550", "#9f6838");
        // polished boards, their seams running back towards the bench
        [4, 10, 18, 28, 41, 57].forEach((dy, i) => box(g, SPAN[0], 104 + dy, SPAN[1] - SPAN[0], 1.4 + i * .3, 0, "#b07541"));
        for (let x = -220; x <= 540; x += 24) line(g, [[160 + (x - 160) * .5, 104], [x, H]], "#a66c3a", .7);
        [[40, 128], [250, 116], [70, 166], [276, 160], [170, 150]].forEach(([x, y]) => oval(g, x, y, 16, 1.6, "#d39b65"));     // shine
        // the red carpet up to the bench, with gold edges
        shape(g, [[146, 113], [174, 113], [194, H], [126, H]], "#a81d38");
        shape(g, [[148, 113], [172, 113], [190, H], [130, H]], "#d0334f");
        line(g, [[147, 113], [128, H]], "#f2c14e", 1.1);
        line(g, [[173, 113], [192, H]], "#f2c14e", 1.1);
      },
      props: [
        prop(100, g => courtHall(g)),     // in front of nothing: the judge's chair stands just in front of the wall
        prop(COURT_FEET.judgeChair, g => highChair(g, COURT_JUDGE, COURT_FEET.judgeChair, 38)),
        prop(COURT_FEET.bench, g => judgeBench(g, COURT_FEET.bench)),
        prop(COURT_FEET.witnessChair, g => highChair(g, COURT_WITNESS, COURT_FEET.witnessChair, 22, "#6b4426")),
        prop(COURT_FEET.witness, g => witnessStand(g, COURT_WITNESS, COURT_FEET.witness)),
        prop(COURT_FEET.juryChairs, g => [246, 274, 302].forEach(x => highChair(g, x, COURT_FEET.juryChairs, 22, "#2a4a94"))),
        prop(COURT_FEET.jury, g => juryBox(g, COURT_FEET.jury)),
        prop(COURT_FEET.lawyerChairs, g => COURT_TABLES.forEach(x => highChair(g, x, COURT_FEET.lawyerChairs, 24, "#3a3450"))),
        prop(COURT_FEET.tables, g => COURT_TABLES.forEach(x => lawyerTable(g, x, COURT_FEET.tables))),
        prop(118, g => { potPlant(g, 12, 118); potPlant(g, 308, 132); }),
      ],
      front: {grass: ["#6aa863", "#83bd77"], bloom: ["#ff9fb5", "#fff0a8", "#c7b4f0"]},
    },
    // 🍕 The Pizza place: chefs behind the counter, customers at the tables, a scooter for deliveries.
    // The oven and the order board are toys; the board hands out an order to cook.
    pizza: {
      back: townBack,
      floor(g) { tilesFloor(g, "#f6e7c8", "#d9a878"); },
      props: [
        prop(100, g => pizzaHall(g)),
        prop(feetAt(PIZZA_DEEP.counter), g => pizzaCounter(g, feetAt(PIZZA_DEEP.counter))),
        prop(feetAt(PIZZA_DEEP.chairs), g => PIZZA_TABLES.forEach(x => [-19, 19].forEach(dx => highChair(g, x + dx, feetAt(PIZZA_DEEP.chairs), 20, "#2f6b50")))),
        prop(feetAt(PIZZA_DEEP.tables), g => PIZZA_TABLES.forEach(x => dinerTable(g, x, feetAt(PIZZA_DEEP.tables)))),
        prop(feetAt(PIZZA_DEEP.scooter) + 2, g => scooter(g, 292, feetAt(PIZZA_DEEP.scooter) + 2)),
        prop(128, g => potPlant(g, 12, 128)),
      ],
      front: {grass: ["#6aa863", "#83bd77"], bloom: ["#ff9fb5", "#fff0a8", "#c7b4f0"]},
    },
    // 🏫 The School: a teacher's desk, six desks for the class, a blackboard that gives a lesson and a bell.
    school: {
      back: townBack,
      floor(g) { boardsFloor(g, "#d9b27a", "#b98a50", "#c49a60", "#e6c592"); },
      props: [
        prop(100, g => schoolHall(g)),
        prop(feetAt(SCHOOL_DEEP.teacher) - 1, g => highChair(g, SCHOOL_TEACHER, feetAt(SCHOOL_DEEP.teacher) - 1, 26, "#2a4a94")),
        prop(feetAt(SCHOOL_DEEP.teacherDesk), g => teacherDesk(g, SCHOOL_TEACHER, feetAt(SCHOOL_DEEP.teacherDesk))),
        prop(feetAt(SCHOOL_DEEP.backSeat) - 2, g => SCHOOL_BACK.forEach(x => stool(g, x, feetAt(SCHOOL_DEEP.backSeat) - 2, "#e8556e"))),
        prop(feetAt(SCHOOL_DEEP.backDesk), g => SCHOOL_BACK.forEach(x => schoolDesk(g, x, feetAt(SCHOOL_DEEP.backDesk)))),
        prop(feetAt(SCHOOL_DEEP.frontSeat) - 2, g => SCHOOL_FRONT.forEach(x => stool(g, x, feetAt(SCHOOL_DEEP.frontSeat) - 2, "#3f8fc8"))),
        prop(feetAt(SCHOOL_DEEP.frontDesk), g => SCHOOL_FRONT.forEach(x => schoolDesk(g, x, feetAt(SCHOOL_DEEP.frontDesk), "#e3b577"))),
        prop(122, g => potPlant(g, 308, 122)),
      ],
      front: {grass: ["#6aa863", "#83bd77"], bloom: ["#ff9fb5", "#fff0a8", "#c7b4f0"]},
    },
    // 🩺 The Pal doctor: a doctor at the desk, a patient on the bed, a nurse beside it and chairs to wait on.
    // The check-up chart says what's wrong (something silly), and the first aid box makes it all better.
    doctor: {
      back: townBack,
      floor(g) { tilesFloor(g, "#eef8f8", "#cfe6ee", 22); },
      props: [
        prop(100, g => doctorHall(g)),
        prop(feetAt(DOC_DEEP.doctor) - 1, g => highChair(g, DOC_DESK, feetAt(DOC_DEEP.doctor) - 1, 24, "#2f8478")),
        prop(feetAt(DOC_DEEP.desk), g => doctorDesk(g, DOC_DESK, feetAt(DOC_DEEP.desk))),
        prop(feetAt(DOC_DEEP.bedFront), g => examBed(g, DOC_BED, feetAt(DOC_DEEP.bedFront))),
        prop(feetAt(DOC_DEEP.nurse) - 2, g => stool(g, 196, feetAt(DOC_DEEP.nurse) - 2, "#fffdf6", "#9a94b0")),
        prop(feetAt(DOC_DEEP.waitChairs), g => [52, 88].forEach(x => highChair(g, x, feetAt(DOC_DEEP.waitChairs), 20, "#3f8fc8"))),
        prop(126, g => potPlant(g, 308, 126)),
      ],
      front: {grass: ["#6aa863", "#83bd77"], bloom: ["#ff9fb5", "#fff0a8", "#c7b4f0"]},
    },
    // 🎅 Santa's workshop: Santa's big chair, the elves' bench of toys and the sleigh to sit in.
    // The wish list hands out a wish to grant, and the sleigh bells jingle.
    workshop: {
      back(g) {
        sky(g, "#2a2f6c", "#8f7fc8");
        for (let i = 0; i < 22; i++) twinkle(g, (i * 71 + 23) % (W + 160) - 80, 3 + (i * 37) % 18, i % 3 ? .8 : 1.3, "#fff6d8");
        hills(g, 98, "#d9def4", [[-40, 70, 60], [270, 68, 380]]);
      },
      floor(g) {
        boardsFloor(g, "#c99a66", "#a87446", "#b5834f", "#dab07c");
        shape(g, [[140, 112], [180, 112], [206, H], [114, H]], "#b01e33");        // a red rug up to Santa's chair
        shape(g, [[143, 112], [177, 112], [200, H], [120, H]], "#d0334f");
        line(g, [[141, 112], [116, H]], "#fffdf6", 1.4); line(g, [[179, 112], [204, H]], "#fffdf6", 1.4);
      },
      props: [
        prop(100, g => workshopHall(g)),
        prop(feetAt(SANTA_DEEP.chair), g => santaChair(g, SANTA_X, feetAt(SANTA_DEEP.chair))),
        prop(feetAt(SANTA_DEEP.tree), g => xmasTree(g, 212, feetAt(SANTA_DEEP.tree))),
        prop(feetAt(SANTA_DEEP.stools) - 2, g => ELF_SEATS.forEach(x => stool(g, x, feetAt(SANTA_DEEP.stools) - 2, "#2fa84f"))),
        prop(feetAt(SANTA_DEEP.bench), g => elfBench(g, 90, feetAt(SANTA_DEEP.bench))),
        prop(feetAt(SANTA_DEEP.sleigh), g => sleigh(g, SLEIGH_X, feetAt(SANTA_DEEP.sleigh))),
      ],
      front: {snow: ["#ffffff", "#e6e9f7"]},
    },
    // 🏛️ The Museum: a long gallery hall with columns, on a stone square. The class's paintings
    // hang in the six frames on its wall, drawn on top as they change (museumWall). A red carpet
    // runs up to a statue of a pal; there are velvet seats, and an easel to paint at.
    museum: {
      back(g) {
        sky(g, "#a9d8f2", "#fdf0dc");
        sun(g, 40, 14, 9);
        [[118, 12, .8], [236, 8, .7], [330, 16, .9], [-30, 10, .7]].forEach(([x, y, s]) => cloud(g, x, y, s));
        hills(g, 96, "#c6e2c4", [[-20, 70, 90], [130, 74, 200], [270, 68, 360]]);
        soft(() => [[-40, 92, .34], [-6, 94, .3], [326, 92, .34], [360, 94, .3]].forEach(([x, y, s]) => tree(g, x, y, s, ["#8cc59a", "#9cd0a6", "#b0dab4"], null, "#7ab88a")));
      },
      floor(g) {
        ground(g, 104, "#efe5d2", "#dccdb2");
        // big stone slabs, their seams running back towards the hall
        [3, 8, 15, 24, 36, 52].forEach(dy => line(g, [[SPAN[0], 104 + dy], [SPAN[1], 104 + dy]], "#d6c6a8", .7));
        for (let x = -200; x <= 520; x += 34) line(g, [[160 + (x - 160) * .55, 104], [x, H]], "#d6c6a8", .7);
        // the red carpet up to the statue, with gold edges
        shape(g, [[147, 124], [173, 124], [192, H], [128, H]], "#a81d38");
        shape(g, [[149, 124], [171, 124], [188, H], [132, H]], "#d0334f");
        line(g, [[148, 124], [130, H]], "#f2c14e", 1.1);
        line(g, [[172, 124], [190, H]], "#f2c14e", 1.1);
      },
      props: [
        prop(104, g => museumHall(g)),
        prop(110, g => ink(g, g => {     // velvet ropes in front of the paintings, open where the carpet is
          const posts = [26, 74, 122, 198, 246, 294];
          posts.forEach((x, i) => {
            const next = posts[i + 1];
            if (next && x !== 122) {
              g.strokeStyle = "#a01f3d"; g.lineWidth = 1.6;
              g.beginPath(); g.moveTo(x, 99); g.quadraticCurveTo((x + next) / 2, 107, next, 99); g.stroke();
            }
          });
          posts.forEach(x => {
            oval(g, x, 110, 3, 1, "#5a463033");
            box(g, x - 1, 97, 2, 13, .6, "#c9962c"); oval(g, x, 97, 1.8, 1.8, "#ffd23f"); box(g, x - 2.4, 108.5, 4.8, 1.6, .6, "#c9962c");
          });
        })),
        prop(114, g => { potPlant(g, 9, 114); potPlant(g, 311, 114); }),
        prop(128, g => ink(g, g => {     // a statue of a pal on a plinth, arms up: ta-da!
          oval(g, 160, 129, 17, 3, "#5a463026");
          box(g, 147, 112, 26, 16, 1, "#e9e2d4"); box(g, 145, 110, 30, 4, 1, "#f7f3ea"); box(g, 145, 125, 30, 4, 1, "#d9d0bf");
          box(g, 151, 116, 18, 6, 1, "#c9962c"); box(g, 153, 117.5, 14, 3, .5, "#f2c14e");
          line(g, [[151, 99], [144, 87]], "#f4f1ea", 3); line(g, [[169, 99], [176, 87]], "#e2ddd2", 3);
          shape(g, [[152, 91], [149, 80], [157, 87]], "#f4f1ea"); shape(g, [[168, 91], [171, 80], [163, 87]], "#e2ddd2");
          oval(g, 160, 99, 10, 11, "#f4f1ea"); oval(g, 164, 100, 6, 9, "#e7e2d8");
          oval(g, 156.5, 96, 1, 1.4, "#b9b1a2"); oval(g, 163.5, 96, 1, 1.4, "#b9b1a2");
          line(g, [[157, 101], [160, 103], [163, 101]], "#b9b1a2", .8);
          box(g, 152, 106, 7, 4, 1.5, "#e2ddd2"); box(g, 161, 106, 7, 4, 1.5, "#d6d0c3");
        })),
        prop(MUSEUM_SEAT_FEET, g => { ottoman(g, 86, MUSEUM_SEAT_FEET); ottoman(g, 234, MUSEUM_SEAT_FEET); }),
        prop(EASEL_FEET, g => paintEasel(g, EASEL_X, EASEL_FEET)),
      ],
      front: {grass: ["#6aa863", "#83bd77"], bloom: ["#ff9fb5", "#fff0a8", "#c7b4f0"]},
    },
    // 🌊 Under the sea: the last place the class party meter opens. Sunlight comes down
    // through the water onto a sandy floor with coral, a sunken chest and a reef. The
    // seaweed, fish and bubbles are painted moving in seaLife(), and hold still in 🌿 Calm.
    sea: {
      back(g) {
        sky(g, "#7fdfee", "#0a3a66", 170);
        glow(g, 160, 4, 120, "#fff6c033");
        // the surface of the water, far above
        for (let i = 0; i < 5; i++) {
          const y = 5 + i * 4;
          line(g, Array.from({length: 27}, (_, n) => [SPAN[0] + n * 20, y + Math.sin(n * .9 + i) * 1.6]), i % 2 ? "#bff6ff" : "#e8fdff", .8);
        }
        soft(() => {
          hills(g, 96, "#1f6f96", [[60, 76, 150], [245, 72, 320]]);
          hills(g, 104, "#2c88a2", [[95, 92, 200], [280, 88, 320]]);
        });
        // a far-off wreck
        soft(() => {
          shape(g, [[18, 104], [46, 100], [58, 108], [36, 112]], "#3a6f8c");
          line(g, [[34, 101], [34, 78]], "#3a6f8c", 2);
          shape(g, [[35, 80], [54, 86], [35, 91]], "#4b86a0");
        });
      },
      floor(g) {
        // the sandy sea floor, where the pals walk
        ground(g, 104, "#f2dca8", "#c9a468");
        patches(g, "#fae9ba", 110, 10);
        for (let i = 0; i < 16; i++) {
          const x = (i * 61 + 12) % W, y = 112 + (i * 37) % 64;
          line(g, [[x - 7, y], [x + 7, y - 1]], "#ddc084", .8);
        }
        // flat stones and shells
        [[46, 164, .8, "#8aa6a0", "#c3d4c8"], [118, 174, .6, "#8aa6a0", "#c3d4c8"],
         [196, 168, .7, "#7f9a96", "#b8cec4"], [268, 172, .9, "#8aa6a0", "#c3d4c8"]].forEach(([x, y, s, c, l]) => rock(g, x, y, s, c, l));
        ink(g, g => {
          [[132, 170], [226, 148], [312, 164]].forEach(([x, y], i) => {
            oval(g, x, y + .6, 5, 1.6, "#a98a5a33");
            oval(g, x, y, 4.2, 2.6, i % 2 ? "#ffd6e3" : "#fffdf6");
            line(g, [[x - 2.6, y + 1], [x, y - 1.8], [x + 2.6, y + 1]], "#e2b8a8", .6);
          });
          // a little starfish
          oval(g, 88, 176, 3.4, 1.6, "#a98a5a33");
          for (let a = 0; a < 5; a++) oval(g, 88 + Math.cos(a * 1.26 - 1.57) * 3, 175 + Math.sin(a * 1.26 - 1.57) * 3, 1.5, 1.5, "#ff9a6a");
          oval(g, 88, 175, 2, 2, "#ffb37a");
        });
        // soft light spots on the sand
        for (let i = 0; i < 11; i++) oval(g, (i * 71 + 26) % W, 114 + (i * 43) % 60, 7, 1.7, "#fff6c833");
      },
      props: [
        // a rowboat half buried in the sand
        prop(116, g => ink(g, g => {
          oval(g, 120, 112, 28, 4, "#3f2f7444");
          shape(g, [[94, 104], [146, 104], [138, 116], [102, 116]], "#5b7f86");
          shape(g, [[98, 106], [142, 106], [135, 113], [105, 113]], "#7fa6a4");
          line(g, [[100, 104], [114, 78]], "#7d573f", 2);
          shape(g, [[114, 81], [132, 89], [114, 98]], "#c9d9d2");
          line(g, [[120, 104], [120, 92]], "#5b7f86", 1);
        })),
        prop(136, g => ink(g, g => bubbleVent(g, 160, 136, 1))),
        // the sunken treasure chest decoration (the code chest is separate)
        prop(139, g => ink(g, g => {
          oval(g, 286, 139, 16, 3, "#3f2f7455");
          box(g, 274, 128, 24, 11, 2, "#a5703e");
          box(g, 274, 128, 24, 3, 1.4, "#c98a4e");
          box(g, 280, 126, 12, 3, 1, "#d9a45c");
          box(g, 284, 132, 4, 4, 1, "#ffd93b");
          oval(g, 286, 134, 1.2, 1.2, "#8a5a00");
          [[278, 136], [294, 136], [282, 139], [293, 139]].forEach(([x, y]) => oval(g, x, y, 2, 1.2, "#ffd93b"));
          line(g, [[274, 138], [298, 131]], "#4f8f5f", 1.4);
          oval(g, 278, 133, 2.4, 1.4, "#6fb583"); oval(g, 296, 136, 2.2, 1.2, "#6fb583");
        })),
        prop(150, g => ink(g, g => coral(g, 296, 150, 1.2, "#b06fd0", "#d9a8f0"))),
        prop(151, g => ink(g, g => bubbleVent(g, 300, 151, .85))),
        // a big clam to sit on
        prop(152, g => ink(g, g => {
          oval(g, 112, 152, 20, 3, "#a98a5a33");
          shape(g, [[96, 151], [112, 142], [128, 151]], "#d98aa8");
          shape(g, [[99, 150], [112, 145], [125, 150]], "#ffc3d6");
          for (let i = 0; i < 4; i++) line(g, [[104 + i * 5, 150], [112, 146]], "#e8a8be", .6);
        })),
        prop(152, g => ink(g, g => rock(g, 206, 152, .7, "#7f9a96", "#b8cec4"))),
        prop(154, g => ink(g, g => coral(g, 26, 154, 1.15, "#e8709a", "#ff9fc0"))),
        prop(154, g => ink(g, g => bubbleVent(g, 92, 154, .9))),
        // a rock ledge to sit on
        prop(161, g => ink(g, g => {
          oval(g, 232, 161, 22, 3.4, "#a98a5a33");
          rock(g, 232, 155, 1.8, "#7f9a96", "#b8cec4");
          oval(g, 232, 158, 18, 3, "#5f8f88");
        })),
        prop(166, g => ink(g, g => rock(g, 92, 166, 1.1, "#7f9a96", "#b8cec4"))),
        prop(168, g => ink(g, g => coral(g, 44, 168, .8, "#ff9a5c", "#ffc28c"))),
        prop(168, g => ink(g, g => coral(g, 278, 168, .75, "#e8709a", "#ff9fc0"))),
        prop(172, g => ink(g, g => rock(g, 246, 172, 1.2, "#728d8a", "#a9c2b8"))),
      ],
      front: {sand: ["#e8cf96", "#d9b97a"], weed: ["#2f8a68", "#6fcf8e"]},
    },
  };
  // The pieces some places share.
  function palm(g, x, y, s, lean) {
    ink(g, g => {
      oval(g, x + lean * s * 3, y + 1, 12 * s, 2.5 * s, "#a98a5a33");
      g.strokeStyle = "#a9835a"; g.lineWidth = 3.2 * s; g.lineCap = "round";
      g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + lean * 2 * s, y - 24 * s, x + lean * 12 * s, y - 44 * s); g.stroke();
      g.strokeStyle = "#c29a6c"; g.lineWidth = 1;
      g.beginPath(); g.moveTo(x - lean * s, y - 2); g.quadraticCurveTo(x + lean * 1 * s, y - 24 * s, x + lean * 11 * s, y - 42 * s); g.stroke();
      const tx = x + lean * 12 * s, ty = y - 44 * s;
      [[-22, 2], [-16, 12], [16, 12], [22, 2], [8, -9], [-9, -8]].forEach(([dx, dy], i) => {
        g.fillStyle = i % 2 ? "#4f9f74" : "#62b083";
        g.beginPath(); g.moveTo(tx, ty);
        g.quadraticCurveTo(tx + dx * s * .6, ty - 9 * s + dy * s * .3, tx + dx * s, ty + dy * s);
        g.quadraticCurveTo(tx + dx * s * .5, ty + dy * s * .1, tx, ty); g.fill();
      });
      oval(g, tx - 2, ty + 2, 2 * s, 2 * s, "#8a6a4a"); oval(g, tx + 3, ty + 2, 2 * s, 2 * s, "#8a6a4a");
    });
  }
  function candyLolly(g, x, y, s, a, b) {
    ink(g, g => {
      oval(g, x, y, 9 * s, 2 * s, "#c76a9a2e");
      line(g, [[x, y], [x, y - 32 * s]], "#fffdf6", 2.6 * s);
      oval(g, x, y - 41 * s, 15 * s, 15 * s, "#1b153018");
      oval(g, x, y - 42 * s, 15 * s, 15 * s, a);
      for (let r = 11; r > 1; r -= 4) { g.strokeStyle = b; g.lineWidth = 2 * s; g.beginPath(); g.arc(x, y - 42 * s, r * s, .5, 5.4); g.stroke(); }
      oval(g, x - 6 * s, y - 49 * s, 3.4 * s, 2 * s, "#ffffffaa");
      shape(g, [[x - 5 * s, y - 24 * s], [x, y - 27 * s], [x - 5 * s, y - 30 * s]], a); shape(g, [[x + 5 * s, y - 24 * s], [x, y - 27 * s], [x + 5 * s, y - 30 * s]], a);
    });
  }
  function cupcake(g, x, y, wrap, top) {
    ink(g, g => {
      oval(g, x, y + .6, 7, 1.6, "#c76a9a2e");
      shape(g, [[x - 5.5, y - 7], [x + 5.5, y - 7], [x + 4, y], [x - 4, y]], wrap);
      [-2.4, 0, 2.4].forEach(dx => line(g, [[x + dx * 1.2, y - 6.4], [x + dx, y - .6]], "#ffffff88", .7));
      oval(g, x, y - 8, 7, 3.2, top); oval(g, x, y - 11, 5, 2.8, "#fff6fb"); oval(g, x, y - 13.6, 3, 2.2, top);
      oval(g, x, y - 16.4, 1.6, 1.6, "#e8576b");
    });
  }
  function crystal(g, x, y, s, colour, light) {
    ink(g, g => {
      glow(g, x, y - 5 * s, 12 * s, colour + "66");
      shape(g, [[x - 5 * s, y], [x - 3 * s, y - 8 * s], [x - 1 * s, y]], colour);
      shape(g, [[x - 2 * s, y], [x + .5 * s, y - 13 * s], [x + 3 * s, y]], light);
      shape(g, [[x + .5 * s, y - 13 * s], [x + 3 * s, y], [x + 1 * s, y]], colour);
      shape(g, [[x + 2 * s, y], [x + 4.5 * s, y - 7 * s], [x + 6 * s, y]], colour);
    });
  }
  // The strip along the bottom, in front of everything. It's the same kind of thing all
  // along a place, so it's drawn as one long piece and slides past a little faster.
  function frontStrip(g, look, w) {
    const at = i => ((i * 97 + 31) % w);
    if (look.grass) {
      for (let i = 0; i < w / 7; i++) {
        const x = at(i) + (i % 3), tall = 4 + (i * 7) % 7, c = look.grass[i % 2];
        line(g, [[x, H + 1], [x - 2, H - tall]], c, 1.4);
        line(g, [[x + 2, H + 1], [x + 3, H - tall * .8]], c, 1.2);
        line(g, [[x + 4, H + 1], [x + 3, H - tall * .6]], c, 1.1);
        if (look.bloom && i % 5 === 0) { oval(g, x - 2, H - tall - 1, 1.6, 1.6, look.bloom[i % look.bloom.length]); oval(g, x - 2, H - tall - 1, .6, .6, "#ffe39a"); }
      }
    }
    if (look.sand) {
      g.fillStyle = look.sand[1];
      g.beginPath(); g.moveTo(0, H);
      for (let x = 0; x <= w; x += 8) g.lineTo(x, H - 4 - Math.sin(x / 23) * 2.4 - Math.sin(x / 7) * .8);
      g.lineTo(w, H); g.closePath(); g.fill();
      g.fillStyle = look.sand[0];
      g.beginPath(); g.moveTo(0, H);
      for (let x = 0; x <= w; x += 8) g.lineTo(x, H - 2.6 - Math.sin(x / 23) * 2 - Math.sin(x / 9) * .6);
      g.lineTo(w, H); g.closePath(); g.fill();
      if (look.shells) for (let i = 0; i < w / 50; i++) oval(g, at(i * 3), H - 3, 1.8, 1.3, look.shells[i % 2]);
      if (look.weed) for (let i = 0; i < w / 40; i++) {
        const x = at(i * 5), tall = 9 + (i * 5) % 8;
        line(g, [[x, H], [x - 2, H - tall * .5], [x + 1, H - tall]], look.weed[0], 2.2);
        line(g, [[x, H], [x - 2, H - tall * .5], [x + 1, H - tall]], look.weed[1], 1);
      }
    }
    if (look.snow) {
      g.fillStyle = look.snow[1];
      g.beginPath(); g.moveTo(0, H);
      for (let x = 0; x <= w; x += 6) g.lineTo(x, H - 5 - Math.abs(Math.sin(x / 31)) * 4);
      g.lineTo(w, H); g.closePath(); g.fill();
      g.fillStyle = look.snow[0];
      g.beginPath(); g.moveTo(0, H);
      for (let x = 0; x <= w; x += 6) g.lineTo(x, H - 3.4 - Math.abs(Math.sin(x / 31)) * 3.4);
      g.lineTo(w, H); g.closePath(); g.fill();
    }
    if (look.sprinkles) {
      box(g, 0, H - 4, w, 4, 0, look.icing);
      for (let i = 0; i < w / 14; i++) oval(g, i * 14 + 4, H - 4, 4, 2 + (i * 7) % 3, look.icing);
      for (let i = 0; i < w / 9; i++) box(g, at(i), H - 3 + (i % 3), 3, 1, .5, look.sprinkles[i % look.sprinkles.length]);
    }
    if (look.rocks) {
      for (let i = 0; i < w / 30; i++) {
        const x = at(i * 2), s = .8 + (i * 3) % 5 * .2;
        oval(g, x, H - 1, 7 * s, 4 * s, look.rocks[0]);
        oval(g, x - 1.4 * s, H - 2.6 * s, 3 * s, 1.6 * s, look.rocks[1]);
      }
    }
  }

  // Where a pal can sit in each place: [x, how deep on the ground from 0 to 1].
  const SEATS = {
    park: [[104, .27], [218, .27]],
    wedding: [[102, .29], [218, .29]],
    beach: [[119, .43], [232, .27]],
    night: [[128, .37], [194, .37]],
    snowy: [[104, .27], [220, .27]],
    candy: [[126, .27], [196, .27]],
    space: [[118, .59], [278, .72]],
    sea: [[112, .59], [232, .72]],
    petpark: [[70, .39]],
    museum: [[86, MUSEUM_SEAT_DEEP], [234, MUSEUM_SEAT_DEEP]],
    // 🎭 The third thing in a row is the part a pal plays while it sits there (partAt): it goes on its name tag.
    court: [[COURT_JUDGE, COURT_DEEP.judge, "⚖️ Judge"], [COURT_WITNESS, COURT_DEEP.witnessSeat, "🙋 Witness"], [256, COURT_DEEP.jurySeat, "👀 Jury"], [294, COURT_DEEP.jurySeat, "👀 Jury"],
            ...COURT_TABLES.map(x => [x, COURT_DEEP.lawyerSeat, "💼 Lawyer"])],
    pizza: [...PIZZA_CHEFS.map((x, i) => [x, PIZZA_DEEP.chef, i ? "🧾 Waiter" : "👩‍🍳 Chef"]), ...PIZZA_TABLES.flatMap(x => [-19, 19].map(dx => [x + dx, PIZZA_DEEP.seat, "🍽️ Customer"])),
            [290, PIZZA_DEEP.scooter, "🛵 Delivery"]],
    school: [[SCHOOL_TEACHER, SCHOOL_DEEP.teacher, "🍎 Teacher"], ...SCHOOL_BACK.map(x => [x, SCHOOL_DEEP.backSeat, "🎒 Pupil"]), ...SCHOOL_FRONT.map(x => [x, SCHOOL_DEEP.frontSeat, "🎒 Pupil"])],
    doctor: [[DOC_DESK, DOC_DEEP.doctor, "🩺 Doctor"], [DOC_BED, DOC_DEEP.bed, "🤒 Patient"], [196, DOC_DEEP.nurse, "💉 Nurse"], [52, DOC_DEEP.wait, "⏳ Waiting"], [88, DOC_DEEP.wait, "⏳ Waiting"]],
    workshop: [[SANTA_X, SANTA_DEEP.santa, "🎅 Santa"], ...ELF_SEATS.map(x => [x, SANTA_DEEP.elf, "🧝 Elf"]), [SLEIGH_X, SANTA_DEEP.sleighSeat, "🦌 Sleigh driver"]],
    market: [], street: [], artpark: [],
    village: [], cavern: [], funpark: [],
    home: [], isle: [],
  };
  // Things to play with: [x, depth, how tall the clickable part is, what it does].
  const TOYS = {
    park: [[160, .27, 50, "splash"], [262, .37, 30, "bounce"], [34, .27, 70, "apples"]],
    wedding: [[160, .31, 80, "bells"], [44, .31, 40, "cake"], [268, .27, 60, "petals"]],
    beach: [[176, .4, 40, "sand"], [30, .27, 80, "coconut"], [72, .62, 26, "bounce"]],
    night: [[160, .27, 50, "sparks"], [216, .27, 50, "fireflies"], [262, .34, 34, "stars"]],
    snowy: [[160, .27, 60, "snow"], [28, .27, 60, "snow"], [268, .43, 30, "bounce"]],
    candy: [[160, .27, 40, "bounce"], [34, .27, 70, "candy"], [286, .27, 70, "candy"]],
    space: [[40, .27, 70, "rocket"], [204, .37, 30, "bounce"], [160, .82, 40, "stars"]],
    sea: [[160, .32, 34, "bubbles"], [92, .64, 36, "bubbles"], [300, .59, 34, "bubbles"]],
    petpark: [[122, .18, 40, "hoop"], [233, .65, 22, "fetch"], [160, .68, 16, "splash"]],
    museum: [],
    court: [[GAVEL_X, COURT_DEEP.bench, 44, "gavel"], [CASE_BOARD, .1, 72, "case"]],
    pizza: [[PIZZA_BOARD, .1, 72, "order"], [PIZZA_OVEN, .1, 64, "oven"]],
    school: [[SCHOOL_BOARD, .02, 64, "lesson"], [SCHOOL_BELL, .1, 72, "schoolbell"]],
    doctor: [[DOC_CHART, .1, 72, "checkup"], [DOC_BOX, .1, 72, "plaster"]],
    workshop: [[WISH_BOARD, .1, 72, "wish"], [SLEIGH_BELLS, SANTA_DEEP.sleigh, 30, "sleigh"]],
    market: [], street: [], artpark: [],
    village: [], cavern: [], funpark: [],
    home: [], isle: [],
  };
  // The gems: [x, depth]. There are three in each place, the same as HANG_FINDS.
  const GEMS = {
    park: [[70, .72], [168, .85], [304, .56]], wedding: [[22, .62], [160, .82], [300, .75]], beach: [[130, .82], [230, .59], [20, .75]],
    night: [[50, .69], [150, .82], [300, .62]], snowy: [[60, .78], [190, .62], [305, .82]], candy: [[90, .69], [240, .82], [20, .56]],
    space: [[80, .75], [240, .56], [310, .82]], sea: [[70, .74], [196, .59], [304, .83]],
    petpark: [[112, .9], [196, .92], [312, .62]], museum: [], market: [], street: [], artpark: [], court: [], pizza: [], school: [], doctor: [], workshop: [], village: [], cavern: [], funpark: [], home: [], isle: [],
  };
  // ❄️ The same spots as TREE_X, SNOWMAN_X and SNOWMAN_DEEP in pixel.py.
  const VILLAGE_TREE_X = 92, SNOWMAN_X = 238, SNOWMAN_DEEP = .49, SNOWMAN_REACH = 46;
  // 🖼️ The class mural board: high on the left of the Park, above the cottage and
  // tree tops, so it never covers a bench, the fountain, a chest or a gem.
  const MURAL = {x: 8, y: 8, w: 80, h: 48, cell: 2};
  // Where ornaments hang on the class tree, as many as TREE_MAX, filled in an order that spreads them out.
  const ORNAMENT_SLOTS = [[52, [-5, 5]], [64, [-10, 0, 10]], [76, [-15, -5, 5, 15]], [88, [-20, -10, 0, 10, 20]],
                          [100, [-20, -12, -4, 4, 12, 20]], [112, [-28, -20, -12, -4, 4, 12, 20, 28]]].flatMap(([y, xs]) => xs.map(dx => [dx, y]));
  const ORNAMENT_ORDER = ORNAMENT_SLOTS.map((_, i) => i * 11 % ORNAMENT_SLOTS.length);
  const PLACE_ICON = {isle: "🏝️", home: "🏠", park: "🌳", wedding: "💒", beach: "🏖️", night: "🌙", snowy: "⛄", candy: "🍭", space: "🚀", sea: "🌊", petpark: "🐾", market: "🛍️", museum: "🏛️", village: "❄️", funpark: "🎡", cavern: "💎", street: "🛍️", artpark: "🎨", court: "⚖️", pizza: "🍕", school: "🏫", doctor: "🩺", workshop: "🎅"};
  const PLACE_LABEL = {isle: "Island", home: "Home", park: "Park", wedding: "Wedding", beach: "Beach", night: "Night", snowy: "Snowy hill", candy: "Candy land", space: "Outer space", sea: "Under the sea", petpark: "Pet Park", market: "Market Street", street: "Market Street", artpark: "Art Park", court: "Court room", pizza: "Pizza place", school: "School", doctor: "Pal doctor", workshop: "Santa's workshop", museum: "Museum", village: "Snow Village", funpark: "Fun Park", cavern: "Crystal cave"};
  const seatFeet = deep => PalStage.groundOf({y: deep});
  const placeAt = (places, x) => { const i = Math.floor(x / W); return places[i] ? {scene: places[i], left: i * W} : null; };
  /** The seat at a spot in the world (the furniture counts as well as the ground in front of it). */
  function seatAt(places, x, y) {
    const at = placeAt(places, x);
    const hit = at && SEATS[at.scene].find(([sx, deep]) => Math.abs(x - at.left - sx) < 22 && y > seatFeet(deep) - 34 && y < seatFeet(deep) + 9);
    return hit ? {x: at.left + hit[0], y: hit[1], part: hit[2] || ""} : null;
  }
  /** 🎭 The part a pal plays sitting at this spot (x in the world, how deep): "👩‍🍳 Chef", or "". */
  function partAt(places, x, deep) {
    const at = placeAt(places, x);
    const near = at ? SEATS[at.scene].filter(([sx, d, part]) => part && Math.abs(x - at.left - sx) < 22 && Math.abs(deep - d) < .05) : [];
    return near.length ? near.sort((a, b) => Math.abs(x - at.left - a[0]) - Math.abs(x - at.left - b[0]))[0][2] : "";
  }
  /** The toy at a spot in the world. */
  function toyAt(places, x, y) {
    const at = placeAt(places, x);
    const hit = at && TOYS[at.scene].find(([tx, deep, tall]) => Math.abs(x - at.left - tx) < 24 && y > seatFeet(deep) - tall && y < seatFeet(deep) + 9);
    return hit ? {x: at.left + hit[0], y: hit[1], fx: hit[3]} : null;
  }
  /** Every toy outside, for 🔧 finding the nearest one. */
  const toysOf = places => places.flatMap((place, i) => (TOYS[place] || []).map(([x, y, , fx]) => ({x: i * W + x, y, fx, place})));
  /** The key of a gem this pal is standing on and hasn't got yet. */
  function gemAt(places, x, deep, found) {
    const at = placeAt(places, x);
    if (!at) return null;
    const i = GEMS[at.scene].findIndex(([gx, gd], n) => !found.has(at.scene + n) && Math.abs(x - at.left - gx) < 18 && Math.abs(deep - gd) < .16);
    return i < 0 ? null : at.scene + i;
  }
  /** ❄️ The index of one of today's 🎁 presents this pal is standing on and hasn't found. */
  function presentAt(places, x, deep, presents) {
    const at = placeAt(places, x);
    return at ? (presents || []).findIndex(p => p.place === at.scene && !p.found && Math.abs(x - at.left - p.x) < 16 && Math.abs(deep - p.deep) < .16) : -1;
  }
  /** 🐞 The index (in the list) of an uncaught wild bug this pal is standing by, or -1. */
  function wildAt(places, x, deep, wild) {
    const at = placeAt(places, x);
    return at ? (wild || []).findIndex(b => b.place === at.scene && !b.caught && Math.abs(x - at.left - b.x) < 20 && Math.abs(deep - b.deep) < .18) : -1;
  }
  /** "tree" or "snowman", for a click or a pal near one of them in the Snow Village. */
  function villageAt(places, x, y) {
    const at = placeAt(places, x);
    if (!at || at.scene !== "village") return null;
    const dx = x - at.left;
    if (Math.abs(dx - SNOWMAN_X) < 26 && y > 96 && y < seatFeet(SNOWMAN_DEEP) + 12) return {what: "snowman", x: at.left + SNOWMAN_X, y: SNOWMAN_DEEP};
    if (Math.abs(dx - VILLAGE_TREE_X) < 34 && y > 30 && y < seatFeet(.34) + 6) return {what: "tree", x: at.left + VILLAGE_TREE_X, y: .31};
    return null;
  }
  /** 🪨 What a click at the cave door or in the Crystal cave landed on. */
  function caveAt(places, x, y) {
    const at = placeAt(places, x), dx = at ? x - at.left : 0;
    if (at && at.scene === "night" && Math.abs(dx - CAVE_DOOR) < 18 && y > 80 && y < 119) return {what: "door", x: at.left + CAVE_DOOR, y: .3};
    if (!at || at.scene !== "cavern") return null;
    if (Math.abs(dx - CAVE_BIG) < 20 && y > 70 && y < 128) return {what: "crystal", x: at.left + CAVE_BIG, y: .42};
    const n = CAVE_CRYSTALS.findIndex(([cx]) => Math.abs(dx - cx) < 12);
    return n >= 0 && y > 96 && y < 119 ? {what: "note", n, x: at.left + CAVE_CRYSTALS[n][0], y: .2} : null;
  }
  /** The 🧰 chest this pal is standing at and hasn't opened today. The chests come from the server. */
  function chestAt(places, x, deep, chests) {
    const at = placeAt(places, x);
    return (at && (chests || []).find(c => c.place === at.scene && !c.open && Math.abs(x - at.left - c.x) < 28 && Math.abs(deep - c.deep) < .2)) || null;     // 28: a pal stops beside it, not on it
  }
  /** 🏛️ What a click in the Museum landed on: {slot} for a frame on the wall, {easel: true}, or null. */
  function museumAt(places, x, y) {
    const at = placeAt(places, x);
    if (!at || at.scene !== "museum") return null;
    const dx = x - at.left, slot = MUSEUM_SPOTS.findIndex(c => Math.abs(dx - c) <= 20);
    if (slot >= 0 && y >= MUSEUM_FRAME_TOP - 2 && y <= MUSEUM_FRAME_TOP + 38) return {slot};
    if (Math.abs(dx - EASEL_X) < 17 && y > EASEL_FEET - 50 && y < EASEL_FEET + 6) return {easel: true, x: at.left + EASEL_X - 22, y: EASEL_DEEP};
    return null;
  }
  // The frames on the Museum's wall, as one picture: made again only when a painting changes.
  const museumArt = {key: null, cv: null};
  function museumWall(wall) {
    const key = JSON.stringify((wall || []).map(w => [w.key, w.frame, w.art, !!w.fav, !!w.theme]));
    if (museumArt.key === key) return museumArt.cv;
    const cv = document.createElement("canvas");
    cv.width = W; cv.height = 80;
    const g = cv.getContext("2d");
    MUSEUM_SPOTS.forEach((x, i) => {
      const w = (wall || [])[i], left = x - 19, top = MUSEUM_FRAME_TOP;
      g.fillStyle = "#5a463040"; g.fillRect(left + 1, top + 2, 38, 30);      // its shadow on the wall
      if (w) {
        g.imageSmoothingEnabled = false; g.drawImage(paintingPicture(w, 1), left, top, 38, 30);
        if (w.theme) {      // 🌟 for this week's theme: a blue star badge on the top-left corner
          oval(g, left + 3, top + 3, 4.6, 4.6, "#1b1530"); oval(g, left + 3, top + 3, 3.8, 3.8, "#5b8def");
          g.fillStyle = "#ffffff"; g.font = "bold 5px sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("★", left + 3, top + 3.3);
        }
        if (w.fav) {        // 🌟 a class favourite: a gold rosette with ribbons on the frame's corner
          const rx = left + 35, ry = top + 2;
          g.fillStyle = "#e8294f"; g.beginPath(); g.moveTo(rx - 3, ry + 2); g.lineTo(rx - 5, ry + 10); g.lineTo(rx - 1, ry + 7); g.closePath(); g.fill();
          g.beginPath(); g.moveTo(rx + 1, ry + 2); g.lineTo(rx + 3, ry + 10); g.lineTo(rx - 1, ry + 7); g.closePath(); g.fill();
          oval(g, rx - 1, ry + 1, 4.6, 4.6, "#c9962c"); oval(g, rx - 1, ry + 1, 3.6, 3.6, "#ffd23f");
          g.fillStyle = "#fff6c8"; g.font = "bold 5px sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("★", rx - 1, ry + 1.3);
        }
        return;
      }
      // an empty frame, waiting for a painting
      g.fillStyle = "#c9b48e"; g.fillRect(left, top, 38, 30);
      g.fillStyle = "#f3ead8"; g.fillRect(left + 2, top + 2, 34, 26);
      g.fillStyle = "#d8c8a8"; g.fillRect(x - 4, top + 14, 8, 2); g.fillRect(x - 1, top + 11, 2, 8);
    });
    museumArt.key = key; museumArt.cv = cv;
    return cv;
  }
  /** 🛒 The stall a click in the Market or on Market Street landed on: {slot, x} (0 to 7, and where
   * to stand), or null. The ground in front of a stall is for walking, so only the stall itself counts. */
  function marketAt(places, x, y) {
    const at = placeAt(places, x);
    if (!at || !(at.scene in MARKET_FIRST) || y < STALL_TOP - 20 || y >= STALL_FEET) return null;
    const slot = MARKET_SPOTS.findIndex(c => Math.abs(x - at.left - c) <= STALL_HALF + 2);
    return slot < 0 ? null : {slot: MARKET_FIRST[at.scene] + slot, x: at.left + MARKET_SPOTS[slot]};
  }
  /** 🎨 The easel in Art Park a click landed on: where to stand to paint at it, or null. */
  function artEaselAt(places, x, y) {
    const at = placeAt(places, x);
    if (!at || at.scene !== "artpark") return null;
    const hit = ART_EASELS.find(([ex, deep]) => Math.abs(x - at.left - ex) < 17 && y > seatFeet(deep) - 50 && y < seatFeet(deep) + 6);
    return hit ? {x: at.left + hit[0] - 22, y: hit[1]} : null;
  }
  // Who sells at each stall, and what's on its counter, as one picture for each place: made again only when they change.
  const marketArt = {};
  function marketWares(all, scene) {
    const stalls = (all || []).slice(MARKET_FIRST[scene], MARKET_FIRST[scene] + MARKET_SPOTS.length);
    const snowy = marketSnowy(), key = JSON.stringify([stalls, snowy]), art = marketArt[scene] || (marketArt[scene] = {key: null, cv: null});
    if (art.key === key) return art.cv;
    const cv = document.createElement("canvas");
    cv.width = W; cv.height = STALL_FEET;
    const g = cv.getContext("2d");
    g.imageSmoothingEnabled = false;
    MARKET_SPOTS.forEach((x, i) => {
      const s = stalls[i];
      if (snowy) snowCap(g, x);       // ❄️ snow on every roof while the Snow Village is open
      if (!s) return;     // the name over the stall is drawn sharp, on top (stallSigns)
      stallLook(g, x, s.look);
      // up to three things on the counter: one or two are drawn bigger than three. Whole
      // pixels a square when they fit, so a drawing stays sharp.
      const most = [24, 20, 14][s.things.length - 1] || 14, spots = [[0], [-11, 11], [-15, 0, 15]][s.things.length - 1] || [];
      s.things.forEach((t, n) => {
        if (spots[n] === undefined) return;
        const img = PalStage.madePicture(t.art, 1), big = Math.max(img.width, img.height);
        const fit = big <= most ? Math.floor(most / big) : most / big;
        const w = Math.max(1, Math.round(img.width * fit)), h = Math.max(1, Math.round(img.height * fit));
        g.drawImage(img, Math.round(x + spots[n] - w / 2), COUNTER_TOP - h, w, h);
      });
    });
    art.key = key; art.cv = cv;
    return cv;
  }
  // 🎨 A seller's own stall: their roof colours and decorations, over the stall in the scenery.
  const STALL_AWNING_COLOURS = () => (typeof S !== "undefined" && S && S.hang && S.hang.stall_awnings) || [];
  // ❄️ Market Street in winter: snow on the stall roofs, and snow falling (still in 🌿 Calm).
  const marketSnowy = () => typeof S !== "undefined" && !!(S && S.hang && S.hang.winter && S.hang.winter.on);
  function snowCap(g, x) {
    const left = x - STALL_HALF - 3, wide = STALL_HALF * 2 + 6;
    box(g, left, STALL_TOP - 8, wide, 3, 1.2, "#ffffff");
    for (let k = 0; k < 6; k++) oval(g, left + 4 + k * (wide - 8) / 5, STALL_TOP - 8, 3.2, 1.8, "#ffffff");
  }
  function marketSnowFall(g, x0, now) {
    const still = typeof PalStage !== "undefined" && PalStage.calm;
    g.fillStyle = "#ffffffcc";
    for (let i = 0; i < 36; i++) {
      const fall = still ? 0 : now / (40 + i % 5 * 9);
      const x = x0 + ((i * 53 + Math.sin(fall / 30 + i) * 6) % W + W) % W, y = ((i * 37 + fall) % STALL_FEET);
      g.fillRect(Math.round(x), Math.round(y), i % 3 ? 1 : 2, i % 3 ? 1 : 2);
    }
  }
  function stallLook(g, x, look) {
    if (!look) return;
    const left = x - STALL_HALF, wide = STALL_HALF * 2, stripe = wide / 6;
    const colours = look.awning !== null && look.awning !== undefined && STALL_AWNING_COLOURS()[look.awning];
    if (colours) {
      const [, a, b] = colours;
      box(g, left - 3, STALL_TOP - 5, wide + 6, 3, 1, a);
      for (let i = 0; i < 6; i++) box(g, left + i * stripe, STALL_TOP - 2, stripe, 7, 0, i % 2 ? b : a);
      for (let i = 0; i < 6; i++) oval(g, left + i * stripe + stripe / 2, STALL_TOP + 5, stripe / 2, 2.6, i % 2 ? b : a);
    }
    const deco = look.deco;
    // Everything goes on the stall itself: the seller's sign covers the space over the roof.
    if (deco === "balloons") [[-17, "#e8294f", 13], [-11, "#ffd23f", 16], [11, "#2f6fe4", 16], [17, "#4cc35a", 13]].forEach(([dx, c, dy]) => {     // tied to the counter's corners
      const bx = x + dx, by = STALL_TOP + dy, tie = x + Math.sign(dx) * (STALL_HALF - 5);
      line(g, [[bx, by + 4], [tie, COUNTER_TOP]], "#5a5470", .5);
      oval(g, bx, by, 3, 3.8, c); oval(g, bx - 1, by - 1.4, .8, 1.1, "#ffffffaa");
    });
    if (deco === "lights") for (let i = 0; i <= 8; i++) {
      const lx = left + i * wide / 8, ly = STALL_TOP + 8 + Math.sin(i / 8 * Math.PI) * 2.5;
      oval(g, lx, ly, 1.3, 1.3, ["#ffd23f", "#e8294f", "#4cc35a", "#7ab8ff"][i % 4]);
    }
    if (deco === "flowers" || deco === "plants") [-1, 1].forEach(side => {
      const px = x + side * (STALL_HALF + 6), py = STALL_FEET;
      box(g, px - 4, py - 7, 8, 7, 1.2, "#c96f4a"); box(g, px - 4.6, py - 8, 9.2, 2, .6, "#e08a62");
      if (deco === "plants") { oval(g, px, py - 13, 5, 6, "#3f8f63"); oval(g, px - 3, py - 11, 3, 4, "#4f9f6c"); oval(g, px + 3, py - 12, 3, 4, "#6fb583"); }
      else [[-2.5, -11, "#ff8fc7"], [2.5, -12, "#ffd23f"], [0, -15, "#e8294f"]].forEach(([dx, dy, c]) => {
        line(g, [[px + dx, py - 8], [px + dx, py + dy + 2]], "#3f8f63", .8);
        oval(g, px + dx, py + dy, 2, 2, c); oval(g, px + dx, py + dy, .7, .7, "#fff3a8");
      });
    });
    if (deco === "stars") [[-16, 14], [0, 12], [16, 14]].forEach(([dx, dy]) => {
      const sx = x + dx, sy = STALL_TOP + dy, pts = [];
      for (let k = 0; k < 10; k++) { const r = k % 2 ? 1.5 : 3.6, t = -Math.PI / 2 + k * Math.PI / 5; pts.push([sx + Math.cos(t) * r, sy + Math.sin(t) * r]); }
      g.fillStyle = "#ffd23f"; g.beginPath(); pts.forEach(([px, py], k) => k ? g.lineTo(px, py) : g.moveTo(px, py)); g.closePath(); g.fill();
    });
    if (deco === "hearts") [[-15, 15], [15, 15], [0, 11]].forEach(([dx, dy]) => {
      const hx = x + dx, hy = STALL_TOP + dy;
      oval(g, hx - 1.4, hy, 1.7, 1.7, "#ff5f9a"); oval(g, hx + 1.4, hy, 1.7, 1.7, "#ff5f9a");
      g.fillStyle = "#ff5f9a"; g.beginPath(); g.moveTo(hx - 3, hy + .4); g.lineTo(hx + 3, hy + .4); g.lineTo(hx, hy + 4); g.closePath(); g.fill();
    });
    if (deco === "snow") {         // 🧊 Snowy: a fat white roof, icicles along the front, and a little snowman by the counter
      box(g, x - STALL_HALF - 4, STALL_TOP - 9, STALL_HALF * 2 + 8, 4, 1.5, "#ffffff");
      for (let i = 0; i < 9; i++) { const ix = x - STALL_HALF + 2 + i * (STALL_HALF * 2 - 4) / 8; g.fillStyle = "#cfeeff"; g.beginPath(); g.moveTo(ix - 1.4, STALL_TOP + 7); g.lineTo(ix + 1.4, STALL_TOP + 7); g.lineTo(ix, STALL_TOP + 11 + i % 3 * 2); g.closePath(); g.fill(); }
      const sx = x + STALL_HALF + 7, sy = STALL_FEET;
      oval(g, sx, sy - 5, 5, 5, "#ffffff"); oval(g, sx, sy - 13, 3.6, 3.6, "#ffffff");
      oval(g, sx - 1.2, sy - 14, .6, .6, "#1b1530"); oval(g, sx + 1.2, sy - 14, .6, .6, "#1b1530"); box(g, sx, sy - 13, 2.4, 1, 0, "#ff9a3c");
    }
    if (deco === "flags") for (let i = 0; i < 7; i++) {      // a row of little pennants hanging under the roof
      const fx = x - STALL_HALF + 4 + i * (wide - 8) / 6, fy = STALL_TOP + 8;
      g.fillStyle = ["#e8294f", "#ffd23f", "#2f6fe4", "#4cc35a"][i % 4]; g.beginPath(); g.moveTo(fx - 2.4, fy); g.lineTo(fx + 2.4, fy); g.lineTo(fx, fy + 5); g.closePath(); g.fill();
    }
  }
  const BOARD_SIGNS = [["court", CASE_BOARD, "📜 Click for a case"], ["pizza", PIZZA_BOARD, "🍕 Click for an order"], ["school", SCHOOL_BOARD, "📚 Click for a lesson"],
                       ["doctor", DOC_CHART, "🩺 Click for a check-up"], ["workshop", WISH_BOARD, "🎁 Click for a wish"]];
  // 🏷️ The names of some places, on big signs: drawn sharp (step 7) so they are easy to read.
  const TITLE_SIGNS = {museum: [160, "🏛️ MUSEUM", 13, 7], petpark: [161, "🐾 PET PARK", 72, 8], market: [160, "🛍️ MARKET STREET", 4, 7],
                       street: [160, "🛍️ MARKET STREET", 4, 7], artpark: [160, "🎨 ART PARK", 8, 7], court: [160, "⚖️ COURT ROOM", 14, 7],
                       pizza: [160, "🍕 PIZZA PLACE", 12, 7], school: [160, "🏫 SCHOOL", 12, 7], doctor: [160, "🩺 PAL DOCTOR", 12, 7], workshop: [160, "🎅 SANTA'S WORKSHOP", 12, 7]};     // 🛍️ one street, its name on each half like a real street
  // 🛒 The name over each stall, drawn at the screen's own sharpness (step 7) so it is easy to read.
  function stallSigns(g, places, all, cam, mine) {
    for (const scene in MARKET_FIRST) {
      const at = places.indexOf(scene);
      if (at < 0 || Math.abs(at * W - cam) >= W) continue;
      const stalls = (all || []).slice(MARKET_FIRST[scene], MARKET_FIRST[scene] + MARKET_SPOTS.length);
      MARKET_SPOTS.forEach((x, i) => {
        const sx = at * W - cam + x, s = stalls[i];
        if (sx < 12 || sx > W - 12) return;
        const who = s && (s.by.length > 9 ? s.by.slice(0, 8) + "…" : s.by), own = s && s.look && s.look.sign;     // 🪧 the seller's own sign, if they put one up
        const label = own ? (MARKET_FIRST[scene] + i === mine ? `⭐ ${own}` : own) : MARKET_FIRST[scene] + i === mine && s ? "⭐ Your stall" : s ? `${who}'s` : "Free stall";
        sign(g, sx, label, STALL_TOP - 19, !s ? 6 : label.length > 10 ? 6 : 7);
        if (s && s.sold_today) {       // 🏷️ a red ribbon: something sold here today
          g.font = "800 5px ui-rounded, Nunito, system-ui, sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
          const words = "Sold today!", wide = Math.ceil(g.measureText(words).width) + 6, tx = Math.round(sx - wide / 2), ty = STALL_TOP - 30;
          g.fillStyle = "#1b1530"; g.fillRect(tx - .6, ty - .6, wide + 1.2, 8.2);
          g.fillStyle = "#e8294f"; g.fillRect(tx, ty, wide, 7);
          g.fillStyle = "#ffffff"; g.fillText(words, sx, ty + 3.8);
        }
        // 🪙 a price tag on the counter under each thing, so you can see what things cost before you click
        const spots = s && [[0], [-11, 11], [-15, 0, 15]][s.things.length - 1];
        if (spots) s.things.forEach((t, n) => {
          if (spots[n] === undefined) return;
          const words = s.things.length > 2 ? `${t.price}` : `🪙${t.price}`;
          g.font = "800 5px ui-rounded, Nunito, system-ui, sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
          const wide = Math.ceil(g.measureText(words).width) + 4, tx = Math.round(sx + spots[n] - wide / 2), ty = COUNTER_TOP + 2;
          g.fillStyle = "#1b1530"; g.fillRect(tx, ty, wide + .6, 8.6);
          g.fillStyle = "#ffe98a"; g.fillRect(tx + .6, ty + .6, wide - .6, 7.4);
          g.fillStyle = "#1b1530"; g.fillText(words, tx + wide / 2 + .3, ty + 4.6);
        });
      });
    }
  }
  /** Whether a click landed on the class mural board in the Park. */
  function muralAt(places, x, y) {
    const at = placeAt(places, x);
    return !!at && at.scene === "park" && x - at.left >= MURAL.x - 6 && x - at.left <= MURAL.x + MURAL.w + 6
      && y >= MURAL.y - 6 && y <= MURAL.y + MURAL.h + 12;
  }
  // ---- Homes ---------------------------------------------------------------------------
  // A home is a row of rooms, one screen each, with open doorways between them. Each room
  // has a wall, a floor, what its kind has built in, and whatever its owner has put in it.
  // Everything is painted behind the pals.
  const WALLS = {w_cream: ["#fdf1d8", "#f5e3bf"], w_pink: ["#ffdce8", "#f9c6d8"], w_blue: ["#d3e9f8", "#b9d8f0"], w_night: ["#2f3a72", "#252f62"],
                 w_mint: ["#d8f3e6", "#c4ead8"], w_sky: ["#a9dcf2", "#a9dcf2"], w_sea: ["#7fc8e8", "#6cbbe0"], w_candy: ["#fff4f8", "#ffb3cc"],
                 w_attic: ["#c99a6b", "#bb8c5e"], w_castle: ["#b9b4c8", "#a7a1b9"], w_green: ["#d4ecc9", "#c3e2b6"], w_dots: ["#fff0f6", "#ffc9dc"],
                 w_hearts: ["#ffe3ec", "#ff8fb3"], w_bubble: ["#dff2fa", "#bfe3f3"], w_splat: ["#fffdf6", "#f1ecdf"], w_music: ["#efe6ff", "#e2d4fb"],
                 w_paws: ["#fff2dc", "#e9cfa6"], w_leaf: ["#9fd189", "#7fbd6a"], w_space: ["#151b45", "#0f1436"], w_sweets: ["#ffeef6", "#ffd6e6"],
                 w_star: ["#5b3fa0", "#4e3590"], w_rainbow: ["#fff4f8", "#ffe9a0"], w_stone: ["#8d8798", "#7b7588"], w_cave: ["#4a3a52", "#3d2f45"],
                 w_lab: ["#e6f4ef", "#cfe9e0"], w_curtain: ["#b8323f", "#962634"], w_aqua: ["#3f9fd0", "#2f8ec0"], w_bakery: ["#fff0f4", "#ffd6e2"],
                 w_wizard: ["#2a2160", "#231b52"], w_jungle: ["#7fc46b", "#5fa25a"]};
  const FLOORS = {f_wood: "#d9a86c", f_check: "#fffdf6", f_grass: "#a4d48d", f_cloud: "#dcecf8", f_carpet: "#b9a4e8", f_tile: "#bfe6f2",
                  f_sand: "#f1dca5", f_rainbow: "#ff9fb5", f_gold: "#f5cf5a", f_red: "#d84a55", f_ice: "#d6f0fb", f_stage: "#9a6a42",
                  f_moon: "#cfcfdc", f_candy: "#ffc9dc", f_diamond: "#c7ecf7", f_stone: "#9a94a6", f_crystal: "#6a5a8a", f_starry: "#3a2f80"};
  const paw = (g, x, y, c) => { oval(g, x, y, 3, 2.5, c); [[-3.2, -3.6], [-1.1, -5.2], [1.3, -5.2], [3.4, -3.6]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, 1.1, 1.4, c)); };
  const note = (g, x, y, c) => { oval(g, x, y, 3, 2.2, c); line(g, [[x + 2.6, y], [x + 2.6, y - 11], [x + 7, y - 8]], c, 1.4); };
  const lolly = (g, x, y, r, c) => { line(g, [[x, y], [x, y + r * 2.6]], "#fffdf6", 1.6); oval(g, x, y, r, r, c); oval(g, x, y, r * .62, r * .62, "#ffffff88"); oval(g, x, y, r * .3, r * .3, c); };
  // A room's back wall is drawn as if the floor started at FLOOR_TOP, then squeezed a little
  // so the floor really starts at ROOM_FLOOR: the ground is deeper than it once was, and the
  // back of it (PalStage.GROUND_TOP) has to be on the floor, not up the wall.
  const FLOOR_TOP = 112, ROOM_FLOOR = 96, WALL_K = ROOM_FLOOR / FLOOR_TOP, FISH_X = 140;
  // 🎨 Where a painting hangs at home: the top of its frame, from how far down the wall it is (0 to 1),
  // and the other way round, from a click at the middle of where it should go.
  const wallTop = level => 6 + Math.max(0, Math.min(1, level || 0)) * 54;
  const wallLevel = y => Math.round(Math.max(0, Math.min(1, (y - 15 - 6) / 54)) * 100) / 100;
  const HOUSE_W = 6, STAIRS_X = [272, 48];     // pixel.py HOUSE_W and STAIRS_X
  // ⛏️ pixel.py HOUSE_H, BASEMENT_STAIRS_X and DIG_X: the basement's screens come after the floors above.
  const HOUSE_H = 4, BASEMENT_STAIRS_X = 200, DIG_X = 60;
  /** pixel.py stairs_x: where the stairs between this floor and the one above it are. */
  const stairsX = floor => floor < 0 ? BASEMENT_STAIRS_X : STAIRS_X[floor % 2];
  // ⛏️ A little wooden stand that a find from the Basement sits on. Returns where its top is.
  function plinth(g, x, y) {
    oval(g, x, y, 13, 2, "#2c535222");
    box(g, x - 10, y - 9, 20, 9, 1, "#a9744f"); box(g, x - 12, y - 11, 24, 3, 1, "#c98a55");
    return y - 11;
  }
  const FURNITURE_ART = {
    rug(g, x, y) { oval(g, x, y, 30, 9, "#ff9fb5"); oval(g, x, y, 24, 6.6, "#ffd9e3"); oval(g, x, y, 14, 3.6, "#ff9fb5"); },
    plant(g, x, y) {
      oval(g, x, y, 8, 2, "#2c535226");
      [[-6, -20, -.5], [6, -21, .5], [0, -27, 0], [-3, -17, -.2], [4, -16, .3]].forEach(([dx, dy], i) => oval(g, x + dx, y + dy, 5, 7, i % 2 ? "#569f70" : "#3f8f63"));
      shape(g, [[x - 7, y - 11], [x + 7, y - 11], [x + 5, y], [x - 5, y]], "#d98a5c");
      box(g, x - 8, y - 13, 16, 3, 1, "#e8a070");
    },
    balloons(g, x, y) {
      [[-9, -52, "#ff8fa8"], [9, -55, "#7ab8ff"], [0, -64, "#ffd27a"]].forEach(([dx, dy, c]) => {
        line(g, [[x, y], [x + dx, y + dy + 8]], "#8a8a9a", .6);
        oval(g, x + dx, y + dy, 6.5, 8, c);
        oval(g, x + dx - 2, y + dy - 3, 1.6, 2.4, "#ffffffaa");
      });
      box(g, x - 3, y - 4, 6, 4, 1, "#b9a4e8");
    },
    lamp(g, x, y) {
      glow(g, x, y - 38, 24, "#ffe7a088");
      oval(g, x, y, 7, 2, "#8a6a4a");
      line(g, [[x, y], [x, y - 34]], "#8a6a4a", 1.8);
      shape(g, [[x - 10, y - 32], [x - 6, y - 46], [x + 6, y - 46], [x + 10, y - 32]], "#ffe39a");
    },
    teddy(g, x, y) {
      oval(g, x - 5, y - 21, 2.6, 2.6, "#b57d44"); oval(g, x + 5, y - 21, 2.6, 2.6, "#b57d44");
      oval(g, x, y - 7, 7.5, 7.5, "#c98f52"); oval(g, x, y - 17, 6.5, 6, "#c98f52");
      oval(g, x, y - 6, 4, 4.4, "#f0d2a8"); oval(g, x, y - 15.5, 2.8, 2.2, "#f0d2a8");
      oval(g, x - 2.4, y - 18.4, .9, .9, "#27324f"); oval(g, x + 2.4, y - 18.4, .9, .9, "#27324f");
      oval(g, x - 7, y - 1.5, 3, 2, "#b57d44"); oval(g, x + 7, y - 1.5, 3, 2, "#b57d44");
    },
    table(g, x, y) {
      oval(g, x, y, 17, 2.6, "#2c535222");
      [-13, 13].forEach(dx => line(g, [[x + dx, y], [x + dx, y - 14]], "#a87440", 2.2));
      box(g, x - 17, y - 18, 34, 5, 1.5, "#d99a5c");
      box(g, x - 4, y - 23, 8, 5, 1, "#8fd0c8"); oval(g, x, y - 26, 3, 3, "#ff8fa8");
    },
    petbed(g, x, y) {     // 🐾 pets at home curl up in it
      oval(g, x, y - 1, 17, 3, "#2c535222"); oval(g, x, y - 5, 17, 7, "#c97b5a"); oval(g, x, y - 6, 13, 4.5, "#ffe1b8");
      [[-6, -6], [0, -5], [6, -6]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, 1.4, 1.1, "#e8a58a"));
    },
    beanbag(g, x, y) { oval(g, x, y - 1, 15, 3, "#2c535222"); oval(g, x, y - 8, 15, 9, "#8fd0c8"); oval(g, x - 2, y - 12, 9.5, 5, "#aee3da"); },
    toybox(g, x, y) {
      oval(g, x - 5, y - 19, 5.5, 5.5, "#ff8fa8"); shape(g, [[x + 3, y - 16], [x + 9, y - 27], [x + 13, y - 16]], "#ffd27a");
      box(g, x - 15, y - 15, 30, 15, 2, "#7ab8ff"); box(g, x - 16, y - 18, 32, 5, 2, "#5a9be8");
      shape(g, [[x, y - 11], [x + 1.6, y - 7.6], [x + 5, y - 7.6], [x + 2.4, y - 5.4], [x + 3.4, y - 2], [x, y - 4], [x - 3.4, y - 2], [x - 2.4, y - 5.4], [x - 5, y - 7.6], [x - 1.6, y - 7.6]], "#ffe39a");
    },
    shelf(g, x, y) {
      box(g, x - 15, y - 48, 30, 48, 2, "#a9744a");
      [0, 1, 2].forEach(row => {
        box(g, x - 12, y - 45 + row * 15, 24, 12, 1, "#f5e3bf");
        ["#ff8fa8", "#7ab8ff", "#ffd27a", "#8fd0c8", "#b9a4e8"].forEach((c, i) => box(g, x - 11 + i * 4.4, y - 43 + row * 15 + (i + row) % 2 * 2, 3.6, 10 - (i + row) % 2 * 2, 0, c));
      });
    },
    bed(g, x, y) {
      oval(g, x, y, 27, 3, "#2c535222");
      box(g, x - 27, y - 29, 6, 29, 2, "#8a5f3c"); box(g, x - 24, y - 12, 49, 12, 2, "#a9744a");
      box(g, x - 23, y - 19, 47, 9, 3, "#fffdf6"); box(g, x - 21, y - 22, 13, 6, 3, "#ffd9e3");
      box(g, x - 6, y - 20, 30, 11, 3, "#b9a4e8"); box(g, x - 6, y - 20, 30, 3, 1.5, "#d6c8f4");
    },
    sofa(g, x, y) {
      oval(g, x, y, 27, 3, "#2c535222");
      box(g, x - 22, y - 26, 44, 16, 5, "#ff8fa8"); box(g, x - 24, y - 14, 48, 11, 4, "#ffa9bc");
      box(g, x - 27, y - 19, 8, 17, 3, "#f0718f"); box(g, x + 19, y - 19, 8, 17, 3, "#f0718f");
      box(g, x - 9, y - 21, 9, 8, 2, "#fff2c0");
    },
    tv(g, x, y) {
      box(g, x - 13, y - 10, 26, 10, 1, "#6d5560");
      box(g, x - 19, y - 33, 38, 23, 2, "#27324f"); box(g, x - 17, y - 31, 34, 19, 1, "#7fc8dc");
      oval(g, x + 9, y - 25, 3.4, 3.4, "#fff0b0"); shape(g, [[x - 17, y - 12], [x - 6, y - 23], [x + 3, y - 15], [x + 9, y - 19], [x + 17, y - 12]], "#62b083");
    },
    tank(g, x, y) {
      box(g, x - 15, y - 11, 30, 11, 1, "#8a6a4a");
      box(g, x - 17, y - 33, 34, 22, 2, "#d6f4f8"); box(g, x - 15, y - 29, 30, 16, 1, "#8ed6e0");
      line(g, [[x - 10, y - 13], [x - 11, y - 22]], "#3f8f63", 1.2); line(g, [[x + 11, y - 13], [x + 10, y - 20]], "#569f70", 1.2);
      [[-3, -22, "#ffa95c"], [6, -18, "#ff8fa8"]].forEach(([dx, dy, c]) => { oval(g, x + dx, y + dy, 3.2, 2, c); shape(g, [[x + dx + 2.5, y + dy], [x + dx + 6, y + dy - 2.4], [x + dx + 6, y + dy + 2.4]], c); });
    },
    disco(g, x, y) {
      line(g, [[x, y - 96], [x, y - 92]], "#8a8a9a", 1);
      oval(g, x, y - 84, 8.5, 8.5, "#c9c9e8");
      for (let i = 0; i < 9; i++) box(g, x - 7 + i % 3 * 5, y - 90 + Math.floor(i / 3) * 4.6, 3, 3, 0, ["#ffffff", "#ff9fb5", "#8fd0c8", "#ffd27a"][i % 4]);
    },
    cupcakes(g, x, y) {
      box(g, x - 12, y - 4, 24, 4, 1, "#fffdf6"); line(g, [[x, y - 4], [x, y]], "#c9c9e8", 1.4);
      [[-7, "#ff8fa8"], [0, "#8fd0c8"], [7, "#ffd27a"]].forEach(([dx, c], i) => {
        shape(g, [[x + dx - 4, y - 12 - i % 2 * 2], [x + dx + 4, y - 12 - i % 2 * 2], [x + dx + 3, y - 5], [x + dx - 3, y - 5]], "#e8a070");
        oval(g, x + dx, y - 14 - i % 2 * 2, 4.6, 3.4, c); oval(g, x + dx, y - 18 - i % 2 * 2, 1.4, 1.4, "#e8553f");
      });
    },
    flowers(g, x, y) {
      box(g, x - 18, y - 7, 36, 7, 2, "#a9744a"); box(g, x - 17, y - 9, 34, 4, 2, "#7a5434");
      [-13, -6, 1, 8, 14].forEach((dx, i) => {
        line(g, [[x + dx, y - 8], [x + dx, y - 18 - i % 2 * 4]], "#3f8f63", 1.2);
        oval(g, x + dx, y - 19 - i % 2 * 4, 3.2, 3.2, ["#ff8fa8", "#ffd27a", "#b9a4e8", "#ff9fb5", "#7ab8ff"][i]); oval(g, x + dx, y - 19 - i % 2 * 4, 1.2, 1.2, "#fff2c0");
      });
    },
    duck(g, x, y) {
      oval(g, x, y - 1, 9, 2, "#2c535222"); oval(g, x, y - 6, 8, 5.5, "#ffd93b"); oval(g, x + 4, y - 13, 4.6, 4.4, "#ffd93b");
      shape(g, [[x + 8, y - 13], [x + 13, y - 12], [x + 8, y - 11]], "#ffa95c"); oval(g, x + 5, y - 14.5, .9, .9, "#27324f"); oval(g, x - 3, y - 7, 3.4, 2.2, "#ffe77a");
    },
    tree(g, x, y) {
      shape(g, [[x - 9, y - 9], [x + 9, y - 9], [x + 7, y], [x - 7, y]], "#d98a5c"); box(g, x - 10, y - 11, 20, 3, 1, "#e8a070");
      line(g, [[x, y - 10], [x, y - 26]], "#8a5f3c", 3);
      [[0, -38, 12], [-9, -30, 9], [9, -30, 9]].forEach(([dx, dy, r], i) => oval(g, x + dx, y + dy, r, r * .9, i ? "#569f70" : "#62b083"));
      [[-6, -34], [5, -40], [8, -28], [-3, -27]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, 1.8, 1.8, "#e8553f"));
    },
    fridge(g, x, y) {
      box(g, x - 13, y - 50, 26, 50, 3, "#f5f2ff"); line(g, [[x - 13, y - 32], [x + 13, y - 32]], "#c9c9e8", 1.2);
      box(g, x + 7, y - 46, 2.4, 10, 1, "#a9a9c8"); box(g, x + 7, y - 28, 2.4, 14, 1, "#a9a9c8");
      oval(g, x - 6, y - 42, 2.4, 2.4, "#ff8fa8"); box(g, x - 9, y - 24, 7, 8, 1, "#ffe39a");
    },
    stove(g, x, y) {
      box(g, x - 15, y - 26, 30, 26, 2, "#fffdf6"); box(g, x - 11, y - 18, 22, 13, 2, "#27324f"); box(g, x - 9, y - 16, 18, 9, 1, "#ffa95c55");
      box(g, x - 15, y - 28, 30, 3, 1, "#c9c9e8"); [-8, 8].forEach(dx => oval(g, x + dx, y - 22, 3.4, 1.2, "#8a8a9a"));
      box(g, x + 1, y - 37, 13, 8, 2, "#ff8fa8"); line(g, [[x + 14, y - 34], [x + 19, y - 35]], "#27324f", 1.4);
    },
    wardrobe(g, x, y) {
      box(g, x - 17, y - 54, 34, 54, 2, "#b57d44"); box(g, x - 15, y - 51, 14, 45, 1, "#c98f52"); box(g, x + 1, y - 51, 14, 45, 1, "#c98f52");
      oval(g, x - 3, y - 28, 1.4, 1.4, "#ffd93b"); oval(g, x + 3, y - 28, 1.4, 1.4, "#ffd93b");
      box(g, x - 17, y - 57, 34, 4, 1, "#8a5f3c"); shape(g, [[x - 9, y - 61], [x - 2, y - 57], [x - 16, y - 57]], "#ff8fa8");
    },
    swing(g, x, y) {
      [-16, 16].forEach(dx => line(g, [[x + dx, y], [x + dx * .8, y - 52]], "#a9744a", 2.6));
      line(g, [[x - 14, y - 52], [x + 14, y - 52]], "#8a5f3c", 3);
      [-7, 7].forEach(dx => line(g, [[x + dx, y - 51], [x + dx, y - 14]], "#8a8a9a", .9));
      box(g, x - 10, y - 15, 20, 3.6, 1, "#ff8fa8");
    },
    chest(g, x, y) {
      oval(g, x, y, 16, 2.4, "#2c535222");
      box(g, x - 15, y - 16, 30, 16, 2, "#a9744a"); box(g, x - 16, y - 24, 32, 9, 4, "#8a5f3c");
      [-9, 9].forEach(dx => box(g, x + dx - 1.5, y - 24, 3, 24, 0, "#ffd27a")); box(g, x - 3, y - 15, 6, 6, 1, "#ffd93b");
      [[-6, -26], [0, -27], [6, -26], [-3, -28]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, 2.4, 1.6, "#ffe14a"));
    },
    drums(g, x, y) {
      oval(g, x, y - 2, 18, 3, "#2c535222");
      oval(g, x, y - 12, 11, 11, "#ff5f7a"); oval(g, x, y - 12, 8, 8, "#fffdf6");
      [[-15, -20], [15, -22]].forEach(([dx, dy]) => { line(g, [[x + dx, y], [x + dx, y + dy + 2]], "#8a8a9a", 1); box(g, x + dx - 6, y + dy, 12, 6, 2, "#7ab8ff"); oval(g, x + dx, y + dy, 6, 1.6, "#fffdf6"); });
      line(g, [[x + 21, y], [x + 21, y - 34]], "#8a8a9a", 1); oval(g, x + 21, y - 34, 8, 1.8, "#ffd93b");
    },
    telescope(g, x, y) {
      [-8, 0, 8].forEach(dx => line(g, [[x, y - 18], [x + dx, y]], "#8a5f3c", 1.6));
      g.save(); g.translate(x, y - 20); g.rotate(-.5);
      box(g, -12, -4, 26, 8, 3, "#7ab8ff"); box(g, 12, -5, 5, 10, 2, "#5a9be8"); box(g, -15, -3, 4, 6, 1, "#27324f");
      g.restore();
    },
    trampoline(g, x, y) {
      [-17, -6, 6, 17].forEach(dx => line(g, [[x + dx, y], [x + dx, y - 8]], "#8a8a9a", 1.4));
      oval(g, x, y - 9, 21, 4.6, "#5a9be8"); oval(g, x, y - 9, 17, 3.4, "#27324f");
    },
    bunkbed(g, x, y) {
      [-27, 25].forEach(dx => box(g, x + dx, y - 56, 4, 56, 1, "#8a5f3c"));
      [[-2, "#ff8fa8"], [-30, "#7ab8ff"]].forEach(([dy, c]) => {
        box(g, x - 24, y + dy - 10, 49, 8, 2, "#a9744a"); box(g, x - 23, y + dy - 16, 47, 7, 3, "#fffdf6");
        box(g, x - 21, y + dy - 18, 12, 5, 2, "#ffd9e3"); box(g, x - 6, y + dy - 17, 30, 9, 3, c);
      });
      [-44, -38].forEach(dy => line(g, [[x + 18, y + dy], [x + 25, y + dy]], "#8a5f3c", 1.2));
    },
    piano(g, x, y) {
      oval(g, x, y, 22, 2.6, "#2c535222");
      box(g, x - 22, y - 36, 44, 34, 2, "#27324f"); box(g, x - 20, y - 22, 40, 6, 1, "#fffdf6");
      for (let i = 0; i < 9; i++) box(g, x - 17 + i * 4.4, y - 22, 2, 3.6, 0, i % 3 === 2 ? "#fffdf6" : "#1b1530");
      [-17, 17].forEach(dx => box(g, x + dx - 2, y - 4, 4, 4, 0, "#1b1530"));
      oval(g, x - 8, y - 30, 2, 2.4, "#ffd27a"); line(g, [[x - 6.5, y - 30], [x - 6.5, y - 35]], "#ffd27a", 1);
    },
    fountain(g, x, y) {
      oval(g, x, y - 5, 22, 6, "#c9c9e8"); oval(g, x, y - 6, 18, 4, "#8ed6e0");
      box(g, x - 3, y - 24, 6, 18, 1, "#c9c9e8"); oval(g, x, y - 24, 9, 3, "#c9c9e8"); oval(g, x, y - 25, 7, 2, "#8ed6e0");
      line(g, [[x, y - 26], [x - 3, y - 36], [x - 9, y - 30]], "#bfeaf2", 1.4); line(g, [[x, y - 26], [x + 3, y - 36], [x + 9, y - 30]], "#bfeaf2", 1.4);
    },
    arcade(g, x, y) {
      box(g, x - 13, y - 52, 26, 52, 2, "#b9a4e8"); box(g, x - 13, y - 52, 26, 8, 2, "#ff5f7a");
      box(g, x - 10, y - 42, 20, 16, 1, "#27324f"); oval(g, x - 3, y - 35, 2, 2, "#ffd93b"); box(g, x + 2, y - 38, 4, 4, 0, "#8fd0c8");
      box(g, x - 13, y - 24, 26, 6, 1, "#9d86d8"); line(g, [[x - 5, y - 22], [x - 5, y - 27]], "#27324f", 1); oval(g, x - 5, y - 28, 1.8, 1.8, "#ff5f7a");
      oval(g, x + 4, y - 22, 1.6, 1.6, "#7ab8ff"); oval(g, x + 8, y - 22, 1.6, 1.6, "#ffd93b");
    },
    robot(g, x, y) {
      oval(g, x, y, 11, 2.2, "#2c535222");
      [-5, 5].forEach(dx => box(g, x + dx - 2.4, y - 9, 5, 9, 1, "#8a8a9a"));
      box(g, x - 10, y - 26, 20, 18, 3, "#c9c9e8"); box(g, x - 5, y - 21, 10, 7, 1, "#7fc8dc");
      box(g, x - 8, y - 40, 16, 13, 3, "#d6d6ee"); oval(g, x - 3.6, y - 34, 2, 2, "#27324f"); oval(g, x + 3.6, y - 34, 2, 2, "#27324f");
      line(g, [[x, y - 40], [x, y - 45]], "#8a8a9a", 1); oval(g, x, y - 46, 2, 2, "#ff5f7a");
      [-13, 13].forEach(dx => line(g, [[x + dx * .8, y - 22], [x + dx, y - 14]], "#8a8a9a", 2));
    },
    trophy(g, x, y) {
      box(g, x - 9, y - 6, 18, 6, 1, "#8a5f3c"); box(g, x - 3, y - 14, 6, 9, 1, "#f5b83d");
      shape(g, [[x - 11, y - 34], [x + 11, y - 34], [x + 7, y - 18], [x - 7, y - 18]], "#ffd93b");
      line(g, [[x - 11, y - 31], [x - 15, y - 26], [x - 8, y - 22]], "#f5b83d", 1.6); line(g, [[x + 11, y - 31], [x + 15, y - 26], [x + 8, y - 22]], "#f5b83d", 1.6);
      oval(g, x - 4, y - 28, 1.6, 3, "#fff6c8");
    },
    rainbowarch(g, x, y) {
      ["#ff5f7a", "#ffa95c", "#ffd93b", "#62b083", "#7ab8ff", "#b9a4e8"].forEach((c, i) => {
        g.strokeStyle = c; g.lineWidth = 3; g.beginPath(); g.arc(x, y - 4, 30 - i * 3, Math.PI, 0); g.stroke();
      });
      cloud(g, x - 28, y - 4, .5); cloud(g, x + 28, y - 4, .5);
    },
    throne(g, x, y) {
      oval(g, x, y, 15, 2.4, "#2c535222");
      box(g, x - 13, y - 46, 26, 34, 4, "#ffd93b"); box(g, x - 9, y - 42, 18, 28, 3, "#e8553f");
      [-10, 0, 10].forEach(dx => shape(g, [[x + dx - 4, y - 46], [x + dx, y - 54], [x + dx + 4, y - 46]], "#ffd93b"));
      box(g, x - 15, y - 16, 30, 8, 2, "#e8553f"); box(g, x - 15, y - 9, 4, 9, 1, "#f5b83d"); box(g, x + 11, y - 9, 4, 9, 1, "#f5b83d");
      oval(g, x, y - 30, 2.4, 2.4, "#7ab8ff");
    },
    unicornpal(g, x, y) {
      oval(g, x, y, 17, 2.4, "#2c535222");
      [-10, -4, 5, 11].forEach(dx => box(g, x + dx - 1.6, y - 13, 3.2, 13, 1, "#fffdf6"));
      oval(g, x, y - 17, 15, 8, "#fffdf6"); oval(g, x + 14, y - 28, 6, 8, "#fffdf6"); oval(g, x + 18, y - 25, 4, 3, "#fffdf6");
      shape(g, [[x + 13, y - 35], [x + 17, y - 35], [x + 16, y - 46]], "#ffd93b");
      [["#ff8fa8", -2], ["#b9a4e8", 1], ["#7ab8ff", 4]].forEach(([c, d]) => oval(g, x + 9 - d, y - 30 + d * 1.6, 2.6, 4.2, c));
      [["#ff8fa8", 0], ["#b9a4e8", 3], ["#7ab8ff", 6]].forEach(([c, d]) => line(g, [[x - 14, y - 20], [x - 19 - d * .3, y - 10 + d]], c, 2));
      oval(g, x + 16, y - 29, .9, .9, "#27324f");
    },
    slide(g, x, y) {
      [-20, -12].forEach(dx => line(g, [[x + dx, y], [x + dx, y - 42]], "#7ab8ff", 2));
      for (let i = 1; i < 5; i++) line(g, [[x - 20, y - i * 9], [x - 12, y - i * 9]], "#7ab8ff", 1.4);
      box(g, x - 22, y - 45, 14, 4, 1, "#5a9be8");
      shape(g, [[x - 10, y - 45], [x - 3, y - 45], [x + 22, y - 5], [x + 24, y], [x + 14, y]], "#ffd27a");
      line(g, [[x - 8, y - 44], [x + 18, y - 3]], "#ffa95c", 1.4);
    },
    rocketbed(g, x, y) {
      oval(g, x, y, 28, 3, "#2c535222");
      shape(g, [[x - 24, y - 12], [x - 36, y - 9], [x - 24, y - 6]], "#ffa95c"); shape(g, [[x - 24, y - 11], [x - 31, y - 9], [x - 24, y - 7]], "#ffe39a");
      box(g, x - 24, y - 18, 46, 16, 7, "#e8e8f6");
      shape(g, [[x + 20, y - 18], [x + 34, y - 10], [x + 20, y - 2]], "#ff5f7a");
      shape(g, [[x - 22, y - 18], [x - 28, y - 25], [x - 14, y - 18]], "#ff5f7a"); shape(g, [[x - 22, y - 2], [x - 28, y + 1], [x - 14, y - 2]], "#ff5f7a");
      oval(g, x + 12, y - 10, 3.6, 3.6, "#7fc8dc");
      box(g, x - 20, y - 23, 26, 7, 3, "#b9a4e8"); box(g, x - 22, y - 22, 9, 5, 2, "#fffdf6");
    },
    dragonegg(g, x, y) {
      glow(g, x, y - 16, 22, "#c5a3ff55");
      oval(g, x, y - 2, 15, 3.4, "#a9744a");
      oval(g, x, y - 16, 10, 14, "#62b083");
      [[-4, -20], [3, -12], [-2, -8], [5, -22], [-5, -12]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, 2.2, 1.6, "#3f8f63"));
      line(g, [[x - 3, y - 27], [x, y - 24], [x - 2, y - 21], [x + 1, y - 18]], "#fff6c8", 1);
      line(g, [[x - 15, y - 3], [x + 14, y]], "#8a5f3c", 1.6); line(g, [[x - 13, y], [x + 15, y - 4]], "#7a5434", 1.4);
    },
    globe(g, x, y) {
      oval(g, x, y - 1, 9, 2, "#2c535222"); box(g, x - 7, y - 4, 14, 4, 1, "#a9744a"); line(g, [[x, y - 4], [x, y - 10]], "#a9744a", 2);
      oval(g, x, y - 22, 12, 12, "#5aa8e8"); shape(g, [[x - 8, y - 28], [x - 1, y - 31], [x + 1, y - 24], [x - 5, y - 18]], "#62b083");
      shape(g, [[x + 3, y - 20], [x + 9, y - 25], [x + 10, y - 15], [x + 5, y - 13]], "#62b083"); oval(g, x - 4, y - 28, 2.4, 1.4, "#ffffff99");
      g.strokeStyle = "#ffd27a"; g.lineWidth = 1.4; g.beginPath(); g.arc(x, y - 22, 14.5, Math.PI * .6, Math.PI * 1.6); g.stroke();
    },
    snowglobe(g, x, y) {
      box(g, x - 11, y - 7, 22, 7, 2, "#a9744a"); box(g, x - 9, y - 9, 18, 3, 1, "#8a5f3c");
      oval(g, x, y - 20, 11, 11, "#d6ecfa"); oval(g, x, y - 14, 4.4, 4, "#ffffff"); oval(g, x, y - 20, 3.2, 3, "#ffffff"); oval(g, x + 2, y - 20.4, .8, .8, "#ffa95c");
      [[-6, -26], [5, -27], [-3, -30], [7, -21], [-7, -18]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, .9, .9, "#ffffff"));
      oval(g, x - 5, y - 25, 2.6, 1.6, "#ffffffaa");
    },
    partycake(g, x, y) {
      oval(g, x, y, 16, 2.4, "#2c535222"); box(g, x - 15, y - 4, 30, 4, 1, "#c9c9e8");
      box(g, x - 13, y - 15, 26, 11, 2, "#ff8fa8"); box(g, x - 9, y - 24, 18, 9, 2, "#fffdf6"); box(g, x - 5, y - 31, 10, 7, 2, "#8fd0c8");
      [-9, -3, 3, 9].forEach(dx => oval(g, x + dx, y - 15, 2.4, 1.8, "#fffdf6"));
      [-3, 0, 3].forEach(dx => { box(g, x + dx - .6, y - 37, 1.2, 6, 0, "#ffd27a"); oval(g, x + dx, y - 38, 1.2, 1.8, "#ffa95c"); });
    },
    gumball(g, x, y) {
      box(g, x - 9, y - 14, 18, 14, 2, "#e8553f"); box(g, x - 3, y - 10, 6, 5, 1, "#c9c9e8");
      oval(g, x, y - 26, 12, 12, "#e6f6fbcc");
      [[-5, -30, "#ff8fa8"], [4, -32, "#ffd27a"], [0, -25, "#7ab8ff"], [-6, -22, "#62b083"], [6, -23, "#b9a4e8"], [1, -35, "#ff5f7a"], [-2, -19, "#ffa95c"]].forEach(([dx, dy, c]) => oval(g, x + dx, y + dy, 2.6, 2.6, c));
      oval(g, x - 5, y - 32, 2.4, 1.6, "#ffffffbb"); box(g, x - 3, y - 41, 6, 4, 1, "#e8553f");
    },
    mirror(g, x, y) {
      oval(g, x, y, 11, 2, "#2c535222"); [-7, 7].forEach(dx => line(g, [[x + dx, y], [x + dx * .6, y - 12]], "#d9a93a", 2));
      oval(g, x, y - 34, 12, 20, "#ffd93b"); oval(g, x, y - 34, 9.5, 17.5, "#bfe6f2");
      line(g, [[x - 5, y - 44], [x - 1, y - 49]], "#ffffff", 1.6); line(g, [[x - 5, y - 38], [x + 1, y - 46]], "#ffffffaa", 1.2);
      twinkle(g, x + 10, y - 50, 3, "#fff6c8"); oval(g, x, y - 55, 3, 3, "#ff8fc7");
    },
    easel(g, x, y) {
      line(g, [[x - 12, y], [x - 2, y - 46]], "#a9744a", 2); line(g, [[x + 12, y], [x + 2, y - 46]], "#a9744a", 2); line(g, [[x, y - 40], [x + 3, y]], "#8a5f3c", 1.6);
      box(g, x - 16, y - 46, 32, 28, 1, "#fffdf6"); box(g, x - 16, y - 19, 32, 3, 1, "#8a5f3c");
      oval(g, x + 7, y - 39, 4, 4, "#ffd93b"); shape(g, [[x - 14, y - 22], [x - 6, y - 34], [x + 1, y - 26], [x + 6, y - 31], [x + 14, y - 22]], "#62b083");
      heart(g, x - 7, y - 40, .75, "#ff5f7a");
      [[-14, "#ff5f7a"], [-9, "#7ab8ff"], [-4, "#ffd93b"]].forEach(([dx, c]) => box(g, x + dx + 20, y - 5, 4, 5, 1, c));
    },
    bathtub(g, x, y) {
      oval(g, x, y, 26, 2.6, "#2c535222"); [-18, 18].forEach(dx => box(g, x + dx - 2, y - 5, 4, 5, 1, "#ffd27a"));
      box(g, x - 25, y - 20, 50, 16, 7, "#fffdf6"); box(g, x - 23, y - 21, 46, 4, 2, "#8ed6e0");
      [[-16, -23, 5], [-8, -26, 6], [1, -24, 5], [9, -27, 6], [17, -23, 4.4], [-3, -30, 4], [5, -32, 3.4]].forEach(([dx, dy, r]) => { oval(g, x + dx, y + dy, r, r * .9, "#ffffff"); oval(g, x + dx - r * .3, y + dy - r * .3, r * .3, r * .25, "#d6f4f8"); });
      line(g, [[x + 22, y - 18], [x + 22, y - 32], [x + 16, y - 32]], "#c9c9e8", 2); oval(g, x + 4, y - 37, 3.4, 2.6, "#ffd93b"); oval(g, x + 7, y - 40, 2.2, 2.2, "#ffd93b");
    },
    saturn(g, x, y) {
      glow(g, x, y - 36, 24, "#ffd27a77");
      oval(g, x, y, 8, 2, "#8a6a4a"); line(g, [[x, y], [x, y - 26]], "#8a6a4a", 1.8);
      oval(g, x, y - 36, 10, 10, "#ffb35c"); line(g, [[x - 8, y - 39], [x + 8, y - 39]], "#ffd27a", 1.6); line(g, [[x - 9, y - 33], [x + 9, y - 33]], "#e8903a", 1.4);
      g.strokeStyle = "#c5a3ff"; g.lineWidth = 2.2; g.beginPath(); g.ellipse(x, y - 36, 18, 4.4, -.25, 0, Math.PI * 2); g.stroke();
      oval(g, x, y - 36, 10, 4, "#ffb35c"); line(g, [[x - 9, y - 35], [x + 9, y - 37]], "#ffd27a", 1.2);
    },
    guitar(g, x, y) {
      [-6, 6].forEach(dx => line(g, [[x, y - 14], [x + dx, y]], "#8a8a9a", 1.2));
      g.save(); g.translate(x, y - 22); g.rotate(-.18);
      box(g, -2, -40, 4, 28, 1, "#8a5f3c"); box(g, -3.4, -46, 6.8, 7, 2, "#6d4a2c");
      [-44, -42, -40].forEach(dy => { oval(g, -4.6, dy, 1, 1, "#ffd27a"); oval(g, 4.6, dy, 1, 1, "#ffd27a"); });
      oval(g, 0, 8, 12, 11, "#ff5f7a"); oval(g, 0, -6, 9, 8.4, "#ff5f7a"); oval(g, 0, 0, 3.6, 3.6, "#27324f");
      box(g, -5, 9, 10, 2.4, 1, "#27324f"); line(g, [[0, -38], [0, 10]], "#fff6c8", .6);
      g.restore();
    },
    hammock(g, x, y) {
      [-26, 26].forEach(dx => { box(g, x + dx - 2, y - 48, 4, 48, 1, "#8a5f3c"); oval(g, x + dx, y - 50, 7, 7, "#62b083"); oval(g, x + dx - 3, y - 54, 5, 5, "#569f70"); });
      shape(g, [[x - 24, y - 38], [x - 10, y - 18], [x, y - 15], [x + 10, y - 18], [x + 24, y - 38], [x + 12, y - 25], [x, y - 22], [x - 12, y - 25]], "#ffa95c");
      [-14, -4, 6, 16].forEach(dx => line(g, [[x + dx, y - 22 - Math.abs(dx) * .5], [x + dx, y - 17 - Math.abs(dx) * .5]], "#ffe39a", 1.4));
      oval(g, x - 8, y - 25, 4.4, 2.6, "#fffdf6");
    },
    bunny(g, x, y) {
      oval(g, x, y, 10, 2, "#2c535222");
      oval(g, x - 3, y - 26, 2.6, 8, "#fffdf6"); oval(g, x + 3, y - 27, 2.6, 8, "#fffdf6"); oval(g, x - 3, y - 26, 1.2, 5.4, "#ffc9e3"); oval(g, x + 3, y - 27, 1.2, 5.4, "#ffc9e3");
      oval(g, x, y - 7, 9, 7.5, "#fffdf6"); oval(g, x, y - 16, 6.4, 5.6, "#fffdf6"); oval(g, x - 9, y - 5, 3, 3, "#ffffff");
      oval(g, x - 2.4, y - 17, .9, .9, "#27324f"); oval(g, x + 2.4, y - 17, .9, .9, "#27324f"); oval(g, x, y - 14.6, 1.1, .8, "#ff8fa8");
      oval(g, x - 4, y - 1.4, 2.6, 1.6, "#ffe3ec"); oval(g, x + 4, y - 1.4, 2.6, 1.6, "#ffe3ec");
    },
    icecream(g, x, y) {
      oval(g, x, y, 24, 2.6, "#2c535222"); [-14, 14].forEach(dx => { oval(g, x + dx, y - 4, 4.4, 4.4, "#27324f"); oval(g, x + dx, y - 4, 1.6, 1.6, "#c9c9e8"); });
      box(g, x - 20, y - 26, 40, 20, 3, "#fffdf6"); box(g, x - 20, y - 14, 40, 3, 0, "#ff8fa8"); box(g, x - 20, y - 26, 40, 4, 2, "#8fd0c8");
      line(g, [[x + 16, y - 26], [x + 16, y - 52]], "#c9c9e8", 1.4); shape(g, [[x - 4, y - 50], [x + 16, y - 60], [x + 36, y - 50]], "#ff8fa8");
      [[-12, "#ffd9e3"], [-4, "#c8f0d8"], [4, "#fff0b0"]].forEach(([dx, c]) => { shape(g, [[x + dx - 3, y - 30], [x + dx + 3, y - 30], [x + dx, y - 22]], "#e8a070"); oval(g, x + dx, y - 31.5, 3.4, 3, c); });
    },
    puppy(g, x, y) {
      oval(g, x, y, 13, 2.2, "#2c535222");
      oval(g, x + 9, y - 10, 2.4, 6, "#c98f52"); oval(g, x, y - 8, 10, 8, "#d9a86c"); oval(g, x - 1, y - 6, 5.4, 5, "#f5dfbe");
      [-5, 3].forEach(dx => oval(g, x + dx, y - 1.4, 3.2, 2, "#d9a86c"));
      oval(g, x - 3, y - 20, 8, 7, "#d9a86c"); oval(g, x - 10, y - 18, 3.2, 6.4, "#8a5f3c"); oval(g, x + 4, y - 18, 3.2, 6.4, "#8a5f3c");
      oval(g, x - 3, y - 16.4, 4.4, 3.2, "#f5dfbe"); oval(g, x - 3, y - 18, 1.6, 1.2, "#27324f");
      oval(g, x - 6, y - 22, 1, 1, "#27324f"); oval(g, x, y - 22, 1, 1, "#27324f"); box(g, x - 8, y - 13.4, 10, 2, 1, "#ff5f7a"); oval(g, x - 3, y - 11.4, 1.4, 1.4, "#ffd93b");
    },
    kitty(g, x, y) {
      oval(g, x, y, 12, 2.2, "#2c535222");
      line(g, [[x + 8, y - 3], [x + 15, y - 8], [x + 13, y - 18]], "#ffa95c", 3);
      oval(g, x, y - 8, 9, 8, "#ffa95c"); oval(g, x, y - 5, 4.4, 4.6, "#fff0dc");
      shape(g, [[x - 7, y - 23], [x - 6, y - 31], [x - 1, y - 25]], "#ffa95c"); shape(g, [[x + 7, y - 23], [x + 6, y - 31], [x + 1, y - 25]], "#ffa95c");
      oval(g, x, y - 20, 7.6, 6.6, "#ffa95c"); [-4, 0, 4].forEach(dx => line(g, [[x + dx - 1, y - 26], [x + dx, y - 23]], "#e8833a", 1));
      oval(g, x - 3, y - 20.6, 1.2, 1.6, "#3f8f63"); oval(g, x + 3, y - 20.6, 1.2, 1.6, "#3f8f63"); oval(g, x, y - 17.6, 1, .7, "#ff8fa8");
      line(g, [[x - 2, y - 17], [x - 9, y - 18]], "#fffdf6", .5); line(g, [[x + 2, y - 17], [x + 9, y - 18]], "#fffdf6", .5);
    },
    canopy(g, x, y) {
      oval(g, x, y, 28, 3, "#2c535222");
      [-26, 24].forEach(dx => box(g, x + dx, y - 62, 3, 62, 1, "#fffdf6"));
      shape(g, [[x - 30, y - 60], [x + 30, y - 60], [x + 24, y - 68], [x - 24, y - 68]], "#ff8fc7"); [-20, -6, 8, 22].forEach(dx => oval(g, x + dx - 3, y - 59, 7, 3, "#ffc9e3"));
      shape(g, [[x - 26, y - 58], [x - 16, y - 58], [x - 22, y - 16]], "#ffc9e3aa"); shape(g, [[x + 26, y - 58], [x + 16, y - 58], [x + 22, y - 16]], "#ffc9e3aa");
      box(g, x - 24, y - 12, 49, 12, 2, "#fffdf6"); box(g, x - 23, y - 19, 47, 9, 3, "#ffffff"); box(g, x - 21, y - 22, 13, 6, 3, "#ffd9e3");
      box(g, x - 6, y - 20, 30, 11, 3, "#ff8fc7"); heart(g, x + 9, y - 16, .65, "#ffffff");
      shape(g, [[x - 4, y - 72], [x, y - 77], [x + 4, y - 72]], "#ffd93b");
    },
    rocketship(g, x, y) {
      oval(g, x, y, 12, 2.2, "#2c535222");
      shape(g, [[x - 8, y - 14], [x - 15, y], [x - 6, y - 3]], "#ff5f7a"); shape(g, [[x + 8, y - 14], [x + 15, y], [x + 6, y - 3]], "#ff5f7a");
      box(g, x - 8, y - 46, 16, 44, 7, "#f1f1fb"); shape(g, [[x - 8, y - 40], [x, y - 58], [x + 8, y - 40]], "#ff5f7a");
      oval(g, x, y - 32, 4.6, 4.6, "#7ab8ff"); oval(g, x, y - 32, 3, 3, "#bfe6f2"); box(g, x - 8, y - 16, 16, 3, 0, "#7ab8ff");
      shape(g, [[x - 4, y - 2], [x + 4, y - 2], [x, y + 6]], "#ffa95c");
    },
    crystalball(g, x, y) {
      glow(g, x, y - 20, 28, "#c5a3ff66");
      shape(g, [[x - 11, y], [x + 11, y], [x + 7, y - 9], [x - 7, y - 9]], "#ffd93b"); box(g, x - 8, y - 11, 16, 3, 1, "#f5b83d");
      oval(g, x, y - 22, 12, 12, "#b9a4e8cc"); oval(g, x + 2, y - 20, 6, 4, "#ff8fc7aa"); oval(g, x - 4, y - 26, 3.6, 2.4, "#ffffffcc");
      twinkle(g, x + 4, y - 26, 2.4, "#fff6c8"); twinkle(g, x - 2, y - 16, 1.8, "#ffffff");
    },
    babydragon(g, x, y) {
      oval(g, x, y, 15, 2.4, "#2c535222");
      line(g, [[x - 8, y - 6], [x - 18, y - 4], [x - 20, y - 10]], "#62b083", 3.4); shape(g, [[x - 20, y - 10], [x - 24, y - 15], [x - 17, y - 13]], "#ffd93b");
      shape(g, [[x - 4, y - 20], [x - 18, y - 34], [x - 14, y - 22], [x - 20, y - 22], [x - 6, y - 14]], "#b9a4e8");
      oval(g, x, y - 10, 10, 9, "#62b083"); oval(g, x + 1, y - 8, 5, 6, "#d6f0b0");
      [-5, 4].forEach(dx => oval(g, x + dx, y - 1.4, 3.2, 2, "#3f8f63"));
      oval(g, x + 6, y - 23, 7.4, 6.6, "#62b083"); oval(g, x + 12, y - 21, 3.6, 3, "#62b083"); oval(g, x + 14, y - 21.6, .6, .6, "#27324f");
      oval(g, x + 7, y - 25, 1.8, 2.2, "#ffffff"); oval(g, x + 7.6, y - 25, 1, 1.4, "#27324f");
      [[2, -29], [6, -30.6], [10, -29]].forEach(([dx, dy]) => shape(g, [[x + dx - 1.6, y + dy + 1], [x + dx, y + dy - 3], [x + dx + 1.6, y + dy + 1]], "#ffd93b"));
      oval(g, x + 3, y - 20, 1.4, 1, "#ff8fa8");
    },
    // 🏆 Prizes for the levels after Royal kingdom (pixel.py HOME_LEVELS).
    wishwell(g, x, y) {
      oval(g, x, y, 20, 3, "#2c535222");
      [-14, 14].forEach(dx => box(g, x + dx - 2, y - 46, 4, 34, 1, "#8a5f3c"));
      shape(g, [[x - 20, y - 44], [x, y - 58], [x + 20, y - 44]], "#e8553f"); shape(g, [[x - 16, y - 45], [x, y - 54], [x + 16, y - 45]], "#ff7a6a");
      line(g, [[x - 12, y - 38], [x + 12, y - 38]], "#6d4a2c", 2); line(g, [[x + 4, y - 38], [x + 4, y - 28]], "#c9c9e8", 1);
      box(g, x + 1, y - 29, 7, 6, 1, "#a9744f");
      box(g, x - 18, y - 16, 36, 16, 3, "#b9b4c8"); oval(g, x, y - 16, 18, 4, "#8a86a0"); oval(g, x, y - 16, 14, 2.6, "#5cc4e6");
      [[-12, -9], [0, -6], [10, -10], [-5, -3], [8, -3]].forEach(([dx, dy]) => box(g, x + dx - 3, y + dy - 2, 7, 4, 1, "#a7a1b9"));
      twinkle(g, x - 4, y - 17, 2.4, "#ffffff"); twinkle(g, x + 13, y - 30, 2, "#ffd93b");
    },
    phoenix(g, x, y) {
      oval(g, x, y, 16, 2.4, "#2c535222");
      glow(g, x, y - 28, 30, "#ffa95c44");
      line(g, [[x - 6, y - 2], [x - 6, y - 10]], "#8a5f3c", 2); line(g, [[x + 6, y - 2], [x + 6, y - 10]], "#8a5f3c", 2);
      [["#ffd93b", 0], ["#ffa95c", 4], ["#e8553f", 8]].forEach(([c, k]) => {
        shape(g, [[x - 4, y - 26], [x - 30 + k, y - 48 + k], [x - 22 + k, y - 30], [x - 28 + k, y - 22], [x - 6, y - 16]], c);
        shape(g, [[x + 4, y - 26], [x + 30 - k, y - 48 + k], [x + 22 - k, y - 30], [x + 28 - k, y - 22], [x + 6, y - 16]], c); });
      oval(g, x, y - 20, 8, 11, "#e8553f"); oval(g, x, y - 18, 5, 7, "#ffa95c");
      oval(g, x, y - 36, 6, 6, "#e8553f"); shape(g, [[x + 4, y - 37], [x + 10, y - 35], [x + 4, y - 33]], "#ffd93b");
      oval(g, x + 2, y - 38, 1.4, 1.4, "#27324f");
      [[-3, -48], [0, -51], [3, -48]].forEach(([dx, dy]) => shape(g, [[x + dx - 2, y + dy + 8], [x + dx, y + dy], [x + dx + 2, y + dy + 8]], "#ffd93b"));
      [[-14, -6], [10, -4], [0, -2]].forEach(([dx, dy]) => shape(g, [[x + dx - 3, y + dy], [x + dx, y + dy - 9], [x + dx + 3, y + dy]], "#ffa95c"));
    },
    goldpal(g, x, y) {
      oval(g, x, y, 17, 2.6, "#2c535222");
      box(g, x - 15, y - 12, 30, 12, 2, "#8a86a0"); box(g, x - 17, y - 14, 34, 4, 1, "#b9b4c8");
      box(g, x - 8, y - 9, 16, 4, 1, "#ffd93b");
      oval(g, x, y - 32, 13, 17, "#f5b83d"); oval(g, x - 3, y - 36, 8, 10, "#ffd93b");
      [-6, 6].forEach(dx => { box(g, x + dx - 3, y - 18, 6, 5, 2, "#f5b83d"); oval(g, x + dx, y - 36, 2.4, 3, "#a8740f"); });
      line(g, [[x - 5, y - 28], [x, y - 25], [x + 5, y - 28]], "#a8740f", 1.4);
      [[-13, -32], [13, -32]].forEach(([dx, dy]) => line(g, [[x + dx, y + dy], [x + dx * 1.5, y + dy - 10]], "#f5b83d", 3));
      [[-10, -52], [0, -56], [10, -52]].forEach(([dx, dy]) => shape(g, [[x + dx - 3, y + dy + 6], [x + dx, y + dy], [x + dx + 3, y + dy + 6]], "#ffd93b"));
      twinkle(g, x + 9, y - 42, 3, "#ffffff"); twinkle(g, x - 12, y - 20, 2, "#fff6c8");
    },
    // 🌟 Dream buys (pixel.py FURNITURE "dream"): big, for saving up a long time.
    tower(g, x, y) {
      oval(g, x, y, 24, 3.4, "#2c535222");
      box(g, x - 20, y - 66, 40, 66, 2, "#b9b4c8");
      for (let r = 0; r < 6; r++) for (let c = 0; c < 3; c++) box(g, x - 20 + c * 14 + r % 2 * 7, y - 64 + r * 11, 12, 9, 1, (r + c) % 3 ? "#a7a1b9" : "#c6c1d4");
      [-20, -8, 4, 16].forEach(dx => box(g, x + dx, y - 74, 6, 9, 1, "#b9b4c8"));
      shape(g, [[x - 22, y - 74], [x, y - 88], [x + 22, y - 74]], "#ff8fb3"); shape(g, [[x - 6, y - 74], [x, y - 88], [x + 2, y - 74]], "#ffb3cc");
      line(g, [[x, y - 88], [x, y - 96]], "#6d4a2c", 1.4); shape(g, [[x, y - 96], [x + 10, y - 93], [x, y - 90]], "#ffd93b");
      box(g, x - 6, y - 50, 12, 16, 6, "#27324f"); oval(g, x, y - 44, 3, 3, "#ffe39a");
      box(g, x - 8, y - 18, 16, 18, 8, "#8a5f3c"); oval(g, x + 4, y - 9, 1.4, 1.4, "#ffd93b");
    },
    balloonride(g, x, y) {
      oval(g, x, y, 18, 3, "#2c535222");
      [[-9, -16, -22, -52], [9, -16, 22, -52], [-3, -16, -8, -48], [3, -16, 8, -48]].forEach(([a, b, c, d]) => line(g, [[x + a, y + b], [x + c, y + d]], "#8a5f3c", 1));
      box(g, x - 11, y - 17, 22, 17, 2, "#c98a55"); for (let i = 0; i < 4; i++) line(g, [[x - 11, y - 14 + i * 4], [x + 11, y - 14 + i * 4]], "#a9744f", 1);
      oval(g, x, y - 72, 30, 28, "#ff5f7a");
      [["#ffd93b", 21], ["#7ab8ff", 11], ["#ffd93b", 3]].forEach(([c, w]) => oval(g, x, y - 72, w, 28, c));
      oval(g, x, y - 72, 1.6, 28, "#ff5f7a");
      shape(g, [[x - 22, y - 54], [x + 22, y - 54], [x + 9, y - 44], [x - 9, y - 44]], "#e8553f");
      oval(g, x - 12, y - 84, 5, 7, "#ffffff55");
    },
    coaster(g, x, y) {
      oval(g, x, y, 34, 3, "#2c535222");
      [-30, -12, 12, 30].forEach(dx => line(g, [[x + dx, y], [x + dx * .7, y - 30]], "#8a8aa8", 2));
      line(g, [[x - 30, y - 2], [x + 30, y - 2]], "#8a8aa8", 2);
      g.strokeStyle = "#e8553f"; g.lineWidth = 4; g.beginPath(); g.arc(x, y - 52, 24, 0, 7); g.stroke();
      g.strokeStyle = "#ffd27a"; g.lineWidth = 1.4; g.beginPath(); g.arc(x, y - 52, 24, 0, 7); g.stroke();
      line(g, [[x - 34, y - 6], [x - 20, y - 30], [x - 4, y - 28]], "#e8553f", 4); line(g, [[x + 4, y - 28], [x + 20, y - 30], [x + 34, y - 6]], "#e8553f", 4);
      box(g, x + 14, y - 84, 16, 9, 3, "#7ab8ff"); oval(g, x + 17, y - 74, 2.4, 2.4, "#27324f"); oval(g, x + 27, y - 74, 2.4, 2.4, "#27324f");
      [[18, -88, "#ff8fa8"], [25, -88, "#ffd93b"]].forEach(([dx, dy, c]) => { oval(g, x + dx, y + dy, 3, 3, c); line(g, [[x + dx, y + dy - 3], [x + dx + (dx > 20 ? 3 : -3), y + dy - 8]], c, 1.4); });
      [[-26, -64], [30, -40]].forEach(([dx, dy]) => twinkle(g, x + dx, y + dy, 3, "#ffd93b"));
    },
    bigdragon(g, x, y) {
      oval(g, x, y, 32, 3.4, "#2c535222");
      line(g, [[x - 14, y - 8], [x - 30, y - 6], [x - 34, y - 16]], "#7a5fc8", 6); shape(g, [[x - 34, y - 16], [x - 40, y - 24], [x - 30, y - 22]], "#ffd93b");
      shape(g, [[x - 6, y - 40], [x - 34, y - 74], [x - 26, y - 50], [x - 38, y - 50], [x - 12, y - 30]], "#c5a3ff");
      shape(g, [[x + 2, y - 40], [x + 22, y - 78], [x + 20, y - 52], [x + 32, y - 56], [x + 10, y - 30]], "#b9a4e8");
      oval(g, x, y - 20, 18, 20, "#7a5fc8"); oval(g, x + 3, y - 17, 10, 14, "#ffe39a");
      for (let i = 0; i < 4; i++) line(g, [[x - 4, y - 28 + i * 6], [x + 10, y - 28 + i * 6]], "#f5cf5a", 1);
      [-10, 10].forEach(dx => oval(g, x + dx, y - 2, 7, 4, "#6a4fb8"));
      line(g, [[x + 6, y - 36], [x + 14, y - 52]], "#7a5fc8", 8);
      oval(g, x + 16, y - 58, 12, 10, "#7a5fc8"); oval(g, x + 26, y - 54, 7, 5, "#7a5fc8"); oval(g, x + 30, y - 55, 1, 1, "#27324f");
      oval(g, x + 17, y - 61, 3, 3.4, "#ffffff"); oval(g, x + 18, y - 61, 1.6, 2.2, "#27324f");
      [[8, -66], [14, -70], [20, -67]].forEach(([dx, dy]) => shape(g, [[x + dx - 2, y + dy + 2], [x + dx, y + dy - 5], [x + dx + 2, y + dy + 2]], "#ffd93b"));
      [[-14, -40], [-8, -44], [-2, -42]].forEach(([dx, dy]) => shape(g, [[x + dx - 2.4, y + dy + 4], [x + dx, y + dy - 2], [x + dx + 2.4, y + dy + 4]], "#ffa95c"));
      oval(g, x + 34, y - 52, 3, 2, "#ffa95c"); oval(g, x + 39, y - 53, 2, 1.4, "#ffe39a");
    },
    // 🎯 Won in the Home goals book (pixel.py HOME_GOALS).
    dinoskel(g, x, y) {
      oval(g, x, y, 30, 3, "#2c535222");
      box(g, x - 26, y - 6, 52, 6, 1, "#8a5f3c"); box(g, x - 28, y - 8, 56, 3, 1, "#a9744f");
      const bone = "#f3ead2";
      [[-10, -6, -12, -24], [6, -6, 4, -24]].forEach(([a, b, c, d]) => line(g, [[x + a, y + b], [x + c, y + d]], bone, 2.4));
      line(g, [[x - 32, y - 18], [x - 20, y - 24], [x - 4, y - 30], [x + 10, y - 30], [x + 20, y - 38], [x + 22, y - 48]], bone, 2.6);
      for (let i = 0; i < 5; i++) line(g, [[x - 8 + i * 4, y - 29], [x - 9 + i * 4, y - 18]], bone, 1.6);
      box(g, x + 14, y - 58, 20, 11, 4, bone); oval(g, x + 21, y - 54, 2.4, 2.4, "#5a3a22");
      for (let i = 0; i < 4; i++) shape(g, [[x + 22 + i * 3, y - 47], [x + 23.4 + i * 3, y - 44], [x + 25 + i * 3, y - 47]], bone);
      line(g, [[x + 14, y - 34], [x + 18, y - 28]], bone, 1.6);
    },
    fireworks(g, x, y) {
      oval(g, x, y, 16, 2.4, "#2c535222");
      box(g, x - 14, y - 16, 28, 16, 2, "#e8553f"); box(g, x - 14, y - 16, 28, 4, 1, "#ffd93b");
      [[-8, "#7ab8ff"], [0, "#62b083"], [8, "#c5a3ff"]].forEach(([dx, c]) => { box(g, x + dx - 2.4, y - 30, 5, 15, 1, c); shape(g, [[x + dx - 3, y - 30], [x + dx, y - 35], [x + dx + 3, y - 30]], "#fffdf6"); });
      [[-12, -56, "#ff8fc7"], [12, -64, "#ffd93b"]].forEach(([dx, dy, c]) => { for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4;
        line(g, [[x + dx + Math.cos(a) * 3, y + dy + Math.sin(a) * 3], [x + dx + Math.cos(a) * 10, y + dy + Math.sin(a) * 10]], c, 1.6); } });
      twinkle(g, x + 2, y - 44, 2.4, "#ffffff");
    },
    // ⛏️ Finds from the Basement's dirt wall (pixel.py DIG_FINDS), each on its own little stand.
    dig_bone(g, x, y) {
      const t = plinth(g, x, y), c = "#f3ead2";
      line(g, [[x - 7, t - 5], [x + 7, t - 5]], c, 3.4);
      [-8, 8].forEach(dx => { oval(g, x + dx, t - 7, 2.6, 2.6, c); oval(g, x + dx, t - 3, 2.6, 2.6, c); });
    },
    dig_shell(g, x, y) {
      const t = plinth(g, x, y);
      oval(g, x, t - 9, 9, 9, "#c9b48c");
      [[6.6, "#b39b6e"], [4.6, "#c9b48c"], [2.8, "#b39b6e"], [1.2, "#d9c7a0"]].forEach(([r, c], i) => oval(g, x + i * .8, t - 9 - i * .4, r, r, c));
      for (let i = 0; i < 6; i++) { const a = i * 1.05; line(g, [[x + Math.cos(a) * 4, t - 9 + Math.sin(a) * 4], [x + Math.cos(a) * 8.6, t - 9 + Math.sin(a) * 8.6]], "#a08758", 1); }
    },
    dig_coin(g, x, y) {
      const t = plinth(g, x, y);
      oval(g, x, t - 9, 8, 8, "#c9971f"); oval(g, x, t - 9, 6.4, 6.4, "#f5cf5a"); oval(g, x, t - 9, 4.4, 4.4, "#e0b63a");
      shape(g, [[x - 2, t - 7], [x, t - 12], [x + 2, t - 7]], "#c9971f"); twinkle(g, x + 6, t - 15, 2.4, "#ffffff");
    },
    dig_crystal(g, x, y) {
      const t = plinth(g, x, y);
      [[-5, 12, "#b9a4e8"], [4, 16, "#c5a3ff"], [0, 20, "#d9c9ff"]].forEach(([dx, h, c]) => shape(g, [[x + dx - 3.4, t], [x + dx - 3.4, t - h + 4], [x + dx, t - h], [x + dx + 3.4, t - h + 4], [x + dx + 3.4, t]], c));
      line(g, [[x - 1, t - 4], [x - 1, t - 15]], "#ffffffaa", 1); twinkle(g, x + 7, t - 18, 2.4, "#ffffff");
    },
    dig_toycar(g, x, y) {
      const t = plinth(g, x, y);
      box(g, x - 10, t - 9, 20, 6, 2, "#e8553f"); box(g, x - 5, t - 14, 11, 6, 2, "#e8553f"); box(g, x - 3, t - 13, 7, 3.4, 1, "#bfe6f2");
      [-6, 6].forEach(dx => { oval(g, x + dx, t - 3, 3, 3, "#27324f"); oval(g, x + dx, t - 3, 1.2, 1.2, "#c9c9e8"); });
      oval(g, x + 9, t - 7, 1.2, 1.2, "#ffe39a");
    },
    dig_pot(g, x, y) {
      const t = plinth(g, x, y);
      oval(g, x, t - 8, 8, 8, "#d98a4a"); box(g, x - 4, t - 22, 8, 8, 1, "#d98a4a"); box(g, x - 5.4, t - 23, 11, 3, 1, "#c27436");
      [-1, 1].forEach(w => line(g, [[x + w * 4, t - 19], [x + w * 9, t - 17], [x + w * 7, t - 11]], "#c27436", 1.6));
      line(g, [[x - 8, t - 9], [x + 8, t - 9]], "#27324f", 1.4); [-4, 0, 4].forEach(dx => oval(g, x + dx, t - 6, 1, 1, "#27324f"));
    },
    dig_geode(g, x, y) {
      const t = plinth(g, x, y);
      oval(g, x, t - 8, 10, 8, "#8a86a0"); oval(g, x, t - 8, 7.4, 5.6, "#fffdf6"); oval(g, x, t - 8, 6, 4.4, "#b9a4e8");
      for (let i = 0; i < 7; i++) { const a = i * .9; shape(g, [[x + Math.cos(a) * 6, t - 8 + Math.sin(a) * 4.4], [x + Math.cos(a) * 2.4, t - 8 + Math.sin(a) * 1.6], [x + Math.cos(a + .4) * 6, t - 8 + Math.sin(a + .4) * 4.4]], i % 2 ? "#c5a3ff" : "#8f6fd8"); }
      twinkle(g, x - 2, t - 9, 2, "#ffffff");
    },
    dig_nugget(g, x, y) {
      const t = plinth(g, x, y);
      [[-4, -5, 6, 5], [3, -6, 5, 5], [0, -10, 5, 4], [5, -3, 3, 3]].forEach(([dx, dy, rx, ry], i) => oval(g, x + dx, t + dy, rx, ry, i % 2 ? "#e0b63a" : "#f5cf5a"));
      twinkle(g, x - 3, t - 11, 2.4, "#ffffff"); twinkle(g, x + 7, t - 8, 1.6, "#fff6c8");
    },
    dig_ruby(g, x, y) {
      const t = plinth(g, x, y);
      shape(g, [[x - 8, t - 12], [x - 4, t - 16], [x + 4, t - 16], [x + 8, t - 12], [x, t - 1]], "#e8304a");
      shape(g, [[x - 8, t - 12], [x + 8, t - 12], [x, t - 1]], "#c41f38"); shape(g, [[x - 4, t - 16], [x + 4, t - 16], [x, t - 12]], "#ff7a8a");
      twinkle(g, x - 3, t - 13, 2, "#ffffff");
    },
    dig_amber(g, x, y) {
      const t = plinth(g, x, y);
      oval(g, x, t - 9, 9, 8, "#f5a52a"); oval(g, x - 1, t - 10, 7, 6, "#ffc04ddd");
      oval(g, x, t - 9, 2.4, 1.6, "#27324f"); oval(g, x - 2.4, t - 9, 1.4, 1.2, "#27324f");
      [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([a, b]) => line(g, [[x + a, t - 9 + b], [x + a * 4, t - 9 + b * 2.6]], "#27324f", .8));
      oval(g, x + 3, t - 13, 2, 1.4, "#ffffffaa");
    },
    dig_skull(g, x, y) {
      const t = plinth(g, x, y), c = "#f3ead2";
      shape(g, [[x - 10, t - 2], [x - 11, t - 12], [x - 4, t - 18], [x + 6, t - 16], [x + 12, t - 9], [x + 11, t - 3]], c);
      oval(g, x - 3, t - 11, 3, 3, "#5a3a22"); oval(g, x + 6, t - 10, 1.4, 1.2, "#5a3a22");
      for (let i = 0; i < 5; i++) shape(g, [[x - 6 + i * 3.4, t - 3], [x - 4.6 + i * 3.4, t], [x - 3.2 + i * 3.4, t - 3]], "#fffdf6");
    },
    dig_egg(g, x, y) {
      const t = plinth(g, x, y);
      glow(g, x, t - 10, 14, "#ffe39a55");
      oval(g, x, t - 10, 7, 10, "#f5b83d"); oval(g, x - 2, t - 12, 4, 6, "#ffd93b");
      line(g, [[x - 6, t - 10], [x - 2, t - 7], [x + 2, t - 10], [x + 6, t - 7]], "#e0a21f", 1);
      twinkle(g, x + 7, t - 18, 2.6, "#ffffff"); twinkle(g, x - 8, t - 4, 1.6, "#fff6c8");
    },
  };
  // 🧩 More furniture, walls and floors, painted with the same brushes (pixel_items.js).
  const BRUSHES = {oval, box, shape, line, glow, twinkle, heart};
  const NEW_WALLS = PalItems.WALL_ART(BRUSHES), NEW_FLOORS = PalItems.FLOOR_ART(BRUSHES);
  Object.assign(FURNITURE_ART, PalItems.FURNITURE(BRUSHES));
  Object.assign(WALLS, PalItems.WALLS);
  Object.assign(FLOORS, PalItems.FLOORS);
  function homeWall(g, wall, p = 0) {
    const [colour, stripe] = WALLS[wall] || WALLS.w_cream;
    g.fillStyle = colour; g.fillRect(0, 0, W, FLOOR_TOP);
    if (NEW_WALLS[wall]) {
      g.save(); g.beginPath(); g.rect(0, 0, W, FLOOR_TOP); g.clip();
      NEW_WALLS[wall](g, W, FLOOR_TOP, starX, starY, p);
      g.restore();
      return;
    }
    if (wall === "w_sky") {
      const fill = g.createLinearGradient(0, 0, 0, FLOOR_TOP);
      fill.addColorStop(0, "#8fd0ee"); fill.addColorStop(1, "#e6f6ee");
      g.fillStyle = fill; g.fillRect(0, 0, W, FLOOR_TOP);
      cloud(g, 60, 30, .7); cloud(g, 150, 52, .5);
    } else if (wall === "w_sea") {
      for (let y = 14; y < FLOOR_TOP; y += 18) line(g, Array.from({length: 21}, (_, i) => [i * 16, y + (i % 2 ? 3 : -3)]), "#9fd8f0", 1.2);
      for (let i = 0; i < 14; i++) oval(g, starX(i), starY(i, 100), 1.6 + i % 3, 1.6 + i % 3, "#d6f4f8aa");
    } else if (wall === "w_castle") {
      for (let r = 0; r * 12 < FLOOR_TOP; r++) for (let c = -1; c < 11; c++) box(g, c * 32 + r % 2 * 16 + 1, r * 12 + 1, 30, 10, 2, (r * 3 + c) % 4 ? stripe : "#c6c1d4");
    } else if (wall === "w_attic") {
      for (let x = 0; x < W; x += 20) { box(g, x, 0, 19, FLOOR_TOP, 0, x % 40 ? colour : stripe); oval(g, x + 10, 20, .9, .9, "#7a5434"); oval(g, x + 10, 90, .9, .9, "#7a5434"); }
    } else if (wall === "w_dots") {
      for (let r = 0; r * 16 < FLOOR_TOP; r++) for (let c = 0; c < 21; c++) oval(g, c * 16 + r % 2 * 8 + 4, r * 16 + 8, 3, 3, stripe);
    } else if (wall === "w_hearts") {
      for (let r = 0; r * 22 < FLOOR_TOP; r++) for (let c = 0; c < 12; c++) heart(g, c * 28 + r % 2 * 14 + 8, r * 22 + 8, 1, r % 2 ? stripe : "#ffb3cc");
    } else if (wall === "w_bubble") {
      box(g, 0, FLOOR_TOP - 34, W, 34, 0, "#fffdf6"); for (let x = 0; x < W; x += 12) line(g, [[x, FLOOR_TOP - 34], [x, FLOOR_TOP]], "#d6ecf4", .8);
      line(g, [[0, FLOOR_TOP - 22], [W, FLOOR_TOP - 22]], "#d6ecf4", .8); line(g, [[0, FLOOR_TOP - 10], [W, FLOOR_TOP - 10]], "#d6ecf4", .8);
      for (let i = 0; i < 22; i++) { const r = 2 + i % 4 * 1.6; g.strokeStyle = "#ffffffcc"; g.lineWidth = 1; g.beginPath(); g.arc(starX(i), starY(i, 70) + 4, r, 0, 7); g.stroke(); oval(g, starX(i) - r * .35, starY(i, 70) + 4 - r * .35, r * .25, r * .2, "#ffffff"); }
    } else if (wall === "w_splat") {
      for (let i = 0; i < 16; i++) { const c = ["#ff8fa8", "#ffd27a", "#8fd0c8", "#b9a4e8", "#7ab8ff"][i % 5], sx = starX(i), sy = starY(i, 100) + 4;
        oval(g, sx, sy, 5 + i % 3 * 2, 4 + i % 2 * 2, c + "aa"); oval(g, sx + 7, sy - 4, 1.6, 1.6, c + "aa"); oval(g, sx - 6, sy + 5, 1.2, 1.2, c + "aa"); }
    } else if (wall === "w_music") {
      for (let x = 16; x < W; x += 32) box(g, x, 0, 16, FLOOR_TOP, 0, stripe);
      for (let i = 0; i < 12; i++) note(g, starX(i), starY(i, 90) + 16, ["#b9a4e8", "#ff8fb3", "#7ab8ff"][i % 3]);
    } else if (wall === "w_paws") {
      for (let i = 0; i < 18; i++) paw(g, starX(i), starY(i, 96) + 10, stripe);
    } else if (wall === "w_leaf") {
      for (let i = 0; i < 46; i++) oval(g, starX(i), starY(i, 104) + 4, 7 + i % 3 * 2, 4 + i % 2 * 2, ["#86c46f", "#6fb05a", "#a8d98f"][i % 3]);
    } else if (wall === "w_space") {
      for (let i = 0; i < 40; i++) oval(g, starX(i), starY(i, 106), .6 + i % 3 * .4, .6 + i % 3 * .4, i % 7 ? "#fff4cf" : "#c5a3ff");
      glow(g, 70, 40, 30, "#c5a3ff33"); glow(g, 250, 70, 26, "#7ab8ff33");
    } else if (wall === "w_sweets") {
      for (let x = 10; x < W; x += 40) { line(g, [[x, 0], [x + 12, FLOOR_TOP]], "#ffb3cc", 5); line(g, [[x + 6, 0], [x + 18, FLOOR_TOP]], "#ffffff", 2); }
    } else if (wall === "w_rainbow") {
      ["#ffb3c6", "#ffd2a8", "#fff0a8", "#c9ecb6", "#bfe0f8", "#d9ccf6"].forEach((c, i) => box(g, 0, i * FLOOR_TOP / 6, W, FLOOR_TOP / 6 + 1, 0, c));
      [[60, 30], [250, 50]].forEach(([x, y]) => cloud(g, x, y, .5));
    } else if (wall === "w_stone" || wall === "w_cave") {
      const cave = wall === "w_cave";
      for (let r = 0; r * 16 < FLOOR_TOP; r++) for (let c = -1; c < 9; c++) {
        const x = c * 38 + r % 2 * 19 + (r * 7 + c * 5) % 6, w = 32 + (r + c) % 3 * 3;
        box(g, x, r * 16 + 2, w, 13, 5, cave ? ((r + c) % 3 ? stripe : "#574660") : ((r + c) % 3 ? stripe : "#9d97a8"));
      }
      if (cave) for (let i = 0; i < 12; i++) twinkle(g, starX(i), starY(i, 100) + 6, 1.6 + i % 2, ["#c5a3ff", "#8fd0f0"][i % 2]);
    } else if (wall === "w_lab") {
      for (let r = 0; r * 14 < FLOOR_TOP; r++) for (let c = 0; c < 20; c++) box(g, c * 16 + .5, r * 14 + .5, 15, 13, 1, (r + c) % 5 ? colour : stripe);
      box(g, 0, FLOOR_TOP - 30, W, 4, 0, "#62b083");
    } else if (wall === "w_curtain") {
      for (let x = 0; x < W; x += 16) { box(g, x, 0, 8, FLOOR_TOP, 0, stripe); line(g, [[x + 12, 0], [x + 12, FLOOR_TOP]], "#cf4552", 1.4); }
      box(g, 0, 0, W, 10, 0, "#7a1f2a"); for (let x = 0; x < W; x += 16) oval(g, x + 8, 10, 8, 4, "#7a1f2a");
      line(g, [[0, 12], [W, 12]], "#ffd93b", 1.4);
    } else if (wall === "w_aqua") {
      const fill = g.createLinearGradient(0, 0, 0, FLOOR_TOP);
      fill.addColorStop(0, "#5cc0e8"); fill.addColorStop(1, "#1f6f9e");
      g.fillStyle = fill; g.fillRect(0, 0, W, FLOOR_TOP);
      for (let i = 0; i < 18; i++) { g.strokeStyle = "#d6f4f8aa"; g.lineWidth = 1; g.beginPath(); g.arc(starX(i), starY(i, 100) + 4, 1.4 + i % 3, 0, 7); g.stroke(); }
      for (let x = 10; x < W; x += 34) line(g, [[x, FLOOR_TOP], [x + 4, FLOOR_TOP - 16], [x - 2, FLOOR_TOP - 30], [x + 3, FLOOR_TOP - 42]], "#3f9f6a", 3);
    } else if (wall === "w_bakery") {
      for (let x = 0; x < W; x += 24) box(g, x, 0, 12, FLOOR_TOP, 0, stripe);
      for (let i = 0; i < 10; i++) { const x = starX(i), y = starY(i, 80) + 12; box(g, x - 4, y, 8, 6, 1, "#d9a86c"); oval(g, x, y, 5, 3.4, ["#ff8fb3", "#fffdf6", "#b9a4e8"][i % 3]); oval(g, x, y - 3.4, 1.4, 1.4, "#e8553f"); }
    } else if (wall === "w_wizard") {
      for (let i = 0; i < 36; i++) oval(g, starX(i), starY(i, 104), .6 + i % 3 * .4, .6 + i % 3 * .4, "#fff4cf");
      for (let i = 0; i < 8; i++) twinkle(g, starX(i + 40), starY(i + 40, 96) + 6, 2.6, "#ffd93b");
      [[60, 30], [250, 70]].forEach(([x, y]) => { oval(g, x, y, 7, 7, "#fff4cf"); oval(g, x + 3, y - 2, 6.4, 6.4, colour); });
    } else if (wall === "w_jungle") {
      for (let i = 0; i < 26; i++) { const x = starX(i), y = starY(i, 108), c = ["#4f9a45", "#6fb35a", "#3d8a3a"][i % 3];
        shape(g, [[x, y], [x + 14, y - 8], [x + 28, y], [x + 14, y + 6]], c); line(g, [[x, y], [x + 28, y]], "#2f6f2e", .8); }
    } else if (wall === "w_star") {
      for (let x = 16; x < W; x += 32) box(g, x, 0, 16, FLOOR_TOP, 0, stripe);
      for (let i = 0; i < 16; i++) twinkle(g, starX(i), starY(i, 100) + 6, 2.6 + i % 3, "#ffd93b");
    } else {
      for (let x = 16; x < W; x += 32) box(g, x, 0, 16, FLOOR_TOP, 0, stripe);
      if (wall === "w_night") for (let i = 0; i < 30; i++) oval(g, starX(i), starY(i, 100), .7 + i % 3 * .3, .7 + i % 3 * .3, "#fff4cf");
      if (wall === "w_candy") for (let i = 0; i < 18; i++) oval(g, starX(i), starY(i, 100), 1.4, 1.4, ["#8fd0c8", "#ffd27a", "#b9a4e8"][i % 3]);
    }
  }
  // Floors are drawn in perspective: lines across get further apart towards the front, and lines
  // going back all point at one spot far behind the wall, so a room has depth.
  const FLOOR_ROWS = [0, .1, .23, .39, .58, .8, 1.06], VANISH_Y = -150;
  const floorY = k => ROOM_FLOOR + (H - ROOM_FLOOR) * k;
  const floorX = (x, y) => W / 2 + (x - W / 2) * (y - ROOM_FLOOR - VANISH_Y) / -VANISH_Y;      // x at the back, moved out to row y
  function perspGrid(g, across, fill, colour) {
    for (let r = 0; r + 1 < FLOOR_ROWS.length; r++) {
      const y0 = floorY(FLOOR_ROWS[r]), y1 = floorY(FLOOR_ROWS[r + 1]);
      for (let c = -across; c < across * 2; c++) {
        const a = c * W / across, b = (c + 1) * W / across, tile = fill && fill(r, c);
        if (tile) shape(g, [[floorX(a, y0), y0], [floorX(b, y0), y0], [floorX(b, y1), y1], [floorX(a, y1), y1]], tile);
      }
      if (colour) line(g, [[0, y0], [W, y0]], colour, .8);
    }
    if (colour) for (let c = -across; c <= across * 2; c++) { const a = c * W / across; line(g, [[floorX(a, ROOM_FLOOR), ROOM_FLOOR], [floorX(a, H + 10), H + 10]], colour, .8); }
  }
  function homeFloor(g, floor, p = 0) {
    const plank = colour => {      // long boards going back, with their ends staggered
      for (let c = -8; c <= 16; c++) { const a = c * 24; line(g, [[floorX(a, ROOM_FLOOR), ROOM_FLOOR], [floorX(a, H + 10), H + 10]], colour, .8); }
      for (let r = 1; r + 1 < FLOOR_ROWS.length; r++) for (let c = -8; c <= 16; c++) if ((c + r * 3) % 5 === 0) {
        const y = floorY(FLOOR_ROWS[r]); line(g, [[floorX(c * 24, y), y], [floorX((c + 1) * 24, y), y]], colour, .8);
      }
    };
    g.fillStyle = FLOORS[floor] || FLOORS.f_wood; g.fillRect(0, ROOM_FLOOR, W, H - ROOM_FLOOR);
    if (NEW_FLOORS[floor]) NEW_FLOORS[floor](g, W, ROOM_FLOOR, H, starX, starY, p);
    else if (floor === "f_check") perspGrid(g, 12, (r, c) => (r + c) % 2 ? "#ffc9dc" : null);
    else if (floor === "f_grass") { patches(g, "#b6df9f", ROOM_FLOOR + 6); flowers(g, ROOM_FLOOR + 10, ["#ff9fb5", "#fff0a8", "#c7b4f0"], 10); }
    else if (floor === "f_cloud") { for (let i = 0; i < 12; i++) cloud(g, (i * 67 + 21) % W, ROOM_FLOOR + 10 + (i * 23) % 56, .8, "#ffffff"); }
    else if (floor === "f_carpet") { for (let r = 0; r < 6; r++) for (let c = 0; c < 16; c++) oval(g, c * 20 + r % 2 * 10 + 5, ROOM_FLOOR + 6 + r * 11, 1.6, 1.2, "#cdbcf2"); }
    else if (floor === "f_tile") perspGrid(g, 14, null, "#fffdf6");
    else if (floor === "f_sand") { for (let i = 0; i < 60; i++) oval(g, starX(i), ROOM_FLOOR + 4 + starY(i, 62), .8, .8, i % 2 ? "#e2c27e" : "#fff4d4"); }
    else if (floor === "f_rainbow") { ["#ff9fb5", "#ffc59a", "#ffe9a0", "#b6e3a8", "#a9d4f5", "#cdbcf2"].forEach((c, i) => box(g, 0, ROOM_FLOOR + i * 12, W, 12, 0, c)); }
    else if (floor === "f_gold") { plank("#d9a93a"); for (let i = 0; i < 16; i++) twinkle(g, starX(i), ROOM_FLOOR + 6 + starY(i, 58), 1.6, "#fff6c8"); }
    else if (floor === "f_red") { [6, H - ROOM_FLOOR - 8].forEach(dy => line(g, [[0, ROOM_FLOOR + dy], [W, ROOM_FLOOR + dy]], "#ffd27a", 1.6)); for (let i = 0; i < 20; i++) oval(g, starX(i), ROOM_FLOOR + 14 + starY(i, 40), 1, 1, "#e8707a"); }
    else if (floor === "f_ice") { for (let i = 0; i < 14; i++) line(g, [[starX(i), ROOM_FLOOR + 6 + starY(i, 56)], [starX(i) + 14, ROOM_FLOOR + 2 + starY(i, 56)]], "#ffffff", 1.4); for (let i = 0; i < 8; i++) twinkle(g, starX(i + 20), ROOM_FLOOR + 6 + starY(i + 20, 58), 1.6, "#ffffff"); }
    else if (floor === "f_stage") { plank("#7a5434"); glow(g, 90, ROOM_FLOOR + 30, 40, "#fff6c855"); glow(g, 230, ROOM_FLOOR + 34, 40, "#ffc9e355"); }
    else if (floor === "f_moon") { for (let i = 0; i < 14; i++) { const r = 2 + i % 4 * 1.6; oval(g, starX(i), ROOM_FLOOR + 8 + starY(i, 54), r * 1.6, r * .7, "#b2b2c6"); oval(g, starX(i), ROOM_FLOOR + 7.4 + starY(i, 54), r * 1.2, r * .45, "#bdbdcf"); } }
    else if (floor === "f_candy") { for (let i = 0; i < 70; i++) box(g, starX(i), ROOM_FLOOR + 4 + starY(i, 62), 3, 1.2, .5, ["#ffffff", "#8fd0c8", "#ffd27a", "#b9a4e8", "#ff5f7a"][i % 5]); }
    else if (floor === "f_stone") { for (let r = 0; r < 5; r++) for (let c = 0; c < 9; c++) box(g, c * 38 + r % 2 * 19 + 1, ROOM_FLOOR + r * 14 + 1, 35, 12, 4, (r + c) % 3 ? "#a6a0b2" : "#8d8798"); }
    else if (floor === "f_crystal") { for (let i = 0; i < 18; i++) { const x = starX(i), y = ROOM_FLOOR + 8 + starY(i, 56); shape(g, [[x - 3, y], [x, y - 7], [x + 3, y]], ["#c5a3ff", "#8fd0f0", "#ff9fd6"][i % 3]); } for (let i = 0; i < 10; i++) twinkle(g, starX(i + 30), ROOM_FLOOR + 6 + starY(i + 30, 58), 1.6, "#ffffff"); }
    else if (floor === "f_starry") { for (let i = 0; i < 30; i++) twinkle(g, starX(i), ROOM_FLOOR + 4 + starY(i, 62), 1 + i % 3 * .6, i % 4 ? "#fff4cf" : "#c5a3ff"); }
    else if (floor === "f_diamond") { for (let r = 0; r < 5; r++) for (let c = 0; c < 17; c++) shape(g, [[c * 20 + r % 2 * 10, ROOM_FLOOR + 6 + r * 14], [c * 20 + r % 2 * 10 + 6, ROOM_FLOOR + r * 14], [c * 20 + r % 2 * 10 + 12, ROOM_FLOOR + 6 + r * 14], [c * 20 + r % 2 * 10 + 6, ROOM_FLOOR + 12 + r * 14]], (r + c) % 3 ? "#e3f6fb" : "#ffffff"); for (let i = 0; i < 10; i++) twinkle(g, starX(i), ROOM_FLOOR + 6 + starY(i, 58), 1.8, "#ffffff"); }
    else plank("#c2915a");
    box(g, 0, ROOM_FLOOR - 4, W, 5, 0, "#fffdf6");
  }
  function homeWindow(g, wall) {
    const dark = ["w_night", "w_castle"].includes(wall);
    box(g, 196, 26, 60, 46, 3, "#fffdf6"); box(g, 200, 30, 52, 38, 2, dark ? "#1f2a5c" : "#a9dcec");
    if (dark) { oval(g, 238, 42, 6, 6, "#fff4cf"); oval(g, 241, 40, 5.4, 5.4, "#1f2a5c"); } else cloud(g, 226, 50, .62);
    line(g, [[226, 30], [226, 68]], "#fffdf6", 2); line(g, [[200, 49], [252, 49]], "#fffdf6", 2);
  }
  const flags = (g, y) => { for (let i = 0; i < 16; i++) { line(g, [[i * 20, y + i % 2 * 3], [i * 20 + 20, y + (i + 1) % 2 * 3]], "#27324f", .8); shape(g, [[i * 20 + 5, y + 2], [i * 20 + 15, y + 2], [i * 20 + 10, y + 11]], ["#ff5f7a", "#ffd93b", "#8fd0c8", "#b9a4e8"][i % 4]); } };
  // What each kind of room has built in (pixel.py HOME_ROOMS), painted on its back wall or its floor.
  const ROOM_ART = {
    living(g, room) {
      homeWindow(g, room.wall);
      box(g, 92, 34, 40, 30, 2, "#c08a56"); box(g, 95, 37, 34, 24, 1, "#a9dcec");
      shape(g, [[95, 61], [107, 45], [116, 54], [121, 48], [129, 61]], "#62b083"); oval(g, 122, 43, 3, 3, "#ffe14a");
      line(g, [[160, 0], [160, 14]], "#27324f", 1); shape(g, [[150, 22], [170, 22], [164, 14], [156, 14]], "#ffd27a");
    },
    r_bed(g, room) {
      homeWindow(g, room.wall);
      [[188, 1], [264, -1]].forEach(([x, way]) => shape(g, [[x, 22], [x + way * 14, 22], [x + way * 9, 76], [x - way * 2, 78]], "#ff9fb5"));
      box(g, 184, 20, 84, 4, 2, "#a9744a");
      box(g, 92, 30, 34, 28, 2, "#a9744a"); box(g, 95, 33, 28, 22, 1, "#27324f");
      oval(g, 104, 42, 4, 4, "#fff4cf"); oval(g, 106, 40, 3.6, 3.6, "#27324f"); twinkle(g, 115, 46, 2, "#fff4cf");
      [[40, 20], [140, 12], [290, 16]].forEach(([x, y]) => twinkle(g, x, y, 3, "#ffffffcc"));
    },
    r_kitchen(g, room) {
      homeWindow(g, room.wall);
      box(g, 66, 22, 108, 26, 2, "#fffdf6"); [0, 1, 2, 3].forEach(i => { box(g, 69 + i * 26.5, 25, 24, 20, 1, "#ffd9e3"); box(g, 79 + i * 26.5, 33, 4, 2, 1, "#a9744a"); });
      box(g, 66, 80, 108, 32, 1, "#fffdf6"); box(g, 64, 76, 112, 5, 1, "#c9c9e8");
      [0, 1, 2, 3].forEach(i => { box(g, 69 + i * 26.5, 84, 24, 24, 1, "#ffd9e3"); oval(g, 81 + i * 26.5, 88, 1.4, 1.4, "#a9744a"); });
      box(g, 104, 74, 26, 4, 1, "#a9dcec"); line(g, [[117, 74], [117, 66], [123, 66]], "#a9a9c8", 1.6);
      [[188, "#ff8fa8"], [276, "#ffd27a"]].forEach(([x, c]) => { line(g, [[x, 22], [x, 30]], "#8a8a9a", .8); oval(g, x, 36, 6, 6, c); line(g, [[x, 42], [x, 50]], "#8a5f3c", 1.6); });
    },
    r_play(g, room) {
      homeWindow(g, room.wall);
      flags(g, 6);
      box(g, 80, 30, 76, 46, 2, "#a9744a"); box(g, 83, 33, 70, 40, 1, "#3f6b58");
      line(g, [[92, 62], [100, 50], [108, 62]], "#fffdf6", 1.2); box(g, 94, 62, 12, 8, 0, "#fffdf6aa");
      oval(g, 130, 46, 5, 5, "#ffe39a"); line(g, [[118, 66], [124, 60], [130, 66], [136, 60], [142, 66]], "#ff9fb5", 1.2);
      [[40, 70, "#ffd93b"], [60, 40, "#ff8fa8"], [176, 56, "#8fd0c8"], [290, 40, "#b9a4e8"]].forEach(([x, y, c]) => twinkle(g, x, y, 5, c));
    },
    r_garden(g) {
      g.fillStyle = "#ffe14a"; g.beginPath(); g.arc(266, 26, 12, 0, 7); g.fill();
      for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; line(g, [[266 + Math.cos(a) * 16, 26 + Math.sin(a) * 16], [266 + Math.cos(a) * 21, 26 + Math.sin(a) * 21]], "#ffe14a", 1.6); }
      line(g, [[0, 92], [W, 92]], "#fffdf6", 2); line(g, [[0, 102], [W, 102]], "#fffdf6", 2);
      for (let x = 6; x < W; x += 14) shape(g, [[x - 4, 108], [x - 4, 86], [x, 82], [x + 4, 86], [x + 4, 108]], "#fffdf6");
      [70, 160, 250].forEach((x, i) => { oval(g, x, 102, 16, 10, i % 2 ? "#569f70" : "#62b083"); oval(g, x - 5, 98, 2, 2, "#ff8fa8"); oval(g, x + 6, 100, 2, 2, "#ffd27a"); });
      [[120, 40], [128, 36]].forEach(([x, y]) => { oval(g, x - 2, y, 2.4, 1.6, "#ff8fc7"); oval(g, x + 2, y, 2.4, 1.6, "#ff8fc7"); });     // butterflies
    },
    r_attic(g) {
      shape(g, [[0, 0], [54, 0], [0, 34]], "#8a5f3c"); shape(g, [[W, 0], [W - 54, 0], [W, 34]], "#8a5f3c");
      line(g, [[0, 34], [54, 0]], "#6d4a2c", 3); line(g, [[W, 34], [W - 54, 0]], "#6d4a2c", 3);
      box(g, 0, 6, W, 5, 0, "#7a5434");
      oval(g, 160, 50, 18, 18, "#fffdf6"); oval(g, 160, 50, 15, 15, "#1f2a5c");
      [[154, 44], [166, 52], [158, 58]].forEach(([x, y]) => oval(g, x, y, .9, .9, "#fff4cf"));
      line(g, [[145, 50], [175, 50]], "#fffdf6", 1.6); line(g, [[160, 35], [160, 65]], "#fffdf6", 1.6);
      line(g, [[100, 11], [100, 30]], "#27324f", 1); glow(g, 100, 34, 18, "#ffe7a088"); oval(g, 100, 34, 4, 5, "#fff6c8");
      [[56, 11], [70, 11], [62, 24]].forEach(p => line(g, [[56, 11], p], "#fffdf6aa", .6));     // a cobweb
      line(g, [[62, 15], [66, 11]], "#fffdf6aa", .6); line(g, [[59, 17], [64, 18]], "#fffdf6aa", .6);
    },
    r_games(g) {
      flags(g, 8);
      glow(g, 160, 50, 36, "#c5a3ff55");
      box(g, 132, 34, 56, 32, 6, "#b9a4e8"); box(g, 135, 37, 50, 26, 5, "#2f3a72");
      line(g, [[150, 56], [150, 44]], "#8fd0c8", 2); oval(g, 150, 43, 3.4, 3.4, "#ff5f7a");
      [[168, 46, "#ffd93b"], [176, 52, "#8fd0c8"], [168, 54, "#ff8fa8"]].forEach(([x, y, c]) => oval(g, x, y, 2.6, 2.6, c));
      [[64, "#ff8fa8"], [234, "#7ab8ff"]].forEach(([x, c]) => { box(g, x, 30, 30, 40, 1, c); twinkle(g, x + 15, 46, 6, "#fff4cf"); box(g, x + 5, 60, 20, 4, 1, "#fffdf6"); });
    },
    r_pool(g, room) {
      homeWindow(g, room.wall);
      oval(g, 70, 54, 12, 12, "#ff5f7a"); oval(g, 70, 54, 6.4, 6.4, WALLS[room.wall] ? WALLS[room.wall][0] : "#fdf1d8");
      [0, 1, 2, 3].forEach(i => box(g, 70 + Math.cos(i * 1.57 + .78) * 9 - 2, 54 + Math.sin(i * 1.57 + .78) * 9 - 2, 4, 4, 1, "#fffdf6"));
      box(g, 78, FLOOR_TOP + 14, 164, 40, 8, "#fffdf6"); box(g, 82, FLOOR_TOP + 18, 156, 32, 6, "#5cc4e6");
      for (let i = 0; i < 6; i++) line(g, [[96 + i * 24, FLOOR_TOP + 26 + i % 2 * 12], [108 + i * 24, FLOOR_TOP + 26 + i % 2 * 12]], "#bfeaf2", 1.4);
      [226, 232].forEach(x => line(g, [[x, FLOOR_TOP + 8], [x, FLOOR_TOP + 26]], "#c9c9e8", 1.4));
      [12, 18].forEach(dy => line(g, [[226, FLOOR_TOP + dy], [232, FLOOR_TOP + dy]], "#c9c9e8", 1.2));
    },
    r_secret(g) {
      [70, 250].forEach(x => { glow(g, x, 40, 24, "#ffb35c66"); box(g, x - 2, 42, 4, 16, 1, "#8a5f3c"); shape(g, [[x - 5, 42], [x + 5, 42], [x, 28]], "#ffa95c"); shape(g, [[x - 2.4, 42], [x + 2.4, 42], [x, 34]], "#ffe39a"); });
      glow(g, 160, 82, 34, "#c5a3ff55");
      [[146, 108, 8, 22, "#b9a4e8"], [160, 108, 10, 30, "#c5a3ff"], [174, 108, 8, 20, "#8fd0c8"]].forEach(([x, y, w, h, c]) => shape(g, [[x - w / 2, y], [x - w / 2, y - h + 6], [x, y - h], [x + w / 2, y - h + 6], [x + w / 2, y]], c));
      [[120, 106], [126, 104], [200, 106], [194, 103], [206, 104]].forEach(([x, y]) => oval(g, x, y, 3, 2, "#ffe14a"));
    },
    r_bath(g, room) {
      homeWindow(g, room.wall);
      oval(g, 110, 46, 16, 20, "#ffd27a"); oval(g, 110, 46, 13, 17, "#bfe6f2"); line(g, [[104, 38], [110, 32]], "#ffffff", 1.6);
      box(g, 96, 70, 28, 4, 1, "#fffdf6"); oval(g, 102, 67, 3, 3, "#ff8fc7"); box(g, 114, 62, 4, 8, 1, "#8fd0c8");
      line(g, [[140, 44], [176, 44]], "#c9c9e8", 2); box(g, 144, 44, 12, 22, 2, "#ff8fa8"); box(g, 159, 44, 12, 18, 2, "#8fd0c8"); line(g, [[144, 60], [156, 60]], "#ffffff", 1.2);
      [[52, 30, 6], [70, 20, 4], [276, 18, 5], [290, 34, 3.4]].forEach(([x, y, r]) => { g.strokeStyle = "#ffffff"; g.lineWidth = 1.2; g.beginPath(); g.arc(x, y, r, 0, 7); g.stroke(); });
    },
    r_art(g, room) {
      homeWindow(g, room.wall);
      line(g, [[30, 18], [180, 24]], "#8a5f3c", .8);
      [[44, "#ff8fa8"], [80, "#7ab8ff"], [116, "#ffd27a"], [152, "#8fd0c8"]].forEach(([x, c], i) => {
        const y = 19 + (x - 30) * .04; box(g, x - 11, y - 1, 22, 26, 1, "#c9b48c"); box(g, x - 10, y, 20, 24, 1, "#fffdf6"); box(g, x - 2, y - 2, 4, 4, 1, "#ff5f7a");
        if (i % 2) oval(g, x, y + 11, 6, 6, c); else shape(g, [[x - 7, y + 20], [x, y + 6], [x + 7, y + 20]], c);
        oval(g, x - 5, y + 5, 2, 2, "#ffd93b"); });
      box(g, 60, 62, 70, 40, 2, "#d9a86c"); box(g, 64, 66, 62, 32, 1, "#fffdf6");
      shape(g, [[66, 96], [80, 74], [94, 88], [106, 70], [124, 96]], "#62b083"); oval(g, 112, 74, 4, 4, "#ffd93b"); heart(g, 76, 74, .9, "#ff8fa8");
      [[150, "#ff5f7a"], [160, "#ffd93b"], [170, "#7ab8ff"]].forEach(([x, c]) => { box(g, x - 4, 100, 8, 10, 2, "#fffdf6"); box(g, x - 4, 100, 8, 3, 1, c); });
    },
    r_music(g) {
      [[60, "#ffd27a"], [160, "#ff8fc7"], [260, "#8fd0c8"]].forEach(([x, c]) => { shape(g, [[x - 6, 0], [x + 6, 0], [x + 30, FLOOR_TOP], [x - 30, FLOOR_TOP]], c + "22"); box(g, x - 7, 0, 14, 6, 2, "#27324f"); oval(g, x, 6, 5, 2, c); });
      [[34, 54], [286, 54]].forEach(([x, y]) => { box(g, x - 14, y - 20, 28, 54, 2, "#27324f"); oval(g, x, y - 6, 8, 8, "#4a5578"); oval(g, x, y - 6, 3.4, 3.4, "#27324f"); oval(g, x, y + 18, 11, 11, "#4a5578"); oval(g, x, y + 18, 4.6, 4.6, "#27324f"); });
      box(g, 120, 28, 80, 30, 4, "#ff5f7a"); box(g, 124, 32, 72, 22, 3, "#ffe39a");
      ["#ff5f7a", "#7ab8ff", "#62b083", "#b9a4e8"].forEach((c, i) => note(g, 136 + i * 16, 48 - i % 2 * 4, c));
      line(g, [[0, 74], [W, 74]], "#ffd27a", 1.6); for (let x = 6; x < W; x += 12) oval(g, x, 74, 2.2, 2.2, ["#ff5f7a", "#ffd93b", "#8fd0c8", "#c5a3ff"][x / 12 % 4 | 0]);
    },
    r_library(g) {
      [[24, 120], [200, 296]].forEach(([a, b]) => {
        box(g, a, 8, b - a, FLOOR_TOP - 8, 2, "#8a5f3c");
        for (let row = 0; row < 4; row++) {
          box(g, a + 3, 11 + row * 25, b - a - 6, 22, 1, "#5a3a22");
          for (let x = a + 5, i = row; x < b - 7; i++) { const w = 4 + (i * 7) % 4, h = 14 + (i * 5) % 7;
            box(g, x, 33 + row * 25 - h, w, h, .5, ["#e8553f", "#7ab8ff", "#ffd27a", "#62b083", "#b9a4e8", "#ff8fa8", "#fffdf6"][i % 7]); x += w + .8; }
        }
      });
      box(g, 132, 26, 56, 40, 2, "#fffdf6"); box(g, 136, 30, 48, 32, 1, "#a9dcec"); cloud(g, 160, 48, .5); line(g, [[160, 30], [160, 62]], "#fffdf6", 2);
      line(g, [[160, 70], [160, 84]], "#ffd27a", 1.2); glow(g, 160, 92, 18, "#fff2a066"); shape(g, [[150, 92], [170, 92], [165, 84], [155, 84]], "#62b083");
    },
    r_pets(g, room) {
      homeWindow(g, room.wall);
      [[64, 30, "#ff8fa8"], [120, 24, "#7ab8ff"]].forEach(([x, y, c]) => { box(g, x - 16, y, 32, 28, 2, c); box(g, x - 13, y + 3, 26, 22, 1, "#fffdf6"); paw(g, x, y + 18, c); });
      box(g, 60, 72, 30, 3, 1, "#a9744a"); [66, 74, 82].forEach(x => { line(g, [[x, 75], [x, 82]], "#8a8a9a", 1); oval(g, x, 84, 2, 2, "#8a8a9a"); });
      shape(g, [[150, 60], [152, 54], [158, 57], [168, 57], [174, 54], [176, 60], [174, 66], [168, 63], [158, 63], [152, 66]], "#fffdf6");
      [[30, FLOOR_TOP + 12, "#ff8fa8"], [290, FLOOR_TOP + 10, "#7ab8ff"]].forEach(([x, y, c]) => { oval(g, x, y, 10, 3.4, c); oval(g, x, y - 1, 7, 2, "#a9744a"); });
    },
    r_tree(g) {
      box(g, 140, 0, 40, FLOOR_TOP, 4, "#8a5f3c"); for (let y = 8; y < FLOOR_TOP; y += 16) line(g, [[146, y], [152, y + 6]], "#6d4a2c", 1.2);
      oval(g, 160, 50, 10, 12, "#5a3a22"); oval(g, 162, 52, 6, 8, "#3a2614"); oval(g, 158, 46, 2.2, 2.2, "#ffd93b"); oval(g, 163, 46, 2.2, 2.2, "#ffd93b");     // an owl's hole
      line(g, [[180, 30], [250, 16]], "#8a5f3c", 5); line(g, [[140, 40], [70, 24]], "#8a5f3c", 5);
      box(g, 222, 34, 56, 44, 22, "#7a5434"); box(g, 226, 38, 48, 36, 18, "#a9dcec"); cloud(g, 250, 58, .5); line(g, [[250, 38], [250, 74]], "#7a5434", 2);
      [[100, 18], [270, 10]].forEach(([x, y]) => { oval(g, x, y, 4, 3, "#ff8fa8"); oval(g, x + 3, y - 2, 2.4, 2.2, "#ff8fa8"); shape(g, [[x + 5, y - 2], [x + 8, y - 1], [x + 5, y]], "#ffa95c"); });
    },
    r_treetop(g) {     // up in the leaves: far-off treetops, a railing and a nest
      oval(g, 268, 26, 15, 15, "#ffe27a"); oval(g, 268, 26, 11, 11, "#fff0a8");
      cloud(g, 120, 30, .8); cloud(g, 200, 18, .6);
      [[0, 92, 30], [52, 96, 26], [110, 90, 32], [176, 95, 28], [236, 91, 30], [300, 94, 26]].forEach(([x, y, r]) => { oval(g, x, y, r, r * .7, "#6fb35a"); oval(g, x - r * .3, y - r * .25, r * .45, r * .3, "#8fcf72"); });
      [[0, 0, 46, 30], [320, 0, 46, 30]].forEach(([x, y, rx, ry]) => { oval(g, x, y, rx, ry, "#4f9a45"); oval(g, x + (x ? -18 : 18), y + 12, 20, 14, "#6fb35a"); });
      [[150, 44], [180, 54]].forEach(([x, y]) => line(g, [[x - 5, y - 2], [x, y], [x + 5, y - 2]], "#3d4a5c", 1.4));
      for (let x = 4; x < W; x += 30) box(g, x, FLOOR_TOP - 28, 5, 28, 1, "#8a5f3c");
      [FLOOR_TOP - 28, FLOOR_TOP - 15].forEach(y => box(g, 0, y, W, 4, 1, "#a9744a"));
      oval(g, 250, FLOOR_TOP - 32, 16, 7, "#8a5f3c"); oval(g, 250, FLOOR_TOP - 34, 12, 4, "#5a3a22");
      [[244, "#bfe6f2"], [251, "#fffdf6"], [257, "#bfe6f2"]].forEach(([x, c]) => oval(g, x, FLOOR_TOP - 37, 3.4, 4.2, c));
    },
    r_space(g) {
      oval(g, 160, 50, 34, 34, "#c9c9e8"); oval(g, 160, 50, 29, 29, "#0b0f2c");
      oval(g, 160, 54, 16, 16, "#5aa8e8"); shape(g, [[150, 46], [158, 42], [160, 50], [152, 58]], "#62b083"); shape(g, [[164, 56], [172, 50], [174, 60], [166, 66]], "#62b083");
      [[136, 34], [184, 30], [180, 74], [140, 70]].forEach(([x, y]) => oval(g, x, y, 1, 1, "#fff4cf"));
      [0, 1, 2, 3, 4, 5, 6, 7].forEach(i => oval(g, 160 + Math.cos(i * .785) * 31.5, 50 + Math.sin(i * .785) * 31.5, 1.6, 1.6, "#8a8aa8"));
      oval(g, 60, 34, 14, 14, "#ffb35c"); g.strokeStyle = "#c5a3ff"; g.lineWidth = 2; g.beginPath(); g.ellipse(60, 34, 24, 5, -.3, 0, 7); g.stroke(); oval(g, 60, 34, 14, 5, "#ffb35c");
      oval(g, 270, 26, 9, 9, "#fff4cf"); oval(g, 274, 23, 8, 8, "#151b45");
      line(g, [[230, 80], [262, 68]], "#ffffff88", 1.4); twinkle(g, 264, 67, 3, "#ffffff");
      box(g, 90, 66, 24, 34, 2, "#fffdf6"); box(g, 93, 69, 18, 28, 1, "#27324f"); shape(g, [[102, 72], [106, 80], [106, 90], [98, 90], [98, 80]], "#ff5f7a"); oval(g, 102, 83, 2, 2, "#7ab8ff");
    },
    r_bakery(g, room) {
      homeWindow(g, room.wall);
      box(g, 40, 18, 120, 4, 1, "#a9744a"); box(g, 40, 44, 120, 4, 1, "#a9744a");
      [[52, "#d9a86c"], [74, "#c98a55"], [96, "#d9a86c"], [118, "#e0b97d"], [140, "#c98a55"]].forEach(([x, c], i) => { oval(g, x, 14, 8, 4, c); line(g, [[x - 4, 12], [x - 1, 15]], "#fffdf6aa", 1); });
      [52, 74, 96, 118, 140].forEach((x, i) => { box(g, x - 5, 36, 10, 8, 2, "#d9a86c"); oval(g, x, 35, 7, 4, ["#ff8fb3", "#fffdf6", "#b9a4e8", "#8fd0c8", "#ffd27a"][i]); oval(g, x, 31, 1.6, 1.6, "#e8553f"); });
      box(g, 30, 72, 140, 40, 2, "#fffdf6"); box(g, 28, 68, 144, 6, 2, "#ff8fb3"); for (let x = 36; x < 168; x += 18) box(g, x, 78, 12, 30, 2, "#ffd9e3");
      box(g, 270, 50, 40, 62, 3, "#c9c9e8"); box(g, 274, 70, 32, 24, 3, "#27324f"); glow(g, 290, 82, 12, "#ffa95c88"); oval(g, 290, 84, 8, 4, "#d9a86c");
    },
    r_cinema(g) {
      box(g, 70, 16, 180, 70, 2, "#27324f"); box(g, 76, 22, 168, 58, 1, "#bfe6f2");
      shape(g, [[76, 80], [120, 46], [150, 66], [184, 38], [244, 80]], "#62b083"); oval(g, 214, 38, 8, 8, "#ffe14a"); cloud(g, 110, 34, .5);
      [[60, 1], [260, -1]].forEach(([x, way]) => shape(g, [[x, 10], [x + way * 22, 10], [x + way * 10, 90], [x - way * 4, 90]], "#7a1f2a"));
      for (let x = 10; x < W; x += 24) { oval(g, x, 6, 2.4, 2.4, "#ffe39a"); }
      box(g, 22, 60, 30, 46, 3, "#e8553f"); box(g, 25, 64, 24, 20, 2, "#bfe6f2"); for (let i = 0; i < 8; i++) oval(g, 29 + i * 2.4, 78 - i % 3 * 3, 2.2, 2.2, "#fff6c8");
      box(g, 25, 88, 24, 6, 1, "#ffd93b"); box(g, 22, 54, 30, 8, 2, "#ffd93b");
    },
    r_aquarium(g) {
      [[20, 20, 130, 70], [170, 20, 130, 70]].forEach(([x, y, w, h], k) => {
        box(g, x - 3, y - 3, w + 6, h + 6, 3, "#5a3a22"); box(g, x, y, w, h, 2, "#7fd0ee");
        box(g, x, y + h - 10, w, 10, 0, "#f1dca5");
        for (let i = 0; i < 3; i++) line(g, [[x + 16 + i * 44, y + h - 8], [x + 20 + i * 44, y + h - 24], [x + 14 + i * 44, y + h - 36]], "#3f9f6a", 2.4);
        [[30, 24, "#ffa95c"], [80, 40, "#ff8fb3"], [104, 18, "#ffd93b"]].forEach(([dx, dy, c], i) => {
          const fx = x + (k ? w - dx : dx), way = k ? -1 : 1;
          oval(g, fx, y + dy, 6, 4, c); shape(g, [[fx - way * 5, y + dy], [fx - way * 10, y + dy - 4], [fx - way * 10, y + dy + 4]], c); oval(g, fx + way * 3, y + dy - 1, .9, .9, "#27324f"); });
        for (let i = 0; i < 5; i++) { g.strokeStyle = "#ffffffcc"; g.lineWidth = 1; g.beginPath(); g.arc(x + 20 + i * 24, y + 10 + (i * 13) % 30, 1.6 + i % 2, 0, 7); g.stroke(); }
      });
      oval(g, 160, 100, 10, 6, "#7ab8ff"); shape(g, [[150, 100], [142, 94], [144, 104]], "#7ab8ff"); oval(g, 165, 98, 1, 1, "#27324f");
    },
    r_wizard(g) {
      box(g, 130, 18, 60, 50, 30, "#5a3a22"); box(g, 134, 22, 52, 44, 26, "#151b45");
      oval(g, 160, 42, 10, 10, "#fff4cf"); oval(g, 165, 39, 9, 9, "#151b45"); twinkle(g, 146, 34, 2, "#fff4cf"); twinkle(g, 176, 56, 1.6, "#fff4cf");
      box(g, 24, 20, 80, 4, 1, "#8a5f3c"); box(g, 24, 50, 80, 4, 1, "#8a5f3c");
      [[34, "#62b083"], [50, "#ff8fb3"], [66, "#7ab8ff"], [84, "#ffd93b"], [96, "#c5a3ff"]].forEach(([x, c], i) => {
        const y = i % 2 ? 50 : 20; box(g, x - 4, y - 12, 8, 12, 3, c + "cc"); box(g, x - 1.6, y - 16, 3.2, 5, 1, "#fffdf6"); glow(g, x, y - 6, 7, c + "44"); });
      [[220, 26], [256, 18], [290, 32]].forEach(([x, y]) => { box(g, x - 2, y, 4, 12, 1, "#fffdf6"); glow(g, x, y - 3, 8, "#ffe39a88"); shape(g, [[x - 2, y], [x, y - 6], [x + 2, y]], "#ffa95c"); });
      oval(g, 250, FLOOR_TOP - 10, 22, 12, "#27324f"); oval(g, 250, FLOOR_TOP - 20, 22, 5, "#3d4a5c"); oval(g, 250, FLOOR_TOP - 21, 18, 3.6, "#62d083");
      [[244, -30], [254, -36], [250, -44]].forEach(([x, dy]) => oval(g, x, FLOOR_TOP + dy, 2.6, 2.6, "#9fe8a8aa"));
    },
    r_dino(g) {
      shape(g, [[30, 90], [70, 30], [86, 30], [126, 90]], "#8a5f3c"); shape(g, [[66, 36], [78, 22], [90, 36]], "#ff7a3a");
      [[74, 14], [84, 8], [68, 6]].forEach(([x, y]) => oval(g, x, y, 4, 3.4, "#b9b4c8aa"));
      line(g, [[76, 34], [72, 50], [76, 62]], "#ff7a3a", 2.4);
      box(g, 236, 30, 84, 22, 10, "#62b083"); oval(g, 248, 38, 4, 4, "#fffdf6"); oval(g, 249, 38, 2, 2.4, "#27324f");
      for (let i = 0; i < 5; i++) shape(g, [[240 + i * 9, 52], [244 + i * 9, 58], [248 + i * 9, 52]], "#fffdf6");
      [[256, 30], [270, 28], [284, 30]].forEach(([x, y]) => shape(g, [[x - 5, y], [x, y - 8], [x + 5, y]], "#ff8fa8"));
      [[150, 102], [176, 96], [202, 104]].forEach(([x, y]) => { oval(g, x, y, 5, 3, "#5fa25a"); [-4, 0, 4].forEach(dx => oval(g, x + dx, y - 4, 1.4, 2, "#5fa25a")); });
    },
    // 👑 Legendary rooms
    r_throne(g) {
      const x = 160, y = FLOOR_TOP;
      box(g, x - 40, y - 4, 80, 4, 0, "#c2258c");
      box(g, x - 22, y - 70, 44, 62, 6, "#ffd93b"); box(g, x - 17, y - 64, 34, 44, 4, "#c2258c"); box(g, x - 13, y - 60, 26, 36, 3, "#e0409a");
      [-22, 22].forEach(dx => { box(g, x + dx - 5, y - 40, 10, 32, 2, "#f2b630"); oval(g, x + dx, y - 42, 5, 4, "#ffe98a"); });
      box(g, x - 20, y - 22, 40, 10, 3, "#e8294f"); box(g, x - 20, y - 12, 40, 12, 2, "#f2b630");
      shape(g, [[x - 14, y - 70], [x - 14, y - 82], [x - 7, y - 75], [x, y - 86], [x + 7, y - 75], [x + 14, y - 82], [x + 14, y - 70]], "#ffd93b");
      [[-9, "#e8294f"], [0, "#4fd0ea"], [9, "#62c97a"]].forEach(([dx, c]) => oval(g, x + dx, y - 74, 2.2, 2.2, c));
      twinkle(g, x + 16, y - 84, 2.6, "#ffffff");
    },
    // ⛏️ Underground (pixel.py HOME_ROOMS "deep"). No windows down here.
    r_basement(g) {
      line(g, [[0, 8], [W, 8]], "#6d6878", 4); line(g, [[0, 15], [W, 15]], "#8a6a4a", 3);
      [90, 230].forEach(x => { line(g, [[x, 8], [x, 24]], "#27324f", 1); glow(g, x, 30, 20, "#ffe7a088"); oval(g, x, 29, 4, 5, "#fff6c8"); });
      // the dirt wall to dig at (pixel.py DIG_X)
      shape(g, [[22, FLOOR_TOP], [18, 64], [32, 40], [62, 32], [92, 42], [102, 70], [98, FLOOR_TOP]], "#7a5434");
      shape(g, [[30, FLOOR_TOP], [28, 70], [40, 50], [62, 44], [84, 52], [90, 76], [88, FLOOR_TOP]], "#946840");
      [[40, 66], [70, 58], [56, 86], [80, 92], [46, 100]].forEach(([x, y], i) => oval(g, x, y, 3, 2, i % 2 ? "#5a3a22" : "#b38250"));
      twinkle(g, 66, 74, 2.4, "#ffd93b"); twinkle(g, 44, 88, 1.6, "#ffffff");
      line(g, [[104, FLOOR_TOP - 4], [118, 56]], "#a9744f", 2.4); shape(g, [[100, FLOOR_TOP - 2], [110, FLOOR_TOP - 6], [108, FLOOR_TOP + 6], [98, FLOOR_TOP + 8]], "#c9c9e8");
      box(g, 268, 64, 40, 48, 3, "#a9744f"); line(g, [[268, 88], [308, 88]], "#8a5f3c", 1.6); box(g, 280, 46, 24, 18, 2, "#c98a55"); line(g, [[280, 55], [304, 55]], "#a9744f", 1.4);
    },
    r_cave(g) {
      for (let x = 6; x < W; x += 26) shape(g, [[x, 0], [x + 12, 0], [x + 6, 14 + (x * 7) % 18]], "#3d2f45");
      [[40, FLOOR_TOP, 22, "#c5a3ff"], [58, FLOOR_TOP, 14, "#8f6fd8"], [272, FLOOR_TOP, 26, "#8fd0f0"], [292, FLOOR_TOP, 16, "#5fb0e0"], [150, 40, 16, "#ff9fd6"]].forEach(([x, y, h, c]) => {
        glow(g, x, y - h / 2, h, c + "44");
        shape(g, [[x - 6, y], [x - 6, y - h + 6], [x, y - h], [x + 6, y - h + 6], [x + 6, y]], c); line(g, [[x - 2, y - 3], [x - 2, y - h + 6]], "#ffffffaa", 1); });
      [[110, 96], [124, 100], [210, 98]].forEach(([x, y]) => { line(g, [[x, y + 10], [x, y]], "#d6ecf4", 2); oval(g, x, y, 6, 4, "#62d0b0"); oval(g, x - 2, y - 1, 1.4, 1.4, "#ffffff"); glow(g, x, y, 8, "#62d0b044"); });
      oval(g, 190, 54, 10, 6, "#151b45"); [[186, 52], [194, 52]].forEach(([x, y]) => oval(g, x, y, 1.6, 1.6, "#ffe39a"));     // someone peeking out
    },
    r_lair(g) {
      [[60, 26], [250, 32]].forEach(([x, r]) => {
        shape(g, [[x - r, FLOOR_TOP], [x - r * .5, FLOOR_TOP - r * .7], [x + r * .4, FLOOR_TOP - r * .8], [x + r, FLOOR_TOP]], "#f2b630");
        for (let i = 0; i < 9; i++) oval(g, x - r * .7 + (i * 17) % (r * 1.4), FLOOR_TOP - 3 - (i * 7) % (r * .5), 3, 1.6, i % 2 ? "#ffd93b" : "#ffe98a");
        twinkle(g, x, FLOOR_TOP - r * .6, 2.4, "#ffffff");
      });
      oval(g, 160, 34, 22, 12, "#14080a");     // someone big is watching from the dark
      [150, 170].forEach(x => { glow(g, x, 32, 7, "#ffd93b88"); oval(g, x, 32, 3, 2, "#ffd93b"); box(g, x - .6, 30, 1.2, 4, 0, "#1b1530"); });
    },
    r_lab(g) {
      box(g, 110, 14, 100, 56, 3, "#3d4a5c"); box(g, 116, 20, 88, 44, 2, "#151b45");
      line(g, [[120, 44], [134, 44], [140, 30], [148, 56], [156, 36], [162, 44], [200, 44]], "#62d083", 1.6);
      [[124, 26, "#ff5f7a"], [132, 26, "#ffd93b"], [140, 26, "#62d083"]].forEach(([x, y, c]) => oval(g, x, y, 1.6, 1.6, c));
      box(g, 20, 70, 80, 6, 1, "#8a8aa8"); [28, 92].forEach(x => box(g, x - 2, 76, 4, 36, 1, "#6d6878"));
      [[38, "#62d083", 1], [56, "#ff8fc7", 0], [76, "#7ab8ff", 1]].forEach(([x, c, round]) => {
        if (round) { oval(g, x, 62, 7, 7, "#e6f4ef"); oval(g, x, 64, 6, 4.4, c); box(g, x - 2, 48, 4, 10, 1, "#e6f4ef"); }
        else { shape(g, [[x - 2, 48], [x + 2, 48], [x + 8, 69], [x - 8, 69]], "#e6f4ef"); shape(g, [[x - 5, 60], [x + 5, 60], [x + 8, 69], [x - 8, 69]], c); }
        oval(g, x + 1, 44, 2, 2, c + "aa"); oval(g, x - 2, 38, 1.4, 1.4, c + "88"); });
      line(g, [[270, FLOOR_TOP], [270, 40]], "#8a8aa8", 4); oval(g, 270, 36, 12, 8, "#b9b4c8"); glow(g, 270, 34, 20, "#7ab8ff55");
      line(g, [[262, 30], [252, 22], [258, 16]], "#c5a3ff", 1.4); line(g, [[280, 30], [292, 20], [286, 12]], "#c5a3ff", 1.4);
    },
    r_candy(g) {
      [[50, 34, 13, "#ff8fa8"], [270, 30, 15, "#8fd0c8"], [110, 22, 9, "#ffd27a"], [214, 24, 10, "#b9a4e8"]].forEach(([x, y, r, c]) => lolly(g, x, y, r, c));
      [[150, "#ff5f7a"], [174, "#62b083"]].forEach(([x, c]) => { line(g, [[x, 96], [x, 46], [x + 8, 38], [x + 16, 46]], "#fffdf6", 5); line(g, [[x, 92], [x, 84]], c, 5); line(g, [[x, 74], [x, 66]], c, 5); line(g, [[x, 56], [x, 48]], c, 5); });
      for (let x = 8; x < W; x += 22) { oval(g, x, FLOOR_TOP - 6, 7, 6, ["#ff8fa8", "#ffd27a", "#8fd0c8", "#b9a4e8"][x / 22 % 4 | 0]); oval(g, x - 2, FLOOR_TOP - 9, 2, 1.4, "#ffffffaa"); }
      box(g, 226, 56, 30, 36, 3, "#8a5f3c"); for (let r = 0; r < 3; r++) for (let c = 0; c < 2; c++) box(g, 229 + c * 13.5, 59 + r * 11, 11, 9, 2, "#a0703f");
      box(g, 226, 78, 30, 14, 2, "#ffd9e3"); twinkle(g, 241, 85, 3, "#ffd93b");
    },
  };
  // Half of an open doorway at the left (way 1) or right (way -1) edge of a room. The two
  // halves meet at the join, so a pal walks straight through.
  // Through it you can see a bit of the next room: its wall, and its floor at the bottom.
  function doorway(g, x, way, next) {
    const wide = 24, left = way > 0 ? x : x - wide, top = 30;
    const wall = (WALLS[next && next.wall] || WALLS.w_cream)[0], floor = FLOORS[next && next.floor] || FLOORS.f_wood;
    box(g, left - (way > 0 ? 0 : 4), top - 4, wide + 4, FLOOR_TOP - top + 4, 0, "#a9744f");      // the wooden frame
    g.save(); g.beginPath(); g.rect(way > 0 ? left : left + 3, top, wide - 3, FLOOR_TOP - top); g.clip();
    box(g, left, top, wide, FLOOR_TOP - top, 0, wall);
    box(g, left, FLOOR_TOP - 12, wide, 12, 0, floor);
    const shade = g.createLinearGradient(way > 0 ? left + wide : left, 0, way > 0 ? left : left + wide, 0);
    shade.addColorStop(0, "#1b153055"); shade.addColorStop(1, "#1b153000");
    g.fillStyle = shade; g.fillRect(left, top, wide, FLOOR_TOP - top);
    g.restore();
    box(g, way > 0 ? left + wide - 4 : left - 1, top - 4, 5, FLOOR_TOP - top + 4, 0, "#c98a55");     // the frame's edge, in front
    box(g, left - (way > 0 ? 0 : 4), top - 7, wide + 4, 4, 1, "#c98a55");
  }
  // A piece's colour (pixel.py FURN_PAINTS: 0 is how it came) and size (FURN_SIZES).
  const PAINTS = ["none", "hue-rotate(60deg)", "hue-rotate(120deg)", "hue-rotate(180deg)", "hue-rotate(240deg)", "hue-rotate(300deg)",
                  "sepia(1) saturate(3) brightness(1.05)", "grayscale(1) brightness(1.12)"];
  const SIZES = [1, 1.4, 1.9];
  const sizeOf = item => SIZES[item.size === undefined ? 1 : item.size] || 1.4;
  // ✏️ A home thing a student drew on the Make grid: three pixels a square, standing on the floor.
  const madeArt = item => item.art && PalStage.madeWorldPicture(item.art, 3);     // a 32 grid thing as big as a 16 grid one
  function drawPiece(g, item, x, y, far = 1) {
    const art = madeArt(item);
    if (!art && !FURNITURE_ART[item.key]) return;
    const s = sizeOf(item) * far;
    g.save(); g.translate(x, y); g.scale(item.flip ? -s : s, s);
    if (item.paint) g.filter = PAINTS[item.paint] || "none";
    if (art) g.drawImage(art, -Math.round(art.width / 2), -art.height);
    else FURNITURE_ART[item.key](g, 0, 0, item.p || 0);
    g.restore();
  }
  // A piece that moves isn't painted into its room: each of its pictures is made once and kept, and
  // the one for right now goes on top, with the pieces standing in front of it on top of that.
  const MOVING = new Set(PalItems.MOVING), moves = item => MOVING.has(item.key) && !item.onwall && !item.art;
  const pieceArt = new Map(), PIECE_PAD = 4;
  function pieceFrame(item, frame) {
    const far = Math.round(PalStage.scaleAt(item.y) * 50) / 50, size = sizeOf(item) * far;
    const key = [item.key, item.art ? JSON.stringify(item.art) : "", item.paint || 0, item.flip ? 1 : 0, size, frame].join("|");
    if (!pieceArt.has(key)) {
      if (pieceArt.size > 400) pieceArt.clear();
      const half = Math.ceil(50 * size) + PIECE_PAD, tall = Math.ceil(104 * size) + PIECE_PAD;
      pieceArt.set(key, {half, tall, cv: crisp(half * 2, tall + 12, ink => drawPiece(ink, Object.assign({}, item, {p: frame / PalItems.FRAMES}), half, tall, far))});
    }
    return pieceArt.get(key);
  }
  function movingPieces(g, home, slot, left, now, calm) {
    const items = roomItems(home, slot).filter(item => !item.coded && !item.onwall && !item.pic).sort((a, b) => a.y - b.y);
    const first = items.findIndex(moves);
    if (first < 0) return;
    for (const item of items.slice(first)) {
      const frame = moves(item) && !calm ? Math.floor(now / 130 + item.x) % PalItems.FRAMES : 0, art = pieceFrame(item, frame);
      g.drawImage(art.cv, Math.round(left + item.x) - art.half, Math.round(seatFeet(item.y)) - art.tall);
    }
  }
  // ---- The house plan: each room has a spot, [column, floor] (pixel.py HOUSE_W) -----------
  const slotOf = room => room.at ? (room.at[1] < 0 ? HOUSE_H - 1 - room.at[1] : room.at[1]) * HOUSE_W + room.at[0] : 0;
  const homeRooms = home => (home && home.rooms && home.rooms.length ? home.rooms : [{kind: "living", wall: "w_cream", floor: "f_wood", at: [0, 0]}]);
  /** Which room of a home stands on screen `slot`, or -1. */
  const roomAtSlot = (home, slot) => homeRooms(home).findIndex(r => slotOf(r) === slot);
  /** The room at [column, floor], or -1. */
  const roomAtSpot = (home, column, floor) => homeRooms(home).findIndex(r => r.at && r.at[0] === column && r.at[1] === floor);
  /** The rooms side by side on the floor at x, as [first screen, last screen]. A 🗝️ locked
      room (server.py secret_shut) stops a pal at its door, unless it's in there already. */
  function homeRun(home, x) {
    let slot = Math.floor(x / W);
    if (roomAtSlot(home, slot) < 0) slot = slotOf(homeRooms(home)[0]);
    const open = s => { const n = roomAtSlot(home, s); return n >= 0 && (s === slot || !homeRooms(home)[n].locked); };
    let first = slot, last = slot;
    while (first % HOUSE_W && open(first - 1)) first--;
    while ((last + 1) % HOUSE_W && open(last + 1)) last++;
    return [first, last];
  }
  /** 🗝️ The locked room a click in a home is asking to go into: on the secret door at the edge
      of a room next to it, or in the locked room itself. Its number, or -1. */
  function secretAt(home, x, y) {
    const slot = Math.floor(x / W), n = roomAtSlot(home, slot), at = x - slot * W, rooms = homeRooms(home);
    if (n < 0 || y > ROOM_FLOOR + 6) return -1;
    if (rooms[n].locked) return n;
    const [column, floor] = rooms[n].at || [0, 0], side = at < 26 ? -1 : at > W - 26 ? 1 : 0;
    const k = side && column + side >= 0 && column + side < HOUSE_W ? roomAtSpot(home, column + side, floor) : -1;
    return k >= 0 && rooms[k].locked && y > 36 * WALL_K ? k : -1;
  }
  // A shut door with a keyhole, at the left (way 1) or right (way -1) edge of a room, in front
  // of a 🗝️ locked room. Drawn where an open doorway would be.
  function secretDoor(g, x, way) {
    const left = way > 0 ? x : x - 22;
    box(g, left, 34, 22, FLOOR_TOP - 32, 2, "#3a2a5a"); box(g, left + 2, 38, 18, FLOOR_TOP - 38, 1, "#5a3f8a");
    [52, 82].forEach(y => box(g, left + 4, y, 14, 2, .5, "#3a2a5a"));
    oval(g, left + 11, 70, 3, 3, "#ffd93b"); shape(g, [[left + 9.4, 71], [left + 12.6, 71], [left + 13.4, 77], [left + 8.6, 77]], "#ffd93b");
    twinkle(g, left + 11, 28, 3, "#ffd93b");
  }
  /** The things standing in the room on screen `slot`, each with its x from that room's left. */
  const roomItems = (home, slot) => (home.items || []).filter(item => Math.floor(item.x / W) === slot).map(item => Object.assign({}, item, {x: item.x - slot * W}));
  // Stairs up, on the back wall, from the floor to a hole in the ceiling. The Treehouse and
  // the Treetop have a ladder instead. Drawn in the wall's own size (see WALL_K).
  function stairsUp(g, x, ladder) {
    box(g, x - 22, 0, 44, 10, 4, "#3a2614"); box(g, x - 18, 0, 36, 6, 3, "#1b1530");
    if (ladder) {
      [x - 8, x + 8].forEach(lx => line(g, [[lx, 0], [lx, FLOOR_TOP]], "#e0b97d", 2.4));
      for (let y = 10; y < FLOOR_TOP; y += 12) line(g, [[x - 8, y], [x + 8, y]], "#e0b97d", 2.2);
      return;
    }
    const way = x > W / 2 ? 1 : -1;      // the stairs climb towards the side wall
    shape(g, [[x - way * 30, FLOOR_TOP], [x + way * 18, 4], [x + way * 30, 4], [x - way * 18, FLOOR_TOP]], "#00000014");
    for (let i = 0; i < 9; i++) {
      const sx = x - way * 26 + way * i * 5.4, sy = FLOOR_TOP - 6 - i * 12;
      box(g, sx - 9, sy, 18, 5, 1, "#c98a55"); box(g, sx - 9, sy + 4, 18, 2, .5, "#8a5f3c");
    }
    line(g, [[x - way * 34, FLOOR_TOP - 30], [x + way * 22, -8]], "#8a5f3c", 2);
    [0, 3, 6].forEach(i => line(g, [[x - way * 26 + way * i * 5.4, FLOOR_TOP - 6 - i * 12], [x - way * 34 + way * i * 6.2, FLOOR_TOP - 30 - i * 12]], "#8a5f3c", 1.4));
  }
  // The top of the stairs from the room below: a hole in the floor with a railing round it.
  function stairsDown(g, x, ladder) {
    const y = ROOM_FLOOR + 3;
    box(g, x - 24, y, 48, 12, 3, "#5a3a22"); box(g, x - 21, y + 2, 42, 9, 2, "#1b1530");
    if (ladder) [x - 8, x + 8].forEach(lx => line(g, [[lx, y + 11], [lx, y - 8]], "#e0b97d", 2.4));
    else for (let i = 0; i < 3; i++) box(g, x - 17 + i * 4, y + 3 + i * 2.6, 26, 2.4, .6, "#c98a55");
    [x - 26, x + 26].forEach(px => box(g, px - 1.2, y - 12, 2.4, 16, .8, "#8a5f3c"));
    box(g, x - 27, y - 13, 54, 2.4, 1, "#a9744f");
  }
  const ladderRoom = room => room && (room.kind === "r_tree" || room.kind === "r_treetop");
  /** Room `slot` of a home, with its doorways, its stairs and everything put in it. */
  function homeRoom(g, home, slot, p = 0) {
    const rooms = homeRooms(home), n = Math.max(0, roomAtSlot(home, slot)), room = rooms[n];
    const [column, floor] = room.at || [0, 0];
    const left = column > 0 ? roomAtSpot(home, column - 1, floor) : -1, right = column + 1 < HOUSE_W ? roomAtSpot(home, column + 1, floor) : -1;
    const above = roomAtSpot(home, column, floor + 1), below = roomAtSpot(home, column, floor - 1);
    homeFloor(g, room.floor, p);
    g.save(); g.scale(1, WALL_K);
    homeWall(g, room.wall, p);
    (ROOM_ART[room.kind] || ROOM_ART.living)(g, room);
    roomDepth(g);
    if (left >= 0) (rooms[left].locked ? secretDoor : doorway)(g, 0, 1, rooms[left]);
    if (right >= 0) (rooms[right].locked ? secretDoor : doorway)(g, W, -1, rooms[right]);
    if (above >= 0) stairsUp(g, stairsX(floor), ladderRoom(room) && ladderRoom(rooms[above]));
    if (n === 0) {     // the door back outside, on top, so a thing by it can never hide it
      box(g, 12, 40, 40, 70, 3, "#8a5f3c"); box(g, 16, 44, 32, 66, 2, "#c08a56");
      box(g, 20, 49, 24, 22, 2, "#d6a473"); box(g, 20, 76, 24, 28, 2, "#d6a473"); oval(g, 43, 80, 2, 2, "#ffd93b");
    }
    g.restore();
    // 🎨 Paintings hang on the wall: a painting's y is how far down the wall it is (wallTop).
    g.imageSmoothingEnabled = false;
    for (const item of roomItems(home, slot)) if (item.pic) {
      const top = Math.round(wallTop(item.y)), left = Math.round(item.x - 19);
      g.fillStyle = "#3b2a1a33"; g.fillRect(left + 1, top + 2, 38, 30);
      g.drawImage(paintingPicture(item.pic, 1), left, top, 38, 30);
    }
    // 🧱 Furniture and drawn things can hang on the wall too: shrunk to fit, at how far down the wall they are.
    for (const item of roomItems(home, slot)) if (item.onwall && !item.coded) hungPiece(g, item);
    skirting(g);
    if (below >= 0) stairsDown(g, stairsX(floor - 1), ladderRoom(room) && ladderRoom(rooms[below]));
    // Normal size sits beside a pal, and like a pal it's smaller at the back.
    // A ✏️ home thing with 💻 code isn't painted in: it stands in the room on its own, to move when it's clicked.
    for (const item of roomItems(home, slot).sort((a, b) => a.y - b.y)) if (!item.coded && !item.onwall && !moves(item)) drawPiece(g, item, item.x, seatFeet(item.y), PalStage.scaleAt(item.y));
  }
  // A room looks like a room, not a flat picture: a trim along the ceiling, the corners a little
  // darker, and soft light from the middle. Drawn in the wall's own size (see WALL_K).
  function roomDepth(g) {
    box(g, 0, 0, W, 5, 0, "#fffdf6aa"); box(g, 0, 5, W, 1.4, 0, "#1b15301f");
    for (const way of [1, -1]) {
      const edge = way > 0 ? 0 : W, fill = g.createLinearGradient(edge, 0, edge + way * 46, 0);
      fill.addColorStop(0, "#1b153030"); fill.addColorStop(1, "#1b153000");
      g.fillStyle = fill; g.fillRect(way > 0 ? 0 : W - 46, 0, 46, FLOOR_TOP);
    }
    const top = g.createLinearGradient(0, 0, 0, 30);
    top.addColorStop(0, "#1b15301c"); top.addColorStop(1, "#1b153000");
    g.fillStyle = top; g.fillRect(0, 0, W, 30);
  }
  // The skirting board, with its shadow on the floor, and the floor darker at the back.
  function skirting(g) {
    const back = g.createLinearGradient(0, ROOM_FLOOR, 0, ROOM_FLOOR + 34);
    back.addColorStop(0, "#1b15302e"); back.addColorStop(1, "#1b153000");
    g.fillStyle = back; g.fillRect(0, ROOM_FLOOR, W, 34);
    box(g, 0, ROOM_FLOOR - 5, W, 6, 0, "#fffdf6"); box(g, 0, ROOM_FLOOR - 5, W, 1.2, 0, "#e6dcc6");
    box(g, 0, ROOM_FLOOR + 1, W, 1.6, 0, "#1b153026");
  }
  const HUNG = 34;     // the most a thing on the wall is across or tall
  function hungPiece(g, item) {
    const pic = madeArt(item) || furniturePicture(item.key, item.paint || 0), k = Math.min(1, HUNG / Math.max(pic.width, pic.height));
    const w = Math.max(1, Math.round(pic.width * k)), h = Math.max(1, Math.round(pic.height * k)), top = Math.round(wallTop(item.y)) + Math.round((HUNG - h) / 2);
    g.save(); g.translate(Math.round(item.x), 0); g.scale(item.flip ? -1 : 1, 1);
    if (item.paint) g.filter = PAINTS[item.paint] || "none";
    g.drawImage(pic, -Math.round(w / 2), top, w, h);
    g.restore();
  }
  /** The piece of furniture at a spot in a home, frontmost first. A thing on the wall counts. */
  function furnitureAt(home, x, y) {
    const hung = ((home && home.items) || []).find(item => (item.pic || item.onwall) && Math.abs(x - item.x) <= 20 && y >= wallTop(item.y) - 2 && y <= wallTop(item.y) + 36);
    if (hung) return hung;
    return ((home && home.items) || []).filter(item => !item.onwall && (FURNITURE_ART[item.key] || item.art)).sort((a, b) => b.y - a.y).find(item => {
      const pic = madeArt(item) || furniturePicture(item.key), s = sizeOf(item) * PalStage.scaleAt(item.y), wide = pic.width * s / 2 + 4, tall = pic.height * s;
      return Math.abs(x - item.x) < wide && y > seatFeet(item.y) - tall && y < seatFeet(item.y) + 9;
    }) || null;
  }
  const pictures = {};
  /** A little picture of a piece of furniture, for a button. */
  function furniturePicture(key, paint = 0, art = null) {
    const name = key + ":" + paint + (art ? JSON.stringify(art) : "");
    return pictures[name] || (pictures[name] = trimmed(crisp(72, 100, ink => drawPiece(ink, {key, paint, size: 0, art}, 36, 96))));
  }
  /** A room as it looks when it's built, for the shop: its kind's own things, or just a wall and a floor. */
  function roomPicture(kind, wall, floor) {
    const name = [kind, wall, floor].join(":");
    return pictures[name] || (pictures[name] = crisp(W, ROOM_FLOOR + 26, ink => {
      homeFloor(ink, floor);
      ink.save(); ink.scale(1, WALL_K);
      homeWall(ink, wall);
      if (ROOM_ART[kind]) ROOM_ART[kind](ink, {wall, floor});
      roomDepth(ink);
      ink.restore();
      skirting(ink);
    }));
  }
  // Just the part of a picture that has something in it.
  function trimmed(cv) {
    const d = cv.getContext("2d").getImageData(0, 0, cv.width, cv.height).data;
    let x0 = cv.width, y0 = cv.height, x1 = 0, y1 = 0;
    for (let y = 0; y < cv.height; y++) for (let x = 0; x < cv.width; x++) if (d[(y * cv.width + x) * 4 + 3] > 40) {
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    }
    const out = document.createElement("canvas");
    out.width = Math.max(1, x1 - x0 + 1); out.height = Math.max(1, y1 - y0 + 1);
    out.getContext("2d").drawImage(cv, -x0, -y0);
    return out;
  }
  const lookColour = key => (WALLS[key] || [FLOORS[key]])[0];
  /** Whether a click in a home is on stairs: "up" on the stairs going up, "down" on the
      top of the stairs coming up from the room below. */
  function stairsAt(home, x, y) {
    const slot = Math.floor(x / W), n = roomAtSlot(home, slot), at = x - slot * W;
    if (n < 0) return null;
    const [column, floor] = homeRooms(home)[n].at || [0, 0];
    if (roomAtSpot(home, column, floor + 1) >= 0 && Math.abs(at - stairsX(floor)) < 30 && y < ROOM_FLOOR + 2) return "up";
    // The ⬇️ sign sits above the hole (at ROOM_FLOOR - 26), so it is part of the clickable stairs too.
    if (roomAtSpot(home, column, floor - 1) >= 0 && Math.abs(at - stairsX(floor - 1)) < 30
        && y > ROOM_FLOOR - 30 && y < ROOM_FLOOR + 22) return "down";
    return null;
  }
  /** ⛏️ Whether a click in a home is on the dirt wall in its Basement. Returns where to stand to dig, or null. */
  function digAt(home, x, y) {
    const slot = Math.floor(x / W), n = roomAtSlot(home, slot), at = x - slot * W;
    if (n < 0 || homeRooms(home)[n].kind !== "r_basement") return null;
    return at > 18 && at < 104 && y > 30 * WALL_K && y < ROOM_FLOOR + 10 ? {x: slot * W + DIG_X + 34, y: .15} : null;
  }
  /** Whether a click in a home is on the front door, back outside, in the Living room. */
  const doorAt = (home, x, y) => {
    const at = x - slotOf(homeRooms(home)[0]) * W;
    return y > 38 * WALL_K && y < ROOM_FLOOR + 4 && at > 10 && at < 54;
  };
  /** The pier at the Beach, if this spot in the world is on it. */
  function fishAt(places, x, y) {
    const at = placeAt(places, x);
    return at && at.scene === "beach" && Math.abs(x - at.left - FISH_X) < 20 && y > 88 && y < 124 ? {x: at.left + FISH_X, y: 0} : null;     // the whole deck
  }

  // The hiding places. Each one is a thing that belongs where it stands: an oak, a log,
  // a picnic and a berry bush in the Park; roses, gifts, flower crates and a party tent
  // in the Wedding garden. Empty and occupied cover looks exactly the same; only the
  // hidden child's own marker gives feedback.
  function coverAt(covers, x, y) {
    return (covers || []).slice().reverse().find(c => Math.abs(x - c.x) < 24 && y > seatFeet(c.y) - 40 && y < seatFeet(c.y) + 8);
  }
  const COVER_ART = {
    oak(g, x, y) {
      shape(g, [[x - 14, y + 1], [x - 7, y - 11], [x + 7, y - 11], [x + 14, y + 1]], "#84603f");
      box(g, x - 8, y - 38, 16, 38, 3, "#946c47");
      line(g, [[x - 4, y - 30], [x - 4, y - 6]], "#b58a5a", 1.6);
      oval(g, x + 2, y - 17, 3.2, 4.6, "#5a412d");
      oval(g, x - 15, y - 41, 16, 13, "#3d7d5e");
      oval(g, x + 15, y - 42, 16, 13, "#438366");
      oval(g, x - 6, y - 52, 17, 13, "#58956b");
      oval(g, x + 9, y - 54, 15, 11, "#58956b");
      oval(g, x, y - 59, 13, 9, "#70a77b");
      oval(g, x - 5, y - 62, 6, 3.4, "#8cbb8e");
      [[-20, -40], [-8, -47], [6, -44], [20, -45], [12, -57], [-12, -58]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, 1.2, 1.5, "#d9a85b"));
    },
    log(g, x, y) {
      box(g, x - 22, y - 19, 44, 19, 9, "#8f6a47");
      box(g, x - 16, y - 19, 34, 5, 2.5, "#a98058");
      line(g, [[x - 6, y - 11], [x + 8, y - 11]], "#775538", 1);
      line(g, [[x, y - 5], [x + 15, y - 5]], "#775538", 1);
      oval(g, x - 15, y - 9.5, 7.5, 9.5, "#c9a274");
      oval(g, x - 15, y - 9.5, 5.4, 7.4, "#46322a");
      oval(g, x + 7, y - 19, 10, 2.8, "#6aa56f");
      oval(g, x + 15, y - 17.5, 5, 2.2, "#7fb87d");
      line(g, [[x + 22, y], [x + 22, y - 5]], "#fff6e6", 1.8);
      shape(g, [[x + 17, y - 5], [x + 22, y - 10], [x + 27, y - 5]], "#e8728a");
      oval(g, x + 21, y - 7, .9, .9, "#fff6e6");
    },
    picnic(g, x, y) {
      [-19, 19].forEach(dx => line(g, [[x + dx, y], [x + dx, y - 6]], "#8a6a4a", 2));
      box(g, x - 22, y - 21, 44, 18, 2, "#fffdf6");
      g.fillStyle = "#ef7d8e";
      for (let i = 0; i < 8; i++) for (let j = 0; j < 3; j++) if ((i + j) % 2) g.fillRect(x - 22 + i * 5.5, y - 21 + j * 6, 5.5, 6);
      box(g, x - 24, y - 24, 48, 4, 1.5, "#d99a5c");
      g.strokeStyle = "#a87440"; g.lineWidth = 1.4;
      g.beginPath(); g.arc(x - 3, y - 31, 6, Math.PI, 0); g.stroke();
      box(g, x - 10, y - 32, 14, 8, 2, "#c98f52");
      box(g, x - 9, y - 33, 12, 2.4, 1, "#fffdf6");
      oval(g, x + 11, y - 26.5, 2.6, 2.6, "#e8576b");
    },
    bush(g, x, y, c) {
      oval(g, x - 11, y - 10, 13, 11, "#3a7955");
      oval(g, x + 11, y - 10, 13, 11, "#47895c");
      oval(g, x, y - 16, 14, 12, "#65a16c");
      oval(g, x - 3, y - 22, 6, 3.2, "#7fb682");
      [[-16, -12], [-6, -20], [6, -10], [12, -18], [18, -8], [-4, -6]].forEach(([dx, dy]) => {
        if (c.key === "roses") { oval(g, x + dx, y + dy, 2.4, 2.4, "#ff9fb5"); oval(g, x + dx, y + dy, 1, 1, "#ffd9e3"); }
        else oval(g, x + dx, y + dy, 1.8, 1.8, "#6f5bc4");
      });
    },
    gifts(g, x, y) {
      box(g, x - 20, y - 20, 24, 20, 2, "#ff9fb5");
      box(g, x - 10, y - 20, 4, 20, 0, "#fff6fb");
      box(g, x - 20, y - 12, 24, 3.5, 0, "#fff6fb");
      box(g, x + 3, y - 14, 18, 14, 2, "#8fd0c8");
      box(g, x + 10, y - 14, 3.5, 14, 0, "#fff2c0");
      box(g, x - 9, y - 31, 17, 11, 2, "#ffd27a");
      box(g, x - 2, y - 31, 3.5, 11, 0, "#b9a4e8");
      oval(g, x - 3.4, y - 33, 3.2, 2.4, "#b9a4e8");
      oval(g, x + 3, y - 33, 3.2, 2.4, "#b9a4e8");
      oval(g, x + 11.7, y - 15.5, 2.6, 2, "#fff2c0");
    },
    crate(g, x, y) {
      box(g, x - 23, y - 24, 28, 24, 2, "#b88655");
      box(g, x + 1, y - 16, 22, 16, 2, "#d4a16b");
      for (let i = 0; i < 3; i++) line(g, [[x - 21, y - 4 - i * 7], [x + 2, y - 4 - i * 7]], "#8c6547", 1);
      line(g, [[x + 3, y - 8], [x + 21, y - 8]], "#b08052", 1);
      oval(g, x - 10, y - 26, 13, 6, "#5b9466");
      oval(g, x + 12, y - 18, 9, 4.5, "#6aa56f");
      [[-16, -29, "#f7c0ca"], [-9, -31, "#fff6fb"], [-3, -28, "#ffd27a"], [9, -21, "#f7c0ca"], [16, -20, "#d6b8f0"]]
        .forEach(([dx, dy, colour]) => oval(g, x + dx, y + dy, 2.6, 2.6, colour));
    },
    tent(g, x, y) {
      box(g, x - 22, y - 17, 44, 17, 1, "#fffdf6");
      for (let i = 0; i < 4; i++) box(g, x - 22 + i * 11.6, y - 17, 5.8, 17, 0, "#ffd6e3");
      shape(g, [[x - 8, y], [x, y - 15], [x + 8, y]], "#6b5560");
      shape(g, [[x - 26, y - 16], [x, y - 36], [x + 26, y - 16]], "#ff9fb5");
      shape(g, [[x - 9, y - 16], [x, y - 36], [x + 9, y - 16]], "#ffc3d4");
      for (let i = 0; i < 6; i++) oval(g, x - 22 + i * 8.8, y - 15.5, 4.4, 2.6, i % 2 ? "#ffc3d4" : "#ff9fb5");
      line(g, [[x, y - 36], [x, y - 43]], "#8a6a4a", 1);
      shape(g, [[x, y - 43], [x + 7, y - 41], [x, y - 39]], "#ffd27a");
    },
  };
  // Each hiding place as a little pixel picture, with its feet at (SPRITE_X, SPRITE_Y).
  const SPRITE_X = 36, SPRITE_Y = 72, sprites = {};
  function coverSprite(c) {
    const key = c.kind + ":" + c.key;
    if (!sprites[key]) sprites[key] = crisp(72, 80, g => inked(COVER_ART[c.kind] || COVER_ART.bush)(g, SPRITE_X, SPRITE_Y, c));
    return sprites[key];
  }
  const coverFeet = c => Math.round(seatFeet(c.y));
  /** Draws a hiding place at its spot in the world. The stage also uses it to hide the pals behind. */
  const cutCover = (g, c, cam = 0) => g.drawImage(coverSprite(c), Math.round(c.x) - cam - SPRITE_X, coverFeet(c) - SPRITE_Y);
  // How tall the solid part of each hiding place is, so a hidden pal can duck just below the top.
  const COVER_HIGH = {oak: 60, log: 19, picnic: 22, bush: 21, gifts: 20, crate: 21, tent: 24};
  const coverHigh = c => COVER_HIGH[c.kind] || 20;
  // The shadow under a hiding place, and a ring round it while a round of hide and seek is on.
  function coverGround(g, c, cam, active) {
    const x = Math.round(c.x) - cam, y = coverFeet(c);
    oval(g, x, y + 2, 25, 4.6, "#234a3526");
    if (!active) return;
    g.strokeStyle = "#fff8cf"; g.lineWidth = 1.6;
    g.beginPath(); g.ellipse(x, y + 3, 24, 5, 0, 0, Math.PI * 2); g.stroke();
  }
  function gem(g, x, y, shine = 0) {
    shape(g, [[x - 6.2, y - 3], [x - 2.6, y - 8.2], [x + 2.6, y - 8.2], [x + 6.2, y - 3], [x, y + 5.4]], "#2f6fc4");
    shape(g, [[x - 5, y - 3], [x - 2, y - 7], [x + 2, y - 7], [x + 5, y - 3], [x, y + 4]], "#6fb6ff");
    shape(g, [[x - 5, y - 3], [x - 2, y - 7], [x - 1, y - 3]], "#a5d2ff");
    shape(g, [[x - 2, y - 7], [x + 2, y - 7], [x, y - 3]], "#e6f3ff");
    if (shine > .7) twinkle(g, x + 5, y - 8, 2.4, "#ffffff");
  }
  // 🍎 An apple to grab: red, or golden and worth more. It sits on the ground and bobs gently unless Calm is on.
  function apple(g, ax, ay, gold = false, shine = 0) {
    g.save(); g.translate(ax, ay); g.scale(1.7, 1.7);       // big enough to spot next to a pal
    const x = 0, y = 0;
    oval(g, x, y + 1, 6.4, 1.8, "#1b15302e");
    oval(g, x, y - 5.2, 5.4, 5.2, gold ? "#f0b52e" : "#e0453f");
    oval(g, x - 1.4, y - 6.8, 2.1, 1.7, gold ? "#ffeaa0" : "#ff9c9c");
    line(g, [[x, y - 10], [x + .8, y - 13]], "#7a4a2a", 1.1);
    shape(g, [[x + .8, y - 12], [x + 5, y - 13.2], [x + 2.8, y - 10.4]], "#5aa45c");
    if (gold && shine) twinkle(g, x, y - 15, 2.2 + shine, "#fff2b0");
    g.restore();
  }
  // ⚽ Pal ball: a goal frame at each end of the game area, and one big pixel ball.
  // Blue scores in the right goal, Orange in the left one.
  const BALL_GAME_WIDTH = 640, BALL_GOAL_X = 14, BALL_INK = {blue: "#3f7ddc", orange: "#e8832f"};
  function goalFrame(g, x, into, colour) {
    const top = seatFeet(.22), bottom = seatFeet(.98), back = x + into * 10;
    line(g, [[x, top], [x, bottom]], colour, 2.4);       // the posts, and the net behind them
    line(g, [[back, top - 4], [back, bottom + 2]], colour, 2.4);
    line(g, [[x, top], [back, top - 4]], colour, 2.4);
    line(g, [[x, bottom], [back, bottom + 2]], colour, 2.4);
    for (let i = 1; i < 5; i++) {
      const y = top + (bottom - top) * i / 5;
      line(g, [[x + into, y], [back, y - 3]], colour + "66", .8);
    }
  }
  function ball(g, x, feet, roll = 0) {
    const r = 8;
    oval(g, x, feet + 1, 9, 2, "#1b15302e");
    g.save(); g.translate(x, feet - r); g.rotate(roll);
    oval(g, 0, 0, r + 1.2, r + 1.2, "#243b53");
    oval(g, 0, 0, r, r, "#fffdf6");
    shape(g, [[-2.8, -2.6], [2.8, -2.6], [3.6, 1.4], [0, 3.8], [-3.6, 1.4]], "#243b53");
    oval(g, -r * .62, -r * .5, 2.2, 2.2, "#cfdae4");
    oval(g, r * .58, -r * .62, 1.7, 1.7, "#cfdae4");
    oval(g, r * .4, r * .55, 1.5, 1.5, "#cfdae4");
    g.restore();
  }
  // A treasure chest: shut with a gold lock, or open with the lid up and coins shining.
  function chest(g, x, y, open, shine = 0) {
    g.save();
        oval(g, x, y + 1, 11, 2.4, "#1b15302e");
    if (open) {
      box(g, x - 9.5, y - 21, 19, 8, 2.5, "#7a4318");
      box(g, x - 8, y - 19.5, 16, 5, 1.5, "#4a2410");
      oval(g, x, y - 11, 7.5, 2.6, "#ffd93b");
      oval(g, x - 2.5, y - 12, 2, 1.3, "#fff2a6");
    }
    box(g, x - 9, y - 11, 18, 11, 1.5, "#8a4f22");
    box(g, x - 9, y - 11, 18, 2, 0, "#6b3a16");
    box(g, x - 6.5, y - 11, 2, 11, 0, "#e0a92e");
    box(g, x + 4.5, y - 11, 2, 11, 0, "#e0a92e");
    if (!open) {
      box(g, x - 9.5, y - 17, 19, 7, 3, "#a8642c");
      box(g, x - 6.5, y - 17, 2, 7, 0, "#e0a92e");
      box(g, x + 4.5, y - 17, 2, 7, 0, "#e0a92e");
      box(g, x - 2.2, y - 12.5, 4.4, 5, 1, "#ffd93b");
      box(g, x - .6, y - 10.5, 1.2, 1.8, 0, "#6b3a16");
      if (shine > .97) twinkle(g, x + 8, y - 17, 2, "#ffffff");     // a quiet glint now and then, so it doesn't shout
    } else twinkle(g, x + 4, y - 16, 2.4 + shine, "#fff8cf");
    g.restore();
  }
  // 🎨 Draw & guess: the picture on a big easel in the middle of the Park, for everyone to watch it grow.
  function easel(g, x, game) {
    const n = game.grid, cell = 4, side = n * cell, left = Math.round(x - side / 2), top = 30;
    line(g, [[x - 18, top + side], [x - 26, 128]], "#8a5a33", 3);
    line(g, [[x + 18, top + side], [x + 26, 128]], "#8a5a33", 3);
    line(g, [[x, top + side], [x, 120]], "#6b4426", 2.4);
    box(g, left - 4, top - 4, side + 8, side + 8, 2, "#8a5a33");
    box(g, left - 2, top - 2, side + 4, side + 4, 1, "#1b1530");
    box(g, left, top, side, side, 0, "#fffdf6");
    for (let i = 0; i < n * n; i++) {
      const ink = game.board[i];
      if (ink !== ".") box(g, left + i % n * cell, top + Math.floor(i / n) * cell, cell, cell, 0, game.colours["0123456789".indexOf(ink)]);
    }
    box(g, left - 6, top + side + 3, side + 12, 3, 1, "#a8723f");
  }
  // 🖼️ The class mural: a big wooden board high on the left of the Park. Every
  // screen paints the same squares from the room state, so it grows live.
  function muralWall(g, mural) {
    const {x, y, w, h, cell} = MURAL, grid = mural && mural.grid, colours = (mural && mural.colours) || [];
    oval(g, x + w / 2, y + h + 8, w / 2 + 6, 3, "#2f6b5022");
    line(g, [[x + 6, y + h], [x + 3, y + h + 8]], "#8a5a33", 2.2);
    line(g, [[x + w - 6, y + h], [x + w - 3, y + h + 8]], "#8a5a33", 2.2);
    box(g, x - 5, y - 5, w + 10, h + 10, 2.5, "#8a5a33");
    box(g, x - 3, y - 3, w + 6, h + 6, 1.5, "#6b4426");
    box(g, x - 1, y - 1, w + 2, h + 2, 0, "#1b1530");
    box(g, x, y, w, h, 0, "#f6eedb");     // warm canvas, not bright white, so a bare board sits in the Park
    for (let row = 0; row < h / cell; row++) for (let col = 0; col < w / cell; col++) {
      const i = row * (w / cell) + col, ink = grid && grid[i];
      if (ink && ink !== ".") {
        const at = parseInt(ink, 16);
        box(g, x + col * cell, y + row * cell, cell, cell, 0, colours[at] || "#f6eedb");
      } else if ((row + col) % 2) box(g, x + col * cell, y + row * cell, cell, cell, 0, "#eee3cb");
    }
    // A little pot of paint on the ledge, so the board looks like it's being used.
    box(g, x + w - 16, y + h + 1, 8, 5, 1, "#8fd0c8");
    box(g, x + w - 15, y + h - 1, 6, 2, 1, "#e8294f");
    line(g, [[x + w - 2, y + h + 3], [x + w + 14, y + h + 7]], "#8a5a33", 1.2);
  }
  // 👗 Fashion show: a pink runway down the middle of the Park, with little footlights.
  function runway(g, x, shine = 0) {
    const top = seatFeet(.27), bottom = seatFeet(.99), half = 25;
    shape(g, [[x - half - 9, top], [x + half + 9, top], [x + half + 15, bottom], [x - half - 15, bottom]], "#ffe4ee");
    shape(g, [[x - half, top + 2], [x + half, top + 2], [x + half + 8, bottom], [x - half - 8, bottom]], "#ff8fb3");
    shape(g, [[x - 5, top + 2], [x + 5, top + 2], [x + 8, bottom], [x - 8, bottom]], "#ffd27a");
    line(g, [[x - half, top + 2], [x - half - 8, bottom]], "#d9477e", 1.4);
    line(g, [[x + half, top + 2], [x + half + 8, bottom]], "#d9477e", 1.4);
    for (let i = 0; i < 6; i++) {
      const y = top + (bottom - top) * (i + .5) / 6;
      const w = 7 + i * 2.2;
      if (i % 2) { twinkle(g, x - w - 26, y, 1.8 + shine * .4, "#fff2b0"); twinkle(g, x + w + 26, y, 1.8 + shine * .4, "#ffd6e6"); }
      else { box(g, x - w - 26, y, 2.4, 2.4, 0, "#ffd93b"); box(g, x + w + 26, y, 2.4, 2.4, 0, "#ff9fc8"); }
    }
    // A little star curtain at the back, so the runway reads as a show.
    for (let i = 0; i < 9; i++) {
      const sx = x - 36 + i * 9;
      twinkle(g, sx, top - 18 + (i % 2) * 3, 1.6 + shine * .3, i % 2 ? "#ff8fb3" : "#ffd93b");
    }
  }
  // ❄️ A present to find: a box with a ribbon, a different colour in each place.
  const PRESENT_INK = [["#e8294f", "#ffd93b"], ["#2f6fe4", "#ffffff"], ["#35b55a", "#e8294f"], ["#a05ce8", "#ffd93b"], ["#ff8fc7", "#ffffff"]];
  function present(g, x, y, i, shine = 0) {
    const [c, r] = PRESENT_INK[i % PRESENT_INK.length];
    oval(g, x, y + 1, 7, 1.8, "#1b15302e");
    box(g, x - 5, y - 8, 10, 8, 1, c);
    box(g, x - 6, y - 10, 12, 3, 1, c);
    box(g, x - 1, y - 10, 2, 10, 0, r);
    oval(g, x - 2.2, y - 11.4, 2, 1.4, r); oval(g, x + 2.2, y - 11.4, 2, 1.4, r);
    if (shine > .7) twinkle(g, x + 6, y - 11, 2.2, "#ffffff");
  }
  // ⛄ The class snowman, bigger with every snowball: the bottom, then the middle, then the head.
  function snowmanBuilt(g, x, feet, s) {
    oval(g, x, feet + 1, 13 * s, 3 * s, "#9ab4c84a");
    oval(g, x, feet - 9 * s, 10 * s, 9.4 * s, "#d3e2ef"); oval(g, x - .6, feet - 9.6 * s, 9.2 * s, 8.6 * s, "#fffefb");
    oval(g, x, feet - 23 * s, 7.4 * s, 7 * s, "#d3e2ef"); oval(g, x - .5, feet - 23.5 * s, 6.8 * s, 6.4 * s, "#fffefb");
    oval(g, x, feet - 34 * s, 5.6 * s, 5.2 * s, "#d3e2ef"); oval(g, x - .4, feet - 34.4 * s, 5 * s, 4.8 * s, "#fffefb");
    box(g, x - 6 * s, feet - 29 * s, 12 * s, 2.4 * s, 1, "#e8294f"); box(g, x + 2 * s, feet - 29 * s, 3 * s, 7 * s, 1, "#e8294f");
    box(g, x - 6 * s, feet - 40 * s, 12 * s, 1.6 * s, .5, "#3e4a6a"); box(g, x - 4 * s, feet - 46 * s, 8 * s, 6.4 * s, .5, "#3e4a6a");
    oval(g, x - 2 * s, feet - 35 * s, .8 * s, .8 * s, "#27324f"); oval(g, x + 2 * s, feet - 35 * s, .8 * s, .8 * s, "#27324f");
    shape(g, [[x, feet - 34 * s], [x + 6 * s, feet - 33 * s], [x, feet - 32.4 * s]], "#f2a15c");
    [16, 21].forEach(up => oval(g, x, feet - up * s, .9 * s, .9 * s, "#3e4a6a"));
  }
  function snowmanGrowing(g, x, feet, balls, need) {
    const f = balls / need;
    oval(g, x, feet + 1, 15, 3.2, "#9ab4c84a");
    oval(g, x + 9, feet - 1, 5, 2.4, "#eef4fb");      // the pile of snow it's rolled from
    if (!balls) { oval(g, x, feet - 2, 8, 3.4, "#fffefb"); return; }
    const r1 = 3 + 7 * Math.min(1, f * 3);
    oval(g, x, feet - r1, r1 + .8, r1, "#d3e2ef"); oval(g, x - .6, feet - r1 - .5, r1, r1 - .5, "#fffefb");
    if (f <= 1 / 3) return;
    const r2 = 2.4 + 5 * Math.min(1, (f - 1 / 3) * 3), y2 = feet - 2 * r1 - r2 + 2.4;
    oval(g, x, y2, r2 + .6, r2, "#d3e2ef"); oval(g, x - .5, y2 - .4, r2, r2 - .4, "#fffefb");
    if (f <= 2 / 3) return;
    const r3 = 2 + 3.6 * Math.min(1, (f - 2 / 3) * 3), y3 = y2 - r2 - r3 + 2;
    oval(g, x, y3, r3 + .5, r3, "#d3e2ef"); oval(g, x - .4, y3 - .3, r3, r3 - .3, "#fffefb");
    if (f >= .85) { oval(g, x - 1.6, y3 - .6, .7, .7, "#27324f"); oval(g, x + 1.6, y3 - .6, .7, .7, "#27324f"); shape(g, [[x, y3 + .2], [x + 4, y3 + .8], [x, y3 + 1.4]], "#f2a15c"); }
  }
  // 🎄 The ornaments: each one a classmate's drawing, small, on a little gold hook.
  const ORNAMENTS = new Map();
  function ornamentSprite(pal) {
    const key = JSON.stringify(pal);
    if (!ORNAMENTS.has(key)) {
      if (ORNAMENTS.size > 120) ORNAMENTS.clear();
      ORNAMENTS.set(key, trimmed(PalStage.puppet(pal, 1).picture(0, {})));
    }
    return ORNAMENTS.get(key);
  }
  function villageLive(g, state, now) {
    const tree = (state.tree || []).slice(-ORNAMENT_SLOTS.length);
    const star = tree.length >= 10, t = now / 1000;
    tree.forEach((o, n) => {
      const [dx, y] = ORNAMENT_SLOTS[ORNAMENT_ORDER[n]], x = VILLAGE_TREE_X + dx;
      let img = null;
      try { img = ornamentSprite(o.pal); } catch (_) { return; }
      const fit = 11 / Math.max(img.width, img.height), w = img.width * fit, h = img.height * fit;
      line(g, [[x, y - h / 2 - 2], [x, y - h / 2]], "#e0a92e", .6);
      g.drawImage(img, x - w / 2, y - h / 2 + (PalStage.calm ? 0 : Math.sin(t * 1.4 + n) * .5), w, h);
    });
    const glowing = star && !PalStage.calm ? .7 + Math.sin(t * 3) * .3 : star ? 1 : 0;
    if (star) glow(g, VILLAGE_TREE_X, 30, 9, `rgba(255, 217, 59, ${.4 * glowing})`);
    shape(g, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map(i => [VILLAGE_TREE_X + Math.sin(i * Math.PI / 5) * (i % 2 ? 2.2 : 5.4), 31 - Math.cos(i * Math.PI / 5) * (i % 2 ? 2.2 : 5.4)]),
          star ? "#ffd93b" : "#d9d4c6");
    const man = state.snowman || {balls: 0, need: 30, built: 0};
    [190, 254, 206, 270, 222, 286].slice(0, Math.min(6, man.built)).forEach(x => snowmanBuilt(g, x, 118, .42));
    if (state.snowmanDone && now - state.snowmanDone < 4000) snowmanBuilt(g, SNOWMAN_X, seatFeet(SNOWMAN_DEEP), .62);
    else snowmanGrowing(g, SNOWMAN_X, seatFeet(SNOWMAN_DEEP), man.balls, man.need);
  }
  // 🪨 The three stones in the cave door, or the way in once it's open.
  function caveDoor(g, cave, t) {
    if (cave.open) {
      shape(g, [[229, 117], [230, 104], [236, 96], [244, 96], [250, 104], [251, 117]], "#150f33");
      glow(g, CAVE_DOOR, 110, 15, "#b98af099"); twinkle(g, 236, 106, 2, "#8ff0ff"); twinkle(g, 244, 112, 1.6, "#ff9fe0");
      return;
    }
    (cave.lit || []).forEach((by, i) => {
      const x = CAVE_DOOR - 9 + i * 9, y = i === 1 ? 102 : 107, c = ["#35ffd8", "#ffd93b", "#ff6fd0"][i];
      oval(g, x, y, 3.4, 3.8, "#242b40");
      if (by) { glow(g, x, y, 10, c + "bb"); oval(g, x, y, 2.6, 3, c); oval(g, x - .8, y - 1, .9, .9, "#ffffff"); }
      else oval(g, x, y, 2.4, 2.8, PalStage.calm || Math.sin(t * 2 + i * 2) < .6 ? "#59647f" : "#7f8bab");
    });
  }
  // 💎 The Crystal cave: this week's big crystal, the pet that's visiting, and the little ones lighting up as they sing.
  function caveLive(g, state, now) {
    const cave = state.cave || {crystal: 0, week: 0}, [c, light] = CAVE_WEEKS[cave.crystal || 0], t = now / 1000, calm = PalStage.calm, kinds = Object.keys(PalStage.PET_ART);
    glow(g, CAVE_BIG, 100, 44 + (calm ? 0 : Math.sin(t * 1.5) * 4), c + "88");
    shape(g, [[142, 122], [138, 106], [146, 94], [151, 122]], c); shape(g, [[169, 122], [175, 98], [182, 108], [178, 122]], c);
    shape(g, [[148, 124], [146, 88], [160, 70], [174, 88], [172, 124]], c); shape(g, [[148, 124], [146, 88], [160, 70], [158, 124]], light);
    line(g, [[160, 70], [166, 90], [163, 124]], "#ffffff99", 1);
    if (cave.have === false) for (let i = 0; i < 3; i++) twinkle(g, CAVE_BIG - 14 + i * 14, 82 + (calm ? 0 : Math.sin(t * 3 + i * 2) * 4), 2.4, "#ffffff");
    const pet = PalStage.petPicture(kinds[cave.week % kinds.length], 2);
    if (pet) g.drawImage(pet, 206 - pet.width / 2, 134 - pet.height - (calm ? 0 : Math.abs(Math.sin(t * 2)) * 2));
    for (const s of state.caveSung || []) {
      const [x, colour] = CAVE_CRYSTALS[s.n], k = 1 - (now - s.at) / 900;
      if (k > 0) { glow(g, x, 108, 22 * k + 6, colour + "cc"); twinkle(g, x, 98 - (1 - k) * 22, 3, colour); }
    }
  }
  // Mist where one place turns into the next.
  function seam(g, x) {
    const fill = g.createLinearGradient(x - 34, 0, x + 34, 0);
    fill.addColorStop(0, "#fffdf600"); fill.addColorStop(.5, "#fffdf6"); fill.addColorStop(1, "#fffdf600");
    g.fillStyle = fill;
    g.fillRect(x - 34, 0, 68, H);
  }
  // 🛍️ The Market and Market Street are one long street: no signpost where they meet.
  const oneStreet = (places, i) => places[i - 1] === "market" && places[i] === "street";
  // A wooden signpost where one place meets the next, with an arrow board each way.
  const SIGN_TOP = 70, SIGN_FEET = 108;
  function postSign(g, x, left, right) {
    g.font = "800 6px ui-rounded, Nunito, system-ui, sans-serif";
    g.textBaseline = "middle";
    const board = (label, y, way) => {
      const wide = Math.ceil(g.measureText(label).width) + 12, x0 = way < 0 ? x - wide + 3 : x - 3;
      g.fillStyle = "#4a2f1e";
      g.beginPath();
      if (way < 0) { g.moveTo(x0 - 4, y + 4.5); g.lineTo(x0, y); g.lineTo(x0 + wide, y); g.lineTo(x0 + wide, y + 9); g.lineTo(x0, y + 9); }
      else { g.moveTo(x0 + wide + 4, y + 4.5); g.lineTo(x0 + wide, y); g.lineTo(x0, y); g.lineTo(x0, y + 9); g.lineTo(x0 + wide, y + 9); }
      g.closePath(); g.fill();
      g.fillStyle = "#c98a55";
      g.beginPath();
      if (way < 0) { g.moveTo(x0 - 2.6, y + 4.5); g.lineTo(x0 + .8, y + 1); g.lineTo(x0 + wide - 1, y + 1); g.lineTo(x0 + wide - 1, y + 8); g.lineTo(x0 + .8, y + 8); }
      else { g.moveTo(x0 + wide + 2.6, y + 4.5); g.lineTo(x0 + wide - .8, y + 1); g.lineTo(x0 + 1, y + 1); g.lineTo(x0 + 1, y + 8); g.lineTo(x0 + wide - .8, y + 8); }
      g.closePath(); g.fill();
      g.fillStyle = "#fff6e0";
      g.textAlign = "center";
      g.fillText(label, x0 + wide / 2 + (way < 0 ? -1 : 1), y + 5);
    };
    board("← " + left, SIGN_TOP, -1);
    board(right + " →", SIGN_TOP + 10, 1);
  }
  // A soft rounded label with a warm edge and a gentle shadow, so it sits in the world
  // instead of floating over it like a white box.
  function sign(g, x, label, top = 88, size = 7) {
    g.font = `800 ${size}px ui-rounded, Nunito, system-ui, sans-serif`;
    g.textAlign = "center";
    g.textBaseline = "middle";
    const wide = Math.ceil(g.measureText(label).width) + 10, tall = size + 5;
    const left = Math.round(Math.max(3, Math.min(W - wide - 4, x - wide / 2)));     // the whole sign stays on the screen
    const r = tall / 2;
    g.fillStyle = "#2c535230";
    g.beginPath(); g.roundRect(left, top + 1.2, wide, tall, r); g.fill();
    g.fillStyle = "#fff8ea";
    g.beginPath(); g.roundRect(left, top, wide, tall, r); g.fill();
    g.strokeStyle = "#d9b98a"; g.lineWidth = .8; g.stroke();
    g.fillStyle = "#3a3560";
    g.fillText(label, left + wide / 2, top + tall / 2 + .5);
  }

  // 🚪 A sign at the left (way -1) or right (way 1) edge of the screen, halfway up the doorway,
  // saying where walking off that side goes. Clicking near that edge goes there (pixel_room.js).
  // ⚡ Each sign is painted once, at the screen's size, and kept: its words (emoji and all) took
  // a slow laptop a lot of time when they were painted again every frame.
  // (Dec 10: smaller and up by the roof, where they cover the sky and not the things on the wall.)
  const EDGE_TOP = 19, EDGE_TALL = 12, edgeKept = new Map();
  function edgeSign(g, way, label) {
    const k = g.getTransform().a, text = way < 0 ? "◀ " + label : label + " ▶", key = k + text;
    let sign = edgeKept.get(key);
    if (!sign) {
      if (edgeKept.size > 40) edgeKept.clear();
      const c = document.createElement("canvas").getContext("2d"), font = "800 6px ui-rounded, Nunito, system-ui, sans-serif";
      c.font = font;
      const wide = Math.ceil(c.measureText(text).width) + 10;
      c.canvas.width = Math.ceil((wide + 2) * k); c.canvas.height = Math.ceil((EDGE_TALL + 3) * k);
      c.scale(k, k);
      c.font = font; c.textAlign = "center"; c.textBaseline = "middle";
      c.fillStyle = "#1b1530";
      c.beginPath(); c.roundRect(1.5, 2, wide, EDGE_TALL, 6); c.fill();
      c.fillStyle = "#fff6d6";
      c.beginPath(); c.roundRect(.5, .5, wide, EDGE_TALL, 6); c.fill();
      c.strokeStyle = "#1b1530"; c.lineWidth = 1; c.stroke();
      c.fillStyle = "#1b1530";
      c.fillText(text, .5 + wide / 2, .5 + EDGE_TALL / 2 + .5);
      sign = {cv: c.canvas, wide};
      edgeKept.set(key, sign);
    }
    const left = way < 0 ? 3 : W - 3 - sign.wide, top = Math.max(EDGE_TOP, way < 0 && edgeBar ? Math.round(edgeBar.bottom) + 2 : 0);     // under the 📍 place bar
    g.drawImage(sign.cv, left - .5, top - .5, sign.cv.width / k, sign.cv.height / k);
  }
  // The name of the room or place you just walked into, big at the top, then it fades away.
  const ARRIVE_STAY = 1400, ARRIVE_FADE = 700, HINT_STAY = 7000;
  let arrived = {key: "", at: 0};
  let edgeBar = null;      // 🗺️ where the 📍 place bar sits over the picture (state.topBar), so a sign can go under it
  function arriving(g, now, key, label, playing) {
    if (key !== arrived.key) arrived = {key, at: now};
    const age = now - arrived.at;
    if (playing || age > ARRIVE_STAY + ARRIVE_FADE || TITLE_SIGNS[key.slice(3)]) return;      // a place with its name on a sign needs no second one
    g.save();
    g.globalAlpha = age < ARRIVE_STAY ? 1 : 1 - (age - ARRIVE_STAY) / ARRIVE_FADE;
    g.font = "900 11px ui-rounded, Nunito, system-ui, sans-serif";
    g.textAlign = "center";
    g.textBaseline = "middle";
    const wide = Math.ceil(g.measureText(label).width) + 20, left = (W - wide) / 2, top = 8 - Math.max(0, 6 - age / 40);
    g.fillStyle = "#1b153055";
    g.beginPath(); g.roundRect(left + 1, top + 2, wide, 20, 10); g.fill();
    g.fillStyle = "#fffdf6";
    g.beginPath(); g.roundRect(left, top, wide, 20, 10); g.fill();
    g.fillStyle = "#1b1530";
    g.fillText(label, W / 2, top + 10.5);
    g.restore();
  }

  // ---- What moves: only a little, and none of it in calm mode -------------------------------
  function butterfly(g, x, y, flap, colour) {
    oval(g, x - 1.2 - flap * 1.4, y, .5 + flap * 1.6, 2, colour);
    oval(g, x + 1.2 + flap * 1.4, y, .5 + flap * 1.6, 2, colour);
    box(g, x - .5, y - 1.5, 1, 3.4, 0, "#3e4a6a");
  }
  // A few birds flapping across the sky together, now and then.
  function birds(g, t, colour) {
    const go = (t * 11) % 900 - 120;      // they cross, then the sky is empty for a while
    if (go > W + 60) return;
    [[0, 0], [-9, 4], [-9, -4], [-18, 8], [-17, -7]].forEach(([dx, dy], i) => {
      const x = go + dx, y = 40 + dy + Math.sin(t * .7) * 4, up = Math.sin(t * 7 + i * 1.3) * 1.8;
      line(g, [[x - 3, y - up], [x, y], [x + 3, y - up]], colour, .9);
    });
  }
  // A little animal pottering about: it walks a bit, stops, looks around and walks back.
  function critter(g, kind, t, x0, y, range) {
    const period = 14, p = (t / period + x0 / 97) % 1;
    const walk = p < .35 ? p / .35 : p < .5 ? 1 : p < .85 ? 1 - (p - .5) / .35 : 0;     // there, rest, back, rest
    const dir = p < .35 ? 1 : p >= .5 && p < .85 ? -1 : (p < .5 ? -1 : 1);
    const moving = (p < .35 || (p >= .5 && p < .85));
    const x = x0 - range / 2 + walk * range, step = moving ? Math.abs(Math.sin(t * 9)) : 0;
    if (kind === "crab") {
      oval(g, x, y + 1, 5, 1.2, "#a98a5a33");
      for (const d of [-1, 1]) [0, 1.6, 3.2].forEach(k => line(g, [[x + d * 2, y - .5], [x + d * (4.6 + k * .2), y + .8 - (moving ? Math.sin(t * 14 + k) * .8 : 0)]], "#d65f46", .6));
      oval(g, x, y - 1.6, 4.4, 2.8, "#f2785c");
      oval(g, x - 5.5, y - 4 - step * .6, 1.8, 1.4, "#f2785c"); oval(g, x + 5.5, y - 4 - step * .6, 1.8, 1.4, "#f2785c");
      oval(g, x - 1.6, y - 3.6, .9, .9, "#fffdf6"); oval(g, x + 1.6, y - 3.6, .9, .9, "#fffdf6");
      oval(g, x - 1.6, y - 3.6, .4, .4, "#1b1530"); oval(g, x + 1.6, y - 3.6, .4, .4, "#1b1530");
    } else if (kind === "bunny") {
      const hop = moving ? Math.abs(Math.sin(t * 6)) * 3 : 0;
      oval(g, x, y + 1, 5, 1.2, "#9ab4c84a");
      oval(g, x, y - 3 - hop, 4.2, 3.2, "#e9eef6");
      oval(g, x + dir * 3.4, y - 5.6 - hop, 2.6, 2.2, "#f4f7fb");
      oval(g, x + dir * 2.6, y - 9.4 - hop, .9, 2.6, "#f4f7fb"); oval(g, x + dir * 4, y - 9 - hop, .9, 2.4, "#e9eef6");
      oval(g, x - dir * 4, y - 3 - hop, 1.4, 1.4, "#ffffff");
      oval(g, x + dir * 4.4, y - 6 - hop, .5, .5, "#27324f");
    } else if (kind === "cat") {
      oval(g, x, y + 1, 6, 1.3, "#1d3f4466");
      oval(g, x, y - 3.4, 5, 2.8, "#2a2440");
      oval(g, x + dir * 4.6, y - 6, 2.8, 2.6, "#2a2440");
      shape(g, [[x + dir * 3, y - 7.6], [x + dir * 3.6, y - 10], [x + dir * 4.6, y - 8]], "#2a2440");
      shape(g, [[x + dir * 5.2, y - 8], [x + dir * 6.4, y - 10], [x + dir * 6.6, y - 7.4]], "#2a2440");
      line(g, [[x - dir * 4.4, y - 3], [x - dir * 7, y - 7 - Math.sin(t * 2) * 1.4]], "#2a2440", 1);
      [-2.6, 2.6].forEach(dx => line(g, [[x + dx, y - 2], [x + dx + (moving ? Math.sin(t * 10 + dx) : 0), y]], "#2a2440", .9));
      const blink = Math.sin(t * 1.3) > .96;
      if (!blink) { oval(g, x + dir * 4, y - 6.4, .6, .6, "#ffe39a"); oval(g, x + dir * 5.6, y - 6.4, .6, .6, "#ffe39a"); }
    } else if (kind === "bird") {
      const peck = !moving && Math.sin(t * 5) > .6 ? 1.4 : 0, hop = moving ? Math.abs(Math.sin(t * 8)) * 1.6 : 0;
      oval(g, x, y + .6, 3.4, .9, "#2f6b5033");
      oval(g, x, y - 2.4 - hop, 3, 2.2, "#a9835a");
      oval(g, x + dir * 2.6, y - 4.2 - hop + peck, 1.7, 1.6, "#8a6a4a");
      shape(g, [[x + dir * 4, y - 4.4 - hop + peck], [x + dir * 5.6, y - 3.8 - hop + peck], [x + dir * 4, y - 3.4 - hop + peck]], "#f2b56b");
      line(g, [[x - dir * 2.6, y - 2.6 - hop], [x - dir * 4.6, y - 3.6 - hop]], "#8a6a4a", .9);
      oval(g, x + dir * 3, y - 4.6 - hop + peck, .35, .35, "#1b1530");
    }
  }
  function butterflies(g, t, colours, spots) {
    spots.forEach(([x, y], i) => butterfly(g, x + Math.sin(t * .5 + i * 2) * 22, y + Math.sin(t * .9 + i) * 7, Math.abs(Math.sin(t * 9 + i)), colours[i % colours.length]));
  }
  // 🌊 A slow fish, with a dark edge and a lighter tail fin.
  function seaFish(g, x, y, dir, colour, fin) {
    oval(g, x, y, 5.8, 3, "#123f5e");
    oval(g, x + dir * .2, y, 5, 2.4, colour);
    shape(g, [[x - dir * 4.6, y], [x - dir * 8, y - 3.6], [x - dir * 8, y + 3.6]], "#123f5e");
    shape(g, [[x - dir * 4.8, y], [x - dir * 7, y - 2.2], [x - dir * 7, y + 2.2]], fin);
    oval(g, x + dir * 2.6, y - .8, .9, .9, "#102a44");
    oval(g, x + dir * 2.8, y - 1.1, .4, .4, "#ffffff");
    shape(g, [[x - dir * .8, y - 2.3], [x + dir * 1.2, y - 4.4], [x + dir * 1.8, y - 2]], fin);
  }
  // A little fish for the school, small enough to read as a shoal.
  function tinyFish(g, x, y, dir, colour) {
    oval(g, x, y, 2.6, 1.3, colour);
    shape(g, [[x - dir * 2, y], [x - dir * 4, y - 1.6], [x - dir * 4, y + 1.6]], colour);
    oval(g, x + dir * 1.2, y - .3, .4, .4, "#143452");
  }
  // A jellyfish, its tentacles drifting behind it.
  function jellyfish(g, x, y, t, calm) {
    glow(g, x, y, 15, "#ff9fc044");
    g.fillStyle = "#ff9fc0";
    g.beginPath(); g.arc(x, y, 7, Math.PI, 0); g.fill();
    g.fillStyle = "#ffd9ea";
    g.beginPath(); g.arc(x - .6, y - .8, 5.6, Math.PI, 0); g.fill();
    for (let i = 0; i < 5; i++) {
      const wob = calm ? 0 : Math.sin(t * 1.5 + i) * 2;
      line(g, [[x - 5.4 + i * 2.7, y], [x - 5.4 + i * 2.7 + wob, y + 10 + (i % 2) * 3]], "#e8a8c0", 1);
    }
    oval(g, x - 2.4, y - 2.2, 1.2, .8, "#ffffffaa");
  }
  // A little sea turtle, paddling slowly.
  function seaTurtle(g, x, y, t, calm) {
    const paddle = calm ? 0 : Math.sin(t * 2.2) * 1.6;
    oval(g, x - 8, y + 2 + paddle, 4.4, 2, "#2f8a68");
    oval(g, x + 7, y + 2 - paddle, 4.4, 2, "#2f8a68");
    oval(g, x, y, 8.4, 5.4, "#1f5f55");
    oval(g, x, y - 1, 7.2, 4.2, "#3f9f72");
    oval(g, x - 2.4, y - 2, 2.2, 1.4, "#8ee0a0");
    oval(g, x + 2.2, y - 1, 1.8, 1.2, "#6fcf8e");
    oval(g, x + 8.2, y - 2, 2.8, 2.2, "#7fcf8e");
    oval(g, x + 9.6, y - 2.7, .5, .5, "#143452");
  }
  // 🌿 A seaweed stem that bends in the water. In calm mode the clock is 0, so it holds still.
  function seaweed(g, x, feet, tall, colour, light, phase, t, calm) {
    const points = [];
    for (let i = 0; i <= 6; i++) {
      const f = i / 6, sway = calm ? 0 : Math.sin(t * 1.1 + phase + f * 2.6) * (1 + f * 4);
      points.push([x + sway, feet - tall * f]);
    }
    line(g, points, "#1f5f55", 3);
    line(g, points, colour, 1.6);
    for (let i = 1; i < 6; i++) {
      const [lx, ly] = points[i], side = i % 2 ? 1 : -1;
      oval(g, lx + side * (2.6 + i * .25), ly - .6, 2.4, 1.2, light);
    }
  }
  // Everything that moves under the sea. Called for the sea even in calm mode, with t = 0,
  // so the fish and seaweed stay in the picture but stop moving.
  function seaLife(g, t, calm) {
    const time = calm ? 0 : t;
    for (let i = 0; i < 3; i++) {
      const x = 52 + i * 104 + (calm ? 0 : Math.sin(time * .22 + i * 1.4) * 8);
      g.globalAlpha = .10;
      shape(g, [[x, 0], [x + 26, 0], [x + 38 + (calm ? 0 : Math.sin(time * .3 + i) * 5), 120], [x + 4, 120]], "#d6fbff");
      g.globalAlpha = 1;
    }
    [[18, 166, 48, "#3f9f72", "#8ee0a0", .2], [38, 178, 32, "#2f8a68", "#6fcf8e", 1.3],
     [62, 180, 24, "#2f8a68", "#6fcf8e", 2.4], [286, 172, 42, "#3f9f72", "#8ee0a0", 2.1],
     [306, 164, 34, "#2f8a68", "#6fcf8e", .8], [238, 178, 26, "#3f9f72", "#8ee0a0", 2.8],
     [272, 180, 20, "#2f8a68", "#6fcf8e", 1.7]].forEach(([x, feet, tall, colour, light, phase]) =>
      seaweed(g, x, feet, tall, colour, light, phase, time, calm));
    [[28, 70, 1, "#ff9a6a", "#ffd0a8"], [212, 52, -1, "#ff8fc7", "#ffd9ea"], [150, 94, 1, "#7ab8ff", "#d6f4ff"]].forEach(([fx, fy, dir, colour, fin], i) => {
      const travel = (time * (4.5 + i * 1.4) + i * 90) % (W + 60);
      const x = calm ? fx : dir > 0 ? travel - 30 : W + 30 - travel;
      const y = fy + (calm ? 0 : Math.sin(time * .6 + i * 2) * 3);
      seaFish(g, x, y, dir, colour, fin);
    });
    // a little school, drifting together
    [[142, 40], [152, 45], [147, 51], [160, 37], [165, 49], [137, 46]].forEach(([sx, sy], i) => {
      const x = calm ? sx : (sx + time * (3.2 + (i % 3) * .7) + i * 7) % (W + 30) - 12;
      const y = sy + (calm ? 0 : Math.sin(time * .9 + i * 1.7) * 2.2);
      tinyFish(g, x, y, 1, i % 2 ? "#8fd0c8" : "#7ab8ff");
    });
    seaTurtle(g, calm ? 206 : 206 + Math.sin(time * .22) * 14, calm ? 30 : 30 + Math.sin(time * .4) * 4, time, calm);
    jellyfish(g, calm ? 238 : 238 + Math.sin(time * .3) * 22, calm ? 55 : 55 + Math.sin(time * .55) * 5, time, calm);
    const n = calm ? 4 : 14;
    for (let i = 0; i < n; i++) {
      const p = calm ? .14 + i * .21 : (time * .13 + i / n) % 1;
      const x = 26 + (i * 47 + 17) % 270 + (calm ? 0 : Math.sin(time * .8 + i) * 4);
      const y = 168 - p * 150, r = 1.5 + (i % 3) * .6;
      oval(g, x, y, r, r, "#d6f4ffdd");
      oval(g, x - r * .35, y - r * .35, r * .4, r * .4, "#ffffff");
    }
  }
  // What moves in a place. `sky` picks the far-off things (clouds, birds, a balloon), which
  // slide past with the back; the rest is on the ground and in front.
  function drift(g, scene, t, sky) {
    if (scene === "village" && !sky) {
      for (let i = 0; i < 26; i++) {
        const fall = (t * (9 + i % 5 * 2) + i * 47) % 200 - 10;
        oval(g, (i * 53 + Math.sin(t * .8 + i) * 8) % W, fall, .9, .9, "#ffffff");
      }
    }
    if (sky && (scene === "park" || scene === "wedding" || scene === "beach" || scene === "snowy")) {
      [[.012, 28, 1.1], [.008, 48, .8], [.016, 18, .7]].forEach(([speed, y, s], i) => {
        cloud(g, ((t * 1000 * speed + i * 137) % 400) - 40, y, s, scene === "wedding" ? "#fff7f2" : "#fffdf6", scene === "wedding" ? "#f6d6e2" : "#d5e6f0");
      });
    }
    if (sky && scene === "park") {
      // a hot air balloon, far away
      const bx = ((t * 3 + 60) % 380) - 30, by = 58 + Math.sin(t * .4) * 3;
      oval(g, bx, by, 7, 8, "#ff8fa8"); oval(g, bx, by, 3, 8, "#ffd27a"); box(g, bx - 2, by + 10, 4, 3, .6, "#a9835a");
      line(g, [[bx - 4, by + 6], [bx - 2, by + 10]], "#8a6a4a", .5); line(g, [[bx + 4, by + 6], [bx + 2, by + 10]], "#8a6a4a", .5);
    }
    if (sky && (scene === "park" || scene === "wedding" || scene === "snowy")) birds(g, t, scene === "snowy" ? "#5a6f8a" : "#4f5f78");
    if (!sky && scene === "park") {
      // the fountain splashing
      for (let i = 0; i < 6; i++) {
        const p = (t * .9 + i / 6) % 1, d = i % 2 ? 1 : -1;
        oval(g, 160 + d * p * 13, 93 - Math.sin(p * 2.2) * 5 + p * p * 20, .8, .8, "#eafafc");
      }
      butterflies(g, t, ["#ffd27a", "#ff9fb5", "#c7b4f0"], [[70, 126], [230, 132], [150, 140], [40, 112]]);
      critter(g, "bird", t, 96, 158, 50);
    }
    if (!sky && scene === "wedding") {
      butterflies(g, t, ["#fffdf6", "#ff9fb5"], [[90, 140], [236, 136]]);
      for (let i = 0; i < 10; i++) {
        const fall = (t * (5 + i % 4) + i * 41) % 150;
        oval(g, 120 + (i * 53) % 90 + Math.sin(t + i) * 5, 40 + fall, 1.4, .9, i % 2 ? "#ff9fb5" : "#fff6fb");
      }
    }
    if (!sky && scene === "beach") {
      // little waves running up the sand and back
      for (let i = 0; i < 5; i++) {
        const x = (i * 71 + 20) % W, reach = Math.sin(t * .9 + i * 1.7);
        oval(g, x + Math.sin(t * .3 + i) * 8, 104 + (i * 5) % 7 + reach * 2.4, 16 + reach * 4, .9, "#ffffffb0");
      }
      critter(g, "crab", t, 212, 163, 60);
    }
    if (sky && scene === "beach") {
      for (let i = 0; i < 2; i++) {
        const x = ((t * (9 + i * 3) + i * 170) % 380) - 30, y = 44 + i * 16 + Math.sin(t * .8 + i) * 4, up = Math.sin(t * 5 + i) * 2.4;
        line(g, [[x - 5, y - up], [x, y], [x + 5, y - up]], "#fffdf6", 1.2);
      }
    }
    if (sky && scene === "snowy") {
      for (let i = 0; i < 4; i++) {
        const p = (t * .22 + i / 4) % 1;
        g.globalAlpha = (1 - p) * .8;
        oval(g, 271.5 + Math.sin(p * 5 + i) * 3 + p * 6, 74 - p * 26, 2 + p * 3.4, 1.6 + p * 2.6, "#ffffff");
        g.globalAlpha = 1;
      }
    }
    if (!sky && scene === "snowy") {
      critter(g, "bunny", t, 120, 150, 90);
      for (let i = 0; i < 46; i++) {
        oval(g, ((i * 53 + Math.sin(t * .6 + i) * 8) % W + W) % W, ((t * (7 + i % 6) + i * 37) % 190) - 6, .8 + (i % 3) * .3, .8 + (i % 3) * .3, "#ffffff");
      }
    }
    if (sky && scene === "night") {
      // a shooting star now and then
      const s = (t % 11) / .9;
      if (s < 1) {
        const x = 110 + s * 120, y = 12 + s * 40;
        g.globalAlpha = 1 - s;
        line(g, [[x - 18, y - 6], [x, y]], "#fff8d8", 1); twinkle(g, x, y, 2, "#ffffff");
        g.globalAlpha = 1;
      }
    }
    if (!sky && scene === "night") {
      // the fire flickering
      const lick = Math.sin(t * 9) * 2, lean = Math.sin(t * 5) * 1.6;
      shape(g, [[153, 119], [156, 108], [160 + lean, 99 - lick], [164, 108], [167, 119]], "#ffa95c");
      shape(g, [[156, 119], [160 + lean * .6, 106 + lick], [164, 119]], "#ffe39a");
      for (let i = 0; i < 4; i++) {
        const p = (t * .5 + i / 4) % 1;
        g.globalAlpha = 1 - p;
        oval(g, 160 + Math.sin(p * 6 + i * 2) * 7, 100 - p * 30, .8, .8, "#ffd27a");
        g.globalAlpha = 1;
      }
      critter(g, "cat", t, 236, 146, 40);
      for (let i = 0; i < 16; i++) {
        const on = .35 + .65 * Math.abs(Math.sin(t * .9 + i * 1.7));
        const x = (i * 83 + Math.sin(t * .4 + i) * 16 + W) % W, y = 100 + (i * 31) % 64 + Math.cos(t * .5 + i * 2) * 6;
        g.globalAlpha = on;
        glow(g, x, y, 6, "#fff2a0cc");
        oval(g, x, y, .9, .9, "#fff8c8");
        g.globalAlpha = 1;
      }
    }
    if (!sky && scene === "candy") for (let i = 0; i < 7; i++) {
      const p = (t * (.05 + (i % 3) * .015) + i / 7) % 1;
      g.globalAlpha = Math.min(1, (1 - p) * 2.5) * .8;
      heart(g, (i * 47 + 22) % W + Math.sin(t + i * 2) * 5, 104 - p * 80, .8 + (i % 2) * .3, ["#ff8fa8", "#fffafc", "#b9a4e8"][i % 3]);
      g.globalAlpha = 1;
    }
    if (sky && scene === "space") {
      for (let i = 0; i < 12; i++) {
        g.globalAlpha = .4 + .6 * Math.abs(Math.sin(t * 1.3 + i * 2.1));
        oval(g, (i * 113 + 40) % W, (i * 59 + 11) % 100, 1.2, 1.2, "#ffffff");
        g.globalAlpha = 1;
      }
      // a flying saucer going by
      const ux = ((t * 7 + 120) % 420) - 50, uy = 66 + Math.sin(t * 1.1) * 5;
      g.fillStyle = "#b5f2ee"; g.beginPath(); g.arc(ux, uy - 1, 4.4, Math.PI, 0); g.fill();
      oval(g, ux, uy, 10, 2.8, "#c7b4f0"); oval(g, ux, uy + .8, 10, 1.8, "#9a86d8");
      [-6, 0, 6].forEach((dx, i) => oval(g, ux + dx, uy + .4, 1, 1, Math.sin(t * 6 + i * 2) > 0 ? "#ffe39a" : "#ff8fa8"));
    }
  }
  // A pool of light on whoever is doing their My Move.
  function spotlight(g, x, feet) {
    g.fillStyle = "rgba(255, 244, 196, .34)";
    g.beginPath();
    g.moveTo(x - 7, 0); g.lineTo(x + 7, 0); g.lineTo(x + 31, feet + 3); g.lineTo(x - 31, feet + 3);
    g.closePath(); g.fill();
    oval(g, x, feet + 2, 33, 7, "rgba(255, 244, 196, .62)");
  }

  // 💒 A wedding: rows of little chairs either side of the aisle, drawn behind the pals.
  function weddingRows(g, wedding, left) {
    const seats = wedding.seats || [];
    shape(g, [[left + 153, seatFeet(.96)], [left + 167, seatFeet(.96)], [left + 165, seatFeet(.18)], [left + 155, seatFeet(.18)]], "#fff6fbcc");
    for (const [x, deep] of seats) {
      const cx = Math.round(left + x), y = Math.round(seatFeet(deep));
      oval(g, cx, y + 1, 6, 1.7, "#3f6a6833");
      box(g, cx - 4.5, y - 8, 9, 8, 1, "#fffdf6");
      box(g, cx - 4.5, y - 12, 9, 5, 1, "#ffc3d4");
      box(g, cx - 4.5, y - 5, 9, 2, 0, "#f6d4e0");
      box(g, cx - 5, y, 1.5, 3, 0, "#e6dccb");
      box(g, cx + 3.5, y, 1.5, 3, 0, "#e6dccb");
    }
  }

  // A place's layers, painted the first time they're needed and kept.
  const kept = {};
  function layersOf(scene) {
    if (kept[scene]) return kept[scene];
    const place = PLACES[scene] || PLACES.park;
    const wide = (margin, draw) => {
      SPAN[0] = -margin; SPAN[1] = W + margin;
      try { return bands(crisp(W + margin * 2, H, ink => { ink.translate(margin, 0); draw(ink); })); }
      finally { SPAN[0] = 0; SPAN[1] = W; }
    };
    const back = wide(BACK_MARGIN, place.back);
    const floor = wide(FLOOR_MARGIN, ink => {
      place.floor(ink);
      const ring = (x, deep, inside, edge) => {
        oval(ink, x, seatFeet(deep) + 1, 13, 3.2, inside);
        ink.strokeStyle = edge;
        ink.lineWidth = 1.6;     // thick enough to stay one unbroken ring of pixels
        ink.beginPath();
        ink.ellipse(x, seatFeet(deep) + 1, 13, 3.2, 0, 0, 7);
        ink.stroke();
      };
      for (const [x, deep] of SEATS[scene]) ring(x, deep, "#fff6c866", "#f5b83d");
      for (const [x, deep] of TOYS[scene]) ring(x, deep, "#ffe0ec66", "#ff5fa2");
      if (scene === "beach") ring(FISH_X, 0, "#d6f4f866", "#2f7fd0");
      if (scene === "village") { ring(SNOWMAN_X, SNOWMAN_DEEP, "#d6f4f866", "#2f7fd0"); ring(VILLAGE_TREE_X, .31, "#fff6c866", "#f5b83d"); }
    });
    const props = place.props.map(p => standing(crisp(W, H, p.draw), p.feet));
    const front = standing(bands(crisp(FRONT_W, H, ink => frontStrip(ink, place.front || {}, FRONT_W))), 999);
    return (kept[scene] = {back, floor, props, front});
  }
  /** A whole place as one still picture, for the 🗺️ map. */
  const pictures2 = {};
  function placePicture(scene) {
    if (pictures2[scene]) return pictures2[scene];
    const art = layersOf(scene), cv = document.createElement("canvas");
    cv.width = W; cv.height = H;
    const g = cv.getContext("2d");
    g.drawImage(art.back, -BACK_MARGIN, 0);
    g.drawImage(art.floor, -FLOOR_MARGIN, 0);
    for (const p of art.props) g.drawImage(p.cv, p.left, p.top);
    g.drawImage(art.front.full, -(FRONT_W - W) / 2, 0);
    return (pictures2[scene] = cv);
  }

  /** Room `slot` of a home, as it looks now. It's painted again only when something in it,
      or a room around it, changes. */
  const homeArt = {};
  // 👑 A room whose wall or floor moves (PalItems.LIVE) is a loop of LIVE_FRAMES pictures, each painted the first time it's needed.
  const LIVE = new Set(PalItems.LIVE);
  function homeRoomPicture(home, slot, frame = 0) {
    home = home || {};
    const key = JSON.stringify([home.rooms, roomItems(home, slot)]);
    if (!homeArt[slot] || homeArt[slot].key !== key) {
      const room = homeRooms(home)[Math.max(0, roomAtSlot(home, slot))];
      homeArt[slot] = {key, live: LIVE.has(room.wall) || LIVE.has(room.floor), frames: []};
    }
    const art = homeArt[slot], n = art.live ? frame % PalItems.LIVE_FRAMES : 0;
    return art.frames[n] || (art.frames[n] = crisp(W, H, ink => homeRoom(ink, home, slot, n / PalItems.LIVE_FRAMES)));
  }
  // ---- Keeping one canvas painted --------------------------------------------------------
  /** Paints `canvas` until the function it returns is called. `read()` gives the
      stage's state, so it can follow the scene and the pals. */
  function start(canvas, read) {
    const g = canvas.getContext("2d");
    const small = document.createElement("canvas"), fine = document.createElement("canvas");
    small.width = W; small.height = H;
    fine.width = W * LIVE_FINE; fine.height = H * LIVE_FINE;
    const lo = small.getContext("2d"), ink = fine.getContext("2d");
    let frame = 0, last = 0, stopped = false, ballDrawn = null;     // the ball eases towards the server's spot
    // The canvas's size, kept by the browser as it changes, so painting never has to stop and measure the page.
    let boxW = canvas.getBoundingClientRect().width, boxH = canvas.getBoundingClientRect().height;
    const sizer = new ResizeObserver(([e]) => { boxW = e.contentRect.width; boxH = e.contentRect.height; });
    sizer.observe(canvas);
    const mix = document.createElement("canvas"), base = document.createElement("canvas"), front = document.createElement("canvas");
    mix.width = base.width = front.width = W; mix.height = base.height = front.height = H;
    const mixG = mix.getContext("2d"), baseG = base.getContext("2d"), frontG = front.getContext("2d");
    let baseKey = "", frontKey = "";
    // 🖼️ The class mural changes a square at a time, but it is a big board: paint it
    // once into its own picture and put that down each frame. The picture is only
    // made again when the squares or colours really change.
    const muralArt = {cv: null, grid: null, colours: null, pad: 18};
    function muralSprite(mural) {
      const grid = mural && mural.grid, colours = (mural && mural.colours) || [];
      if (muralArt.cv && muralArt.grid === grid && muralArt.colours === colours) return muralArt;
      const pad = muralArt.pad;
      const cv = document.createElement("canvas");
      cv.width = Math.ceil((MURAL.w + pad * 2) * FINE);
      cv.height = Math.ceil((MURAL.h + pad * 2) * FINE);
      const c = cv.getContext("2d");
      c.scale(FINE, FINE);
      c.translate(-(MURAL.x - pad), -(MURAL.y - pad));
      muralWall(c, mural);
      muralArt.cv = cv; muralArt.grid = grid; muralArt.colours = colours;
      return muralArt;
    }
    function artFor(scene, home, n, frame) {
      if (scene === "home") {     // each room is painted again only when something in it changes
        home = home || {};
        return homeRoomPicture(home, n, frame);
      }
      return null;
    }
    // Paints `img` at x, fading in over its left edge (round `seam`, unless it's the first
    // place) and stopping at `right`. Going left to right, each place fades in over the last.
    function blendIn(img, x, seam, fade, right, into = baseG) {
      if (!(fade && seam + BLEND > 0 && seam - BLEND < W)) {     // no fade on the screen: straight on, cut off at `right`
        const from = Math.max(0, -Math.round(x)), to = Math.min(W, Math.round(right)) - Math.max(0, Math.round(x));
        if (to > 0 && from < img.width) into.drawImage(img, from, 0, Math.min(to, img.width - from), H, Math.max(0, Math.round(x)), 0, Math.min(to, img.width - from), H);
        return;
      }
      mixG.globalCompositeOperation = "source-over";
      mixG.clearRect(0, 0, W, H);
      mixG.drawImage(img, Math.round(x), 0);
      mixG.globalCompositeOperation = "destination-in";
      if (fade) {
        const ramp = mixG.createLinearGradient(seam - BLEND, 0, seam + BLEND, 0);
        ramp.addColorStop(0, "#0000"); ramp.addColorStop(1, "#000f");
        mixG.fillStyle = ramp;
      } else mixG.fillStyle = "#000f";
      mixG.fillRect(0, 0, Math.max(0, Math.min(W, right)), H);
      if (right < W) { mixG.globalCompositeOperation = "destination-out"; mixG.fillRect(Math.max(0, right), 0, W, H); }
      into.drawImage(mix, 0, 0);
    }
    function paint(now) {
      if (stopped) return;
      frame = requestAnimationFrame(paint);
      if (!boxW || now - last < 33) return;
      last = now;
      const ratio = Math.min(1.5, devicePixelRatio || 1), w = Math.round(boxW * ratio), h = Math.round(boxH * ratio);
      if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
      const state = read(), places = state.places || ["park"], cam = Math.round(state.camX || 0), first = Math.floor(cam / W);
      const showing = [first, first + 1].filter(i => places[i]);
      const playing = state.game && ["hiding", "drawing", "playing"].includes(state.game.phase), hiding = playing && state.game.kind === "hide";
      const covers = (state.cover || []).filter(c => c.x - cam > -40 && c.x - cam < W + 40).sort((a, b) => a.y - b.y);
      const isle = places[0] === "isle" && state.island, inside = places.includes("home") || !!isle, race = playing && ["race", "petrace"].includes(state.game.kind) ? state.game : null;
      const locked = !inside && !places.includes("cavern") && places.filter(p => p !== "village" && p !== "funpark").length < Object.keys(PLACES).length - 3 && !places.includes("village")
        && Math.abs(places.length * W - cam - W) < 40;
      const edge = playing && cam > 320 - W && 640 - cam >= 0 && 640 - cam <= W ? 640 - cam : null;
      const t = now / 1000, calm = PalStage.calm;
      // The places in view, and any whose edge fades into view, from left to right.
      const near = inside ? showing : places.map((p, i) => i).filter(i => i * W - cam < W + BLEND && (i + 1) * W - cam > -BLEND);
      const scenery = [];
      lo.clearRect(0, 0, W, H);
      // A fine layer: painted three times bigger, then turned into pixels on top of what's there.
      const finely = draw => {
        ink.setTransform(1, 0, 0, 1, 0, 0);
        ink.clearRect(0, 0, fine.width, fine.height);
        ink.scale(LIVE_FINE, LIVE_FINE);
        draw();
        lo.drawImage(fine, 0, 0, W, H);
      };
      if (isle) {
        // 1. 🏝️ An island: each screen drawn whole (pixel_island.js), as its sea and creatures move.
        for (const i of showing) {
          lo.save(); lo.translate(i * W - cam, 0);
          lo.beginPath(); lo.rect(0, 0, W, H); lo.clip();
          PalIsle.screen(lo, isle, i, now, calm, state.isleMoving || null, state.isleInfo || {house_x: 92, shell_x: []});
          lo.restore();
        }
      } else if (inside) {
        // 1. A home: each room is one picture, behind everything.
        const liveFrame = calm ? 0 : Math.floor(now / PalItems.LIVE_MS);     // 👑 a wall or floor that moves
        for (const i of showing) lo.drawImage(artFor(places[i], state.home, i, liveFrame), i * W - cam, 0);
        for (const i of showing) if (places[i]) movingPieces(lo, state.home || {}, i, i * W - cam, now, calm);
      } else {
        // 1. Far away, the sky and hills slide past slowly; then the ground, at the pals' own
        // pace. Each place fades into the next. It only changes when the camera moves, so the
        // two are kept as one picture until it does.
        const key = cam + ":" + places.join();
        if (baseKey !== key) {
          baseKey = key;
          baseG.clearRect(0, 0, W, H);
          for (const i of near) {
            const d = i * W - cam, art = layersOf(places[i]), right = i + 1 < places.length ? d + W + BLEND : W;
            blendIn(art.back, BACK_SLIDE * d - BACK_MARGIN, d, i > 0, right);
          }
          for (const i of near) {
            const d = i * W - cam;
            blendIn(layersOf(places[i]).floor, d - FLOOR_MARGIN, d, i > 0, i + 1 < places.length ? d + W + BLEND : W);
          }
        }
        lo.drawImage(base, 0, 0);
      }
      // 2. What lies on the ground, and the clouds and birds far off (which are all up in the
      // sky, above the ground), painted fine and then turned into pixels.
      finely(() => {
        if (!inside && !calm) for (const i of near) {
          const d = i * W - cam;
          ink.save();
          ink.beginPath(); ink.rect(d - BLEND, 0, W + BLEND * 2, H); ink.clip();
          ink.translate(BACK_SLIDE * d, 0);
          drift(ink, places[i], t, true);
          ink.restore();
        }
        for (const i of showing) {
          ink.save();
          ink.beginPath(); ink.rect(i * W - cam, 0, W, H); ink.clip();
          ink.translate(i * W - cam, 0);
          if (!inside && state.birthday && places[i] === "park") birthdayTable(ink, 174, seatFeet(.6), t, calm);
          if (places[i] === "wedding" && state.wedding && state.wedding.phase === "ceremony") weddingRows(ink, state.wedding, i * W - cam);
          if (state.found) GEMS[places[i]].forEach(([x, deep], n) => {
            if (state.found.has(places[i] + n)) return;
            oval(ink, x, seatFeet(deep) + 1, 5, 1.4, "#1b15302e");
            gem(ink, x, seatFeet(deep) - 6 + (calm ? 0 : Math.sin(now / 300 + n) * 1.5), calm ? 0 : Math.abs(Math.sin(now / 700 + n * 2)));
          });
          for (const c of state.chests || []) if (c.place === places[i]) chest(ink, c.x, seatFeet(c.deep), c.open, calm ? 0 : Math.abs(Math.sin(now / 600 + c.x)));
          (state.presents || []).forEach((p, n) => {
            if (p.place === places[i] && !p.found) present(ink, p.x, seatFeet(p.deep) + (calm ? 0 : Math.sin(now / 400 + n) * .8), n, calm ? 0 : Math.abs(Math.sin(now / 650 + n * 3)));
          });
          ink.restore();
        }
        if (!inside) for (let i = 1; i < places.length; i++) {
          const x = i * W - cam;
          if (x < -20 || x > W + 20 || oneStreet(places, i)) continue;
          oval(ink, x, SIGN_FEET + 1, 7, 1.6, "#1b15302e");
          box(ink, x - 1.5, SIGN_TOP + 8, 3, SIGN_FEET - SIGN_TOP - 8, .8, "#8a5a3a");
          box(ink, x - .5, SIGN_TOP + 8, 1, SIGN_FEET - SIGN_TOP - 8, .4, "#a9744f");
        }
        if (locked) seam(ink, places.length * W - cam);
        const clock = performance.now();
        for (const m of state.room || []) if (m.spotUntil > clock) spotlight(ink, m.x - cam, PalStage.groundOf(m));
        for (const c of covers) coverGround(ink, c, cam, hiding);
        if (edge !== null) line(ink, [[edge - 2, PalStage.GROUND_TOP - 6], [edge - 2, H]], "#b76e43", 3);
        if (race) for (let i = 0; i < 16; i++) box(ink, race.finish - cam + i % 2 * 4, PalStage.GROUND_TOP - 8 + i * 5, 4, 5, 0, i % 4 < 2 ? "#1b1530" : "#fffdf6");
        if (playing && state.game.kind === "draw" && state.game.board) easel(ink, 160 - cam, state.game);
        if (playing && state.game.kind === "apples") for (const a of state.game.apples || []) {
          const bob = calm ? 0 : Math.sin(now / 360 + a.id) * 1.2;
          apple(ink, a.x - cam, seatFeet(a.y) + bob, a.gold, calm ? 0 : Math.abs(Math.sin(now / 520 + a.id)));
        }
        const fashion = !inside && state.game && state.game.kind === "fashion"
          && (state.game.phase === "dressing" || state.game.phase === "runway");
        if (fashion) runway(ink, 160 - cam, calm ? 0 : Math.abs(Math.sin(now / 650)));
      });
      // 3. Things standing on the ground, from the back to the front. Any that could be in
      // front of a pal go to the stage too, which hides the pals behind them.
      if (!inside) {
        const standing = near.flatMap(i => layersOf(places[i]).props.map(p => ({p, x: i * W + p.left}))).sort((a, b) => a.p.feet - b.p.feet);
        for (const {p, x} of standing) {
          if (x - cam > W || x + p.cv.width - cam < 0) continue;
          lo.drawImage(p.cv, x - cam, p.top);
          if (p.feet > PalStage.GROUND_TOP) scenery.push({y: PalStage.depthAt(p.feet), x, top: p.top, mask: p.mask});
        }
      }
      // 4. What moves: butterflies, fish, the fire, falling snow. (A painted fine pass costs
      // a slow laptop a lot, so there's none when nothing here moves.)
      const moving = showing.filter(i => !calm && !inside || ["sea", "village", "cavern", "funpark"].includes(places[i]) || places[i] === "night" && state.cave);
      if (moving.length) finely(() => {
        for (const i of moving) {
          ink.save();
          ink.beginPath(); ink.rect(i * W - cam, 0, W, H); ink.clip();
          ink.translate(i * W - cam, 0);
          if (!calm) drift(ink, places[i], t, false);
          if (places[i] === "sea") seaLife(ink, t, calm);
          if (places[i] === "village") villageLive(ink, state, now);
          if (places[i] === "cavern") caveLive(ink, state, now);
          if (places[i] === "funpark" && typeof PalPark !== "undefined") PalPark.live(ink, state.park);
          if (places[i] === "night" && state.cave) caveDoor(ink, state.cave, t);
          ink.restore();
        }
      });
      // 🏛️ The paintings in the Museum's frames.
      const museumPlace = places.indexOf("museum");
      if (!inside && museumPlace >= 0 && Math.abs(museumPlace * W - cam) < W) lo.drawImage(museumWall(state.museum), museumPlace * W - cam, 0);
      // 🛒 The sellers at the Market's stalls, and what's on their counters.
      for (const scene in MARKET_FIRST) {
        const at = places.indexOf(scene);
        if (!inside && at >= 0 && Math.abs(at * W - cam) < W) {
          lo.drawImage(marketWares(state.market, scene), at * W - cam, 0);
          if (marketSnowy()) marketSnowFall(lo, at * W - cam, performance.now());
        }
      }
      // The 🖼️ class mural, already in fine pixels: straight on, a third of the size.
      const muralPlace = places.indexOf("park");
      if (!inside && muralPlace >= 0 && Math.abs(muralPlace * W - cam) < W) {
        const art = muralSprite(state.mural);
        lo.drawImage(art.cv, muralPlace * W - cam + MURAL.x - art.pad, MURAL.y - art.pad, art.cv.width / FINE, art.cv.height / FINE);
      }
      // 5. The hiding places, standing on top of all that.
      for (const c of covers) cutCover(lo, c, cam);
      // 6. The strip along the front, sliding a little faster than the ground.
      if (!inside) {
        if (frontKey !== baseKey) {     // like the sky and the ground, only painted again when the camera moves
          frontKey = baseKey;
          frontG.clearRect(0, 0, W, H);
          for (const i of near) {
            const d = i * W - cam, f = layersOf(places[i]).front, x = FRONT_SLIDE * d - (FRONT_W - W) / 2;
            blendIn(f.full, x, d * FRONT_SLIDE, i > 0, i + 1 < places.length ? FRONT_SLIDE * (d + W) + BLEND : W, frontG);
          }
        }
        lo.drawImage(front, 0, 0);
        for (const i of near) {
          const d = i * W - cam, f = layersOf(places[i]).front, x = FRONT_SLIDE * d - (FRONT_W - W) / 2;
          scenery.push({y: 9, x: Math.round(x) + f.left + cam, top: f.top, mask: f.mask});
        }
      }
      state.scenery = scenery;
      // The ⚽ ball and its goals stay on top of the scenery, so they are never lost behind a bush.
      if (playing && state.game.kind === "ball") {
        goalFrame(lo, BALL_GOAL_X - cam, 1, BALL_INK.orange);       // Orange scores on the left
        goalFrame(lo, BALL_GAME_WIDTH - BALL_GOAL_X - cam, -1, BALL_INK.blue);   // Blue scores on the right
        const b = state.game.ball;
        if (b) {
          const tx = b.x, ty = seatFeet(b.y);
          if (!ballDrawn || Math.hypot(tx - ballDrawn.x, ty - ballDrawn.y) > 120) ballDrawn = {x: tx, y: ty, at: now};
          else {
            const dt = Math.max(0, Math.min(.1, (now - ballDrawn.at) / 1000));
            ballDrawn.at = now;
            const ease = 1 - Math.exp(-14 * dt);       // the server sends the ball 5 times a second: ease in between
            ballDrawn.x += (tx - ballDrawn.x) * ease;
            ballDrawn.y += (ty - ballDrawn.y) * ease;
          }
          ball(lo, ballDrawn.x - cam, ballDrawn.y, PalStage.calm ? 0 : ballDrawn.x / 10);
        }
      }
      // 7. Onto the screen in big pixels, with the words kept sharp enough to read.
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.imageSmoothingEnabled = false;
      g.clearRect(0, 0, w, h);
      g.drawImage(small, 0, 0, w, h);
      g.scale(w / W, h / H);
      if (isle) for (const i of showing) {        // 🏝️ the creatures, shells and trophies, sharp
        g.save(); g.translate(i * W - cam, 0);
        g.beginPath(); g.rect(0, 0, W, H); g.clip();
        PalIsle.live(g, isle, i, now, calm, state.isleInfo || {shell_x: []});
        g.restore();
      }
      const rooms = inside && state.home && state.home.rooms;
      // 🚪 When the camera rests on one room or place, the way out at each side has a sign saying
      // where it goes, and the name of where you are fades in at the top as you arrive.
      const here = Math.round(cam / W), settled = Math.abs(cam - here * W) < 3;
      edgeBar = state.topBar || null;
      if (rooms) {
        // At home: signs on the stairs saying where they go.
        const home = state.home, at = slot => rooms[roomAtSlot(home, slot)];
        if (settled && at(here)) {
          const room = at(here), column = here % HOUSE_W, toLeft = column > 0 && at(here - 1), toRight = column + 1 < HOUSE_W && at(here + 1);
          const named = r => r.locked ? `🔒 ${r.name}` : `${r.icon || "🚪"} ${r.name}`;
          if (toLeft) edgeSign(g, -1, named(toLeft));
          if (toRight) edgeSign(g, 1, named(toRight));
          arriving(g, now, "home" + (home.name || "") + here, `${room.icon || "🏠"} ${home.mine ? room.name : `${home.name}'s ${room.name.toLowerCase()}`}`, playing);
        }
        for (const i of [first, first + 1]) {
          const room = at(i), x = i * W - cam;
          if (!room) continue;
          const [column, floor] = room.at || [0, 0], up = rooms[roomAtSpot(home, column, floor + 1)], down = rooms[roomAtSpot(home, column, floor - 1)];
          const ux = x + stairsX(floor), dx = x + stairsX(floor - 1);
          if (up && ux > 20 && ux < W - 20) sign(g, ux, `⬆️ ${up.name}`, 30, 6);
          if (down && dx > 20 && dx < W - 20) sign(g, dx, `⬇️ ${down.name}`, ROOM_FLOOR - 26, 6);
          if (room.kind === "r_basement" && x + DIG_X > 20 && x + DIG_X < W - 20) sign(g, x + DIG_X, "⛏️ Click to dig!", 22, 6);
        }
      } else if (settled && !playing && places[here]) {
        if (isle) {      // 🏝️ more island either way, and the boat at the dock at the far left
          if (here === 0) edgeSign(g, -1, "🛶 Sail to the Hang out");
          else edgeSign(g, -1, "🏝️");
          if (places[here + 1]) edgeSign(g, 1, "🏝️");
          arriving(g, now, "isle" + isle.id + (isle.title || ""), `🏝️ ${isle.title || (isle.mine ? "My island" : `${isle.name}'s island`)} · ${isle.level_name}`, playing);
        } else {
        const street = i => (oneStreet(places, here) && i === here - 1) || (oneStreet(places, here + 1) && i === here + 1);     // 🛍️ the other half of the same street
        if (places[here - 1]) edgeSign(g, -1, street(here - 1) ? "🛍️ More stalls" : `${PLACE_ICON[places[here - 1]] || ""} ${PLACE_LABEL[places[here - 1]]}`);
        if (places[here + 1]) edgeSign(g, 1, street(here + 1) ? "🛍️ More stalls" : `${PLACE_ICON[places[here + 1]] || ""} ${PLACE_LABEL[places[here + 1]]}`);
        arriving(g, now, "out" + places[here], `${PLACE_ICON[places[here]] || ""} ${PLACE_LABEL[places[here]]}`, playing);
        }
      } else for (let i = 1; i < places.length; i++) if (Math.abs(i * W - cam - W / 2) < W / 2 + 40 && !oneStreet(places, i)) postSign(g, i * W - cam, PLACE_LABEL[places[i - 1]], PLACE_LABEL[places[i]]);
      if (locked) sign(g, places.length * W - cam - 52, "🔒 Fill the party meter!");
      const v = places.indexOf("village");
      const onScreen = x => x > 30 && x < W - 30;          // a sign only over something you can see
      const park = places.indexOf("park"), mx = park * W - cam + MURAL.x + MURAL.w + 40;
      const fresh = now - arrived.at < HINT_STAY;       // 👆 "click me" signs show for a moment when you arrive, then get out of the way
      if (park >= 0 && !inside && fresh && onScreen(mx)) sign(g, mx, "🖼️ Class mural", MURAL.y + MURAL.h + 4);     // on the sharp front layer
      if (!inside && fresh) for (const [name, bx, words] of BOARD_SIGNS) {     // 🎭 the board that hands out a card to act out
        const i = places.indexOf(name), x = i * W - cam + bx;
        if (i >= 0 && onScreen(x)) sign(g, x, words, 74, 6);
      }
      if (!inside) stallSigns(g, places, state.market, cam, state.myStall);
      if (!inside) places.forEach((name, i) => {
        const t = TITLE_SIGNS[name], x = t && i * W - cam + t[0], bar = state.topBar;
        if (!t || !onScreen(x)) return;
        g.font = `800 ${t[3]}px ui-rounded, Nunito, system-ui, sans-serif`;
        const wide = Math.ceil(g.measureText(t[1]).width) + 10;
        if (!bar || x - wide / 2 > bar.right + 2 || t[2] > bar.bottom) { sign(g, x, t[1], t[2], t[3]); return; }
        // 🗺️ The place bar covers the top left on small screens: the title moves beside it, or under it if there's no room.
        if (bar.right + wide + 8 < W) sign(g, bar.right + 4 + wide / 2, t[1], t[2], t[3]);
        else sign(g, x, t[1], Math.round(bar.bottom) + 2, t[3]);
      });
      if (v >= 0 && !inside) {
        const man = state.snowman || {balls: 0, need: 30}, sx = v * W - cam + SNOWMAN_X, tx = v * W - cam + VILLAGE_TREE_X;
        if (onScreen(sx)) sign(g, sx, `⛄ ${man.balls} of ${man.need}: click to roll!`, 90, 6);
        if (onScreen(tx)) sign(g, tx, `🎄 Class tree: ${(state.tree || []).length}`, 17, 6);     // under the place bar at the top
      }
      // 🪨 The cave door says how many stones are lit, and the Crystal cave says what's in it this week.
      const cave = !inside && !playing && state.cave, night = places.indexOf("night") * W - cam + CAVE_DOOR, den = places.indexOf("cavern");
      if (cave && onScreen(night)) sign(g, night, cave.open ? "💎 Click to go in!" : `🪨 ${cave.lit.filter(Boolean).length} of 3 stones lit`, 64, 6);
      if (cave && den >= 0 && onScreen(den * W - cam + CAVE_BIG)) sign(g, den * W - cam + CAVE_BIG, `💎 This week: ${cave.name}`, 54, 6);
      // 🎡 The Fun Park's rides, and how many bricks the next one still needs.
      const fair = places.indexOf("funpark");
      if (!inside && !playing && fair >= 0 && state.park && Math.abs(fair * W - cam) < W) for (const [x, words, top] of PalPark.signs(state.park)) if (onScreen(fair * W - cam + x)) sign(g, fair * W - cam + x, words, top, 6);
      // 🐞 Wild bugs (each student their own) and a class swarm. On top, in full colour: the layers under it keep to the palette.
      if (!inside && !playing) [...(state.wild || []), ...(state.swarm && state.swarm.bugs || [])].forEach((b, n) => {
        const at = places.indexOf(b.place);
        if (at < 0 || b.caught) return;
        const bx = at * W - cam + b.x + (calm ? 0 : Math.sin(now / 900 + n * 2) * 6), foot = seatFeet(b.deep);
        if (!onScreen(bx)) return;
        const by = foot - 2 - (calm ? 0 : Math.abs(Math.sin(now / 160 + n)) * 1.5);
        g.save();
        g.globalAlpha = calm ? .5 : .35 + Math.abs(Math.sin(now / 500 + n)) * .3;      // a soft glow, so it's easy to spot
        g.beginPath(); g.arc(bx, by - 8, 11, 0, Math.PI * 2); g.fillStyle = "#fff6a8"; g.fill();
        g.globalAlpha = 1;
        oval(g, bx, foot + 1, 8, 2, "#1b153033");
        g.font = "16px serif"; g.textAlign = "center"; g.textBaseline = "bottom"; g.fillStyle = "#000";      // an emoji takes the fill's see-through
        g.translate(bx, by);
        if (!calm) g.rotate(Math.sin(now / 200 + n) * .15);
        g.fillText(b.emoji, 0, 0);
        g.restore();
      });
      if (edge !== null && !race) sign(g, edge - 48, "Play area ends here", 104);     // under the sign for the next place
      if (race) {
        sign(g, W / 2, race.kind === "petrace" ? "🐾 PET RACE: CHEER! 📣" : race.light === "red" ? "🔴 RED LIGHT: FREEZE!" : "🟢 GREEN LIGHT: RUN!", 8, 11);
        if (race.finish - cam > 0 && race.finish - cam < W) sign(g, race.finish - cam, "🏁 Finish", 104);
      }
      if (playing && state.game.kind === "ball") {
        const lx = BALL_GOAL_X - cam, rx = BALL_GAME_WIDTH - BALL_GOAL_X - cam;
        if (onScreen(lx + 30)) sign(g, lx + 34, "← Orange goal", 70, 6);
        if (onScreen(rx - 30)) sign(g, rx - 34, "Blue goal →", 70, 6);
      }
      if (hiding) for (const c of covers) sign(g, Math.round(c.x) - cam, c.name, Math.min(coverFeet(c) + 7, H - 13), 6);     // the name stays on the screen
      // 🔧 A toy that runs a student's own code says whose it is.
      if (!playing) for (const t of state.tinkers || []) {
        const i = places.indexOf(t.place), toy = i >= 0 && TOYS[t.place].find(row => row[3] === t.name), x = toy ? i * W + toy[0] - cam : -1;
        if (x > 0 && x < W) sign(g, x, `🔧 ${t.by}'s ${t.of}`, Math.max(12, seatFeet(toy[1]) - Math.max(toy[2], 46) - 18), 6);
      }
      // On the class screen, each chest says what it asks for and how many have opened it today.
      if (!playing) for (const c of state.chests || []) {
        const i = places.indexOf(c.place), x = i * W + c.x - cam;
        if (i >= 0 && "count" in c && x > 0 && x < W) sign(g, x, `🧰 ${c.job}${c.count ? ` ✅ ${c.count}` : ""}`, seatFeet(c.deep) - 66, 6);     // above a pal standing at it
      }
      // On a student's screen, a shut chest says it can be opened with code, only once your pal is near it.
      const me = (state.room || []).find(m => m.seat === state.you);
      if (!playing && me) for (const c of state.chests || []) {
        const i = places.indexOf(c.place), x = i * W + c.x - cam, far = Math.abs(me.x - i * W - c.x);
        if (far < 34 || far > 110) continue;     // standing at it: the panel on the right says it all; far away: no sign
        if (i >= 0 && !("count" in c) && !c.open && x > 0 && x < W) sign(g, x, "🧰 Click to code me open", seatFeet(c.deep) - 26, 6);
      }
    }
    frame = requestAnimationFrame(paint);
    return () => { stopped = true; cancelAnimationFrame(frame); sizer.disconnect(); };
  }

  /** Hides the part of a pal (already drawn on the stage, at world x) that stands behind a
      piece of scenery. */
  const cutScenery = (g, piece) => g.drawImage(piece.mask, piece.x, piece.top);
  return {start, cutScenery, placePicture, seatAt, partAt, toyAt, toysOf, gemAt, chestAt, presentAt, wildAt, villageAt, caveAt, coverAt, cutCover, coverHigh, furniturePicture, roomPicture, furnitureAt, lookColour, doorAt, stairsAt, digAt, secretAt, homeRun, roomAtSlot, roomAtSpot, slotOf, homeRooms, homeRoomPicture, fishAt, muralAt, museumAt, marketAt, artEaselAt, paintingPicture, wallLevel, PAINT: {w: PAINT_W, h: PAINT_H, colours: PAINT_COLOURS, inks: PAINT_INKS, paper: PAINT_PAPER}, PLACES: Object.keys(PLACES)};
})();
