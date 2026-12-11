// Pixel Pals: the pictures of the things to work towards (pixel_items.py).
//   🛹 rides, 🪽 things for the back, and more hats, faces and sparkles: in pixels, on a little pad
//   🛋️ furniture (sets, dream buys, the Level road), walls and floors: painted like the rest of a home
// It loads before stage.js, which wears and rides them, and hangout.js, which puts them in homes.
"use strict";

const PalItems = (() => {
  // ---- The pad: a small grid to paint on. Every shape gets a dark edge when it's done. ----
  const EDGE = "#2a1f47";
  function pixels(w, h, draw, edge = EDGE) {
    const W = w + 2, H = h + 2, grid = new Array(W * H).fill(null);
    const dot = (x, y, c) => { x = Math.floor(x) + 1; y = Math.floor(y) + 1; if (x >= 0 && y >= 0 && x < W && y < H) grid[y * W + x] = c; };
    const each = (x0, y0, x1, y1, inside, c) => { for (let y = Math.floor(y0); y <= y1; y++) for (let x = Math.floor(x0); x <= x1; x++) if (inside(x + .5, y + .5)) dot(x, y, c); };
    const p = {
      dot,
      oval: (cx, cy, rx, ry, c) => each(cx - rx, cy - ry, cx + rx, cy + ry, (x, y) => ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1, c),
      box: (x, y, bw, bh, c) => each(x, y, x + bw - 1, y + bh - 1, () => true, c),
      poly: (pts, c) => {
        const xs = pts.map(q => q[0]), ys = pts.map(q => q[1]);
        each(Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys), (x, y) => {
          let inside = false;
          for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
            const [xi, yi] = pts[i], [xj, yj] = pts[j];
            if (yi > y !== yj > y && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
          }
          return inside;
        }, c);
      },
      line: (x0, y0, x1, y1, c, thick = 1) => {
        const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) * 2));
        for (let i = 0; i <= n; i++) {
          const x = x0 + (x1 - x0) * i / n, y = y0 + (y1 - y0) * i / n;
          if (thick === 1) dot(x, y, c); else p.oval(x, y, thick / 2, thick / 2, c);
        }
      },
      rows: (x, y, rows, ink) => rows.forEach((row, r) => Array.from(row).forEach((ch, i) => { if (ch !== ".") dot(x + i, y + r, ink[ch]); })),
    };
    draw(p);
    const cv = document.createElement("canvas");
    cv.width = W; cv.height = H;
    const g = cv.getContext("2d");
    for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i++) {
      let c = grid[i];
      if (!c && edge && ((x && grid[i - 1]) || (x + 1 < W && grid[i + 1]) || (y && grid[i - W]) || (y + 1 < H && grid[i + W]))) c = edge;
      if (c) { g.fillStyle = c; g.fillRect(x, y, 1, 1); }
    }
    return cv;
  }
  const RAINBOW = ["#ff5f7a", "#ffa95c", "#ffd93b", "#62c97a", "#5aa9f0", "#b98af0"];
  const hex = k => Math.round(Math.max(0, Math.min(1, k)) * 255).toString(16).padStart(2, "0");     // how see-through, as the last two letters of a colour
  const eye = (p, x, y) => { p.box(x, y, 2, 2, "#ffffff"); p.dot(x + 1, y + 1, "#1b1530"); p.dot(x + 1, y, "#1b1530"); };

  // ---- 🛹 Rides, facing right. `seat` is where the pal's feet go, `hover` is how far off the
  // ground it floats, `under` is painted behind the pal's feet (a board) instead of over them,
  // `sit` sits the pal down, and `frames` are its moving pictures. `trail` is what it leaves behind.
  const dragon = (p, f, [body, belly, wing, dark, horn]) => {
    p.poly([[2, 20], [11, 15], [13, 20], [8, 23]], body); p.poly([[2, 20], [0, 15], [5, 18]], horn);
    p.oval(17, 19, 10, 6.5, body); p.oval(18, 21, 7.5, 4.2, belly);
    for (const x of [13, 17, 21]) p.line(x, 18, x, 25, dark);
    p.poly([[23, 18], [27, 8], [33, 9], [29, 20]], body);
    p.oval(32, 8, 5, 4.2, body); p.oval(36, 10, 3.6, 2.6, body); p.dot(38, 9, dark); p.line(35, 11, 38, 11, dark);
    eye(p, 32, 6);
    p.poly([[28, 5], [25, 0], [30, 3]], horn); p.poly([[31, 4], [30, 0], [33, 3]], horn);
    for (const [x, y] of [[26, 9], [24, 13], [22, 15]]) p.poly([[x, y], [x - 3, y - 2], [x + 1, y - 3]], horn);
    p.oval(12, 25, 3, 2, dark); p.oval(23, 25, 3, 2, dark);
    if (f) { p.poly([[13, 17], [1, 9], [4, 15], [0, 17], [6, 19], [4, 22], [13, 21]], wing); p.line(13, 18, 3, 11, dark); }
    else { p.poly([[14, 17], [5, 1], [9, 7], [10, 2], [13, 8], [16, 4], [19, 17]], wing); p.line(15, 16, 7, 4, dark); p.line(16, 16, 11, 5, dark); }
  };
  const bird = (p, f, [body, light, wing, tip]) => {
    p.poly([[9, 17], [0, 12], [3, 16], [0, 18], [4, 19], [1, 22], [11, 21]], wing); p.line(2, 13, 8, 17, tip); p.line(2, 21, 8, 19, tip);
    p.oval(17, 17, 9.5, 6, body); p.oval(19, 19, 6.5, 3.6, light);
    p.oval(28, 10, 5, 5, body); p.poly([[25, 12], [23, 18], [28, 16]], body); p.poly([[32, 9], [37, 11], [32, 13]], "#ffd93b"); eye(p, 29, 8);
    for (const x of [25, 27, 29]) p.line(x, 6, x - 2, 1 + (x - 25), tip);
    if (f) { p.poly([[21, 16], [8, 14], [2, 22], [8, 21], [8, 25], [13, 22], [15, 24], [19, 20]], wing); p.line(19, 17, 5, 20, tip); }
    else { p.poly([[21, 16], [13, 0], [10, 3], [7, 2], [8, 7], [5, 8], [11, 17]], wing); p.line(17, 13, 12, 3, tip); p.line(14, 13, 9, 5, tip); }
  };
  const legs = (p, f, xs, y, h, w, c, foot) => xs.forEach((x, i) => { const up = (i + f) % 2; p.box(x, y, w, h - up * 2, c); p.box(x, y + h - 2 - up * 2, w + 1, 2, foot); });
  const RIDES = {
    skateboard: {w: 24, h: 8, seat: [12, 1], under: true, draw(p) {
      p.box(3, 1, 18, 2, "#ff5fa2"); p.box(0, 0, 4, 2, "#ff5fa2"); p.box(20, 0, 4, 2, "#ff5fa2"); p.box(4, 2, 16, 1, "#c2258c");
      for (const x of [5, 18]) { p.oval(x + .5, 5.5, 2, 2, "#ffd93b"); p.dot(x, 5, "#ffffff"); }
    }},
    scooter: {w: 24, h: 24, seat: [9, 18], under: true, draw(p) {
      p.box(2, 18, 17, 2, "#35d0bd"); p.line(18, 18, 21, 4, "#c9c9e8", 2); p.box(16, 2, 7, 2, "#3a3358"); p.box(15, 2, 2, 2, "#ff5fa2"); p.box(22, 2, 2, 2, "#ff5fa2");
      for (const x of [3, 19]) { p.oval(x + .5, 21.5, 2.3, 2.3, "#3a3358"); p.dot(x, 21, "#ffffff"); }
    }},
    snowsled: {w: 30, h: 11, seat: [12, 3], under: true, trail: ["#ffffff", "#d6ecfa"], draw(p) {
      p.box(2, 2, 22, 3, "#d99a5c"); p.box(2, 4, 22, 1, "#a9744f"); for (const x of [6, 13, 20]) p.box(x, 5, 2, 4, "#a9744f");
      p.line(1, 9, 25, 9, "#e8294f", 1.6); p.line(25, 9, 28, 6, "#e8294f", 1.6); p.line(28, 6, 27, 2, "#e8294f", 1.6); p.line(27, 2, 24, 2, "#e8294f", 1.6);
    }},
    duckride: {w: 34, h: 24, seat: [13, 15], hover: 1, draw(p) {
      p.oval(14, 17, 13, 6.5, "#ffd93b"); p.poly([[2, 15], [0, 9], [8, 13]], "#ffd93b"); p.oval(14, 20, 11, 3, "#f5b83d");
      p.oval(25, 8, 6, 6, "#ffd93b"); p.box(22, 11, 6, 5, "#ffd93b"); p.poly([[30, 8], [34, 10], [30, 12]], "#ff9a3c"); eye(p, 26, 6);
      p.oval(11, 17, 5, 3, "#f5b83d"); p.dot(21, 4, "#fff6c8"); p.dot(22, 4, "#fff6c8");
    }},
    cloudride: {w: 32, h: 14, seat: [16, 5], hover: 6, trail: ["#ffffff", "#d9e8fa"], draw(p) {
      p.oval(16, 8, 15, 4.5, "#d9e2fa"); p.oval(8, 7, 6, 4.5, "#ffffff"); p.oval(16, 5, 8, 5, "#ffffff"); p.oval(24, 7, 6, 4.5, "#ffffff"); p.oval(16, 8, 13, 3, "#ffffff");
      p.dot(13, 7, "#3a3358"); p.dot(19, 7, "#3a3358"); p.line(15, 8, 17, 8, "#3a3358"); p.dot(11, 8, "#ff9fb5"); p.dot(21, 8, "#ff9fb5");
    }},
    carpet: {w: 34, h: 10, seat: [17, 4], hover: 8, under: true, frames: 2, trail: ["#ffd93b", "#c5a3ff", "#ffffff"], draw(p, f) {
      for (let x = 0; x < 30; x++) { const y = 3 + Math.round(Math.sin(x / 4.2 + f * 2.2) * 1.4); p.box(x + 2, y, 1, 3, x < 3 || x > 26 ? "#ffd93b" : "#8a4fd8"); if (x % 5 === 2 && x > 3 && x < 27) p.dot(x + 2, y + 1, "#ffd93b"); if (x < 3 || x > 26) p.dot(x + 2, y + 3, "#ffd93b"); }
    }},
    racecar: {w: 38, h: 18, seat: [15, 9], trail: ["#c9c9e8", "#8a8aa8"], draw(p) {
      p.poly([[1, 8], [8, 7], [22, 7], [35, 10], [37, 14], [1, 14]], "#e8294f"); p.box(1, 11, 36, 2, "#ffffff"); p.poly([[21, 7], [26, 3], [28, 8]], "#a9dcec");
      p.box(0, 2, 2, 7, "#3a3358"); p.box(0, 1, 7, 2, "#e8294f"); p.oval(17, 10, 2.5, 2.5, "#ffffff"); p.dot(17, 9, "#1b1530"); p.dot(17, 10, "#1b1530"); p.dot(36, 11, "#ffd93b");
      for (const x of [8, 30]) { p.oval(x, 14, 4, 4, "#2a2140"); p.oval(x, 14, 1.6, 1.6, "#c9c9e8"); }
    }},
    sharkride: {w: 40, h: 22, seat: [16, 11], hover: 4, frames: 2, trail: ["#8ed6e0", "#d9f4f7", "#ffffff"], draw(p, f) {
      p.poly([[6, 13], [0, f ? 4 : 6], [4, 13], [0, f ? 20 : 22], [9, 16]], "#6f86a8");
      p.oval(21, 13, 17, 6.6, "#6f86a8"); p.poly([[8, 15], [36, 15], [30, 20], [14, 20]], "#eef4fa");
      p.poly([[22, 7], [19, 0], [28, 7]], "#5a7192"); p.poly([[20, 16], [14, 21], [23, 19]], "#5a7192"); eye(p, 31, 9);
      for (const x of [29, 31, 33, 35]) p.dot(x, 16, "#e8294f"); for (const x of [30, 32, 34]) p.dot(x, 16, "#ffffff"); for (const x of [25, 27]) p.line(x, 11, x, 14, "#5a7192");
    }},
    ufo: {w: 38, h: 18, seat: [19, 8], hover: 12, frames: 2, trail: ["#8ee06b", "#eaffd6"], draw(p, f) {
      p.oval(19, 10, 18, 5, "#b9c0d8"); p.oval(19, 8, 12, 3.4, "#dfe4f2"); p.oval(19, 12, 15, 3, "#8a93b4");
      for (let i = 0; i < 6; i++) p.box(4 + i * 5.6, 10, 2, 2, (i + f) % 2 ? "#ffd93b" : "#8ee06b"); p.oval(19, 15, 5, 1.6, "#8ee06b");
    }},
    unicornride: {w: 38, h: 32, seat: [15, 17], sit: true, frames: 2, trail: RAINBOW, draw(p, f) {
      RAINBOW.forEach((c, i) => p.line(5, 17, 0 + i % 2, 18 + i * 1.6, c, 1.8));
      legs(p, f, [6, 11, 19, 24], 23, 8, 3, "#f3ecff", "#c5a3ff");
      p.oval(16, 20, 12, 6, "#fffaff"); p.poly([[22, 20], [25, 8], [31, 9], [28, 22]], "#fffaff"); p.oval(30, 9, 5, 4, "#fffaff"); p.oval(34, 11, 3, 2.6, "#ffe3ef");
      p.poly([[29, 5], [33, 0], [32, 6]], "#ffd93b"); p.poly([[26, 6], [26, 2], [29, 5]], "#fffaff"); eye(p, 30, 8);
      RAINBOW.forEach((c, i) => p.line(25 - i * .5, 6 + i * 2.4, 21, 8 + i * 2.6, c, 2.2)); p.oval(16, 23, 9, 2, "#ece2ff");
    }},
    trexride: {w: 40, h: 34, seat: [15, 17], sit: true, frames: 2, draw(p, f) {
      p.poly([[10, 17], [0, 24], [2, 26], [12, 25]], "#5fb85a"); legs(p, f, [11, 19], 24, 9, 5, "#4a9c48", "#357a36");
      p.oval(17, 20, 10, 7, "#6cc765"); p.oval(19, 22, 7, 4.6, "#d8f0a8"); p.poly([[20, 20], [22, 8], [29, 10], [27, 20]], "#6cc765");
      p.box(22, 3, 15, 8, "#6cc765"); p.box(24, 11, 12, 3, "#6cc765"); p.box(26, 10, 11, 1, "#7a1f2a"); for (const x of [27, 30, 33, 36]) p.dot(x, 10, "#ffffff"); eye(p, 27, 5); p.dot(35, 5, "#357a36");
      p.line(26, 18, 30, 19, "#4a9c48", 2); for (const [x, y] of [[21, 3], [19, 8], [17, 12], [11, 15], [7, 19]]) p.poly([[x, y], [x - 2, y - 3], [x + 3, y - 1]], "#ffa95c");
    }},
    dragonride: {w: 42, h: 28, seat: [17, 14], hover: 9, sit: true, frames: 2, trail: ["#ffa95c", "#ffd93b", "#e8294f"], draw: (p, f) => dragon(p, f, ["#8a4fd8", "#ffd27a", "#c5a3ff", "#5a2f9a", "#ffd93b"])},
    gemdragon: {w: 42, h: 28, seat: [17, 14], hover: 9, sit: true, frames: 2, trail: ["#8ff0ff", "#ffffff", "#c5a3ff", "#ff9fd6"], draw: (p, f) => {
      dragon(p, f, ["#4fd0ea", "#e6fbff", "#b8f4ff", "#2f8fc0", "#ff8fd6"]);
      for (const [x, y] of [[14, 17], [20, 15], [26, 15], [30, 11]]) { p.dot(x, y, "#ffffff"); p.dot(x + 1, y + 1, "#ffffff"); }
    }},
    bouncyball: {w: 20, h: 20, seat: [10, 5], under: true, bounce: 9, trail: ["#ff8fa8", "#7ab8ff"], draw(p) {
      p.oval(10, 11, 9, 8.5, "#ff5f7a"); p.box(2, 10, 16, 3, "#ffd93b"); p.oval(6, 6, 2, 1.6, "#ffc9d6"); p.line(7, 2, 5, 0, "#ff5f7a", 2); p.line(13, 2, 15, 0, "#ff5f7a", 2);
      p.dot(8, 11, "#1b1530"); p.dot(12, 11, "#1b1530"); p.line(9, 12, 11, 12, "#1b1530");
    }},
    hoverboard: {w: 28, h: 8, seat: [14, 2], hover: 7, under: true, frames: 2, trail: ["#35d0bd", "#b8fff2", "#ffffff"], draw(p, f) {
      p.box(2, 2, 24, 2, "#3a3358"); p.box(0, 1, 4, 2, "#3a3358"); p.box(24, 1, 4, 2, "#3a3358"); p.box(4, 4, 20, 1, f ? "#35d0bd" : "#b8fff2");
      for (const x of [5, 12, 19]) p.box(x, 5 + f, 4, 2, f ? "#b8fff2" : "#35d0bd");
    }},
    rocketride: {w: 42, h: 18, seat: [20, 8], hover: 9, frames: 2, trail: ["#ffa95c", "#ffd93b", "#ffffff", "#8a8aa8"], draw(p, f) {
      p.poly([[8, 7], [f ? 0 : 3, 10], [8, 13]], "#ffa95c"); p.poly([[8, 8], [f ? 3 : 5, 10], [8, 12]], "#ffd93b");
      p.poly([[8, 6], [4, 0], [16, 6]], "#e8294f"); p.poly([[8, 14], [4, 18], [16, 14]], "#e8294f");
      p.box(8, 6, 24, 8, "#f1f1fb"); p.poly([[32, 5], [41, 10], [32, 15]], "#e8294f"); p.box(12, 6, 3, 8, "#7ab8ff"); p.oval(27, 10, 2.6, 2.6, "#7ab8ff"); p.dot(26, 9, "#ffffff"); p.box(8, 13, 24, 1, "#c9c9e8");
    }},
    phoenixride: {w: 38, h: 28, seat: [17, 12], hover: 10, sit: true, frames: 2, trail: ["#ffa95c", "#ffd93b", "#e8294f", "#ffffff"], draw: (p, f) => bird(p, f, ["#e8452f", "#ffb04a", "#ff7a2f", "#ffd93b"])},
    starwhale: {w: 46, h: 26, seat: [20, 9], hover: 12, frames: 2, trail: ["#c5a3ff", "#ffffff", "#7ab8ff", "#ffd93b"], draw(p, f) {
      p.poly([[7, 15], [0, f ? 5 : 8], [5, 11], [8, f ? 3 : 6], [11, 14]], "#3a4fa8"); p.oval(25, 15, 19, 9, "#3a4fa8"); p.oval(28, 19, 15, 5, "#b9c8f5");
      for (let x = 18; x < 40; x += 4) p.line(x, 17, x, 23, "#8fa3e0"); p.poly([[24, 17], [f ? 16 : 18, 25], [29, 21]], "#2f3f8c"); eye(p, 37, 12);
      for (const [x, y] of [[14, 11], [20, 9], [26, 12], [31, 8], [17, 15], [23, 14]]) p.dot(x, y, "#ffffff"); for (const [x, y] of [[28, 9], [12, 14]]) { p.box(x - 1, y, 3, 1, "#ffd93b"); p.box(x, y - 1, 1, 3, "#ffd93b"); }
    }},
    bugride: {w: 34, h: 20, seat: [14, 7], sit: true, frames: 2, trail: ["#e8294f", "#ffc9d6"], draw(p, f) {
      for (const [i, x] of [7, 13, 19].entries()) p.line(x, 15, x + ((i + f) % 2 ? 2 : -1), 19, "#1b1530", 1.6);
      p.oval(14, 11, 12.5, 8, "#e8294f"); p.box(1, 15, 26, 3, "#3a2140"); p.line(14, 3, 14, 15, "#8f1d3a"); p.oval(27, 11, 5, 5, "#2a2140"); p.box(28, 9, 2, 2, "#ffffff"); p.dot(29, 10, "#1b1530");
      p.line(28, 6, 31, 1, "#2a2140"); p.line(30, 7, 33, 3, "#2a2140"); for (const [x, y] of [[7, 8], [9, 13], [19, 7], [20, 13], [4, 12]]) p.oval(x, y, 1.8, 1.8, "#2a2140"); p.dot(9, 5, "#ffb3c6"); p.dot(10, 4, "#ffb3c6");
    }},
    paintbrush: {w: 42, h: 12, seat: [17, 4], hover: 9, under: true, frames: 2, trail: RAINBOW, draw(p, f) {
      p.box(0, 4, 24, 3, "#d99a5c"); p.box(0, 6, 24, 1, "#a9744f"); p.box(24, 3, 5, 5, "#c9c9e8"); p.poly([[29, 2], [38, 3], [42, 6], [37, 9], [29, 9]], "#f3ead2");
      RAINBOW.slice(0, 5).forEach((c, i) => p.line(34 + (i + f) % 2, 2.5 + i * 1.5, 40, 4 + i * .9, c, 1.6));
    }},
    codetrain: {w: 44, h: 24, seat: [13, 11], frames: 2, trail: ["#ffffff", "#c9c9e8"], draw(p, f) {
      p.box(2, 10, 22, 9, "#2f6fe4"); p.box(4, 12, 7, 4, "#1b1530"); p.rows(5, 13, ["g.ggg", "gg..g"], {g: "#3ddc84"}); p.box(14, 12, 7, 4, "#1b1530"); p.rows(15, 13, ["ggg.g", "g.gg."], {g: "#3ddc84"});
      p.box(24, 10, 15, 9, "#35d0bd"); p.box(31, 2, 5, 8, "#3a3358"); p.box(30, 1, 7, 2, "#ffd93b"); p.box(39, 13, 2, 4, "#ffd93b"); p.poly([[39, 18], [44, 22], [38, 22]], "#e8294f"); p.box(1, 19, 41, 2, "#3a3358");
      for (const x of [6, 14, 22, 30, 37]) { p.oval(x, 21, 2.6, 2.6, "#e8294f"); p.dot(x - .5 + (f ? 1 : -1), 20, "#ffd93b"); }
    }},
    // 🚂 Not for sale: the car a friend sits in behind a Code train. The hitch on its front links it to the one ahead.
    traincar: {w: 24, h: 16, seat: [11, 3], sit: true, frames: 2, draw(p, f) {
      p.box(22, 7, 2, 2, "#3a3358"); p.box(1, 2, 20, 9, "#ffb03a"); p.box(1, 2, 20, 2, "#ffd93b"); p.box(4, 6, 14, 3, "#1b1530"); p.rows(5, 7, ["g.gg.ggg.g", "gg.g.gg.gg"], {g: "#3ddc84"});
      p.box(0, 11, 23, 2, "#3a3358");
      for (const x of [5, 16]) { p.oval(x, 13, 2.6, 2.6, "#e8294f"); p.dot(x - .5 + (f ? 1 : -1), 12, "#ffd93b"); }
    }},
    shootingstar: {w: 42, h: 24, seat: [28, 9], hover: 10, under: true, frames: 2, trail: ["#ffd93b", "#ffffff", "#ffc9e3"], draw(p, f) {
      [["#ff8fc7", 8], ["#ffd93b", 12], ["#7ab8ff", 16]].forEach(([c, y], i) => p.line((i + f) % 2 * 4, y + 1, 22, 10 + i * 2, c, 2.6));
      const pts = []; for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 5.4 : 12; pts.push([29 + Math.cos(a) * r, 13 + Math.sin(a) * r]); }
      p.poly(pts, "#ffd93b"); p.dot(27, 12, "#1b1530"); p.dot(31, 12, "#1b1530"); p.line(28, 14, 30, 14, "#1b1530"); p.dot(25, 8, "#fff6c8");
    }},
    boltboard: {w: 30, h: 8, seat: [15, 2], hover: 6, under: true, frames: 2, trail: ["#3ddc84", "#cfd6e8", "#ffffff"], draw(p, f) {
      p.oval(15, 3, 15, 2.6, "#cfd6e8"); p.box(3, 4, 24, 1, "#8a93b4"); p.box(11, 2, 8, 2, "#1b1530"); p.dot(13, 2, "#3ddc84"); p.dot(16, 2, "#3ddc84");
      for (const x of [6, 14, 22]) p.box(x, 5, 3, f ? 3 : 2, f ? "#8ff0ff" : "#3ddc84");
    }},
    batride: {w: 44, h: 24, seat: [22, 8], hover: 10, frames: 2, trail: ["#8a6fd0", "#4a3c8a"], draw(p, f) {
      const up = f ? 14 : 0;
      for (const d of [-1, 1]) p.poly([[22 + d * 5, 12], [22 + d * 21, 2 + up], [22 + d * 19, 10 + up * .6], [22 + d * 14, 9 + up * .5], [22 + d * 12, 15 + up * .3], [22 + d * 5, 18]], "#5a3f9a");
      p.oval(22, 14, 8, 7, "#7a5cc4"); p.oval(22, 17, 5, 4, "#b39ae8");
      p.poly([[15, 10], [15, 3], [20, 8]], "#7a5cc4"); p.poly([[29, 10], [29, 3], [24, 8]], "#7a5cc4");
      p.box(18, 11, 3, 3, "#ffffff"); p.box(24, 11, 3, 3, "#ffffff"); p.dot(19, 12, "#1b1530"); p.dot(25, 12, "#1b1530");
      p.box(20, 16, 1, 2, "#ffffff"); p.box(24, 16, 1, 2, "#ffffff");
    }},
    // 👑 Legendary
    pegasus: {w: 40, h: 32, seat: [15, 17], hover: 8, sit: true, frames: 2, trail: ["#ffffff", "#ffe98a", "#9ad2ff"], draw(p, f) {
      ["#9ad2ff", "#c5a3ff", "#9ad2ff"].forEach((c, i) => p.line(5, 17, i, 19 + i * 2, c, 2));
      legs(p, f, [6, 11, 19, 24], 23, 7, 3, "#f3f6ff", "#ffd93b");
      p.oval(16, 20, 12, 6, "#ffffff"); p.poly([[22, 20], [25, 8], [31, 9], [28, 22]], "#ffffff"); p.oval(30, 9, 5, 4, "#ffffff"); p.oval(34, 11, 3, 2.6, "#eef4ff");
      p.poly([[26, 6], [26, 2], [29, 5]], "#ffffff"); eye(p, 30, 8);
      ["#9ad2ff", "#c5a3ff", "#9ad2ff", "#c5a3ff"].forEach((c, i) => p.line(25 - i * .5, 6 + i * 2.6, 21, 8 + i * 2.8, c, 2.2));
      if (f) { p.poly([[12, 17], [2, 10], [6, 15], [1, 17], [8, 19], [4, 22], [14, 21]], "#eef4ff"); p.line(13, 18, 4, 12, "#c5d6f5"); }
      else { p.poly([[13, 17], [6, 0], [10, 5], [12, 0], [15, 6], [19, 2], [20, 17]], "#eef4ff"); p.line(15, 16, 8, 3, "#c5d6f5"); p.line(17, 16, 13, 3, "#c5d6f5"); }
      p.oval(16, 23, 9, 2, "#e6ecfa");
    }},
    rainbowphoenix: {w: 38, h: 28, seat: [17, 12], hover: 12, sit: true, frames: 2, trail: [...RAINBOW, "#ffffff"], draw(p, f) {
      bird(p, f, ["#ff5f7a", "#ffd93b", "#b98af0", "#5aa9f0"]);
      RAINBOW.forEach((c, i) => p.line(10, 16 + i * .6, 0, 10 + i * 2.2, c, 1.6));
      for (const [x, y] of [[15, 15], [20, 16]]) p.dot(x, y, "#ffffff");
    }},
    golddragon: {w: 42, h: 28, seat: [17, 14], hover: 10, sit: true, frames: 2, trail: ["#ffd93b", "#ffffff", "#fff2a6", "#ffa95c"], draw: (p, f) => {
      dragon(p, f, ["#ffc83d", "#fff2b0", "#ffe27a", "#c98a1e", "#ffffff"]);
      p.box(29, 2, 6, 2, "#e8294f"); for (const x of [29, 31, 33]) p.dot(x + .5, 1, "#ffd93b");
      for (const [x, y] of [[13, 17], [19, 15], [25, 16], [31, 12]]) { p.dot(x, y, "#ffffff"); p.dot(x + 1, y + 1, "#fff6c8"); }
    }},
    kingdragon: {w: 46, h: 32, seat: [19, 17], hover: 14, sit: true, frames: 2, trail: ["#ff8fd6", "#8ff0ff", "#ffffff", "#ffd93b", "#b98af0"], draw: (p, f) => {
      const d = {...p, poly: (pts, c) => p.poly(pts.map(([x, y]) => [x + 2, y + 3]), c), oval: (x, y, rx, ry, c) => p.oval(x + 2, y + 3, rx, ry, c),
                 line: (a, b, c2, d2, c, w) => p.line(a + 2, b + 3, c2 + 2, d2 + 3, c, w), dot: (x, y, c) => p.dot(x + 2, y + 3, c), box: (x, y, w, h, c) => p.box(x + 2, y + 3, w, h, c)};
      dragon(d, f, ["#4a3ab8", "#9a7ff0", "#4f8fe8", "#1b1250", "#ffd93b"]);
      d.oval(18, 21, 4, 2.2, "#ff8fd6"); d.oval(14, 19, 2, 1.4, "#8ff0ff");                 // a galaxy on its tummy
      p.poly([[31, 5], [32, 1], [34, 3], [36, 0], [38, 3], [40, 1], [41, 5], [41, 7], [31, 7]], "#ffd93b");    // 👑
      p.dot(33, 5, "#e8294f"); p.dot(36, 4, "#5ad0f0"); p.dot(39, 5, "#62c97a");
      for (const [x, y, i] of [[6, 12, 0], [12, 6, 1], [22, 13, 0], [28, 18, 1], [16, 24, 0], [9, 21, 1], [44, 8, 0], [3, 27, 1]])
        p.dot(x, y, (i + f) % 2 ? "#ffffff" : "#ffd93b");
    }},
    robotride: {w: 30, h: 34, seat: [14, 10], frames: 2, draw(p, f) {
      legs(p, f, [6, 18], 23, 10, 4, "#8a93b4", "#3a3358"); p.box(3, 10, 24, 14, "#b9c0d8"); p.box(3, 10, 24, 2, "#dfe4f2"); p.box(6, 14, 18, 7, "#1b1530");
      p.box(9, 16, 3, 3, f ? "#3ddc84" : "#8ff0b8"); p.box(18, 16, 3, 3, f ? "#3ddc84" : "#8ff0b8"); p.line(13, 19, 17, 19, "#3ddc84"); p.box(0, 14, 3, 6, "#8a93b4"); p.box(27, 14, 3, 6, "#8a93b4"); p.dot(5, 22, "#e8294f"); p.dot(7, 22, "#ffd93b");
    }},
    // 🎄 Christmas
    reindeerride: {w: 40, h: 34, seat: [15, 19], sit: true, frames: 2, draw(p, f) {
      legs(p, f, [6, 11, 19, 24], 25, 8, 3, "#a9744f", "#5a3a25");
      p.oval(16, 22, 12, 6, "#b9824e"); p.oval(4, 19, 2, 2, "#fffdf6"); p.poly([[22, 22], [25, 10], [31, 11], [28, 24]], "#b9824e"); p.oval(16, 25, 8, 2, "#d9a877");
      p.oval(30, 11, 5, 4, "#b9824e"); p.oval(34, 13, 3, 2.6, "#d9a877"); p.oval(37, 13, 1.8, 1.8, "#ff2f3f"); eye(p, 30, 9);
      for (const [a, b, c, d] of [[28, 7, 26, 1], [27, 4, 24, 3], [31, 7, 33, 1], [32, 4, 35, 3]]) p.line(a, b, c, d, "#6b4426");
      p.box(10, 16, 11, 3, "#e8294f"); p.box(10, 18, 11, 1, "#ffd93b"); p.line(24, 14, 28, 17, "#e8294f"); p.dot(26, 17, "#ffd93b");
    }},
    polarbear: {w: 40, h: 26, seat: [15, 10], sit: true, frames: 2, draw(p, f) {
      legs(p, f, [5, 11, 21, 27], 17, 8, 4, "#f4f8ff", "#c9d6ee");
      p.oval(16, 14, 14, 7, "#ffffff"); p.oval(2, 12, 2, 2, "#ffffff"); p.oval(16, 18, 10, 2.4, "#e6ecf7");
      p.oval(28, 6, 2, 2, "#ffffff"); p.oval(34, 6, 2, 2, "#ffffff"); p.oval(31, 11, 6, 5.4, "#ffffff"); p.oval(36, 13, 3, 2.4, "#e6ecf7"); p.dot(38, 12, "#1b1530"); eye(p, 31, 9);
      p.box(23, 15, 7, 3, "#e8294f"); p.box(24, 18, 2, 4, "#e8294f"); p.dot(24, 21, "#ffffff");
    }},
    santasleigh: {w: 40, h: 22, seat: [17, 12], trail: ["#ffffff", "#d6ecfa"], draw(p) {
      p.line(2, 20, 34, 20, "#f2c14e", 1.6); p.line(34, 20, 38, 16, "#f2c14e", 1.6); p.line(38, 16, 37, 12, "#f2c14e", 1.6); p.box(8, 16, 2, 4, "#f2c14e"); p.box(27, 16, 2, 4, "#f2c14e");
      p.oval(7, 5, 4.4, 4.4, "#b9824e"); p.box(11, 3, 4, 5, "#2fa84f"); p.box(12, 3, 1, 5, "#ffd93b");
      p.poly([[2, 8], [6, 3], [10, 4], [11, 10], [27, 10], [31, 4], [37, 5], [34, 16], [4, 16]], "#c41f3a"); p.box(4, 14, 30, 2, "#f2c14e"); p.oval(20, 12, 1.6, 1.6, "#ffd93b");
    }},
    flyingsleigh: {w: 60, h: 30, seat: [16, 17], hover: 10, frames: 2, trail: ["#ffffff", "#ffd93b", "#ff8fa8"], draw(p, f) {
      p.line(2, 26, 32, 26, "#f2c14e", 1.6); p.line(32, 26, 35, 22, "#f2c14e", 1.6); p.box(8, 22, 2, 4, "#f2c14e"); p.box(26, 22, 2, 4, "#f2c14e");
      p.oval(7, 10, 4.4, 4.4, "#b9824e"); p.box(11, 8, 4, 5, "#2fa84f"); p.box(12, 8, 1, 5, "#ffd93b");
      p.poly([[2, 14], [5, 8], [9, 9], [10, 16], [26, 16], [30, 10], [35, 11], [32, 22], [4, 22]], "#c41f3a"); p.box(4, 20, 28, 2, "#f2c14e");
      p.line(34, 14, 44, 13, "#f2c14e");
      for (const [a, b, c, d] of f ? [[42, 18, 39, 23], [44, 18, 42, 23], [48, 18, 51, 22], [50, 18, 54, 21]] : [[42, 18, 42, 24], [44, 18, 45, 24], [48, 18, 48, 24], [50, 18, 51, 24]]) p.line(a, b, c, d, "#8f5d36");
      p.oval(46, 15, 6, 3.6, "#b9824e"); p.oval(40, 13, 1.6, 1.6, "#fffdf6"); p.poly([[49, 15], [51, 8], [54, 9], [52, 17]], "#b9824e"); p.oval(54, 8, 3.2, 2.6, "#b9824e"); p.oval(57, 9, 1.6, 1.6, "#ff2f3f");
      p.dot(54, 7, "#1b1530"); p.line(52, 6, 51, 1, "#6b4426"); p.line(51, 3, 49, 2, "#6b4426"); p.line(54, 6, 56, 1, "#6b4426"); p.line(55, 3, 57, 3, "#6b4426");
    }},
    penguinride: {w: 32, h: 14, seat: [13, 3], under: true, trail: ["#ffffff", "#d6ecfa"], draw(p) {
      p.poly([[10, 6], [4, 1], [9, 9]], "#2a2f4a"); p.oval(1.5, 9, 2, 1.4, "#ff9a3c"); p.oval(14, 8, 13, 5, "#2a2f4a"); p.oval(15, 10.4, 11, 2.8, "#ffffff");
      p.oval(26, 6, 4.4, 4.4, "#2a2f4a"); p.oval(27, 7, 2.6, 2.6, "#ffffff"); p.poly([[29, 6], [32, 7.4], [29, 9]], "#ff9a3c"); p.dot(27, 6, "#1b1530");
    }},
  };
  // ---- 🪽 On the back. "wings" are the right-hand one (its root is the left edge, at `root`
  // down), and the other is a mirror of it. A "cape" is fitted to the body. A "pack" sits
  // behind, "tails" fan out low down, and "float" drifts up above.
  const BACKS = {
    beewings: {kind: "wings", w: 16, h: 16, root: 11, fast: true, draw(p) { p.oval(8, 5, 8, 4.4, "#e6f8ff"); p.oval(7, 12, 6, 3.2, "#cdeefa"); p.line(1, 8, 13, 4, "#9fd8ee"); p.line(1, 11, 10, 13, "#9fd8ee"); }},
    fairywings: {kind: "wings", w: 18, h: 22, root: 12, draw(p) { p.poly([[0, 13], [7, 0], [16, 1], [17, 8], [8, 14]], "#ff9fd6"); p.poly([[0, 12], [11, 13], [15, 19], [9, 22], [2, 17]], "#c5a3ff"); p.oval(12, 5, 2.6, 2.2, "#ffe3f3"); p.oval(9, 17, 2, 1.6, "#eadcff"); p.dot(15, 2, "#ffffff"); }},
    batwings: {kind: "wings", w: 20, h: 18, root: 10, draw(p) { p.poly([[0, 12], [3, 5], [10, 0], [19, 3], [20, 13], [16, 10], [13, 15], [10, 11], [6, 16], [4, 12]], "#4a2f7a"); p.line(3, 6, 18, 4, "#2a1f47"); p.line(3, 7, 13, 13, "#2a1f47"); p.line(3, 8, 6, 14, "#2a1f47"); }},
    butterflywings: {kind: "wings", w: 18, h: 24, root: 13, draw(p) { p.oval(10, 7, 8, 7.4, "#ff9a3c"); p.poly([[0, 14], [4, 4], [12, 12]], "#ff9a3c"); p.oval(8, 18, 6, 5.4, "#ffb85c"); p.oval(13, 4, 2, 2, "#fff2a6"); p.oval(15, 9, 1.6, 1.6, "#fff2a6"); p.oval(10, 20, 1.8, 1.8, "#fff2a6"); p.line(1, 13, 12, 5, "#7a2f10"); p.line(1, 14, 9, 18, "#7a2f10"); }},
    angelwings: {kind: "wings", w: 20, h: 24, root: 8, draw(p) { for (const [x, y, rx, ry] of [[8, 6, 8, 5], [13, 10, 6.5, 4.6], [13, 15, 5.4, 4], [10, 19, 4.4, 3.6]]) p.oval(x, y, rx, ry, "#ffffff"); p.box(1, 7, 8, 8, "#ffffff"); for (const [a, b, c, d] of [[8, 11, 18, 11], [6, 15, 17, 16], [5, 18, 13, 20]]) p.line(a, b, c, d, "#cfe0f5"); p.line(2, 5, 13, 3, "#eaf2ff"); }},
    dragonwings: {kind: "wings", w: 22, h: 22, root: 11, draw(p) { p.poly([[0, 12], [4, 6], [13, 0], [22, 6], [20, 18], [16, 13], [13, 20], [9, 14], [5, 19], [3, 14]], "#e8452f"); for (const [x, y] of [[20, 14], [13, 17], [6, 16]]) p.line(4, 7, x, y, "#8f1d2a"); p.line(1, 11, 13, 1, "#8f1d2a", 1.6); p.dot(13, 0, "#ffd93b"); }},
    rainbowwings: {kind: "wings", w: 22, h: 24, root: 9, draw(p) { RAINBOW.forEach((c, i) => p.poly([[0, 8 + i * 1.6], [20 - i * 2, 0 + i * 3.6], [22 - i * 2.4, 4 + i * 3.6], [2, 12 + i * 1.8]], c)); p.dot(19, 2, "#ffffff"); p.dot(16, 7, "#ffffff"); }},
    ladywings: {kind: "wings", w: 16, h: 20, root: 8, fast: true, draw(p) { p.oval(8, 10, 8, 9, "#e8294f"); for (const [x, y] of [[5, 5], [11, 8], [6, 13], [11, 15]]) p.oval(x, y, 1.8, 1.8, "#2a1f47"); p.dot(8, 3, "#ffb3c6"); p.dot(9, 3, "#ffb3c6"); }},
    gemwings: {kind: "wings", w: 20, h: 22, root: 12, draw(p) { p.poly([[0, 12], [8, 2], [15, 0], [10, 10]], "#8ff0ff"); p.poly([[2, 12], [12, 8], [20, 8], [12, 14]], "#5ad0f0"); p.poly([[1, 14], [10, 14], [16, 19], [7, 18]], "#b98af0"); p.line(3, 10, 13, 2, "#ffffff"); p.line(4, 12, 16, 9, "#e6fbff"); p.line(4, 15, 12, 17, "#eadcff"); }},
    paintwings: {kind: "wings", w: 20, h: 22, root: 11, draw(p) { [["#ff5f7a", 12, 4, 6, 4], ["#ffd93b", 14, 9, 6, 3.6], ["#62c97a", 12, 13, 6, 3.4], ["#5aa9f0", 8, 17, 5, 3.4]].forEach(([c, x, y, rx, ry]) => { p.oval(x, y, rx, ry, c); p.line(0, 11, x, y, c, 4); }); p.oval(18, 2, 1.4, 1.4, "#ff5f7a"); p.oval(18, 16, 1.4, 1.4, "#62c97a"); p.dot(10, 3, "#ffc9d6"); p.dot(13, 8, "#fff6c8"); }},
    robowings: {kind: "wings", w: 20, h: 20, root: 9, draw(p) { for (let i = 0; i < 4; i++) p.poly([[0, 7 + i * 2], [18 - i * 3, i * 4.4], [20 - i * 3, 3 + i * 4.4], [2, 11 + i * 2]], i % 2 ? "#8a93b4" : "#dfe4f2"); for (let i = 0; i < 4; i++) p.dot(17 - i * 3, 2 + i * 4, "#3ddc84"); }},
    // 👑 Legendary
    phoenixwings: {kind: "wings", w: 22, h: 24, root: 10, frames: 2, draw(p, f) {
      p.poly([[0, 12], [6, 4], [14, 0], [22, 2], [18, 8], [22, 10], [16, 14], [20, 18], [12, 18], [14, 22], [6, 18], [2, 16]], "#e8452f");
      p.poly([[2, 12], [8, 6], [15, 3], [19, 5], [13, 9], [17, 12], [10, 14], [11, 18], [5, 15]], "#ffa95c"); p.poly([[3, 12], [9, 8], [13, 7], [10, 11], [12, 13], [6, 13]], "#ffd93b");
      for (const [x, y] of f ? [[21, 1], [22, 9], [19, 19], [13, 23]] : [[20, 4], [21, 13], [16, 20]]) p.dot(x, y, f ? "#ffd93b" : "#fff2a6");
    }},
    galaxywings: {kind: "wings", w: 22, h: 24, root: 9, frames: 2, draw(p, f) {
      p.poly([[0, 8], [8, 1], [18, 0], [22, 4], [20, 12], [22, 18], [14, 22], [8, 20], [2, 14]], "#251a5a");
      p.oval(12, 8, 6, 4, "#5a3fa8"); p.oval(13, 8, 3, 2, "#ff8fd6"); p.oval(10, 16, 5, 3, "#3a4fa8"); p.oval(10, 16, 2, 1.4, "#8ff0ff");
      for (const [x, y, i] of [[4, 8, 0], [17, 3, 1], [19, 14, 0], [7, 19, 1], [15, 18, 0], [20, 8, 1], [9, 4, 0]]) p.dot(x, y, (i + f) % 2 ? "#ffffff" : "#ffd93b");
    }},
    goldwings: {kind: "wings", w: 24, h: 24, root: 8, frames: 2, draw(p, f) {
      p.poly([[0, 8], [6, 2], [14, 0], [22, 1], [24, 4], [19, 6], [24, 9], [18, 11], [22, 14], [15, 15], [18, 19], [11, 19], [12, 23], [6, 20], [2, 15]], "#ffc83d");
      p.poly([[2, 9], [7, 4], [14, 2], [19, 3], [15, 6], [19, 8], [13, 10], [16, 13], [10, 14], [11, 17], [6, 16]], "#ffe98a");
      for (const [a, b, c, d] of [[3, 8, 20, 4], [3, 10, 20, 10], [3, 12, 17, 16], [3, 14, 10, 20]]) p.line(a, b, c, d, "#d99a1e");
      for (const [x, y] of f ? [[21, 2], [22, 9], [7, 21]] : [[16, 5], [14, 12], [19, 16]]) p.dot(x, y, "#ffffff");
    }},
    redcape: {kind: "cape", w: 18, h: 18, draw(p) { p.poly([[4, 0], [14, 0], [18, 18], [0, 18]], "#e8294f"); for (const x of [5, 12]) p.line(x, 4, x - 1, 17, "#b51c3d"); p.oval(9, 10, 3, 3, "#ffd93b"); }},
    royalcape: {kind: "cape", w: 18, h: 18, draw(p) { p.poly([[4, 0], [14, 0], [18, 18], [0, 18]], "#7a3fe4"); p.box(0, 15, 18, 3, "#ffffff"); for (const x of [2, 6, 10, 14]) p.dot(x, 16, "#1b1530"); p.box(4, 0, 10, 2, "#ffd93b"); for (const [x, y] of [[6, 6], [11, 8], [7, 11]]) p.dot(x, y, "#ffd93b"); }},
    codecape: {kind: "cape", w: 18, h: 18, draw(p) { p.poly([[4, 0], [14, 0], [18, 18], [0, 18]], "#1b2a24"); p.rows(3, 3, ["..gg.ggg", "..ggg.g", ".gg.gg.ggg", ".g.ggg.gg", "ggg.g.gggg", "gg.ggg.g.gg", "g.gg.ggg.gg"].flatMap(r => [r, ""]), {g: "#3ddc84"}); }},
    galaxycape: {kind: "cape", w: 18, h: 18, draw(p) { p.poly([[4, 0], [14, 0], [18, 18], [0, 18]], "#251a5a"); p.oval(8, 9, 5, 4, "#5a3fa8"); p.oval(9, 9, 2.6, 2, "#ff8fd6"); for (const [x, y] of [[5, 3], [12, 4], [3, 13], [14, 12], [9, 15], [6, 8], [15, 16]]) p.dot(x, y, "#ffffff"); for (const [x, y] of [[12, 8], [4, 16]]) p.dot(x, y, "#ffd93b"); }},
    pawcape: {kind: "cape", w: 18, h: 18, draw(p) { p.poly([[4, 0], [14, 0], [18, 18], [0, 18]], "#ffb3c8"); for (const [x, y] of [[5, 4], [10, 9], [3, 13]]) p.rows(x, y, ["b.b", "...", "bbb", ".b."], {b: "#8a5a3c"}); }},
    backpack: {kind: "pack", w: 12, h: 14, draw(p) { p.box(1, 2, 10, 12, "#2f6fe4"); p.box(3, 0, 6, 3, "#1f4fb0"); p.box(2, 8, 8, 5, "#5a9af5"); p.box(5, 9, 2, 1, "#ffd93b"); }},
    turtleshell: {kind: "pack", w: 18, h: 18, big: true, draw(p) { p.oval(9, 9, 9, 9, "#3f8f4a"); p.oval(9, 9, 6.6, 6.6, "#62b065"); for (const [x, y] of [[9, 5], [5, 9], [13, 9], [9, 13], [9, 9]]) p.oval(x, y, 1.8, 1.8, "#2f6f3a"); }},
    jetpack: {kind: "pack", w: 14, h: 22, frames: 2, draw(p, f) { for (const x of [0, 8]) { p.box(x, 4, 6, 11, "#c9c9e8"); p.poly([[x, 5], [x + 3, 0], [x + 6, 5]], "#e8294f"); p.box(x, 8, 6, 2, "#ffd93b"); p.poly([[x, 15], [x + 6, 15], [x + 3, f ? 22 : 19]], "#ffa95c"); p.poly([[x + 1, 15], [x + 5, 15], [x + 3, f ? 19 : 17]], "#ffd93b"); } p.box(6, 8, 2, 4, "#3a3358"); }},
    treasurepack: {kind: "pack", w: 15, h: 14, draw(p) { p.box(0, 5, 15, 9, "#a0673a"); p.box(0, 1, 15, 5, "#b97a45"); p.box(0, 5, 15, 1, "#5a3518"); p.box(2, 1, 2, 13, "#ffd93b"); p.box(11, 1, 2, 13, "#ffd93b"); p.box(6, 5, 3, 4, "#ffd93b"); p.dot(7, 6, "#1b1530"); p.dot(4, 0, "#ffd93b"); p.dot(8, 0, "#ff5f7a"); p.dot(10, 0, "#7ab8ff"); }},
    balloonpack: {kind: "float", w: 26, h: 26, draw(p) { for (const [x, y] of [[5, 10], [13, 6], [21, 10]]) p.line(x, y + 5, 13, 25, "#8a8a9a"); [["#ff5f7a", 5, 9], ["#ffd93b", 21, 9], ["#7ab8ff", 13, 5]].forEach(([c, x, y]) => { p.oval(x, y, 4.6, 5.2, c); p.dot(x - 2, y - 3, "#ffffff"); p.dot(x - 2, y - 2, "#ffffff"); }); }},
    foxtails: {kind: "tails", w: 36, h: 24, draw(p) { for (let i = 0; i < 7; i++) { const a = Math.PI * (1.08 + i * .14), x = 18 + Math.cos(a) * 15, y = 22 + Math.sin(a) * 18; p.line(18, 22, x, y, i % 2 ? "#ff9a3c" : "#f5833a", 5); p.oval(x, y, 2.8, 2.8, "#fff2dc"); } }},
    // 🎄 Christmas
    giftsack: {kind: "pack", w: 16, h: 18, big: true, draw(p) { p.box(9, 0, 5, 4, "#2fa84f"); p.box(11, 0, 1, 4, "#ffd93b"); p.oval(8, 11, 8, 7, "#b9824e"); p.box(5, 3, 6, 4, "#b9824e"); p.box(5, 5, 6, 1, "#e8294f"); p.box(4, 11, 3, 3, "#8f5d36"); p.dot(11, 13, "#d9a877"); }},
    candywings: {kind: "wings", w: 18, h: 22, root: 13, draw(p) {
      p.line(1, 13, 11, 3, "#ffffff", 3); p.line(11, 3, 15, 4, "#ffffff", 3); p.line(15, 4, 16, 8, "#ffffff", 3); for (let i = 0; i < 5; i++) p.line(2 + i * 2.2, 13 - i * 2.2, 3.4 + i * 2.2, 11.6 - i * 2.2, "#e8294f", 1.6); p.dot(15, 5, "#e8294f"); p.dot(16, 7, "#e8294f");
      p.line(1, 14, 12, 19, "#ffffff", 3); p.line(12, 19, 16, 17, "#ffffff", 3); for (let i = 0; i < 5; i++) p.line(2.4 + i * 2.6, 13.6 + i * 1.2, 2.4 + i * 2.6, 15.6 + i * 1.2, "#2fa84f", 1.6);
    }},
    snowangel: {kind: "wings", w: 20, h: 24, root: 8, draw(p) {
      for (const [x, y, rx, ry] of [[8, 6, 8, 5], [13, 10, 6.5, 4.6], [13, 15, 5.4, 4], [10, 19, 4.4, 3.6]]) p.oval(x, y, rx, ry, "#e6f6ff"); p.box(1, 7, 8, 8, "#e6f6ff");
      for (const [a, b, c, d] of [[8, 11, 18, 11], [6, 15, 16, 16], [5, 19, 12, 21]]) p.line(a, b, c, d, "#8fd8ff");
      p.rows(9, 3, [".w.", "www", ".w."], {w: "#ffffff"}); p.rows(13, 12, [".w.", "www", ".w."], {w: "#ffffff"}); p.dot(4, 9, "#ffffff"); p.dot(8, 18, "#ffffff");
    }},
    ribbonwings: {kind: "wings", w: 18, h: 18, root: 9, draw(p) { p.poly([[0, 9], [13, 0], [18, 4], [16, 13], [8, 11]], "#e8294f"); p.poly([[0, 9], [10, 12], [14, 18], [5, 17]], "#c41f3a"); p.line(2, 9, 14, 4, "#ffd93b"); p.line(3, 10, 10, 15, "#ffd93b"); p.oval(1.5, 9, 2, 2, "#ffd93b"); }},
  };
  // ---- 🧢 Hats (they stand on their bottom row) and faces (they're centred on the eyes) ----
  const WEAR = {
    shroomhat: [13, 9, p => { p.oval(6.5, 5, 6.5, 5, "#e8294f"); p.box(0, 6, 13, 3, null); p.box(3, 6, 7, 3, "#fff2dc"); for (const [x, y] of [[3, 3], [7, 1], [10, 4], [6, 4]]) p.box(x, y, 2, 1, "#ffffff"); }],
    berryhat: [11, 10, p => { p.poly([[0, 4], [2, 2], [9, 2], [11, 4], [9, 8], [6, 10], [5, 10], [2, 8]], "#e8294f"); p.box(3, 1, 5, 2, "#2fa84f"); p.dot(5, 0, "#2fa84f"); for (const [x, y] of [[3, 5], [6, 4], [8, 6], [5, 7]]) p.dot(x, y, "#ffd93b"); }],
    duckhat: [12, 10, p => { p.oval(5, 7, 5, 3, "#ffd93b"); p.oval(8, 3, 2.8, 2.8, "#ffd93b"); p.box(10, 3, 2, 1, "#ff9a3c"); p.dot(8, 2, "#1b1530"); p.oval(4, 7, 2, 1.2, "#f5b83d"); p.dot(0, 5, "#ffd93b"); }],
    ninjaband: [15, 5, p => { p.box(2, 1, 12, 3, "#e8294f"); p.box(6, 1, 4, 3, "#c9c9e8"); p.dot(7, 2, "#3a3358"); p.line(1, 2, 0, 0, "#e8294f"); p.line(1, 3, 0, 4, "#e8294f"); }],
    conehat: [9, 13, p => { p.poly([[0, 13], [4, 3], [5, 3], [9, 13]], "#e8b070"); p.line(3, 8, 6, 12, "#c98a45"); p.line(6, 7, 3, 12, "#c98a45"); p.oval(4.5, 3, 3.6, 3, "#ff8fc7"); p.dot(4, 0, "#e8294f"); p.dot(3, 2, "#ffffff"); }],
    pizzahat: [13, 11, p => { p.poly([[6, 0], [7, 0], [13, 10], [0, 10]], "#ffc94a"); p.box(0, 9, 13, 2, "#c98a45"); for (const [x, y] of [[6, 3], [4, 7], [9, 7]]) p.oval(x, y, 1.4, 1.4, "#e8294f"); p.dot(7, 6, "#2fa84f"); }],
    axolotlhat: [15, 8, p => { for (const [x, d] of [[1, -1], [13, 1]]) { for (const y of [2, 4, 6]) p.line(x, y, x - d * 2, y + 1, "#ff5f9a", 1.4); } p.box(3, 1, 9, 7, "#ffb3cf"); p.dot(5, 4, "#1b1530"); p.dot(9, 4, "#1b1530"); p.line(6, 6, 8, 6, "#c2557f"); p.box(4, 0, 7, 1, "#ffb3cf"); }],
    sharkhat: [15, 9, p => { p.oval(7, 6, 7, 4, "#6f86a8"); p.poly([[5, 3], [5, 0], [10, 4]], "#5a7192"); p.box(1, 7, 13, 2, "#eef4fa"); for (let x = 2; x < 13; x += 2) p.dot(x, 8, "#e8294f"); p.dot(11, 5, "#1b1530"); p.dot(3, 5, "#1b1530"); }],
    rainbowhair: [15, 8, p => RAINBOW.forEach((c, i) => p.oval(2 + i * 2.2, 4.5 - (i === 2 || i === 3 ? 1 : 0), 2.6, 3.6, c))],
    dinohood: [13, 10, p => { p.oval(6.5, 7, 6.5, 5, "#62b865"); p.box(2, 7, 9, 3, "#62b865"); for (const x of [2, 5, 8]) p.poly([[x, 3], [x + 1.5, 0], [x + 3, 3]], "#ffd93b"); p.dot(3, 5, "#ffffff"); p.dot(9, 5, "#ffffff"); p.dot(3, 6, "#1b1530"); p.dot(9, 6, "#1b1530"); for (let x = 1; x < 12; x += 2) p.dot(x, 9, "#ffffff"); }],
    jester: [15, 9, p => { p.poly([[2, 8], [0, 2], [7, 5]], "#e8294f"); p.poly([[5, 8], [7, 0], [10, 8]], "#ffd93b"); p.poly([[13, 8], [15, 2], [8, 5]], "#2f6fe4"); p.box(2, 7, 11, 2, "#7a3fe4"); for (const [x, y] of [[0, 2], [7, 0], [14, 2]]) p.dot(x, y, "#fff2a6"); }],
    raincloud: [15, 12, p => { p.oval(5, 4, 4.4, 3.2, "#8fa3c8"); p.oval(10, 4, 4.4, 3.4, "#8fa3c8"); p.oval(7, 2.6, 3.6, 2.6, "#b9c8e4"); for (const [x, y] of [[3, 8], [7, 9], [11, 8], [5, 11], [9, 11]]) p.box(x, y, 1, 2, "#4fa8f0"); }],
    knight: [13, 11, p => { p.oval(6.5, 6, 6.5, 6, "#b9c0d8"); p.box(0, 6, 13, 5, "#b9c0d8"); p.box(1, 7, 11, 2, "#1b1530"); p.box(6, 5, 1, 6, "#8a93b4"); p.poly([[6, 1], [9, 0], [13, 3], [8, 3]], "#e8294f"); }],
    tvhead: [14, 12, p => { p.line(4, 2, 2, 0, "#3a3358"); p.line(9, 2, 11, 0, "#3a3358"); p.box(0, 2, 14, 10, "#a0673a"); p.box(1, 3, 10, 8, "#1b1530"); RAINBOW.forEach((c, i) => p.box(2 + i * 1.4, 4, 2, 6, c)); p.dot(12, 5, "#ffd93b"); p.dot(12, 8, "#ffd93b"); }],
    phoenixcrown: [13, 11, p => { for (const [x, h] of [[0, 5], [3, 8], [6, 11], [9, 8], [12, 5]]) { p.poly([[x - 1, 10], [x + .5, 10 - h], [x + 3, 10]], "#e8452f"); p.poly([[x, 10], [x + .7, 12 - h], [x + 2, 10]], "#ffb04a"); } p.box(0, 8, 13, 3, "#ffd93b"); p.box(5, 9, 3, 1, "#e8294f"); }],
    icecrown: [15, 13, p => { for (const [x, h] of [[1, 6], [4, 9], [7, 13], [10, 9], [13, 6]]) { p.poly([[x - 1.5, 10], [x, 10 - h], [x + 1.5, 10]], "#8ff0ff"); p.line(x - .5, 9, x - .2, 11 - h, "#e6fbff"); } p.box(0, 9, 15, 4, "#cfe8f5"); p.box(0, 9, 15, 1, "#ffffff"); p.box(6, 10, 3, 2, "#4fd0ea"); p.dot(2, 11, "#b98af0"); p.dot(12, 11, "#b98af0"); }],
    cosmiccrown: [17, 14, p => { p.poly([[0, 13], [0, 6], [4, 9], [8, 4], [9, 4], [13, 9], [17, 6], [17, 13]], "#ffd93b"); p.box(0, 11, 17, 3, "#7a3fe4"); for (const [x, c] of [[3, "#ff5fd2"], [8, "#35ffd8"], [13, "#ff5fd2"]]) p.box(x, 11, 2, 2, c); p.oval(8.5, 2.5, 2.5, 2.5, "#b98af0"); p.line(4, 3, 13, 2, "#ffd93b"); p.dot(0, 5, "#ffffff"); p.dot(16, 5, "#ffffff"); p.dot(8, 8, "#fff2a6"); }],
    galaxyspecs: [15, 6, p => { for (const x of [0, 9]) { p.box(x, 0, 6, 6, "#251a5a"); p.oval(x + 3, 3, 2, 1.4, "#b98af0"); p.dot(x + 1, 1, "#ffffff"); p.dot(x + 4, 4, "#ffd93b"); } p.box(6, 2, 3, 1, "#ffd93b"); }],
    starcap: [13, 8, p => { p.oval(6, 6, 6, 6, "#7a3fe4"); p.box(0, 6, 13, 2, "#5a2fb0"); p.box(10, 6, 3, 2, "#ffd93b"); p.rows(4, 1, ["..y..", "yyyyy", ".yyy.", ".y.y."], {y: "#ffd93b"}); }],
    neoncrown: [13, 8, p => { p.poly([[0, 7], [0, 0], [3, 4], [6, 0], [7, 0], [10, 4], [13, 0], [13, 7]], "#1b1530"); p.line(0, 0, 3, 4, "#35ffd8"); p.line(3, 4, 6, 0, "#35ffd8"); p.line(6, 0, 9, 4, "#ff5fd2"); p.line(9, 4, 12, 0, "#ff5fd2"); p.box(0, 6, 13, 1, "#ffe94a"); p.dot(6, 4, "#ffffff"); }],
    gemhat: [13, 11, p => { p.poly([[0, 4], [3, 0], [10, 0], [13, 4], [7, 11], [6, 11]], "#4fd0ea"); p.poly([[3, 0], [6, 4], [0, 4]], "#8ff0ff"); p.poly([[4, 0], [9, 0], [6, 4]], "#e6fbff"); p.line(0, 4, 12, 4, "#2f8fc0"); p.line(4, 4, 6, 10, "#2f8fc0"); p.dot(9, 1, "#ffffff"); }],
    bughat: [13, 8, p => { p.oval(6.5, 6, 6, 5, "#e8c98a"); p.box(0, 6, 13, 2, "#c9a05a"); p.box(1, 5, 11, 1, "#8a5f3c"); p.oval(9, 3, 2, 1.6, "#e8294f"); p.dot(9, 3, "#1b1530"); p.dot(8, 2, "#1b1530"); p.dot(11, 3, "#1b1530"); }],
    brainhat: [13, 8, p => { p.oval(6.5, 4.5, 6.5, 4, "#ff9fc0"); p.line(6, 1, 6, 7, "#d9618f"); for (const [a, b, c, d] of [[1, 4, 4, 3], [2, 6, 5, 6], [8, 3, 11, 4], [8, 6, 11, 6], [3, 2, 4, 2], [8, 1, 9, 2]]) p.line(a, b, c, d, "#d9618f"); }],
    brushhat: [13, 11, p => { p.line(8, 5, 11, 0, "#d99a5c", 1.6); p.box(10, 0, 2, 2, "#ff5fa2"); p.box(1, 4, 11, 7, "#c9c9e8"); p.box(1, 4, 11, 2, "#35d0bd"); p.box(2, 6, 2, 3, "#35d0bd"); p.box(8, 6, 2, 2, "#35d0bd"); p.box(1, 10, 11, 1, "#8a93b4"); }],
    crystalcrown: [13, 10, p => { p.poly([[0, 8], [1, 2], [3, 8]], "#ff6fd0"); p.poly([[3, 8], [6, 0], [7, 0], [10, 8]], "#8ff0ff"); p.poly([[10, 8], [12, 2], [13, 8]], "#b98af0"); p.box(0, 7, 13, 3, "#ffd93b"); p.dot(6, 8, "#e8294f"); p.dot(2, 8, "#35d0bd"); p.dot(10, 8, "#35d0bd"); p.dot(6, 3, "#ffffff"); }],
    antennahat: [11, 11, p => { p.box(1, 7, 9, 4, "#cfd6e8"); p.box(1, 10, 9, 1, "#8a93b4"); p.box(5, 3, 1, 4, "#8a93b4"); p.oval(5.5, 2, 2, 2, "#3ddc84"); p.dot(5, 1, "#ffffff"); p.box(3, 8, 2, 1, "#1b1530"); p.box(6, 8, 2, 1, "#1b1530"); }],
    handhat: [11, 12, p => { for (const [x, y] of [[1, 3], [3, 1], [5, 0], [7, 1]]) p.box(x, y, 2, 6, "#ffd93b"); p.box(1, 6, 8, 5, "#ffd93b"); p.poly([[9, 8], [11, 4], [11, 7], [9, 10]], "#ffd93b"); p.box(1, 10, 8, 2, "#e8294f"); p.line(3, 3, 3, 6, "#d99a2e"); p.line(5, 3, 5, 6, "#d99a2e"); p.line(7, 3, 7, 6, "#d99a2e"); }],
    keyhat: [15, 7, p => { p.box(0, 0, 15, 7, "#3a3358"); for (let r = 0; r < 2; r++) for (let c = 0; c < 6; c++) p.box(1 + c * 2.3, 1 + r * 2, 1.6, 1, (r + c) % 4 ? "#e8e4f5" : "#ff5fa2"); p.box(4, 5, 7, 1, "#3ddc84"); }],
    whiskers: [17, 6, p => { for (const y of [1, 3, 5]) { p.line(0, y, 4, 3, "#3a3358"); p.line(16, y, 12, 3, "#3a3358"); } p.box(7, 2, 3, 2, "#ff8fa8"); }, null],
    glasses3d: [13, 4, p => { p.box(0, 0, 13, 4, "#fffdf6"); p.box(1, 1, 5, 2, "#e8294f"); p.box(7, 1, 5, 2, "#35c8e8"); }],
    ninjamask: [15, 9, p => { p.box(0, 0, 15, 9, "#2a2140"); p.box(2, 3, 11, 3, null); p.box(0, 8, 15, 1, "#1b1530"); }, null],
    swirlspecs: [13, 5, p => { for (const x of [0, 8]) { p.oval(x + 2.5, 2.5, 2.6, 2.6, "#fffdf6"); p.rows(x, 0, [".kkk.", "k..k.", "k.kk.", "k...k", ".kkk."], {k: "#7a3fe4"}); } p.box(5, 2, 3, 1, "#3a3358"); }, null],
    roboteyes: [13, 5, p => { p.box(0, 0, 13, 5, "#8a93b4"); p.box(1, 1, 4, 3, "#1b1530"); p.box(8, 1, 4, 3, "#1b1530"); p.box(2, 2, 2, 1, "#3ddc84"); p.box(9, 2, 2, 1, "#3ddc84"); }],
    laservisor: [15, 4, p => { p.box(0, 0, 15, 4, "#2a2140"); p.box(1, 1, 13, 2, "#ff2f5f"); p.box(3, 1, 4, 1, "#ffc9d6"); }],
    comicspecs: [15, 6, p => { p.poly([[0, 0], [6, 1], [6, 5], [1, 5]], "#ff5fd2"); p.poly([[15, 0], [9, 1], [9, 5], [14, 5]], "#ff5fd2"); p.box(6, 2, 3, 1, "#ff5fd2"); p.box(2, 2, 3, 2, "#4a1f6a"); p.box(10, 2, 3, 2, "#4a1f6a"); p.dot(0, 0, "#ffd93b"); p.dot(14, 0, "#ffd93b"); }],
    medalspecs: [13, 6, p => { p.rows(0, 0, ["..y...", "..y...", "yyyyy.", ".yyy..", ".y.y.."], {y: "#ffd93b"}); p.rows(8, 0, ["..y..", "..y..", "yyyyy", ".yyy.", ".y.y."], {y: "#ffd93b"}); p.box(5, 2, 3, 1, "#c98a2e"); }],
    // 🎄 Christmas
    elfhat: [11, 8, p => p.rows(0, 0, ["........y..", ".......gg..", ".....gggg..", "....ggggg..", "...gggggg..", "..ggggggg..", ".ggggggggg.", "rrwrrwrrwrr"], {g: "#2fa84f", y: "#ffd93b", r: "#e8294f", w: "#ffffff"})],
    puddinghat: [11, 9, p => p.rows(0, 0, ["....grg....", "...wwwww...", "..wwwwwww..", ".wwbwwwbww.", ".bwbbwbbwb.", "bbbbbbbbbbb", "bbdbbbdbbbb", "bbbbbdbbbbb", ".bbbbbbbbb."], {b: "#7a4322", d: "#3a1f10", w: "#fffdf6", r: "#e8294f", g: "#2fa84f"})],
    treehat: [9, 11, p => p.rows(0, 0, ["....y....", "...yyy...", "....g....", "...ggg...", "..grggg..", "...gggg..", "..ggggbg.", ".gyggggg.", "..ggggg..", ".ggrgggyg", "ggggbgggg"], {g: "#2f8a52", y: "#ffd93b", r: "#ff5f7a", b: "#7ab8ff"})],
    lightshat: [13, 3, p => p.rows(0, 0, ["krkykbkrkykbk", "kkkkkkkkkkkkk", "kykbkrkykbkrk"], {k: "#2f7a52", r: "#ff5f7a", y: "#ffd93b", b: "#7ab8ff"})],
    starhat: [9, 9, p => p.rows(0, 0, ["....y....", "....y....", "...yyy...", "yyyyyyyyy", ".yyywyyy.", "..yyyyy..", "..yyyyy..", ".yyy.yyy.", ".y.....y."], {y: "#ffd93b", w: "#fff6c8"})],
    snowcrown: [11, 7, p => p.rows(0, 0, ["w...w.w...w", "wb.wbwbw.bw", "wbbwbbbwbbw", "wbbbbwbbbbw", "wbbbwwwbbbw", "wbbbbwbbbbw", "wwwwwwwwwww"], {w: "#ffffff", b: "#8fd8ff"})],
    gingerhat: [9, 10, p => p.rows(0, 0, ["...bbb...", "..bwbwb..", "..bbbbb..", "...brb...", "bbbbbbbbb", "..bbgbb..", "..bbbbb..", "..bbgbb..", "..bb.bb..", "..bb.bb.."], {b: "#c9813e", w: "#ffffff", r: "#e8294f", g: "#2fa84f"})],
    rednose: [4, 4, p => p.rows(0, 0, [".rr.", "rwrr", "rrrr", ".rr."], {r: "#ff2f3f", w: "#ffc9cf"})],
    santabeard: [13, 8, p => { p.poly([[0, 0], [13, 0], [12, 5], [8, 8], [5, 8], [1, 5]], "#ffffff"); p.oval(4, 1.5, 2.6, 1.5, "#eef2fa"); p.oval(9, 1.5, 2.6, 1.5, "#eef2fa"); p.box(6, 2, 2, 1, "#e8294f"); }],
    frostspecs: [13, 5, p => { for (const x of [0, 8]) { p.oval(x + 2.5, 2.5, 2.6, 2.6, "#d6f4ff"); p.rows(x, 0, ["..w..", "w.w.w", ".www.", "w.w.w", "..w.."], {w: "#5aa9f0"}); } p.box(5, 2, 3, 1, "#5aa9f0"); }],
  };
  // Below the eyes, like a moustache: how far down (pixel_stage.js drawWear).
  const FACE_BELOW = {whiskers: [2, 8], ninjamask: [0, 99], rednose: [1, 10], santabeard: [0, 8]};
  const SPARKLES = {
    thunderspark: ["#ffe94a", "#ffffff", "#5aa9f0"], lavaspark: ["#e8452f", "#ffa95c", "#ffd93b", "#7a1f2a"],
    auroraspark: ["#3ddc9a", "#5aa9f0", "#b98af0", "#b8fff2"], diamondspark: ["#8ff0ff", "#ffffff", "#e6fbff", "#4fd0ea"],
    partyspark: ["#ff5f7a", "#ffd93b", "#35d0bd", "#b98af0"], legendspark: ["#ffd93b", "#ff5fd2", "#35ffd8", "#ffffff", "#b98af0"],
    shakespark: ["#ffd93b", "#ff8fc7", "#7ab8ff", "#ffffff"],
    masterspark: ["#3ddc84", "#8ff0ff", "#ffffff", "#ffd93b"],
    phoenixspark: ["#e8452f", "#ffa95c", "#ffd93b", "#fff2a6", "#ff5f7a"],
    novaspark: ["#ffffff", "#ff5fd2", "#35ffd8", "#ffd93b", "#b98af0", "#7ab8ff"],
    // 🎄 Christmas
    snowspark: ["#ffffff", "#d6f4ff", "#8fd8ff"], hollyspark: ["#e8294f", "#2fa84f", "#ffffff"],
    xmaslights: ["#ff5f7a", "#ffd93b", "#3ddc84", "#7ab8ff", "#ffffff"], jinglespark: ["#ffd93b", "#fff2a6", "#e8294f", "#ffffff"],
  };
  // ---- 🎟️ Ticket booth (pixel_tickets.py): things that are already here, painted all in gold ----
  const GOLD = ["#6a3d0c", "#a9701a", "#d99a2e", "#f5b83d", "#ffd93b", "#fff2a6", "#ffffff"];
  const goldInk = c => {
    if (typeof c !== "string" || c[0] !== "#") return c;
    const n = parseInt(c.slice(1, 7), 16), light = (.3 * (n >> 16) + .59 * (n >> 8 & 255) + .11 * (n & 255)) / 255;
    return GOLD[Math.min(GOLD.length - 1, Math.floor(light * GOLD.length))];
  };
  const goldPad = p => ({
    dot: (x, y, c) => p.dot(x, y, goldInk(c)), oval: (x, y, rx, ry, c) => p.oval(x, y, rx, ry, goldInk(c)),
    box: (x, y, w, h, c) => p.box(x, y, w, h, goldInk(c)), poly: (pts, c) => p.poly(pts, goldInk(c)),
    line: (x0, y0, x1, y1, c, thick) => p.line(x0, y0, x1, y1, goldInk(c), thick),
    rows: (x, y, rows, ink) => p.rows(x, y, rows, Object.fromEntries(Object.entries(ink).map(([k, c]) => [k, goldInk(c)]))),
  });
  const GOLD_TRAIL = ["#ffd93b", "#fff2a6", "#ffffff", "#f5b83d"];
  const TICKET_GOLD = {tk_board: "skateboard", tk_unicorn: "unicornride", tk_cape: "redcape", tk_wings: "butterflywings", tk_duckhat: "duckhat", tk_specs: "glasses3d", tk_knight: "knight"};
  for (const [key, from] of Object.entries(TICKET_GOLD)) {
    if (WEAR[from]) WEAR[key] = [WEAR[from][0], WEAR[from][1], p => WEAR[from][2](goldPad(p)), WEAR[from][3]];
    else {
      const all = RIDES[from] ? RIDES : BACKS;
      all[key] = Object.assign({}, all[from], {draw: (p, f) => all[from].draw(goldPad(p), f)}, RIDES[from] ? {trail: GOLD_TRAIL} : {});
    }
  }
  if (FACE_BELOW.glasses3d) FACE_BELOW.tk_specs = FACE_BELOW.glasses3d;
  SPARKLES.tk_spark = GOLD_TRAIL;
  const kept = {};
  const keep = (key, make) => kept[key] || (kept[key] = make());
  const ride = (key, frame = 0) => { const r = RIDES[key]; return keep(`r:${key}:${frame}`, () => pixels(r.w, r.h, p => r.draw(p, frame))); };
  const back = (key, frame = 0) => { const b = BACKS[key]; return keep(`b:${key}:${frame}`, () => pixels(b.w, b.h, p => b.draw(p, frame))); };
  const wear = key => keep(`w:${key}`, () => pixels(WEAR[key][0], WEAR[key][1], WEAR[key][2], WEAR[key][3] === null ? null : EDGE));
  /** A picture of a ride or a thing for the back, for a button. Wings show both. */
  function picture(key) {
    if (RIDES[key]) return ride(key);
    if (!BACKS[key]) return WEAR[key] ? wear(key) : null;
    if (BACKS[key].kind !== "wings") return back(key);
    return keep(`p:${key}`, () => {
      const one = back(key), cv = document.createElement("canvas");
      cv.width = one.width * 2; cv.height = one.height;
      const g = cv.getContext("2d");
      g.drawImage(one, one.width, 0);
      g.translate(one.width, 0); g.scale(-1, 1); g.drawImage(one, 0, 0);
      return cv;
    });
  }

  // ---- 🛋️ Furniture, walls and floors ------------------------------------------------------
  // Painted with hangout.js's own brushes (`brushes`), so they match the rest of a home. A piece
  // stands on (x, y). The ones in MOVING are painted again and again with `p` going from 0 to 1.
  const MOVING = ["jumbotron", "carousel", "lighttree", "ghostking", "kraken", "bigrex", "portal", "megabot", "ufobeam",
                  "lavalamp", "jukebox", "dancefloor", "levelcrystal", "rainbowfall", "ferriswheel", "icecastle", "blackhole",
                  "rocketpad", "dragonhoard", "wishstar", "toytrain"];
  const FRAMES = 12;           // pictures in one turn of a moving piece
  const TAU = Math.PI * 2, wave = (p, k = 0) => Math.sin((p + k) * TAU);
  const FURNITURE = ({oval, box, shape, line, glow, twinkle, heart}) => {
    const shadow = (g, x, y, r) => oval(g, x, y, r, Math.max(2, r * .12), "#2c535222");
    const look = (g, x, y, s = 1) => { oval(g, x, y, 2.2 * s, 2.6 * s, "#ffffff"); oval(g, x + .5 * s, y + .3 * s, 1.2 * s, 1.6 * s, "#27324f"); };
    return {
    // ⚽ Sports
    punchbag(g, x, y) {
      shadow(g, x, y, 14); line(g, [[x - 14, y], [x - 14, y - 62], [x + 4, y - 62]], "#8a93b4", 3); line(g, [[x - 20, y], [x - 4, y]], "#6d7694", 3); line(g, [[x + 4, y - 62], [x + 4, y - 52]], "#c9c9e8", 1.4);
      box(g, x - 5, y - 52, 18, 38, 7, "#e8452f"); box(g, x - 5, y - 46, 18, 4, 0, "#ffffff"); box(g, x - 5, y - 24, 18, 4, 0, "#ffffff"); box(g, x - 2, y - 40, 4, 12, 2, "#ff8a7a");
    },
    goalnet(g, x, y) {
      shadow(g, x, y, 32);
      for (let i = 0; i < 7; i++) line(g, [[x - 28 + i * 9.4, y - 38], [x - 24 + i * 8, y - 4]], "#c9d6e8", .8); for (let i = 0; i < 4; i++) line(g, [[x - 28, y - 32 + i * 9], [x + 28, y - 32 + i * 9]], "#c9d6e8", .8);
      line(g, [[x - 30, y], [x - 30, y - 40], [x + 30, y - 40], [x + 30, y]], "#fffdf6", 3.4); oval(g, x + 12, y - 5, 5.4, 5.4, "#fffdf6"); oval(g, x + 12, y - 5, 2, 2, "#27324f"); [[8, -8], [16, -8], [12, -1]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, 1, 1, "#27324f"));
    },
    hoop(g, x, y) {
      shadow(g, x, y, 14); box(g, x - 10, y - 4, 20, 4, 1, "#3a4468"); line(g, [[x, y - 2], [x, y - 60]], "#6d7694", 3); box(g, x - 18, y - 88, 36, 26, 2, "#fffdf6"); box(g, x - 8, y - 78, 16, 11, 1, "#e8452f"); box(g, x - 6, y - 76, 12, 7, 1, "#fffdf6");
      line(g, [[x - 9, y - 62], [x + 9, y - 62]], "#ff7a2f", 2.6); for (let i = 0; i < 4; i++) line(g, [[x - 8 + i * 5.2, y - 61], [x - 5 + i * 3.4, y - 50]], "#fffdf6", 1); oval(g, x + 16, y - 5, 5, 5, "#f5833a"); line(g, [[x + 11, y - 5], [x + 21, y - 5]], "#7a3a14", .8); line(g, [[x + 16, y - 10], [x + 16, y]], "#7a3a14", .8);
    },
    cupshelf(g, x, y) {
      shadow(g, x, y, 22); box(g, x - 21, y - 58, 42, 58, 2, "#8a5f3c"); box(g, x - 18, y - 55, 36, 52, 1, "#5a3a22"); [-38, -20].forEach(dy => box(g, x - 18, y + dy, 36, 2.4, 0, "#a9744f"));
      const cup = (cx, cy, c) => { shape(g, [[cx - 4.6, cy - 12], [cx + 4.6, cy - 12], [cx + 2, cy - 5], [cx - 2, cy - 5]], c); box(g, cx - 3, cy - 3, 6, 3, .5, c); line(g, [[cx, cy - 5], [cx, cy - 3]], c, 1.6); };
      cup(x - 9, y - 38, "#ffd93b"); cup(x + 8, y - 38, "#dfe4f2"); cup(x, y - 20, "#ffd93b"); cup(x - 11, y - 3, "#e0a06a"); cup(x + 11, y - 3, "#dfe4f2"); oval(g, x, y - 8, 4.4, 4.4, "#fffdf6"); oval(g, x, y - 8, 1.6, 1.6, "#27324f"); twinkle(g, x - 7, y - 50, 2, "#ffffff");
    },
    skateramp(g, x, y) {
      shadow(g, x, y, 32); g.fillStyle = "#c98a55"; g.beginPath(); g.moveTo(x - 34, y); g.lineTo(x - 34, y - 32); g.lineTo(x - 28, y - 32); g.quadraticCurveTo(x - 22, y - 4, x, y - 4); g.quadraticCurveTo(x + 22, y - 4, x + 28, y - 32); g.lineTo(x + 34, y - 32); g.lineTo(x + 34, y); g.fill();
      g.strokeStyle = "#e8c090"; g.lineWidth = 2; g.beginPath(); g.moveTo(x - 28, y - 32); g.quadraticCurveTo(x - 22, y - 4, x, y - 4); g.quadraticCurveTo(x + 22, y - 4, x + 28, y - 32); g.stroke();
      [-31, 31].forEach(dx => line(g, [[x + dx - 4, y - 33], [x + dx + 4, y - 33]], "#8a93b4", 2.4)); box(g, x - 9, y - 13, 18, 3, 1.4, "#ff5fa2"); [-5, 5].forEach(dx => oval(g, x + dx, y - 8.6, 2, 2, "#ffd93b")); [["#7ab8ff", -22], ["#ffd93b", 22]].forEach(([c, dx]) => oval(g, x + dx, y - 5, 3, 2.4, c));
    },
    jumbotron(g, x, y, p = 0) {
      shadow(g, x, y, 32); [-24, 24].forEach(dx => { line(g, [[x + dx, y], [x + dx, y - 34]], "#6d7694", 3.4); line(g, [[x + dx - 6, y], [x + dx + 6, y]], "#4a5272", 3); });
      box(g, x - 34, y - 80, 68, 48, 3, "#27324f"); box(g, x - 31, y - 77, 62, 42, 1, "#1f6f4a"); for (let i = 0; i < 4; i++) box(g, x - 31 + i * 16, y - 77, 8, 42, 0, "#2a8a5c");
      const bx = x - 22 + p * 44, by = y - 46 - Math.abs(wave(p * 1.5)) * 22; oval(g, bx, by, 5, 5, "#fffdf6"); oval(g, bx, by, 2, 2, "#27324f"); line(g, [[x + 24, y - 42], [x + 24, y - 66], [x + 30, y - 66]], "#fffdf6", 1.6);
      for (let i = 0; i < 9; i++) oval(g, x - 32 + i * 8, y - 84, 2.4, 2.4, (Math.floor(p * 6) + i) % 2 ? "#ffd93b" : "#ff5f7a"); box(g, x - 18, y - 76, 24, 9, 1, "#27324f"); [0, 1, 2].forEach(i => box(g, x - 15 + i * 7, y - 74, 4, 5, 0, i === 1 ? "#ff5f7a" : "#ffd93b"));
    },
    // 🍭 Sweet shop
    lollilamp(g, x, y) { glow(g, x, y - 48, 26, "#ffb3cc88"); shadow(g, x, y, 10); oval(g, x, y - 1, 8, 2.6, "#fffdf6"); line(g, [[x, y], [x, y - 36]], "#fffdf6", 3); oval(g, x, y - 48, 14, 14, "#ff8fa8"); oval(g, x, y - 48, 10.4, 10.4, "#fffdf6"); oval(g, x, y - 48, 7, 7, "#ff8fa8"); oval(g, x, y - 48, 3.6, 3.6, "#fffdf6"); shape(g, [[x, y - 32], [x - 8, y - 36], [x - 8, y - 28]], "#8fd0c8"); shape(g, [[x, y - 32], [x + 8, y - 36], [x + 8, y - 28]], "#8fd0c8"); },
    donutchair(g, x, y) {
      shadow(g, x, y, 20); oval(g, x, y - 24, 20, 20, "#e0a860"); oval(g, x, y - 25, 18, 18, "#ff8fc0"); for (let i = 0; i < 14; i++) { const a = i * .9, r = 10 + i % 3 * 3; line(g, [[x + Math.cos(a) * r, y - 25 + Math.sin(a) * r], [x + Math.cos(a) * r + 2, y - 24 + Math.sin(a) * r]], ["#ffd93b", "#7ab8ff", "#ffffff", "#8ee06b"][i % 4], 1.6); }
      oval(g, x, y - 25, 7, 7, "#e0a860"); oval(g, x, y - 25, 5.4, 5.4, "#8a5f3c"); box(g, x - 16, y - 10, 32, 8, 4, "#ffc9e3"); [-12, 12].forEach(dx => box(g, x + dx - 2, y - 3, 4, 3, 1, "#8a5f3c"));
    },
    gummybear(g, x, y) {
      shadow(g, x, y, 16); const c = "#ff5f7add", l = "#ff9fb0"; [-8, 8].forEach(dx => { oval(g, x + dx, y - 48, 4.4, 4.4, c); oval(g, x + dx * 1.5, y - 22, 4, 6, c); oval(g, x + dx * .9, y - 4, 6, 4.4, c); }); oval(g, x, y - 18, 12, 14, c); oval(g, x, y - 38, 11, 10, c); oval(g, x, y - 16, 7, 8, l); oval(g, x, y - 34, 5, 3.6, l); oval(g, x - 4, y - 40, 1.4, 1.8, "#7a1f35"); oval(g, x + 4, y - 40, 1.4, 1.8, "#7a1f35"); oval(g, x, y - 35.6, 1.4, 1, "#7a1f35"); oval(g, x - 6, y - 44, 2, 1.6, "#ffffffbb"); oval(g, x - 7, y - 24, 1.6, 3, "#ffffff99");
    },
    cupcaketable(g, x, y) {
      shadow(g, x, y, 22); box(g, x - 3, y - 20, 6, 18, 1, "#fffdf6"); oval(g, x, y - 2, 10, 3, "#fffdf6"); oval(g, x, y - 21, 23, 5, "#ffb3cc"); oval(g, x, y - 23, 23, 5, "#ffd9e6");
      [[-12, "#ff8fa8", "#e8554f"], [0, "#fffdf6", "#ff5f7a"], [12, "#b9a4e8", "#ffd93b"]].forEach(([dx, c, t]) => { shape(g, [[x + dx - 5, y - 32], [x + dx + 5, y - 32], [x + dx + 3.6, y - 24], [x + dx - 3.6, y - 24]], "#d9a86c"); oval(g, x + dx, y - 33, 6, 3.6, c); oval(g, x + dx, y - 36.4, 4, 3, c); oval(g, x + dx, y - 39.4, 1.6, 1.6, t); });
    },
    chocofall(g, x, y) {
      shadow(g, x, y, 20); oval(g, x, y - 4, 20, 5.4, "#c9c9e8"); oval(g, x, y - 6, 17, 4, "#6d3f1f"); box(g, x - 4, y - 46, 8, 42, 2, "#8a5230"); [[16, 14], [12, 28], [8, 41]].forEach(([r, h]) => { oval(g, x, y - h, r, 4, "#c9c9e8"); oval(g, x, y - h - 1.4, r - 1.4, 3, "#6d3f1f"); for (let i = -2; i <= 2; i++) line(g, [[x + i * r * .4, y - h], [x + i * r * .42, y - h + 9]], "#7a4a26", 2.4); });
      oval(g, x, y - 48, 4, 4, "#8a5230"); [[-22, -8, "#ff5f7a"], [22, -9, "#e8294f"]].forEach(([dx, dy, c]) => { shape(g, [[x + dx - 4, y + dy - 3], [x + dx + 4, y + dy - 3], [x + dx, y + dy + 5]], c); box(g, x + dx - 2, y + dy - 5, 4, 2, 0, "#62b065"); });
    },
    carousel(g, x, y, p = 0) {
      shadow(g, x, y, 32); oval(g, x, y - 4, 32, 6, "#b9688a"); oval(g, x, y - 7, 32, 6, "#ffd9e6"); line(g, [[x, y - 8], [x, y - 66]], "#fffdf6", 5);
      for (let i = 0; i < 5; i++) line(g, [[x, y - 14 - i * 11], [x + 1, y - 20 - i * 11]], "#ff8fa8", 5);
      const ponies = [0, 1, 2, 3].map(i => ({a: (p + i / 4) * TAU, c: ["#ff8fa8", "#8fd0c8", "#ffd27a", "#b9a4e8"][i]})).sort((a, b) => Math.sin(a.a) - Math.sin(b.a));
      for (const {a, c} of ponies) { const px = x + Math.cos(a) * 22, py = y - 24 + Math.sin(a) * 4 + Math.sin(a * 2) * 4, k = .82 + Math.sin(a) * .18, w = Math.sin(a) > 0 ? 1 : -1;
        line(g, [[px, y - 64], [px, py + 12]], "#ffd93b", 1.6); oval(g, px, py, 8 * k, 5 * k, c); oval(g, px - w * 7 * k, py - 6 * k, 3.6 * k, 3.4 * k, c); line(g, [[px - w * 5 * k, py - 2], [px - w * 7 * k, py - 6 * k]], c, 4 * k); [-4, 4].forEach(dx => line(g, [[px + dx * k, py + 3], [px + dx * k, py + 9 * k]], c, 2)); oval(g, px - w * 8 * k, py - 7 * k, .9, .9, "#27324f"); }
      shape(g, [[x - 34, y - 62], [x, y - 88], [x + 34, y - 62]], "#ff8fa8"); for (let i = 0; i < 4; i++) { const a = -34 + i * 17 + (p * 4 % 1) * 8; shape(g, [[x + Math.max(-34, a), y - 62], [x, y - 88], [x + Math.min(34, a + 8), y - 62]], "#fff4f8"); } for (let i = 0; i < 8; i++) oval(g, x - 30 + i * 8.6, y - 61, 4.4, 3.6, i % 2 ? "#8fd0c8" : "#ffd27a"); oval(g, x, y - 90, 3, 3, "#ffd93b");
    },
    // 🧚 Fairy garden
    toadstool(g, x, y) { shadow(g, x, y, 18); box(g, x - 7, y - 20, 14, 20, 5, "#fff2dc"); shape(g, [[x - 20, y - 18], [x - 16, y - 30], [x, y - 36], [x + 16, y - 30], [x + 20, y - 18]], "#e8452f"); oval(g, x, y - 19, 20, 4.6, "#e8452f"); oval(g, x, y - 18, 15, 3, "#f5dcc0"); [[-10, -26, 3], [2, -31, 3.6], [11, -25, 2.6], [-3, -23, 2]].forEach(([dx, dy, r]) => oval(g, x + dx, y + dy, r, r * .8, "#fffdf6")); },
    beehive(g, x, y) { shadow(g, x, y, 16); box(g, x - 14, y - 6, 28, 6, 1, "#8a5f3c"); [[14, 10], [16, 18], [14, 26], [10, 33], [5, 39]].forEach(([r, h], i) => oval(g, x, y - h, r, 5.4, i % 2 ? "#f5c04a" : "#ffd465")); oval(g, x, y - 14, 4, 4.4, "#5a3518"); [[-18, -34], [20, -26], [12, -46]].forEach(([dx, dy]) => { oval(g, x + dx, y + dy, 3, 2.2, "#ffd93b"); line(g, [[x + dx, y + dy - 2], [x + dx, y + dy + 2]], "#27324f", 1); oval(g, x + dx - 1, y + dy - 3, 2, 1.6, "#ffffffcc"); }); },
    rosearch(g, x, y) {
      shadow(g, x, y, 28); g.strokeStyle = "#fffdf6"; g.lineWidth = 3.4; g.beginPath(); g.moveTo(x - 24, y); g.lineTo(x - 24, y - 44); g.arc(x, y - 44, 24, Math.PI, 0); g.lineTo(x + 24, y); g.stroke();
      for (let i = 0; i < 26; i++) { const t = i / 25, a = Math.PI + (t - .28) / .44 * Math.PI, px = t < .28 ? x - 24 : t > .72 ? x + 24 : x + Math.cos(a) * 24, py = t < .28 ? y - t / .28 * 44 : t > .72 ? y - (1 - t) / .28 * 44 : y - 44 + Math.sin(a) * 24; oval(g, px + (i % 3 - 1) * 2.4, py, 4, 3.2, i % 2 ? "#5fae6a" : "#7cc47f"); if (i % 2 === 0) { oval(g, px, py, 3.2, 3, ["#ff5f8a", "#ff9fc0", "#ffffff"][i / 2 % 3]); oval(g, px, py, 1.2, 1.2, "#ffd93b"); } }
    },
    frogpond(g, x, y) { oval(g, x, y - 5, 33, 9, "#b9b4c8"); oval(g, x, y - 6, 29, 7, "#5cb8d8"); oval(g, x - 6, y - 7, 18, 3.6, "#8ed6ec"); for (let i = 0; i < 8; i++) oval(g, x - 30 + i * 8.6, y - 1 - (i % 2), 4, 2.6, i % 2 ? "#a7a1b9" : "#c6c1d4"); [[-16, -6], [17, -5]].forEach(([dx, dy]) => { oval(g, x + dx, y + dy, 7, 2.6, "#5fae6a"); oval(g, x + dx, y + dy - 2, 2.4, 1.8, "#ff9fc0"); }); oval(g, x + 2, y - 11, 8, 6, "#6cc765"); oval(g, x + 2, y - 9, 5, 3.6, "#d8f0a8"); [-2, 6].forEach(dx => { oval(g, x + dx, y - 17, 3, 3, "#6cc765"); look(g, x + dx, y - 17.4, .8); }); line(g, [[x - 2, y - 11], [x + 2, y - 9.6], [x + 6, y - 11]], "#357a36", 1); },
    fairyhouse(g, x, y) { glow(g, x, y - 24, 30, "#ffe39a44"); shadow(g, x, y, 22); box(g, x - 15, y - 30, 30, 30, 8, "#fff2dc"); shape(g, [[x - 24, y - 26], [x - 10, y - 50], [x, y - 60], [x + 10, y - 50], [x + 24, y - 26]], "#b98af0"); oval(g, x, y - 27, 24, 5, "#b98af0"); [[-10, -36, 3], [6, -44, 3], [12, -32, 2.6]].forEach(([dx, dy, r]) => oval(g, x + dx, y + dy, r, r, "#eadcff")); box(g, x - 5, y - 17, 10, 17, 5, "#8a5f3c"); oval(g, x + 2.4, y - 8, 1, 1, "#ffd93b"); oval(g, x - 10, y - 17, 3, 3, "#ffe39a"); oval(g, x + 10, y - 17, 3, 3, "#ffe39a"); box(g, x + 8, y - 62, 5, 14, 1, "#a9744f"); [[-22, -8], [21, -5]].forEach(([dx, dy]) => { oval(g, x + dx, y + dy, 3, 3, "#ff9fc0"); oval(g, x + dx, y + dy, 1.2, 1.2, "#ffd93b"); }); twinkle(g, x - 18, y - 48, 3, "#ffd93b"); twinkle(g, x + 20, y - 44, 2.4, "#ffffff"); },
    lighttree(g, x, y, p = 0) {
      shadow(g, x, y, 28); glow(g, x, y - 52, 44, "#ffe39a33"); shape(g, [[x - 6, y], [x - 4, y - 34], [x + 4, y - 34], [x + 7, y]], "#8a6a8a"); line(g, [[x, y - 30], [x - 18, y - 50]], "#8a6a8a", 4); line(g, [[x, y - 30], [x + 18, y - 48]], "#8a6a8a", 4);
      [[-18, -54, 15], [18, -52, 15], [0, -68, 18], [-8, -50, 13], [10, -62, 14]].forEach(([dx, dy, r], i) => oval(g, x + dx, y + dy, r, r * .86, ["#ff9fd0", "#c5a3ff", "#ffb8dc", "#b98af0", "#ffc9e8"][i]));
      for (let i = 0; i < 14; i++) { const on = .5 + wave(p, i * .31) * .5, a = i * 2.4, r = 6 + i * 1.7, lx = x + Math.cos(a) * r, ly = y - 58 + Math.sin(a) * r * .72; glow(g, lx, ly, 5 * on + 1, "#fff2a0aa"); oval(g, lx, ly, .8 + on * 1.4, .8 + on * 1.4, ["#fff2a0", "#ffffff", "#b8fff2"][i % 3]); }
      for (let i = 0; i < 4; i++) { const t = (p + i / 4) % 1; oval(g, x - 20 + i * 13 + wave(p, i * .2) * 4, y - 40 + t * 40, 1.8, 1.4, "#ffb8dc"); } line(g, [[x - 14, y - 46], [x - 14, y - 30]], "#c9a05a", .8); box(g, x - 17, y - 30, 6, 7, 1, "#ffe39a"); oval(g, x - 14, y - 26, 2, 2.4, "#fffdf6");
    },
    // 🎄 Christmas
    giftpile(g, x, y) {
      shadow(g, x, y, 20);
      [[-14, 0, 13, 10, "#e8294f", "#ffd93b"], [1, 0, 15, 13, "#2fa84f", "#ffffff"], [-7, -11, 12, 9, "#7ab8ff", "#ff5fa2"]].forEach(([dx, dy, w, h, c, r]) => {
        box(g, x + dx, y + dy - h, w, h, 1, c); box(g, x + dx + w / 2 - 1, y + dy - h, 2, h, 0, r); box(g, x + dx, y + dy - h / 2 - 1, w, 2, 0, r);
        oval(g, x + dx + w / 2 - 2.4, y + dy - h - 1, 2.4, 1.6, r); oval(g, x + dx + w / 2 + 2.4, y + dy - h - 1, 2.4, 1.6, r);
      });
    },
    candycane(g, x, y) {
      shadow(g, x, y, 9); line(g, [[x - 4, y - 2], [x - 4, y - 36], [x - 1, y - 43], [x + 5, y - 45], [x + 10, y - 41], [x + 10, y - 35]], "#ffffff", 6);
      for (let i = 0; i < 6; i++) line(g, [[x - 6.4, y - 4 - i * 6], [x - 1.6, y - 7 - i * 6]], "#e8294f", 2.2);
      line(g, [[x - 2, y - 45], [x + 1, y - 41]], "#e8294f", 2.2); line(g, [[x + 6, y - 46], [x + 8, y - 42]], "#e8294f", 2.2); line(g, [[x + 8, y - 38], [x + 12, y - 38]], "#e8294f", 2.2);
      oval(g, x - 8, y - 20, 4, 2.6, "#2fa84f"); oval(g, x, y - 20, 4, 2.6, "#2fa84f"); oval(g, x - 4, y - 20, 1.6, 1.6, "#ffd93b");
    },
    snowpal(g, x, y) {
      shadow(g, x, y, 16); line(g, [[x - 9, y - 28], [x - 19, y - 35]], "#8a5a33", 1.6); line(g, [[x + 9, y - 28], [x + 19, y - 35]], "#8a5a33", 1.6);
      oval(g, x, y - 10, 13, 11, "#ffffff"); oval(g, x, y - 27, 9.6, 8.6, "#ffffff"); oval(g, x, y - 40, 6.8, 6.4, "#ffffff"); oval(g, x + 3, y - 8, 7, 6, "#eef3fb");
      box(g, x - 7.4, y - 47, 14.8, 2.4, .6, "#3a3450"); box(g, x - 4.6, y - 55, 9.2, 8.4, 1, "#3a3450"); box(g, x - 4.6, y - 49.6, 9.2, 1.8, 0, "#e8294f");
      [-2.6, 2.6].forEach(dx => oval(g, x + dx, y - 41.6, 1, 1, "#1b1530")); shape(g, [[x, y - 40], [x + 8, y - 38.4], [x, y - 37.4]], "#ff9a3c");
      box(g, x - 7.4, y - 35.6, 14.8, 3.4, 1, "#e8294f"); box(g, x + 3, y - 34, 3.4, 9, 1, "#e8294f"); [-29, -24, -14, -8].forEach(dy => oval(g, x - 1, y + dy, 1.1, 1.1, "#3a3450"));
    },
    fireplace(g, x, y) {
      glow(g, x, y - 12, 44, "#ffb05c55"); shadow(g, x, y, 28); box(g, x - 25, y - 42, 50, 42, 2, "#b9b2c6");
      for (let r = 0; r < 6; r++) for (let c = 0; c < 5; c++) box(g, x - 24 + c * 10 - (r % 2 ? 4 : 0), y - 40 + r * 6.6, 8.6, 5, .8, "#cfc8da");
      box(g, x - 29, y - 47, 58, 6, 1.5, "#8a5a33"); box(g, x - 14, y - 28, 28, 28, [12, 12, 0, 0], "#2a1c22");
      shape(g, [[x - 10, y - 1], [x - 7, y - 12], [x - 3, y - 7], [x, y - 18], [x + 4, y - 8], [x + 8, y - 13], [x + 10, y - 1]], "#ff8a2a");
      shape(g, [[x - 5, y - 1], [x - 2, y - 9], [x, y - 12], [x + 3, y - 8], [x + 5, y - 1]], "#ffd93b"); box(g, x - 11, y - 3, 22, 3, 1, "#6b4426");
      [[-19, "#e8294f"], [0, "#2fa84f"], [19, "#e8294f"]].forEach(([dx, c]) => { box(g, x + dx - 2.6, y - 41, 5.2, 8, 1, c); box(g, x + dx - 2.6, y - 35.4, 8.4, 4, 1.6, c); box(g, x + dx - 3.2, y - 42, 6.4, 2.6, .8, "#fffdf6"); });
    },
    xmastree(g, x, y) {
      shadow(g, x, y, 20); box(g, x - 3.4, y - 9, 6.8, 9, 1, "#7d5a3c");
      [[0, 21], [14, 16.6], [27, 12]].forEach(([up, half]) => { shape(g, [[x - half, y - 6 - up], [x, y - 32 - up], [x + half, y - 6 - up]], "#2f8a52"); shape(g, [[x, y - 32 - up], [x + half, y - 6 - up], [x + half * .2, y - 6 - up]], "#256a44"); });
      [[-12, -12, "#ff5f7a"], [9, -15, "#ffd93b"], [-2, -24, "#7ab8ff"], [-8, -30, "#ffd93b"], [7, -34, "#ff5f7a"], [0, -44, "#7ab8ff"], [15, -9, "#ffffff"], [-4, -52, "#ffffff"]]
        .forEach(([dx, dy, c]) => { glow(g, x + dx, y + dy, 5, c + "88"); oval(g, x + dx, y + dy, 1.8, 1.8, c); });
      shape(g, [[x, y - 70], [x + 2.4, y - 64], [x + 7, y - 64], [x + 3.4, y - 60.4], [x + 4.6, y - 55], [x, y - 58.4], [x - 4.6, y - 55], [x - 3.4, y - 60.4], [x - 7, y - 64], [x - 2.4, y - 64]], "#ffd93b");
    },
    toytrain(g, x, y, p = 0) {      // a toy train that goes round and round a little tree
      shadow(g, x, y, 36); oval(g, x, y - 5, 36, 8, "#7d5a3c"); oval(g, x, y - 5, 32, 6, "#f3e6c8");
      const car = (k, body, top) => { const a = (p - k) * TAU, cx = x + Math.cos(a) * 34, cy = y - 5 + Math.sin(a) * 7; return [cy, () => {
        box(g, cx - 6, cy - 9, 12, 7, 1.4, body); if (top) { box(g, cx - 2, cy - 15, 5, 6, 1, top); box(g, cx - 5, cy - 12, 3, 3, .6, "#3a3450"); }
        [-3.4, 3.4].forEach(dx => oval(g, cx + dx, cy - 1.6, 2, 2, "#3a3450")); }]; };
      const tree = [y - 5, () => {
        box(g, x - 2, y - 12, 4, 7, 1, "#7d5a3c"); [[0, 13], [9, 10], [17, 7]].forEach(([up, half]) => shape(g, [[x - half, y - 10 - up], [x, y - 28 - up], [x + half, y - 10 - up]], "#2f8a52"));
        for (let i = 0; i < 6; i++) { const on = .5 + wave(p, i * .17) * .5, lx = x + [-7, 5, -2, 6, -4, 1][i], ly = y - 16 - i * 5; glow(g, lx, ly, 3 + on * 3, "#fff2a0aa"); oval(g, lx, ly, 1 + on, 1 + on, ["#ff5f7a", "#ffd93b", "#7ab8ff"][i % 3]); }
        twinkle(g, x, y - 47, 3 + wave(p) * 1.4, "#ffd93b"); }];
      [car(0, "#e8294f", "#c41f3a"), car(.09, "#2fa84f"), car(.18, "#7ab8ff"), tree].sort((a, b) => a[0] - b[0]).forEach(([, draw]) => draw());
      const a = p * TAU, puff = (p * 4) % 1; oval(g, x + Math.cos(a) * 34 - 3, y - 22 + Math.sin(a) * 7 - puff * 7, 2 + puff * 2, 2 + puff * 2, "#ffffffcc");
    },
    // 👻 Spooky
    pumpkin(g, x, y) { glow(g, x, y - 14, 26, "#ffa95c66"); shadow(g, x, y, 18); [-9, 9].forEach(dx => oval(g, x + dx, y - 13, 10, 13, "#e8782a")); oval(g, x, y - 13, 10, 13.6, "#ff9a3c"); line(g, [[x, y - 26], [x + 3, y - 33]], "#5f8a3a", 3); [-7, 7].forEach(dx => shape(g, [[x + dx - 4, y - 14], [x + dx, y - 21], [x + dx + 4, y - 14]], "#fff2a0")); shape(g, [[x - 11, y - 10], [x - 5, y - 8], [x - 2, y - 10], [x + 2, y - 8], [x + 5, y - 10], [x + 11, y - 10], [x + 6, y - 3], [x - 6, y - 3]], "#fff2a0"); },
    batlamp(g, x, y) { glow(g, x, y - 44, 24, "#c5a3ff88"); shadow(g, x, y, 10); oval(g, x, y - 1, 9, 2.6, "#3a2a5a"); line(g, [[x, y], [x, y - 30]], "#3a2a5a", 2.4); shape(g, [[x, y - 46], [x - 28, y - 58], [x - 24, y - 44], [x - 17, y - 46], [x - 13, y - 38], [x, y - 36], [x + 13, y - 38], [x + 17, y - 46], [x + 24, y - 44], [x + 28, y - 58]], "#4a3570"); oval(g, x, y - 42, 10, 10, "#c5a3ff"); oval(g, x, y - 42, 7, 7, "#eadcff"); [-5, 5].forEach(dx => shape(g, [[x + dx - 3, y - 49], [x + dx, y - 57], [x + dx + 3, y - 49]], "#4a3570")); oval(g, x - 3, y - 43, 1.4, 1.8, "#27324f"); oval(g, x + 3, y - 43, 1.4, 1.8, "#27324f"); [-2, 2].forEach(dx => shape(g, [[x + dx - 1, y - 38], [x + dx, y - 35], [x + dx + 1, y - 38]], "#ffffff")); },
    webchair(g, x, y) { shadow(g, x, y, 20); box(g, x - 18, y - 50, 36, 46, 8, "#4a3570"); box(g, x - 15, y - 47, 30, 30, 6, "#2f2148"); const cx = x, cy = y - 32; for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; line(g, [[cx, cy], [cx + Math.cos(a) * 14, cy + Math.sin(a) * 14]], "#d9d2ea", .8); } [5, 9, 13].forEach(r => line(g, Array.from({length: 9}, (_, i) => [cx + Math.cos(i * Math.PI / 4) * r, cy + Math.sin(i * Math.PI / 4) * r]), "#d9d2ea", .8)); box(g, x - 20, y - 18, 40, 12, 4, "#6a4f9a"); [-20, 14].forEach(dx => box(g, x + dx, y - 26, 7, 22, 3, "#4a3570")); [-14, 14].forEach(dx => box(g, x + dx - 2, y - 5, 4, 5, 1, "#27324f")); oval(g, x + 10, y - 42, 2.4, 2.4, "#27324f"); line(g, [[x + 10, y - 50], [x + 10, y - 44]], "#d9d2ea", .6); },
    skeleton(g, x, y) { shadow(g, x, y, 14); const b = "#f5f0e0"; line(g, [[x - 5, y - 2], [x - 4, y - 14], [x, y - 24], [x + 5, y - 14], [x + 9, y - 3]], b, 2.6); line(g, [[x - 8, y - 2], [x - 4, y - 2]], b, 2.6); line(g, [[x + 8, y - 2], [x + 12, y - 2]], b, 2.6); line(g, [[x, y - 24], [x, y - 44]], b, 2.4); [-40, -35, -30].forEach(dy => line(g, [[x - 7, y + dy], [x + 7, y + dy]], b, 2)); line(g, [[x - 6, y - 41], [x - 14, y - 34], [x - 16, y - 46]], b, 2.2); line(g, [[x + 6, y - 41], [x + 13, y - 48], [x + 18, y - 42]], b, 2.2); oval(g, x, y - 54, 8.4, 8, b); box(g, x - 4, y - 49, 8, 5, 1, b); oval(g, x - 3, y - 55, 2.2, 2.6, "#27324f"); oval(g, x + 3, y - 55, 2.2, 2.6, "#27324f"); shape(g, [[x - 1, y - 50], [x, y - 52], [x + 1, y - 50]], "#27324f"); [-2, 0, 2].forEach(dx => line(g, [[x + dx, y - 47], [x + dx, y - 45]], "#27324f", .6)); box(g, x - 7, y - 64, 14, 3, 1, "#3a2a5a"); box(g, x - 4.4, y - 72, 9, 9, 1, "#3a2a5a"); box(g, x - 4.4, y - 66, 9, 2, 0, "#e8452f"); },
    coffinbed(g, x, y) { shadow(g, x, y, 32); shape(g, [[x - 34, y - 3], [x - 30, y - 22], [x + 14, y - 26], [x + 32, y - 18], [x + 34, y - 3]], "#5a3a22"); shape(g, [[x - 29, y - 10], [x - 26, y - 22], [x + 14, y - 25], [x + 28, y - 17], [x + 29, y - 10]], "#b8323f"); box(g, x - 25, y - 25, 16, 9, 4, "#fffdf6"); shape(g, [[x - 8, y - 12], [x - 6, y - 23], [x + 15, y - 24], [x + 27, y - 17], [x + 28, y - 11]], "#3a2a5a"); box(g, x - 34, y - 10, 68, 10, 2, "#7a4f2c"); box(g, x - 32, y - 8, 64, 2, 0, "#a9744f"); shape(g, [[x - 5, y - 6], [x, y - 9], [x + 5, y - 6], [x, y - 1]], "#ffd93b"); },
    ghostking(g, x, y, p = 0) {
      const by = y - 14 + wave(p) * 4, sway = wave(p, .25) * 2; oval(g, x, y, 20 - wave(p) * 2, 3, "#2c535233"); glow(g, x, by - 34, 42, "#d6f4ff44");
      g.fillStyle = "#f4fbffee"; g.beginPath(); g.moveTo(x - 24, by); g.lineTo(x - 24, by - 34); g.arc(x, by - 34, 24, Math.PI, 0); g.lineTo(x + 24, by); for (let i = 0; i < 4; i++) g.quadraticCurveTo(x + 18 - i * 12 + sway, by + (i % 2 ? -8 : 10), x + 12 - i * 12, by); g.fill();
      [-1, 1].forEach(s => oval(g, x + s * 26, by - 24 + wave(p, s * .2) * 4, 6, 4.4, "#f4fbff")); [-8, 8].forEach(dx => { oval(g, x + dx, by - 36, 4, 5.4, "#27324f"); oval(g, x + dx - 1, by - 38, 1.4, 1.6, "#ffffff"); }); oval(g, x, by - 22, 5, 4 + Math.max(0, wave(p)) * 3, "#27324f"); [-14, 14].forEach(dx => oval(g, x + dx, by - 28, 3.6, 2.2, "#ffc9dc"));
      shape(g, [[x - 14, by - 54], [x - 16, by - 70], [x - 7, by - 62], [x, by - 73], [x + 7, by - 62], [x + 16, by - 70], [x + 14, by - 54]], "#ffd93b"); [[-9, "#e8294f"], [0, "#5aa9f0"], [9, "#e8294f"]].forEach(([dx, c]) => oval(g, x + dx, by - 58, 2, 2, c));
      for (let i = 0; i < 3; i++) { const a = (p + i / 3) * TAU; glow(g, x + Math.cos(a) * 32, by - 30 + Math.sin(a) * 12, 7, "#8ff0ffaa"); oval(g, x + Math.cos(a) * 32, by - 30 + Math.sin(a) * 12, 2, 2.6, "#d6f4ff"); }
    },
    // 🌊 Ocean
    jellylamp(g, x, y) { glow(g, x, y - 44, 28, "#c5a3ff77"); shadow(g, x, y, 10); oval(g, x, y - 1, 9, 2.6, "#3f6f9a"); line(g, [[x, y], [x, y - 20]], "#3f6f9a", 2); for (let i = 0; i < 5; i++) line(g, [[x - 10 + i * 5, y - 38], [x - 12 + i * 5, y - 30], [x - 9 + i * 5, y - 22], [x - 11 + i * 5, y - 15]], i % 2 ? "#ff9fd6" : "#c5a3ff", 1.8); g.fillStyle = "#b98af0dd"; g.beginPath(); g.arc(x, y - 40, 16, Math.PI, 0); g.fill(); for (let i = 0; i < 4; i++) oval(g, x - 12 + i * 8, y - 39, 4.4, 3, "#c5a3ff"); oval(g, x - 5, y - 49, 4, 3, "#ffffffaa"); oval(g, x - 4, y - 43, 1.2, 1.6, "#27324f"); oval(g, x + 4, y - 43, 1.2, 1.6, "#27324f"); },
    clamchair(g, x, y) { shadow(g, x, y, 24); shape(g, [[x - 24, y - 16], [x - 26, y - 38], [x - 14, y - 52], [x, y - 56], [x + 14, y - 52], [x + 26, y - 38], [x + 24, y - 16]], "#ff9fb5"); for (let i = -2; i <= 2; i++) line(g, [[x + i * 5, y - 16], [x + i * 11, y - 50 + Math.abs(i) * 5]], "#ffc9d6", 2.4); oval(g, x, y - 14, 25, 8, "#ff8fa8"); oval(g, x, y - 17, 21, 6, "#fff2dc"); oval(g, x + 10, y - 20, 4.6, 4.6, "#ffffff"); oval(g, x + 8.6, y - 21.6, 1.4, 1.4, "#e6f4ff"); [-14, 14].forEach(dx => oval(g, x + dx, y - 4, 4, 4, "#e0718c")); },
    coral(g, x, y) { oval(g, x, y - 2, 26, 5, "#e9d29a"); const branch = (bx, h, c) => { line(g, [[bx, y - 3], [bx, y - h]], c, 4.4); line(g, [[bx, y - h * .5], [bx - 8, y - h * .75], [bx - 8, y - h * .95]], c, 3.4); line(g, [[bx, y - h * .4], [bx + 8, y - h * .62], [bx + 8, y - h * .84]], c, 3.4); oval(g, bx, y - h, 2.8, 2.8, c); oval(g, bx - 8, y - h * .95, 2.2, 2.2, c); oval(g, bx + 8, y - h * .84, 2.2, 2.2, c); }; branch(x - 12, 38, "#ff7a8a"); branch(x + 13, 30, "#b98af0"); branch(x + 1, 46, "#ffa95c"); oval(g, x - 20, y - 6, 5, 4, "#ff9fd6"); [[-21, -8], [-19, -5]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, 1, 1, "#ffe3f3")); shape(g, [[x + 16, y - 46], [x + 24, y - 50], [x + 24, y - 42]], "#ffd93b"); oval(g, x + 14, y - 46, 6, 4, "#ffd93b"); oval(g, x + 11, y - 47, 1, 1, "#27324f"); },
    sharkbed(g, x, y) { shadow(g, x, y, 34); shape(g, [[x - 34, y - 4], [x - 36, y - 24], [x - 24, y - 42], [x - 6, y - 36], [x + 8, y - 12], [x + 8, y - 4]], "#6f86a8"); shape(g, [[x - 24, y - 40], [x - 18, y - 56], [x - 8, y - 38]], "#5a7192"); shape(g, [[x - 32, y - 12], [x - 10, y - 30], [x + 6, y - 12]], "#b8323f"); for (let i = 0; i < 5; i++) shape(g, [[x - 26 + i * 5, y - 18 - i * 2.4], [x - 23 + i * 5, y - 12 - i * 2], [x - 21 + i * 5, y - 21 - i * 2]], "#ffffff"); look(g, x - 24, y - 32, 1.2); box(g, x - 22, y - 16, 56, 14, 4, "#eef4fa"); box(g, x - 4, y - 20, 38, 16, 4, "#5aa9f0"); [4, 14, 24].forEach(dx => line(g, [[x + dx, y - 16], [x + dx + 4, y - 13], [x + dx + 8, y - 16]], "#a9d4f5", 1.4)); box(g, x - 22, y - 22, 16, 9, 4, "#ffffff"); shape(g, [[x + 34, y - 12], [x + 36, y - 30], [x + 28, y - 16]], "#6f86a8"); },
    submarine(g, x, y) { shadow(g, x, y, 32); oval(g, x, y - 20, 32, 18, "#ffd93b"); oval(g, x, y - 13, 28, 9, "#f5b83d"); box(g, x - 9, y - 48, 20, 14, 4, "#f5b83d"); line(g, [[x + 4, y - 48], [x + 4, y - 60], [x + 12, y - 60]], "#8a93b4", 2.6); [-16, 2, 20].forEach(dx => { oval(g, x + dx, y - 21, 6.4, 6.4, "#8a93b4"); oval(g, x + dx, y - 21, 4.6, 4.6, "#a9e0f5"); oval(g, x + dx - 1.4, y - 22.6, 1.4, 1.2, "#ffffff"); }); shape(g, [[x - 30, y - 20], [x - 38, y - 32], [x - 38, y - 8]], "#e8452f"); [-14, 14].forEach(dx => box(g, x + dx - 5, y - 4, 10, 4, 1, "#8a93b4")); },
    kraken(g, x, y, p = 0) {
      oval(g, x, y - 3, 35, 7, "#5cb8d8"); oval(g, x, y - 4, 30, 5, "#8ed6ec");
      for (let i = 0; i < 6; i++) { const s = i < 3 ? -1 : 1, k = i % 3, bx = x + s * (12 + k * 8), top = y - 34 - k * 4 + wave(p, i * .17) * 6, sw = wave(p, i * .23) * 5; line(g, [[bx, y - 3], [bx + s * 4, y - 14], [bx + s * 2 + sw, y - 24], [bx + s * 7 + sw, top]], i % 2 ? "#b05fc8" : "#9a4fb8", 5); oval(g, bx + s * 7 + sw, top, 3, 3, "#c97fe0"); [0, 1].forEach(n => oval(g, bx + s * 3 + sw * .5, y - 13 - n * 8, 1.2, 1.2, "#f0c9ff")); }
      const by = y - 22 + wave(p) * 2; oval(g, x, by - 18, 19, 22, "#b05fc8"); oval(g, x, by + 2, 15, 9, "#b05fc8"); [[-8, -32, 3], [7, -36, 2.4], [10, -26, 2]].forEach(([dx, dy, r]) => oval(g, x + dx, by + dy, r, r, "#d08fe8"));
      [-7, 7].forEach(dx => { oval(g, x + dx, by - 12, 5, 6, "#ffffff"); oval(g, x + dx + wave(p) * 1.2, by - 11, 2.6, 3.6, "#27324f"); oval(g, x + dx - .8, by - 13, 1, 1.2, "#ffffff"); }); line(g, [[x - 5, by - 1], [x, by + 2], [x + 5, by - 1]], "#5a1f78", 1.8); [-12, 12].forEach(dx => oval(g, x + dx, by - 3, 3, 2, "#ff9fd6"));
      for (let i = 0; i < 3; i++) { const t = (p + i / 3) % 1; oval(g, x - 16 + i * 16, y - 8 - t * 50, 1.6, 1.6, "#d6f4ffcc"); }
    },
    // 🦖 Dino land
    dinonest(g, x, y) { shadow(g, x, y, 24); oval(g, x, y - 5, 24, 7, "#a9744f"); for (let i = 0; i < 10; i++) line(g, [[x - 22 + i * 4.6, y - 8], [x - 17 + i * 4.2, y - 1]], i % 2 ? "#8a5f3c" : "#c99a6b", 1.8); [[-10, "#d8f0a8", "#8ac46b"], [10, "#ffe3c0", "#f0a86a"], [0, "#d6ecfa", "#7ab8e8"]].forEach(([dx, c, s], i) => { const ey = y - 15 - (i === 2 ? 4 : 0); oval(g, x + dx, ey, 7.4, 10, c); [[-2, -4], [3, 0], [-1, 4]].forEach(([a, b]) => oval(g, x + dx + a, ey + b, 1.7, 1.7, s)); }); oval(g, x, y - 5, 21, 4, "#b98a5c"); },
    fernpot(g, x, y) { shadow(g, x, y, 14); for (let i = 0; i < 9; i++) { const a = -Math.PI * (.08 + i * .105), ex = x + Math.cos(a) * 30, ey = y - 16 + Math.sin(a) * 46; line(g, [[x, y - 14], [x + Math.cos(a) * 15, y - 18 + Math.sin(a) * 30], [ex, ey]], i % 2 ? "#4f9a45" : "#3d8a3a", 2.2); for (let k = 1; k < 5; k++) { const t = k / 5, lx = x + (ex - x) * t, ly = y - 16 + (ey - y + 16) * t - 4 * Math.sin(t * Math.PI); oval(g, lx, ly, 4.4 - t * 2, 2, i % 2 ? "#6fb35a" : "#5fa25a"); } } shape(g, [[x - 11, y - 16], [x + 11, y - 16], [x + 8, y], [x - 8, y]], "#c27436"); box(g, x - 12, y - 18, 24, 4, 1, "#d98a4a"); [-5, 0, 5].forEach(dx => shape(g, [[x + dx - 2, y - 5], [x + dx, y - 10], [x + dx + 2, y - 5]], "#8a4f22")); },
    bonechair(g, x, y) { shadow(g, x, y, 18); const b = "#f3ead2", bone = (x0, y0, x1, y1) => { line(g, [[x0, y0], [x1, y1]], b, 4); [[x0, y0], [x1, y1]].forEach(([a, c]) => { oval(g, a - 2, c, 2.8, 2.8, b); oval(g, a + 2, c, 2.8, 2.8, b); }); }; bone(x - 14, y - 2, x - 14, y - 22); bone(x + 14, y - 2, x + 14, y - 22); bone(x - 14, y - 24, x - 16, y - 54); bone(x + 14, y - 24, x + 16, y - 54); [-30, -38, -46].forEach(dy => line(g, [[x - 13, y + dy], [x, y + dy - 2], [x + 13, y + dy]], "#e0d2ac", 3)); box(g, x - 17, y - 24, 34, 8, 4, "#7fb56a"); oval(g, x, y - 58, 9, 7, b); oval(g, x - 3, y - 59, 2, 2.2, "#5a3a22"); oval(g, x + 3, y - 59, 2, 2.2, "#5a3a22"); },
    babytrike(g, x, y) { shadow(g, x, y, 22); line(g, [[x - 14, y - 12], [x - 26, y - 6]], "#7aa8e0", 6); [-10, -2, 8].forEach(dx => box(g, x + dx - 3, y - 10, 7, 10, 2, "#5f8fcc")); oval(g, x - 3, y - 17, 17, 11, "#7aa8e0"); oval(g, x - 3, y - 12, 12, 5, "#c9e0f8"); shape(g, [[x + 4, y - 18], [x + 2, y - 40], [x + 14, y - 46], [x + 22, y - 36], [x + 20, y - 20]], "#f0a86a"); [[5, -38], [13, -43], [20, -35]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, 2.6, 2.6, "#ffd27a")); oval(g, x + 15, y - 24, 11, 9, "#7aa8e0"); oval(g, x + 23, y - 20, 5, 4.4, "#8fb8ea"); [[14, -33], [20, -32]].forEach(([dx, dy]) => shape(g, [[x + dx - 2, y + dy], [x + dx + 2, y + dy - 9], [x + dx + 3, y + dy]], "#fffdf6")); shape(g, [[x + 25, y - 24], [x + 29, y - 30], [x + 28, y - 22]], "#fffdf6"); look(g, x + 16, y - 26); },
    volcano(g, x, y) { glow(g, x, y - 54, 26, "#ffa95c77"); shadow(g, x, y, 34); shape(g, [[x - 35, y], [x - 12, y - 50], [x + 12, y - 50], [x + 35, y]], "#7a5a4a"); shape(g, [[x - 35, y], [x - 12, y - 50], [x - 4, y - 50], [x - 16, y]], "#8f6c5a"); oval(g, x, y - 50, 12, 4, "#e8452f"); oval(g, x, y - 50, 8, 2.6, "#ffd93b"); line(g, [[x - 4, y - 49], [x - 7, y - 34], [x - 3, y - 24], [x - 9, y - 8]], "#ff7a2f", 4.4); line(g, [[x + 6, y - 49], [x + 11, y - 30], [x + 8, y - 20]], "#ff7a2f", 3.6); line(g, [[x - 4, y - 49], [x - 6, y - 36]], "#ffd93b", 1.8); [[-8, -62, 3], [4, -70, 3.6], [12, -60, 2.4], [-2, -78, 2]].forEach(([dx, dy, r], i) => oval(g, x + dx, y + dy, r, r, i % 2 ? "#ffd93b" : "#ff7a2f")); oval(g, x - 4, y - 86, 8, 5, "#c9c0c8aa"); oval(g, x + 6, y - 90, 6, 4, "#c9c0c8aa"); },
    bigrex(g, x, y, p = 0) {
      const stomp = Math.abs(wave(p * 1)) * 3, jaw = Math.max(0, wave(p, .1)) * 5, by = y - stomp * .6; shadow(g, x, y, 34); const c = "#5fb85a", d = "#4a9c48", l = "#d8f0a8";
      line(g, [[x - 12, by - 26], [x - 26, by - 22 + wave(p) * 3], [x - 35, by - 32 + wave(p) * 6]], c, 8); box(g, x - 14, y - 20 - (wave(p) > 0 ? stomp : 0), 11, 20, 4, d); box(g, x + 4, y - 20 - (wave(p) > 0 ? 0 : stomp), 11, 20, 4, d); [[-12, wave(p) > 0], [6, wave(p) <= 0]].forEach(([dx, up]) => { for (let i = 0; i < 3; i++) oval(g, x + dx + 1 + i * 4, y - 1 - (up ? stomp : 0), 1.8, 1.6, "#fffdf6"); });
      oval(g, x, by - 34, 19, 20, c); oval(g, x + 4, by - 31, 12, 15, l); for (let i = 0; i < 4; i++) line(g, [[x - 4, by - 42 + i * 7], [x + 14, by - 42 + i * 7]], "#bfe08a", 1); line(g, [[x + 12, by - 42], [x + 20, by - 38], [x + 22, by - 42]], d, 3.4); line(g, [[x + 6, by - 48], [x + 12, by - 60]], c, 13);
      box(g, x + 2, by - 80, 31, 17, 6, c); box(g, x + 8, by - 65 + jaw, 23, 8, 3, d); box(g, x + 10, by - 66, 20, 3 + jaw, 0, "#7a1f2a"); for (let i = 0; i < 5; i++) shape(g, [[x + 11 + i * 4, by - 64], [x + 13 + i * 4, by - 60], [x + 15 + i * 4, by - 64]], "#ffffff"); look(g, x + 14, by - 74, 1.4); oval(g, x + 30, by - 74, 1.2, 1.2, "#2f6f2e"); [[2, -78], [-4, -66], [-10, -56], [-16, -46], [-19, -36]].forEach(([dx, dy]) => shape(g, [[x + dx - 3, by + dy + 4], [x + dx - 4, by + dy - 4], [x + dx + 4, by + dy + 1]], "#ffa95c"));
    },
    // 🧙 Magic
    broom(g, x, y) { glow(g, x, y - 30, 24, "#c5a3ff44"); oval(g, x, y, 18, 2, "#2c535218"); line(g, [[x - 14, y - 26], [x + 32, y - 46]], "#a9744f", 3); shape(g, [[x - 12, y - 33], [x - 8, y - 22], [x - 34, y - 8], [x - 36, y - 20]], "#e0b060"); for (let i = 0; i < 5; i++) line(g, [[x - 11, y - 29 + i * 1.4], [x - 35, y - 19 + i * 2.6]], "#b98a3c", 1); line(g, [[x - 13, y - 33], [x - 8, y - 22]], "#e8452f", 2.6); [[-22, -38], [18, -28], [30, -56], [2, -50]].forEach(([dx, dy], i) => twinkle(g, x + dx, y + dy, 2 + i % 2, i % 2 ? "#ffd93b" : "#c5a3ff")); },
    potions(g, x, y) { shadow(g, x, y, 24); box(g, x - 24, y - 62, 48, 62, 2, "#6a4a30"); box(g, x - 21, y - 59, 42, 56, 1, "#3f2a1a"); [-42, -22].forEach(dy => box(g, x - 21, y + dy, 42, 2.6, 0, "#8a6040")); const jar = (cx, cy, c, r) => { if (r) { oval(g, cx, cy - 6, 5.4, 5.6, c); box(g, cx - 1.8, cy - 15, 3.6, 5, 0, "#e6f4ef"); } else { shape(g, [[cx - 1.8, cy - 13], [cx + 1.8, cy - 13], [cx + 6, cy], [cx - 6, cy]], c); box(g, cx - 1.8, cy - 16, 3.6, 4, 0, "#e6f4ef"); } box(g, cx - 2.2, cy - 17, 4.4, 2.4, 0, "#b98a5c"); oval(g, cx - 1.6, cy - 7, 1.2, 1.6, "#ffffffaa"); }; jar(x - 13, y - 42, "#62d083", 1); jar(x, y - 42, "#ff8fc7", 0); jar(x + 13, y - 42, "#7ab8ff", 1); jar(x - 12, y - 22, "#ffd93b", 0); jar(x + 3, y - 22, "#c5a3ff", 1); jar(x + 14, y - 22, "#ff7a5c", 0); box(g, x - 18, y - 11, 9, 8, 1, "#b8323f"); box(g, x - 9, y - 14, 6, 11, 1, "#3f6fb0"); oval(g, x + 8, y - 8, 5, 5, "#f3ead2"); oval(g, x + 6.4, y - 8.6, 1.4, 1.6, "#27324f"); oval(g, x + 10, y - 8.6, 1.4, 1.6, "#27324f"); },
    cauldron(g, x, y) { glow(g, x, y - 34, 30, "#8ee06b55"); shadow(g, x, y, 22); [-12, 12].forEach(dx => line(g, [[x + dx, y - 8], [x + dx * 1.3, y]], "#27324f", 4)); [[-8, "#ff7a2f"], [0, "#ffd93b"], [8, "#ff7a2f"]].forEach(([dx, c]) => shape(g, [[x + dx - 4, y], [x + dx, y - 9], [x + dx + 4, y]], c)); oval(g, x, y - 20, 22, 17, "#3a3f5a"); oval(g, x - 8, y - 22, 5, 8, "#545a7a"); oval(g, x, y - 33, 22, 6, "#27324f"); oval(g, x, y - 34, 18, 4.4, "#8ee06b"); [[-8, -37, 4], [6, -38, 5], [-1, -46, 3.4], [10, -50, 2.6], [-10, -54, 2.4]].forEach(([dx, dy, r]) => { oval(g, x + dx, y + dy, r, r, "#a8f08acc"); oval(g, x + dx - r * .3, y + dy - r * .3, r * .3, r * .3, "#ffffff"); }); },
    owlperch(g, x, y) { shadow(g, x, y, 14); oval(g, x, y - 1, 12, 3, "#8a5f3c"); line(g, [[x, y], [x, y - 26]], "#a9744f", 3); line(g, [[x - 14, y - 26], [x + 14, y - 26]], "#a9744f", 3); oval(g, x, y - 42, 13, 16, "#a0744a"); oval(g, x, y - 38, 8, 10, "#f0dcb8"); for (let r = 0; r < 3; r++) for (let c = -1; c < 2; c++) oval(g, x + c * 5, y - 43 + r * 5, 1.4, 1, "#c99a6b"); [-12, 12].forEach(dx => oval(g, x + dx, y - 41, 4, 11, "#8a5f3c")); [-8, 8].forEach(dx => shape(g, [[x + dx - 4, y - 56], [x + dx * 1.2, y - 66], [x + dx + 4, y - 54]], "#8a5f3c")); [-5, 5].forEach(dx => { oval(g, x + dx, y - 51, 5.4, 5.4, "#fffdf6"); oval(g, x + dx, y - 51, 2.8, 3, "#27324f"); oval(g, x + dx - 1, y - 52, 1, 1, "#ffffff"); }); shape(g, [[x - 2, y - 48], [x + 2, y - 48], [x, y - 43]], "#ffa95c"); [-4, 4].forEach(dx => oval(g, x + dx, y - 26, 3, 2, "#ffa95c")); },
    flybooks(g, x, y) { glow(g, x, y - 36, 34, "#ffe39a33"); oval(g, x, y, 18, 2, "#2c535218"); const book = (cx, cy, c, s, t) => { g.save(); g.translate(cx, cy); g.rotate(t); shape(g, [[0, 0], [-15 * s, -8 * s], [-15 * s, 4 * s], [0, 10 * s]], c); shape(g, [[0, 0], [15 * s, -8 * s], [15 * s, 4 * s], [0, 10 * s]], c); shape(g, [[0, -1.6 * s], [-13 * s, -9 * s], [-13 * s, 1.6 * s], [0, 7 * s]], "#fffdf6"); shape(g, [[0, -1.6 * s], [13 * s, -9 * s], [13 * s, 1.6 * s], [0, 7 * s]], "#f3ead2"); [0, 3].forEach(k => { line(g, [[-10 * s, (-5 + k) * s], [-3 * s, (-1 + k) * s]], "#c9b48c", .8); line(g, [[10 * s, (-5 + k) * s], [3 * s, (-1 + k) * s]], "#c9b48c", .8); }); g.restore(); }; book(x - 14, y - 24, "#b8323f", .9, -.15); book(x + 15, y - 44, "#3f6fb0", .9, .2); book(x - 10, y - 66, "#62a05a", .8, -.1); [[-28, -44], [26, -18], [10, -74], [0, -42]].forEach(([dx, dy]) => twinkle(g, x + dx, y + dy, 2.6, "#ffd93b")); },
    portal(g, x, y, p = 0) {
      shadow(g, x, y, 30); glow(g, x, y - 44, 46, "#b98af055"); box(g, x - 30, y - 8, 60, 8, 2, "#8a86a0"); box(g, x - 34, y - 4, 68, 4, 1, "#a7a1b9"); g.strokeStyle = "#8a86a0"; g.lineWidth = 8; g.beginPath(); g.ellipse(x, y - 44, 26, 36, 0, 0, TAU); g.stroke(); for (let i = 0; i < 12; i++) { const a = i * TAU / 12; oval(g, x + Math.cos(a) * 26, y - 44 + Math.sin(a) * 36, 3, 3, (Math.floor(p * 12) + i) % 4 ? "#b9b4c8" : "#8ff0ff"); }
      oval(g, x, y - 44, 22, 32, "#3a1f7a"); for (let n = 0; n < 3; n++) for (let i = 0; i < 16; i++) { const t = i / 16, a = (p + n / 3) * TAU + t * 5, r = 1 - t; oval(g, x + Math.cos(a) * 20 * r, y - 44 + Math.sin(a) * 29 * r, 3.4 * r + .8, 3.4 * r + .8, ["#b98af0", "#ff8fd6", "#5aa9f0"][n]); } glow(g, x, y - 44, 12, "#ffffffcc"); oval(g, x, y - 44, 3.6, 5, "#ffffff"); for (let i = 0; i < 5; i++) { const t = (p + i / 5) % 1, a = i * 2.2; twinkle(g, x + Math.cos(a) * (12 + t * 24), y - 44 + Math.sin(a) * (14 + t * 30), 2.6 * (1 - t) + .6, "#ffffff"); }
    },
    // 🎮 Gamer
    neonsign(g, x, y) { glow(g, x, y - 46, 34, "#ff5fd255"); shadow(g, x, y, 14); line(g, [[x, y], [x, y - 28]], "#3a4468", 3); box(g, x - 10, y - 3, 20, 3, 1, "#27324f"); box(g, x - 30, y - 68, 60, 40, 5, "#1b1a35"); const neon = (pts, c) => { line(g, pts, c, 3.4); line(g, pts, "#ffffffcc", 1); }; neon([[x - 25, y - 56], [x - 22, y - 42], [x - 18, y - 50], [x - 14, y - 42], [x - 11, y - 56]], "#ff5fd2"); neon([[x - 6, y - 55], [x + 2, y - 55], [x + 2, y - 43], [x - 6, y - 43], [x - 6, y - 55]], "#35ffd8"); neon([[x + 6, y - 56], [x + 9, y - 42], [x + 13, y - 50], [x + 17, y - 42], [x + 20, y - 56]], "#ffe94a"); neon([[x + 25, y - 56], [x + 25, y - 48]], "#ff5fd2"); oval(g, x + 25, y - 43, 1.6, 1.6, "#ff5fd2"); neon([[x - 25, y - 63], [x + 25, y - 63]], "#5aa9f0"); neon([[x - 25, y - 34], [x + 25, y - 34]], "#5aa9f0"); },
    gamechair(g, x, y) { shadow(g, x, y, 16); [-14, -5, 5, 14].forEach(dx => { line(g, [[x, y - 8], [x + dx, y - 2]], "#27324f", 2.4); oval(g, x + dx, y - 1, 2, 2, "#4a5272"); }); line(g, [[x, y - 8], [x, y - 18]], "#4a5272", 3); box(g, x - 15, y - 62, 30, 42, 8, "#27324f"); box(g, x - 15, y - 58, 5, 34, 2, "#ff5f7a"); box(g, x + 10, y - 58, 5, 34, 2, "#ff5f7a"); box(g, x - 8, y - 70, 16, 11, 4, "#27324f"); box(g, x - 6, y - 67, 12, 4, 2, "#ff5f7a"); box(g, x - 17, y - 26, 34, 10, 4, "#3a4468"); box(g, x - 17, y - 26, 34, 3, 1.4, "#ff5f7a"); [-20, 15].forEach(dx => box(g, x + dx, y - 36, 5, 14, 2, "#4a5272")); },
    vrset(g, x, y) { glow(g, x, y - 40, 24, "#35ffd844"); shadow(g, x, y, 16); oval(g, x, y - 2, 14, 4, "#c9c9e8"); line(g, [[x, y - 2], [x, y - 22]], "#8a93b4", 3); oval(g, x, y - 32, 11, 12, "#e8e4f5"); box(g, x - 17, y - 44, 34, 19, 7, "#27324f"); box(g, x - 14, y - 41, 28, 12, 4, "#3a2f80"); oval(g, x - 6, y - 35, 3.4, 3.4, "#35ffd8"); oval(g, x + 6, y - 35, 3.4, 3.4, "#35ffd8"); line(g, [[x - 16, y - 38], [x - 18, y - 50], [x, y - 54], [x + 18, y - 50], [x + 16, y - 38]], "#4a5272", 3); [[-24, -16], [24, -16]].forEach(([dx, dy]) => { box(g, x + dx - 3, y + dy, 6, 14, 3, "#e8e4f5"); oval(g, x + dx, y + dy + 1, 5, 4, "#27324f"); oval(g, x + dx, y + dy + 5, 1.4, 1.4, "#ff5f7a"); }); },
    pinball(g, x, y) { shadow(g, x, y, 22); [-16, 16].forEach(dx => line(g, [[x + dx, y], [x + dx, y - 18]], "#8a93b4", 3)); shape(g, [[x - 20, y - 14], [x + 20, y - 14], [x + 18, y - 54], [x - 18, y - 54]], "#b8323f"); shape(g, [[x - 16, y - 17], [x + 16, y - 17], [x + 14, y - 52], [x - 14, y - 52]], "#2a1f5a"); [[-6, -44, "#ffd93b"], [7, -42, "#35ffd8"], [0, -34, "#ff5fd2"], [-9, -30, "#8ee06b"], [9, -30, "#ffa95c"]].forEach(([dx, dy, c]) => { oval(g, x + dx, y + dy, 3.4, 3, c); oval(g, x + dx, y + dy, 1.4, 1.2, "#ffffff"); }); line(g, [[x - 10, y - 22], [x - 3, y - 19]], "#fffdf6", 2.4); line(g, [[x + 10, y - 22], [x + 3, y - 19]], "#fffdf6", 2.4); oval(g, x + 2, y - 26, 2, 2, "#dfe4f2"); box(g, x - 20, y - 80, 40, 26, 3, "#27324f"); box(g, x - 17, y - 77, 34, 20, 2, "#ff8fa8"); twinkle(g, x - 8, y - 68, 5, "#ffd93b"); twinkle(g, x + 8, y - 66, 4, "#ffffff"); box(g, x - 10, y - 62, 20, 4, 1, "#27324f"); },
    gamepc(g, x, y) { shadow(g, x, y, 34); box(g, x - 34, y - 24, 68, 4, 1, "#3a4468"); [-30, 28].forEach(dx => box(g, x + dx, y - 20, 3, 20, 0, "#27324f")); box(g, x - 26, y - 60, 38, 26, 2, "#1b1a35"); const c = ["#ff5f7a", "#ffa95c", "#ffd93b", "#62c97a", "#5aa9f0", "#b98af0"]; box(g, x - 24, y - 58, 34, 22, 1, "#5cc4e6"); shape(g, [[x - 24, y - 36], [x - 14, y - 48], [x - 4, y - 40], [x + 4, y - 46], [x + 10, y - 36]], "#62b083"); oval(g, x + 3, y - 52, 3, 3, "#ffe14a"); box(g, x - 10, y - 34, 6, 8, 0, "#3a4468"); box(g, x - 16, y - 27, 18, 3, 1, "#3a4468"); box(g, x + 16, y - 56, 17, 32, 2, "#1b1a35"); [-48, -36].forEach(dy => { oval(g, x + 24, y + dy, 5, 5, "#ff5fd2"); oval(g, x + 24, y + dy, 3.4, 3.4, "#35ffd8"); oval(g, x + 24, y + dy, 1.4, 1.4, "#1b1a35"); }); c.forEach((k, i) => box(g, x - 24 + i * 5, y - 24, 4, 2, 0, k)); oval(g, x + 8, y - 24, 2.4, 1.4, "#dfe4f2"); },
    megabot(g, x, y, p = 0) {
      shadow(g, x, y, 30); const bob = wave(p) * 1.6, c = "#8a93b4", l = "#dfe4f2"; [-13, 13].forEach(dx => { box(g, x + dx - 5, y - 26, 10, 22, 2, c); box(g, x + dx - 8, y - 6, 16, 6, 2, "#4a5272"); oval(g, x + dx, y - 16, 3.4, 3.4, "#4a5272"); });
      const b = y + bob; [-1, 1].forEach(s => { const up = wave(p, s * .25) * 10; line(g, [[x + s * 22, b - 50], [x + s * 31, b - 40], [x + s * 30, b - 34 - up - 8]], c, 6); oval(g, x + s * 30, b - 34 - up - 9, 5, 5, "#ff5f7a"); oval(g, x + s * 22, b - 50, 6, 6, "#4a5272"); });
      box(g, x - 22, b - 58, 44, 34, 5, l); box(g, x - 22, b - 58, 44, 5, 2, "#ffffff"); box(g, x - 13, b - 50, 26, 18, 3, "#1b1a35"); const bars = [0, .2, .45, .7, .9]; bars.forEach((k, i) => { const h = 4 + (wave(p * 2, k) + 1) * 5; box(g, x - 11 + i * 4.8, b - 34 - h, 3.4, h, 0, ["#35ffd8", "#62d083", "#ffd93b", "#ffa95c", "#ff5f7a"][i]); });
      box(g, x - 15, b - 84, 30, 24, 5, c); box(g, x - 12, b - 80, 24, 14, 3, "#1b1a35"); const blink = p > .9 ? .6 : 3.4; [-6, 6].forEach(dx => oval(g, x + dx, b - 73, 3.4, blink, "#35ffd8")); line(g, [[x, b - 84], [x, b - 91]], "#4a5272", 2); glow(g, x, b - 92, 8, "#ff5f7aaa"); oval(g, x, b - 92, 3, 3, Math.floor(p * 4) % 2 ? "#ff5f7a" : "#ffd93b"); box(g, x - 7, b - 64, 14, 2.4, 0, "#62d083");
    },
    // 🚀 Space
    moonlamp(g, x, y) { glow(g, x, y - 32, 32, "#fff2c088"); shadow(g, x, y, 14); [-10, 0, 10].forEach(dx => line(g, [[x, y - 16], [x + dx, y]], "#a9744f", 2.4)); oval(g, x, y - 32, 18, 18, "#f3ead2"); oval(g, x - 3, y - 35, 14, 14, "#fff8e0"); [[-7, -40, 4], [6, -30, 5], [-6, -25, 3], [8, -42, 2.4]].forEach(([dx, dy, r]) => oval(g, x + dx, y + dy, r, r * .8, "#e0d2ac")); },
    alienpal(g, x, y) { shadow(g, x, y, 14); [-7, 7].forEach(dx => oval(g, x + dx, y - 3, 5, 3.4, "#62b865")); oval(g, x, y - 14, 11, 12, "#8ee06b"); oval(g, x, y - 11, 6.4, 7, "#d8f8c0"); line(g, [[x - 10, y - 16], [x - 18, y - 24]], "#8ee06b", 3.4); line(g, [[x + 10, y - 16], [x + 18, y - 11]], "#8ee06b", 3.4); oval(g, x, y - 34, 17, 13, "#8ee06b"); [[-8, 4], [8, 4], [0, 4.4]].forEach(([dx, r], i) => { const ey = y - (i === 2 ? 39 : 33); oval(g, x + dx, ey, r, r + .8, "#ffffff"); oval(g, x + dx, ey + .6, 2, 2.6, "#27324f"); oval(g, x + dx - .8, ey - .6, .8, .8, "#ffffff"); }); line(g, [[x - 4, y - 26], [x, y - 24], [x + 4, y - 26]], "#2f6f2e", 1.6); [-8, 8].forEach(dx => { line(g, [[x + dx * .6, y - 45], [x + dx, y - 56]], "#62b865", 2); oval(g, x + dx, y - 57, 3, 3, "#ffd93b"); }); },
    sleeppod(g, x, y) { glow(g, x, y - 26, 36, "#8ff0ff44"); shadow(g, x, y, 34); shape(g, [[x - 35, y - 3], [x - 32, y - 16], [x + 32, y - 16], [x + 35, y - 3]], "#8a93b4"); oval(g, x, y - 18, 34, 17, "#dfe4f2"); oval(g, x, y - 20, 29, 13, "#a9e8ff"); box(g, x - 25, y - 22, 14, 8, 4, "#ffffff"); oval(g, x + 6, y - 15, 20, 7, "#7a6fe0"); g.strokeStyle = "#ffffffaa"; g.lineWidth = 2; g.beginPath(); g.ellipse(x - 4, y - 24, 20, 8, -.1, Math.PI * 1.05, Math.PI * 1.6); g.stroke(); [[-26, "#ff5f7a"], [-20, "#ffd93b"], [-14, "#62d083"]].forEach(([dx, c]) => oval(g, x + dx, y - 7, 2, 2, c)); box(g, x + 4, y - 10, 24, 5, 1, "#27324f"); line(g, [[x + 6, y - 7], [x + 11, y - 7], [x + 13, y - 9], [x + 16, y - 5], [x + 18, y - 7], [x + 26, y - 7]], "#62d083", 1); },
    controldesk(g, x, y) { shadow(g, x, y, 34); shape(g, [[x - 35, y], [x - 32, y - 22], [x + 32, y - 22], [x + 35, y]], "#4a5272"); shape(g, [[x - 32, y - 22], [x - 26, y - 34], [x + 26, y - 34], [x + 32, y - 22]], "#8a93b4"); box(g, x - 26, y - 68, 52, 32, 3, "#27324f"); box(g, x - 23, y - 65, 46, 26, 2, "#151b45"); [[-16, -58], [-4, -50], [10, -60], [17, -46], [-12, -44]].forEach(([dx, dy]) => oval(g, x + dx, y + dy, .9, .9, "#ffffff")); oval(g, x + 6, y - 52, 8, 8, "#ffa95c"); line(g, [[x - 5, y - 50], [x + 17, y - 55]], "#ffe39a", 2); [["#ff5f7a", -22], ["#ffd93b", -15], ["#62d083", -8], ["#5aa9f0", -1]].forEach(([c, dx]) => oval(g, x + dx, y - 28, 2.4, 2, c)); line(g, [[x + 14, y - 26], [x + 17, y - 36]], "#c9c9e8", 2); oval(g, x + 17, y - 37, 3, 3, "#e8294f"); [-18, 0, 18].forEach(dx => { box(g, x + dx - 6, y - 16, 12, 9, 1, "#27324f"); line(g, [[x + dx - 4, y - 10], [x + dx - 1, y - 13], [x + dx + 4, y - 11]], "#62d083", 1); }); },
    hologlobe(g, x, y) { shadow(g, x, y, 18); shape(g, [[x - 16, y], [x + 16, y], [x + 11, y - 9], [x - 11, y - 9]], "#4a5272"); oval(g, x, y - 9, 11, 3, "#35ffd8"); shape(g, [[x - 9, y - 9], [x + 9, y - 9], [x + 24, y - 36], [x - 24, y - 36]], "#35ffd833"); glow(g, x, y - 46, 30, "#35c8ff55"); oval(g, x, y - 46, 19, 19, "#2f8fd8cc"); [[-6, -52, 7, 5], [7, -42, 6, 6], [-9, -38, 4, 3]].forEach(([dx, dy, rx, ry]) => oval(g, x + dx, y + dy, rx, ry, "#62e0a0cc")); g.strokeStyle = "#b8fff2"; g.lineWidth = 1; [0, 10].forEach(k => { g.beginPath(); g.ellipse(x, y - 46, 19, 6 + k * .6, 0, 0, TAU); g.stroke(); }); g.strokeStyle = "#ffd93b"; g.lineWidth = 2; g.beginPath(); g.ellipse(x, y - 46, 29, 8, -.3, 0, TAU); g.stroke(); oval(g, x + 26, y - 54, 3, 3, "#fffdf6"); },
    ufobeam(g, x, y, p = 0) {
      const by = y - 62 + wave(p) * 4; shape(g, [[x - 12, by + 8], [x + 12, by + 8], [x + 28, y], [x - 28, y]], "#8ee06b44"); shape(g, [[x - 7, by + 8], [x + 7, by + 8], [x + 16, y], [x - 16, y]], "#d8f8c055"); oval(g, x, y, 28, 4, "#8ee06b55");
      const cy = y - 8 - ((wave(p, .1) + 1) * 9); oval(g, x, cy, 10, 6.4, "#fffdf6"); oval(g, x - 9, cy - 4, 4.4, 4, "#fffdf6"); oval(g, x - 11, cy - 3, 2.6, 2, "#ffc9d6"); oval(g, x - 9, cy - 6, .9, .9, "#27324f"); [[3, -2], [6, 2], [0, 3]].forEach(([a, b]) => oval(g, x + a, cy + b, 2, 1.6, "#3a3358")); [-5, 5].forEach(dx => line(g, [[x + dx, cy + 5], [x + dx + wave(p, dx * .1) * 2, cy + 10]], "#fffdf6", 2));
      g.fillStyle = "#a9e8ffcc"; g.beginPath(); g.arc(x, by - 4, 15, Math.PI, 0); g.fill(); oval(g, x, by - 9, 6, 7, "#8ee06b"); oval(g, x - 2.4, by - 10, 1.6, 2.2, "#27324f"); oval(g, x + 2.4, by - 10, 1.6, 2.2, "#27324f"); oval(g, x, by, 33, 9, "#b9c0d8"); oval(g, x, by - 3, 25, 6, "#dfe4f2"); oval(g, x, by + 5, 18, 4.4, "#8a93b4"); for (let i = 0; i < 7; i++) oval(g, x - 27 + i * 9, by + 1.4 - Math.abs(3 - i) * .8, 2.4, 2.2, (Math.floor(p * 6) + i) % 3 ? "#ffd93b" : "#ff5f7a");
    },
    // ⭐ On the Level road
    lavalamp(g, x, y, p = 0) { glow(g, x, y - 32, 28, "#ff8fa855"); shadow(g, x, y, 12); shape(g, [[x - 11, y], [x + 11, y], [x + 7, y - 14], [x - 7, y - 14]], "#8a93b4"); shape(g, [[x - 7, y - 14], [x + 7, y - 14], [x + 11, y - 36], [x + 5, y - 58], [x - 5, y - 58], [x - 11, y - 36]], "#5a2f9a"); [0, .28, .55, .8].forEach((k, i) => { const t = (p + k) % 1, yy = y - 18 - (t < .5 ? t * 2 : 2 - t * 2) * 34; oval(g, x + wave(p, k) * 3, yy, 3.4 + i % 2 * 1.6, 4.4 + i % 2, i % 2 ? "#ff5f9a" : "#ffa95c"); }); oval(g, x, y - 16, 6, 3, "#ff5f9a"); shape(g, [[x - 5, y - 58], [x + 5, y - 58], [x + 3, y - 66], [x - 3, y - 66]], "#8a93b4"); },
    jukebox(g, x, y, p = 0) {
      shadow(g, x, y, 22); g.fillStyle = "#b8323f"; g.beginPath(); g.moveTo(x - 22, y); g.lineTo(x - 22, y - 44); g.arc(x, y - 44, 22, Math.PI, 0); g.lineTo(x + 22, y); g.fill(); ["#ffd93b", "#ff8fa8", "#8fd0c8"].forEach((c, i) => { g.strokeStyle = (Math.floor(p * 6) + i) % 3 ? c : "#ffffff"; g.lineWidth = 2.6; g.beginPath(); g.moveTo(x - 19 + i * 3.4, y - 4); g.lineTo(x - 19 + i * 3.4, y - 44); g.arc(x, y - 44, 19 - i * 3.4, Math.PI, 0); g.lineTo(x + 19 - i * 3.4, y - 4); g.stroke(); }); oval(g, x, y - 46, 10, 10, "#27324f"); oval(g, x, y - 46, 4, 4, "#ffd93b"); line(g, [[x, y - 46], [x + Math.cos(p * TAU) * 9, y - 46 + Math.sin(p * TAU) * 9]], "#8a93b4", 1.4); box(g, x - 9, y - 28, 18, 20, 2, "#5a1f2a"); for (let i = 0; i < 4; i++) line(g, [[x - 7, y - 24 + i * 4.4], [x + 7, y - 24 + i * 4.4]], "#ffd93b", 1.4);
      [0, .5].forEach((k, i) => { const t = (p + k) % 1, nx = x + (i ? 26 : -28) + wave(p, k) * 3, ny = y - 40 - t * 36; oval(g, nx, ny, 3, 2.2, ["#7a3fe4", "#ff5fa2"][i]); line(g, [[nx + 2.6, ny], [nx + 2.6, ny - 10], [nx + 6, ny - 8]], ["#7a3fe4", "#ff5fa2"][i], 1.4); });
    },
    dancefloor(g, x, y, p = 0) { const c = ["#ff5fa2", "#ffd93b", "#35d0bd", "#7ab8ff", "#c5a3ff"], beat = Math.floor(p * 6); shape(g, [[x - 36, y], [x + 36, y], [x + 28, y - 22], [x - 28, y - 22]], "#27324f"); for (let r = 0; r < 3; r++) for (let k = 0; k < 5; k++) { const top = y - 21 + r * 7, w0 = 28 + r * 2.5, w1 = w0 + 2.5, x0 = x - w0 + k * w0 * .4, x1 = x - w1 + k * w1 * .4; shape(g, [[x0 + 1, top], [x0 + w0 * .4 - 1, top], [x1 + w1 * .4 - 1, top + 6], [x1 + 1, top + 6]], c[(r * 2 + k + beat) % 5] + ((r + k + beat) % 2 ? "ff" : "77")); } [-30, 30].forEach((dx, i) => { const a = wave(p, i * .5) * 8; line(g, [[x + dx, y - 22], [x + dx, y - 60]], "#4a5272", 2); oval(g, x + dx, y - 62, 4, 4, "#8a93b4"); shape(g, [[x + dx, y - 60], [x - dx * .3 + a - 8, y - 22], [x - dx * .3 + a + 8, y - 22]], c[(beat + i * 2) % 5] + "44"); }); },
    levelcrystal(g, x, y, p = 0) { const by = y - 14 + wave(p) * 4; shadow(g, x, y, 20); shape(g, [[x - 18, y], [x + 18, y], [x + 12, y - 8], [x - 12, y - 8]], "#4a3f8a"); oval(g, x, y - 8, 12, 3, "#ffd93b"); glow(g, x, by - 34, 40, "#ffe39a55"); shape(g, [[x, by - 74], [x + 18, by - 40], [x, by - 4], [x - 18, by - 40]], "#ffd93b"); shape(g, [[x, by - 74], [x, by - 4], [x - 18, by - 40]], "#ffe98a"); shape(g, [[x, by - 74], [x + 6 * wave(p, .2), by - 40], [x, by - 4], [x - 18, by - 40]], "#fff6c8aa"); for (let i = 0; i < 6; i++) { const a = (p + i / 6) * TAU; if (Math.sin(a) > -.4) twinkle(g, x + Math.cos(a) * 28, by - 38 + Math.sin(a) * 10, 3, ["#ffffff", "#ff8fd6", "#8ff0ff"][i % 3]); } },
    // 🌟 Dream buys that move
    rainbowfall(g, x, y, p = 0) {
      const c = ["#ff5f7a", "#ffa95c", "#ffd93b", "#62c97a", "#5aa9f0", "#b98af0"]; shadow(g, x, y, 34); shape(g, [[x - 34, y - 2], [x - 30, y - 66], [x - 18, y - 84], [x + 18, y - 84], [x + 30, y - 66], [x + 34, y - 2]], "#8a86a0"); [[-28, -20, 8], [-26, -46, 7], [28, -24, 8], [26, -54, 7], [-20, -74, 6], [20, -76, 6]].forEach(([dx, dy, r], i) => oval(g, x + dx, y + dy, r, r * .8, i % 2 ? "#a7a1b9" : "#9a94a6")); c.forEach((k, i) => { box(g, x - 18 + i * 6, y - 80, 6.4, 72, 0, k); for (let n = 0; n < 4; n++) { const t = (p + n / 4 + i * .13) % 1; box(g, x - 16.4 + i * 6, y - 80 + t * 64, 2.4, 9, 1, "#ffffff99"); } });
      oval(g, x, y - 5, 33, 7, "#8ed6ec"); oval(g, x, y - 6, 27, 5, "#b8ecfa"); for (let i = 0; i < 7; i++) { const t = (p + i / 7) % 1; oval(g, x - 20 + i * 6.6, y - 8 - Math.sin(t * Math.PI) * 10, 2, 2, "#ffffffcc"); } [-24, 24].forEach(dx => { oval(g, x + dx, y - 84, 8, 5, "#7cc47f"); oval(g, x + dx, y - 87, 2, 2, "#ff9fc0"); });
    },
    ferriswheel(g, x, y, p = 0) {
      shadow(g, x, y, 30); line(g, [[x - 22, y], [x, y - 48], [x + 22, y]], "#8a93b4", 3.4); line(g, [[x - 28, y - 1], [x + 28, y - 1]], "#6d7694", 3); g.strokeStyle = "#ff8fa8"; g.lineWidth = 3; g.beginPath(); g.arc(x, y - 50, 33, 0, TAU); g.stroke(); g.strokeStyle = "#ffd93b"; g.lineWidth = 1.4; g.beginPath(); g.arc(x, y - 50, 27, 0, TAU); g.stroke();
      for (let i = 0; i < 8; i++) { const a = (p / 8 + i / 8) * TAU; line(g, [[x, y - 50], [x + Math.cos(a) * 33, y - 50 + Math.sin(a) * 33]], "#dfe4f2", 1.2); oval(g, x + Math.cos(a + .39) * 33, y - 50 + Math.sin(a + .39) * 33, 1.8, 1.8, (Math.floor(p * 4) + i) % 2 ? "#ffffff" : "#ffd93b"); } for (let i = 0; i < 8; i++) { const a = (p / 8 + i / 8) * TAU, cx = x + Math.cos(a) * 33, cy = y - 50 + Math.sin(a) * 33, c = ["#ff5f7a", "#5aa9f0"][i % 2]; line(g, [[cx, cy], [cx, cy + 3]], "#6d7694", 1.4); box(g, cx - 5, cy + 3, 10, 7, 3, c); box(g, cx - 3.6, cy + 4, 7, 3, 1, "#e6f8ff"); } oval(g, x, y - 50, 5, 5, "#ffd93b"); oval(g, x, y - 50, 2, 2, "#ff5f7a");
    },
    icecastle(g, x, y, p = 0) {
      shadow(g, x, y, 35); glow(g, x, y - 40, 44, "#b8f4ff55"); const tower = (cx, w, h, c) => { box(g, cx - w / 2, y - h, w, h, 1, c); shape(g, [[cx - w / 2 - 3, y - h], [cx, y - h - w * 1.3], [cx + w / 2 + 3, y - h]], "#5ad0f0"); shape(g, [[cx - w / 2 - 3, y - h], [cx, y - h - w * 1.3], [cx - 1, y - h]], "#8ff0ff"); box(g, cx - 2, y - h + 8, 4, 7, 2, "#2f8fc0"); box(g, cx - w / 2, y - h, w * .3, h, 1, "#ffffff66"); }; tower(x - 26, 14, 40, "#cdeefa"); tower(x + 26, 14, 40, "#cdeefa"); tower(x, 20, 60, "#e6fbff"); box(g, x - 28, y - 28, 56, 28, 2, "#d6f4ff"); for (let i = 0; i < 7; i++) box(g, x - 28 + i * 8.4, y - 33, 5, 6, 0, "#d6f4ff"); box(g, x - 8, y - 20, 16, 20, 8, "#2f8fc0"); box(g, x - 6, y - 18, 12, 18, 6, "#1f5f90"); [-18, 18].forEach(dx => box(g, x + dx - 2.4, y - 18, 5, 8, 2, "#5ad0f0"));
      for (let i = 0; i < 9; i++) { const t = (p + i / 9) % 1; oval(g, x - 32 + i * 8 + wave(p, i * .3) * 3, y - 92 + t * 92, 1.4, 1.4, "#ffffff"); } [[-26, -50], [0, -78], [26, -46], [14, -30]].forEach(([dx, dy], i) => twinkle(g, x + dx, y + dy, 1.4 + (wave(p, i * .25) + 1) * 1.8, "#ffffff"));
    },
    // 👑 Legendary
    rocketpad(g, x, y, p = 0) {
      shadow(g, x, y, 34); box(g, x - 34, y - 6, 68, 6, 2, "#6d7694"); box(g, x - 30, y - 8, 60, 3, 1, "#ffd93b");
      box(g, x + 18, y - 92, 6, 86, 1, "#e8452f"); for (let i = 0; i < 7; i++) line(g, [[x + 18, y - 10 - i * 12], [x + 24, y - 20 - i * 12]], "#ffd0c8", 1); line(g, [[x + 18, y - 70], [x + 8, y - 70]], "#8a93b4", 2);
      const lift = Math.max(0, wave(p)) * 4, sh = wave(p * 6) * .8, ry = y - 10 - lift;
      for (let i = 0; i < 5; i++) { const t = (p + i / 5) % 1; oval(g, x + (i % 2 ? 1 : -1) * (6 + t * 22), y - 4 - t * 6, 4 + t * 6, 3 + t * 4, `rgba(230,230,240,${((1 - t) * .8).toFixed(2)})`); }
      for (let i = 0; i < 3; i++) { const fl = 10 + wave(p * 3, i * .3) * 4; shape(g, [[x - 6 + i * 4 + sh, ry], [x - 4 + i * 4 + sh, ry + fl], [x - 2 + i * 4 + sh, ry]], ["#ffa95c", "#ffd93b", "#ffa95c"][i]); }
      g.save(); g.translate(sh, -lift);
      shape(g, [[x - 8, y - 32], [x - 15, y - 12], [x - 8, y - 16]], "#e8294f"); shape(g, [[x + 8, y - 32], [x + 15, y - 12], [x + 8, y - 16]], "#e8294f");
      box(g, x - 8, y - 70, 16, 58, 3, "#f1f1fb"); shape(g, [[x - 8, y - 70], [x, y - 92], [x + 8, y - 70]], "#e8294f");
      oval(g, x, y - 52, 4.6, 4.6, "#7ab8ff"); oval(g, x - 1.4, y - 53.4, 1.4, 1.4, "#ffffff"); box(g, x - 8, y - 30, 16, 3, 0, "#e8294f"); box(g, x - 3, y - 12, 6, 3, 1, "#8a93b4");
      g.restore();
    },
    dragonhoard(g, x, y, p = 0) {
      g.save(); g.translate(x, y); g.scale(.78, .78); g.translate(-x, -y);     // drawn big, then shrunk to fit beside a pal
      shadow(g, x, y, 42); const b = 1 + wave(p) * .04;
      shape(g, [[x - 44, y], [x - 30, y - 18], [x - 10, y - 26], [x + 12, y - 24], [x + 32, y - 16], [x + 44, y]], "#f2b630");
      for (let i = 0; i < 26; i++) oval(g, x - 38 + (i * 37) % 76, y - 3 - (i * 13) % 18, 3.4, 1.8, i % 3 ? "#ffd93b" : "#ffe98a");
      [[-20, -22, "#e8294f"], [16, -20, "#4fd0ea"], [2, -6, "#62c97a"]].forEach(([dx, dy, c]) => shape(g, [[x + dx, y + dy - 3], [x + dx + 3, y + dy], [x + dx, y + dy + 3], [x + dx - 3, y + dy]], c));
      line(g, [[x - 30, y - 8], [x - 40, y - 4], [x - 30, y + 2], [x + 10, y + 2]], "#7a3fe4", 5); shape(g, [[x + 10, y - 2], [x + 18, y + 2], [x + 10, y + 6]], "#ffd93b");
      oval(g, x - 4, y - 34, 26 * b, 16 * b, "#8a4fd8"); oval(g, x - 4, y - 28, 20 * b, 8 * b, "#ffd27a");
      for (let i = 0; i < 5; i++) shape(g, [[x - 24 + i * 9, y - 44 - i % 2 * 2], [x - 20 + i * 9, y - 54 * b + i % 2], [x - 16 + i * 9, y - 46]], "#ffd93b");
      shape(g, [[x - 10, y - 40], [x - 32, y - 62 + wave(p) * 2], [x - 26, y - 46], [x - 36, y - 48], [x - 18, y - 34]], "#c5a3ff");
      oval(g, x + 26, y - 26, 12, 9, "#8a4fd8"); oval(g, x + 34, y - 22, 7, 5, "#9a62e8"); oval(g, x + 37, y - 23, 1.2, 1, "#5a2f9a");
      line(g, [[x + 22, y - 28], [x + 28, y - 27]], "#2a1f47", 1.4);
      shape(g, [[x + 18, y - 32], [x + 14, y - 44], [x + 22, y - 34]], "#ffd93b"); shape(g, [[x + 24, y - 34], [x + 24, y - 46], [x + 28, y - 34]], "#ffd93b");
      for (let i = 0; i < 3; i++) { const t = (p + i / 3) % 1; g.globalAlpha = 1 - t; g.fillStyle = "#ffffff"; g.font = `bold ${Math.round(5 + t * 4)}px sans-serif`; g.fillText("z", x + 40 + t * 6, y - 34 - t * 26); g.globalAlpha = 1; }
      for (let i = 0; i < 6; i++) twinkle(g, x - 36 + (i * 29) % 72, y - 6 - (i * 11) % 20, 1 + (wave(p, i / 6) + 1) * 1.2, "#ffffff");
      g.restore();
    },
    wishstar(g, x, y, p = 0) {
      shadow(g, x, y, 26);
      [[-16, -6, 12], [0, -9, 14], [16, -6, 12]].forEach(([dx, dy, r]) => oval(g, x + dx, y + dy, r, r * .6, "#ffffff")); oval(g, x, y - 4, 26, 5, "#e6ecfa");
      const fy = y - 56 + wave(p) * 5;
      glow(g, x, fy, 46, "#fff2a655"); glow(g, x, fy, 26, "#ffe39a88");
      RAINBOW.forEach((c, i) => line(g, Array.from({length: 8}, (_, k) => [x - 4 + i * 1.6 + Math.sin(k * .9 + p * TAU) * 4, fy + 12 + k * 4]), c + "aa", 1.6));
      const pts = []; for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 11 : 26; pts.push([x + Math.cos(a) * r, fy + Math.sin(a) * r]); }
      shape(g, pts, "#ffd93b"); shape(g, pts.map(([px, py]) => [x + (px - x) * .62, fy + (py - fy) * .62]), "#fff2a6");
      look(g, x - 6, fy - 2, 1.2); look(g, x + 6, fy - 2, 1.2); line(g, [[x - 4, fy + 6], [x, fy + 8], [x + 4, fy + 6]], "#c98a1e", 1.4);
      oval(g, x - 11, fy + 4, 2.6, 1.6, "#ff9fc0"); oval(g, x + 11, fy + 4, 2.6, 1.6, "#ff9fc0");
      for (let i = 0; i < 8; i++) { const a = (p + i / 8) * TAU; twinkle(g, x + Math.cos(a) * 36, fy + Math.sin(a) * 18, 2 + i % 2 * 1.4, ["#ffffff", "#ff8fd6", "#8ff0ff", "#ffd93b"][i % 4]); }
    },
    blackhole(g, x, y, p = 0) {
      oval(g, x, y, 26, 3, "#2c535233"); const cy = y - 46; glow(g, x, cy, 46, "#b98af066"); const ring = front => { for (let n = 0; n < 5; n++) { g.strokeStyle = ["#ffd93b", "#ffa95c", "#ff5f9a", "#b98af0", "#5aa9f0"][n]; g.lineWidth = 2.6; g.beginPath(); g.ellipse(x, cy, 33 - n * 3, 10 - n, -.25, front ? 0 : Math.PI, front ? Math.PI : TAU); g.stroke(); } }; ring(false); oval(g, x, cy, 18, 18, "#0f0a24"); g.strokeStyle = "#fff2c0"; g.lineWidth = 1.6; g.beginPath(); g.arc(x, cy, 18, 0, TAU); g.stroke(); for (let i = 0; i < 12; i++) { const a = (p + i / 12) * TAU, r = 20 + i % 3 * 6; if (Math.sin(a) < 0) continue; oval(g, x + Math.cos(a) * r * 1.2, cy + Math.sin(a) * r * .34 - Math.cos(a) * r * .28, 1.2, 1.2, "#ffffff"); } ring(true); for (let i = 0; i < 6; i++) { const t = 1 - (p + i / 6) % 1, a = i * 1.05 + t * 3; oval(g, x + Math.cos(a) * (14 + t * 22), cy + Math.sin(a) * (14 + t * 28), 1 + t, 1 + t, ["#ffffff", "#ffd93b", "#8ff0ff"][i % 3]); }
    },
    };
  };
  const WALLS = {w_pixel: ["#4a3f9a", "#3f358a"], w_sunset: ["#ffb07a", "#ff8f9a"], w_city: ["#2a2f5c", "#1f2448"], w_haunted: ["#4a4468", "#3f3a5a"],
                 w_neon: ["#1b1a35", "#151430"], w_aurora: ["#12274a", "#0f1f3c"], w_code: ["#14241d", "#0f1c17"],
                 w_fireflies: ["#1f4a3a", "#163a2e"], w_deepsea: ["#0c2350", "#0a1d44"], w_fireworks: ["#0b0a24", "#14122e"], w_rainbowlive: ["#bfe8ff", "#a9dcf5"],
                 w_galaxylive: ["#0a0820", "#120c30"], w_throne: ["#7a1f3a", "#6a1a32"], w_lair: ["#2a1418", "#1a0c10"]};
  const FLOORS = {f_flower: "#b6df9f", f_chess: "#fffdf6", f_water: "#5cb8d8", f_neon: "#1b1a35", f_lava: "#5a2f2a", f_galaxy: "#251a5a",
                  f_koi: "#3a8fb0", f_disco: "#1b1a35", f_cloudlive: "#cdeefa", f_starlive: "#120c30"};
  // 👑 These move (pixel_items.py LIVE_LOOKS): a room with one is painted LIVE_FRAMES times, LIVE_MS apart.
  const LIVE = ["w_fireflies", "w_deepsea", "w_fireworks", "w_rainbowlive", "w_galaxylive", "f_koi", "f_disco", "f_cloudlive", "f_starlive", "w_throne", "w_lair"];
  const LIVE_FRAMES = 24, LIVE_MS = 180;
  // How each is painted: W across, `top` is where the floor starts. `at(i)` and `down(i, deep)` scatter things.
  // The ones in LIVE get `p`, going from 0 to 1 and round again.
  const WALL_ART = ({oval, box, shape, line, glow, twinkle}) => ({
    w_pixel(g, W, top) { const art = [["#ff8fa8", [".xx.xx.", "xxxxxxx", "xxxxxxx", ".xxxxx.", "..xxx..", "...x..."]], ["#ffe94a", ["...x...", "..xxx..", "xxxxxxx", ".xxxxx.", ".xxxxx.", ".x...x."]], ["#8ff0b8", ["..xxx..", ".xxxxx.", "xx.x.xx", "xxxxxxx", ".x.x.x.", "x.....x"]]]; for (let r = 0; r < 3; r++) for (let c = 0; c < 7; c++) { const [ink, rows] = art[(r + c) % 3], x = c * 50 + r % 2 * 25 - 6, y = 8 + r * 36; rows.forEach((row, ry) => Array.from(row).forEach((ch, rx) => { if (ch === "x") box(g, x + rx * 3, y + ry * 3, 3, 3, 0, ink); })); } },
    w_sunset(g, W, top) { ["#7a4f9a", "#b8608f", "#e87a7a", "#ffa06a", "#ffc47a", "#ffe09a"].forEach((c, i) => box(g, 0, i * top / 6, W, top / 6 + 1, 0, c)); oval(g, W / 2, top - 22, 26, 26, "#fff2c0"); box(g, 0, top - 22, W, 22, 0, "#4a5a9a"); for (let i = 0; i < 5; i++) box(g, W / 2 - 30 + i * 4, top - 19 + i * 4, 60 - i * 8, 1.6, 0, "#ffd9a0"); [[40, 12], [280, 14]].forEach(([x, w]) => { line(g, [[x, top - 8], [x + 4, top - 50]], "#2a2140", 3); for (let i = 0; i < 5; i++) { const a = Math.PI + i * .78; line(g, [[x + 4, top - 50], [x + 4 + Math.cos(a) * w, top - 54 + Math.sin(a) * 8 + 4]], "#2a2140", 2.4); } }); },
    w_city(g, W, top, at, down) { for (let i = 0; i < 24; i++) oval(g, at(i), down(i, 50), .7, .7, "#fff4cf"); oval(g, 270, 22, 10, 10, "#fff4cf"); for (let i = 0; i < 12; i++) { const h = 30 + i * 37 % 46, x = i * 28 - 4; box(g, x, top - h, 25, h, 0, i % 2 ? "#3a4080" : "#333a70"); for (let r = 0; r * 10 < h - 12; r++) for (let c = 0; c < 3; c++) if ((i * 5 + r * 3 + c) % 4) box(g, x + 4 + c * 7, top - h + 6 + r * 10, 4, 5, 0, (i + r + c) % 3 ? "#ffe39a" : "#8fd0f0"); } },
    w_haunted(g, W, top, at, down) { for (let x = 0; x < W; x += 32) { box(g, x, 0, 16, top, 0, "#3f3a5a"); oval(g, x + 24, 30, 4, 6, "#57507a"); oval(g, x + 24, 76, 4, 6, "#57507a"); } [[60, 24], [250, 30]].forEach(([x, y]) => { box(g, x - 14, y, 28, 36, 2, "#8a6a30"); box(g, x - 11, y + 3, 22, 30, 1, "#2a2440"); oval(g, x, y + 15, 7, 8, "#d9d2ea"); oval(g, x - 3, y + 14, 1.6, 2, "#27324f"); oval(g, x + 3, y + 14, 1.6, 2, "#27324f"); box(g, x - 8, y + 23, 16, 8, 2, "#7a5a9a"); }); for (let i = 0; i < 5; i++) line(g, [[0, 0], [30 - i * 6, 4 + i * 7]], "#d9d2ea", .8); for (let i = 1; i < 4; i++) line(g, [[i * 9, 0], [i * 5, i * 5], [0, i * 9]], "#d9d2ea", .8); },
    w_neon(g, W, top) { for (let i = 0; i < 9; i++) line(g, [[W / 2, 34], [i * 80 - 160, top]], "#7a3fe455", 1.2); for (let i = 0; i < 5; i++) line(g, [[0, 50 + i * i * 4], [W, 50 + i * i * 4]], "#7a3fe455", 1.2); const neon = (pts, c) => { line(g, pts, c + "55", 6); line(g, pts, c, 2.4); line(g, pts, "#ffffffcc", .8); }; neon([[0, 12], [W, 12]], "#ff5fd2"); neon([[0, top - 8], [W, top - 8]], "#35ffd8"); neon([[40, 60], [54, 34], [68, 60], [40, 60]], "#ffe94a"); neon([[240, 34], [272, 34], [272, 60], [240, 60], [240, 34]], "#35ffd8"); neon([[150, 74], [140, 64], [150, 54], [160, 64], [150, 74]], "#ff5fd2"); neon([[96, 40], [110, 54]], "#5aa9f0"); neon([[110, 40], [96, 54]], "#5aa9f0"); },
    w_aurora(g, W, top, at, down) { for (let i = 0; i < 36; i++) oval(g, at(i), down(i, top - 10), .6 + i % 3 * .3, .6 + i % 3 * .3, "#fff4cf"); [["#3ddc9a", 20], ["#5aa9f0", 34], ["#b98af0", 48]].forEach(([c, y], n) => { for (let x = 0; x < W; x += 4) { const yy = y + Math.sin(x / 34 + n * 1.4) * 12; box(g, x, yy, 4, 22 + Math.sin(x / 13 + n) * 6, 0, c + "44"); box(g, x, yy, 4, 8, 0, c + "66"); } }); for (let i = 0; i < 8; i++) shape(g, [[i * 44 - 20, top], [i * 44 + 4, top - 26 - i % 3 * 8], [i * 44 + 30, top]], i % 2 ? "#e6f4ff" : "#c9e0f5"); },
    // 👑 Legendary walls: they move
    w_fireflies(g, W, top, at, down, p = 0) {
      const sky = g.createLinearGradient(0, 0, 0, top); sky.addColorStop(0, "#0f2a2e"); sky.addColorStop(1, "#1f4a3a"); g.fillStyle = sky; g.fillRect(0, 0, W, top);
      glow(g, 250, 22, 22, "#fff4cf33"); oval(g, 250, 22, 9, 9, "#fff4cf");
      for (let i = 0; i < 9; i++) { const x = i * 38 - 6, h = 60 + (i * 23) % 30, c = i % 2 ? "#163a2e" : "#1b4434"; shape(g, [[x - 18, top], [x, top - h], [x + 18, top]], c); shape(g, [[x - 12, top - h * .45], [x, top - h - 8], [x + 12, top - h * .45]], c); }
      for (let i = 0; i < 22; i++) {
        const a = (p + i * .37) * TAU, fx = at(i) + Math.sin(a) * 8, fy = 14 + down(i, top - 24) + Math.cos(a * 2) * 5, on = (Math.sin(a * 2 + i) + 1) / 2;
        glow(g, fx, fy, 6 + on * 4, "#dcff78" + hex(.25 + on * .35)); oval(g, fx, fy, 1.2, 1.2, on > .3 ? "#f4ffb0" : "#b8d870");
      }
    },
    w_deepsea(g, W, top, at, down, p = 0) {
      const sea = g.createLinearGradient(0, 0, 0, top); sea.addColorStop(0, "#1f5f9a"); sea.addColorStop(1, "#0c2350"); g.fillStyle = sea; g.fillRect(0, 0, W, top);
      for (let i = 0; i < 5; i++) { const s = wave(p, i * .2) * 6; shape(g, [[40 + i * 64 + s, 0], [60 + i * 64 + s, 0], [30 + i * 64, top], [i * 64, top]], "#8fd0f018"); }
      for (let i = 0; i < 7; i++) { const x = 20 + i * 46, h = 18 + (i * 13) % 20; for (let k = 0; k < 3; k++) line(g, Array.from({length: 6}, (_, j) => [x + k * 4 + Math.sin(j + p * TAU + k) * 2, top - j * h / 5]), ["#2fa87a", "#3fc08a", "#62d0a0"][k], 2); }
      [[70, 40, "#ff8fd6"], [230, 30, "#b98af0"]].forEach(([x, y, c], i) => {
        const yy = y + wave(p, i * .5) * 8, sq = 1 + wave(p * 2, i * .5) * .12;
        glow(g, x, yy, 16, c + "44"); oval(g, x, yy, 9 * sq, 7 / sq, c + "dd");
        for (let k = 0; k < 4; k++) line(g, [[x - 5 + k * 3.4, yy + 4], [x - 5 + k * 3.4 + wave(p, k * .25) * 2, yy + 12], [x - 5 + k * 3.4, yy + 18]], c + "aa", 1);
      });
      [[150, 50, "#ffa95c", 1], [110, 76, "#ffd93b", -1], [280, 70, "#5ae0d0", -1], [30, 62, "#ff5f7a", 1]].forEach(([x, y, c, d], i) => {
        const fx = x + wave(p, i * .25) * 24 * d, fy = y + wave(p * 2, i * .3) * 3, dir = Math.cos((p + i * .25) * TAU) * d >= 0 ? 1 : -1, flap = wave(p * 4) * 1.5;
        oval(g, fx, fy, 7, 4, c); shape(g, [[fx - dir * 6, fy], [fx - dir * 12, fy - 4 + flap], [fx - dir * 12, fy + 4 + flap]], c); oval(g, fx + dir * 3.4, fy - 1, 1.2, 1.2, "#1b1530");
      });
      for (let i = 0; i < 14; i++) { const t = (p + i / 14) % 1, r = 1.2 + i % 3 * .5; oval(g, at(i) + Math.sin(t * TAU * 2 + i) * 2, top - t * top, r, r, "#d6f4ffaa"); }
    },
    w_fireworks(g, W, top, at, down, p = 0) {
      const sky = g.createLinearGradient(0, 0, 0, top); sky.addColorStop(0, "#0b0a24"); sky.addColorStop(1, "#2a2058"); g.fillStyle = sky; g.fillRect(0, 0, W, top);
      for (let i = 0; i < 30; i++) oval(g, at(i), down(i, top - 30), .6, .6, "#fff4cf");
      [[60, 30, "#ff5f9a", 0], [160, 22, "#ffd93b", .33], [260, 34, "#35ffd8", .66], [110, 46, "#b98af0", .5], [215, 50, "#ffa95c", .16]].forEach(([x, y, c, start]) => {
        const t = (p + 1 - start) % 1;
        if (t < .25) { const k = t / .25, yy = top - (top - y) * k; line(g, [[x, yy], [x, yy + 6]], "#fff2c0", 1.4); return; }
        const k = (t - .25) / .75, r = 4 + k * 26;
        glow(g, x, y, r + 6, c + "33");
        g.globalAlpha = 1 - k;
        for (let n = 0; n < 12; n++) { const a = n / 12 * TAU, px = x + Math.cos(a) * r, py = y + Math.sin(a) * r + k * k * 8; line(g, [[x + Math.cos(a) * r * .6, y + Math.sin(a) * r * .6 + k * k * 6], [px, py]], c, 1.6); oval(g, px, py, 1.3, 1.3, "#ffffff"); }
        g.globalAlpha = 1;
      });
      for (let i = 0; i < 11; i++) { const h = 16 + (i * 29) % 26, x = i * 30 - 4; box(g, x, top - h, 27, h, 0, "#14122e"); for (let r = 0; r * 8 < h - 8; r++) for (let c = 0; c < 3; c++) if ((i * 5 + r * 3 + c) % 3) box(g, x + 4 + c * 8, top - h + 5 + r * 8, 3, 3, 0, "#ffe39a"); }
    },
    w_rainbowlive(g, W, top, at, down, p = 0) {
      g.fillStyle = "#bfe8ff"; g.fillRect(0, 0, W, top);
      RAINBOW.forEach((c, n) => { for (let x = 0; x < W; x += 4) box(g, x, 10 + n * 14 + Math.sin(x / 40 + (p + n * .08) * TAU) * 10, 4, 15, 0, c); });
      for (let i = 0; i < 5; i++) { const cx = i * 80 - 40 + p * 80; [[-10, 0, 9], [0, -4, 11], [11, 0, 9]].forEach(([dx, dy, r]) => oval(g, cx + dx, top - 16 + dy, r, r * .7, "#ffffff")); }
      for (let i = 0; i < 14; i++) twinkle(g, at(i), down(i, top - 10), 1 + (wave(p, i / 14) + 1) * 1.4, "#ffffff");
    },
    w_galaxylive(g, W, top, at, down, p = 0) {
      g.fillStyle = "#0a0820"; g.fillRect(0, 0, W, top);
      [[60, 30, "#b98af033", 50], [270, 70, "#ff8fd622", 60], [170, 90, "#5aa9f022", 50]].forEach(([x, y, c, r]) => glow(g, x, y, r, c));
      for (let i = 0; i < 50; i++) { const r = i % 4 ? .5 : 1; oval(g, at(i), down(i, top), r, r, i % 5 ? "#ffffff" : "#ffe39a"); }
      const gx = 160, gy = 50;
      glow(g, gx, gy, 40, "#c5a3ff55");
      for (let arm = 0; arm < 3; arm++) for (let k = 0; k < 26; k++) { const a = p * TAU + arm * TAU / 3 + k * .22, r = 3 + k * 1.5, s = 1.6 - k * .04; oval(g, gx + Math.cos(a) * r * 1.6, gy + Math.sin(a) * r * .7, s, s, ["#ffffff", "#ff8fd6", "#8ff0ff"][(k + arm) % 3]); }
      glow(g, gx, gy, 12, "#fff6c8aa"); oval(g, gx, gy, 6, 4, "#fff6c8");
      const py = 26 + wave(p) * 3; oval(g, 50, py, 13, 13, "#ff9a6a"); oval(g, 46, py - 4, 6, 4, "#ffc49a"); g.strokeStyle = "#ffe39a"; g.lineWidth = 2; g.beginPath(); g.ellipse(50, py, 22, 5, -.3, 0, TAU); g.stroke();
      oval(g, 280, 34 - wave(p) * 3, 8, 8, "#8ff0b8"); oval(g, 277, 31 - wave(p) * 3, 3, 2, "#c8ffe0");
      const t = (p * 2) % 1; if (t < .4) { const k = t / .4, sx = 230 - k * 120, sy = 10 + k * 40; line(g, [[sx, sy], [sx + 26, sy - 9]], "#ffffff88", 1.6); twinkle(g, sx, sy, 3, "#ffffff"); }
      for (let i = 0; i < 10; i++) twinkle(g, at(i + 60), down(i + 60, top - 10), (wave(p, i / 10) + 1) * 1.6, "#ffffff");
    },
    // 👑 The Legendary rooms' own walls
    w_throne(g, W, top, at, down, p = 0) {
      for (let x = 0; x < W; x += 40) box(g, x, 0, 20, top, 0, "#6a1a32");
      box(g, 0, 0, W, 6, 0, "#ffd93b"); box(g, 0, top - 14, W, 3, 0, "#ffd93b");
      [100, 220].forEach(x => { box(g, x - 12, 10, 24, 44, 0, "#2f6fe4"); shape(g, [[x - 12, 54], [x, 46], [x + 12, 54], [x + 12, 60], [x - 12, 60]], "#2f6fe4"); box(g, x - 12, 10, 24, 3, 0, "#ffd93b"); shape(g, [[x - 6, 30], [x - 6, 22], [x - 3, 26], [x, 20], [x + 3, 26], [x + 6, 22], [x + 6, 30]], "#ffd93b"); });
      [40, 280].forEach((x, i) => {
        const fl = 1 + wave(p * 3, i * .3) * .2, sway = wave(p * 4, i * .2);
        box(g, x - 3, 48, 6, 14, 1, "#8a6a30"); glow(g, x, 40, 18 + wave(p * 2, i * .4) * 4, "#ffb04a55");
        shape(g, [[x - 5, 48], [x - 2 + sway * 1.5, 48 - 14 * fl], [x + 5, 48]], "#ffa95c"); shape(g, [[x - 3, 48], [x + sway, 48 - 8 * fl], [x + 3, 48]], "#ffe94a");
      });
    },
    w_lair(g, W, top, at, down, p = 0) {
      g.fillStyle = "#2a1418"; g.fillRect(0, 0, W, top);
      glow(g, 160, top, 90, "#ff5a1f33");
      for (let x = 4; x < W; x += 30) shape(g, [[x, 0], [x + 14, 0], [x + 7, 12 + (x * 7) % 20]], "#1a0c10");
      for (let i = 0; i < 4; i++) {
        const x = 30 + i * 80, pts = Array.from({length: 7}, (_, k) => [x + Math.sin(k * 1.7 + i) * 8, 10 + k * 15]);
        line(g, pts, "#ff5a1f55", 5); line(g, pts, "#ffa95c", 1.6);
        const k = (p + i / 4) % 1 * 6, n = Math.floor(k), f = k - n;
        oval(g, pts[n][0] + (pts[n + 1][0] - pts[n][0]) * f, pts[n][1] + (pts[n + 1][1] - pts[n][1]) * f, 2, 2, "#fff2a6");
      }
      for (let i = 0; i < 16; i++) { const t = (p + i / 16) % 1; oval(g, at(i) + Math.sin(t * TAU + i) * 4, top - t * top, 1, 1, t < .7 ? "#ffa95c" : "#ff5a1f"); }
    },
    w_code(g, W, top) { const ink = ["#3ddc84", "#8ff0b8", "#ffd93b", "#ff8fc7", "#7ab8ff"]; for (let r = 0; r < 9; r++) { let x = 10 + [0, 16, 32, 16, 0, 16, 16, 32, 0][r], i = r; while (x < W - 24) { const w = 10 + (r * 7 + i * 11) % 26; box(g, x, 8 + r * 12, w, 4.4, 2, ink[(r + i * 2) % 5] + (i % 3 ? "cc" : "ff")); x += w + 6; if (++i > r + 3 + r % 3 * 2) break; } } },
  });
  const FLOOR_ART = ({oval, box, shape, line, glow, twinkle}) => ({
    f_flower(g, W, top, H, at, down) { for (let i = 0; i < 40; i++) { const x = at(i), y = top + 4 + down(i, 62), c = ["#ff8fc7", "#ffd93b", "#ffffff", "#c5a3ff"][i % 4]; [[-2, 0], [2, 0], [0, -2], [0, 2]].forEach(([a, b]) => oval(g, x + a, y + b * .7, 1.7, 1.3, c)); oval(g, x, y, 1.1, .9, "#ffa95c"); } },
    f_chess(g, W, top, H) { for (let r = 0; r < 6; r++) for (let c = 0; c < 16; c++) if ((r + c) % 2) box(g, c * 20, top + r * 14, 20, 14, 0, "#3a3358"); },
    f_water(g, W, top, H, at, down) { for (let i = 0; i < 26; i++) { const x = at(i), y = top + 4 + down(i, 64); line(g, [[x, y], [x + 5, y - 2], [x + 10, y]], i % 2 ? "#8ed6ec" : "#d6f4ff", 1.4); } [[70, 26], [220, 50]].forEach(([x, y]) => { oval(g, x, top + y, 9, 3, "#62b065"); oval(g, x + 2, top + y - 2, 2.4, 1.8, "#ff9fc0"); }); },
    f_neon(g, W, top, H) { for (let i = 0; i < 6; i++) line(g, [[0, top + i * 14], [W, top + i * 14]], "#ff5fd2", 1.4); for (let i = -6; i <= 16; i++) line(g, [[W / 2 + (i - 5) * 22, top], [W / 2 + (i - 5) * 44, H]], "#35ffd8", 1.2); },
    f_lava(g, W, top, H, at, down) { for (let r = 0; r < 5; r++) for (let c = 0; c < 9; c++) box(g, c * 38 + r % 2 * 19 - 8, top + r * 15 + 1, 34, 13, 6, (r + c) % 3 ? "#4a2a28" : "#3f2422"); for (let r = 0; r < 5; r++) line(g, Array.from({length: 18}, (_, i) => [i * 19, top + r * 15 + (i % 2 ? 1.4 : -.6)]), r % 2 ? "#ff7a2f" : "#ffa95c", 2); for (let i = 0; i < 12; i++) glow(g, at(i), top + 6 + down(i, 60), 8, "#ffa95c77"); },
    // 👑 Legendary floors: they move
    f_koi(g, W, top, H, at, down, p = 0) {
      for (let i = 0; i < 18; i++) { const x = at(i), y = top + 4 + down(i, 70); line(g, [[x, y], [x + 6, y - 1.6], [x + 12, y]], "#8ed6ec88", 1.2); }
      const koi = (cx, cy, rx, ry, a, s, c1, c2) => {
        for (let k = 4; k >= 0; k--) { const b = a - s * k * .09, r = 4 - k * .6; oval(g, cx + Math.cos(b) * rx, cy + Math.sin(b) * ry, r, r * .8, k === 1 ? c2 : c1); }
        const t = a - s * .5, tx = cx + Math.cos(t) * rx, ty = cy + Math.sin(t) * ry; shape(g, [[tx, ty], [tx - 3, ty - 3 + wave(p * 4)], [tx + 3, ty + 3 + wave(p * 4)]], c1);
      };
      koi(90, top + 34, 50, 14, p * TAU, 1, "#ff7a2f", "#ffffff"); koi(220, top + 50, 44, 12, 2 - p * TAU, -1, "#ffffff", "#e8294f"); koi(160, top + 66, 60, 8, 4 + p * TAU, 1, "#ffd93b", "#ff7a2f");
      [[40, 20], [270, 30], [190, 74], [30, 70]].forEach(([x, y], i) => { const yy = top + y + wave(p, i / 4); oval(g, x, yy, 9, 3.4, "#62b065"); shape(g, [[x, yy], [x + 9, yy - 2], [x + 9, yy + 2]], "#3a8fb0"); if (i % 2) oval(g, x - 2, yy - 2, 2.4, 1.8, "#ff9fc0"); });
    },
    f_disco(g, W, top, H, at, down, p = 0) {
      const c = ["#ff5fa2", "#ffd93b", "#35d0bd", "#7ab8ff", "#c5a3ff", "#ff9a3c"], beat = Math.floor(p * 12);
      for (let r = 0; r < 6; r++) for (let k = 0; k < 16; k++) box(g, k * 20 + 1, top + r * 14 + 1, 18, 12, 1, c[(r * 3 + k * 5 + beat) % 6] + ((r + k + beat) % 3 ? "bb" : "ff"));
      for (let i = 0; i < 6; i++) glow(g, i * 60 + 30 + wave(p, i / 6) * 20, top + 40, 24, "#ffffff33");
    },
    f_cloudlive(g, W, top, H, at, down, p = 0) {
      const sky = g.createLinearGradient(0, top, 0, H); sky.addColorStop(0, "#9fd8f5"); sky.addColorStop(1, "#e6f6ff"); g.fillStyle = sky; g.fillRect(0, top, W, H - top);
      for (let row = 0; row < 3; row++) for (let i = -1; i < 5; i++) {
        const x = i * 80 + (row % 2 ? 40 : 0) + p * 80 * (row % 2 ? -1 : 1), y = top + 12 + row * 24;
        [[-12, 0, 10], [0, -4, 13], [12, 0, 10]].forEach(([dx, dy, r]) => oval(g, x + dx, y + dy, r, r * .55, row === 1 ? "#ffffff" : "#f4faff"));
      }
      for (let i = 0; i < 6; i++) twinkle(g, at(i), top + 6 + down(i, 70), (wave(p, i / 6) + 1) * 1.2, "#ffffff");
    },
    f_starlive(g, W, top, H, at, down, p = 0) {
      [[70, 30, "#b98af044"], [240, 50, "#ff8fd633"], [160, 70, "#5aa9f033"]].forEach(([x, y, c]) => glow(g, x, top + y, 44, c));
      for (let i = 0; i < 50; i++) { const x = at(i), y = top + 3 + down(i, 76), on = wave(p, i / 7); if (i % 6) { const r = .6 + (on + 1) * .3; oval(g, x, y, r, r, i % 2 ? "#ffffff" : "#c5a3ff"); } else twinkle(g, x, y, 1.6 + on * 1.2, "#ffd93b"); }
      for (let s = 0; s < 2; s++) { const t = (p * 2 + s * .5) % 1; if (t < .5) { const k = t / .5, d = s ? -1 : 1, x = (s ? 300 : 40) + d * k * 200, y = top + 10 + k * 50 + s * 10; line(g, [[x, y], [x - d * 24, y - 6]], "#ffffffaa", 1.6); twinkle(g, x, y, 3, "#fff6c8"); } }
    },
    f_galaxy(g, W, top, H, at, down) { [[80, 24, "#b98af055"], [220, 40, "#ff8fd644"], [150, 60, "#5aa9f055"]].forEach(([x, y, c]) => glow(g, x, top + y, 40, c)); for (let i = 0; i < 44; i++) { const x = at(i), y = top + 4 + down(i, 64); if (i % 5) oval(g, x, y, .9, .7, i % 2 ? "#ffffff" : "#c5a3ff"); else twinkle(g, x, y, 2.4, "#ffd93b"); } },
  });

  // ---- 🤖 Bolt, as it grows (pixel_bolt.py STAGES). Frame 1 is a blink, or the propeller turned. ----
  const BOLT_INK = [["#a9744f", "#8a5a3a", "#ffb04a"], ["#cfd6e8", "#8a93b4", "#3ddc84"], ["#7ab8ff", "#3f7ddc", "#fff6c9"], ["#5fd3c4", "#2f9a8c", "#d6f4ff"],
                    ["#ff7a7a", "#c93a4a", "#ffd93b"], ["#ffd93b", "#d99a2e", "#ffffff"], ["#7a4fd0", "#4a2a94", "#35ffd8"]];
  function drawBolt(p, stage, f) {
    const [body, dark, glow] = BOLT_INK[stage];
    if (stage === 2) { p.box(6, 1, 2, 4, "#3a3358"); p.box(f ? 4 : 0, 1, f ? 6 : 14, 1, "#e8294f"); }
    else { p.box(6, 2, 2, 3, dark); p.box(6, 0, 2, 2, f ? "#ffffff" : glow); }
    p.box(1, 4, 12, 7, body); p.box(1, 10, 12, 1, dark);
    p.box(3, 5, 8, 4, "#1b1530");
    for (const x of [4, 8]) p.box(x, f ? 7 : 6, 2, f ? 1 : 2, glow);
    p.box(2, 11, 10, 6, body); p.box(0, 11, 2, 4, dark); p.box(12, 11, 2, 4, dark);
    p.box(5, 12, 4, 3, dark); p.dot(6, 13, glow); p.dot(7, 13, glow);
    if (stage === 0) { p.box(9, 4, 2, 1, "#d9a06a"); p.box(3, 15, 2, 2, "#d9a06a"); p.dot(11, 12, "#6a4428"); }
    if (stage === 3) for (const [x, y] of [[1, 1], [3, 3], [11, 2]]) p.box(x, y, 2, 2, "#d6f4ff");
    if (stage === 4) for (const x of [3, 9]) { p.box(x, 17, 2, 1, "#ffa95c"); p.box(x, 18, 2, f ? 2 : 1, "#ffd93b"); }
    else { p.box(2, 17, 4, 2, "#3a3358"); p.box(8, 17, 4, 2, "#3a3358"); }
    if (stage === 5) { for (const x of [3, 6, 9]) p.box(x, 3, 2, 1, "#fff6c9"); p.box(2, 5, 1, 4, "#fff6c9"); }
    if (stage === 6) for (const [x, y] of [[2, 5], [11, 8], [3, 16], [10, 11], [11, 5]]) p.dot(x, y, f ? "#ffffff" : "#ff8fd6");
  }
  const bolt = (stage, frame = 0) => keep(`bolt:${stage}:${frame}`, () => pixels(14, 20, p => drawBolt(p, stage, frame)));

  return {RIDES, BACKS, WEAR, FACE_BELOW, SPARKLES, ride, back, wear, picture, bolt, FURNITURE, MOVING, FRAMES, WALLS, FLOORS, WALL_ART, FLOOR_ART, LIVE, LIVE_FRAMES, LIVE_MS};
})();

if (typeof module !== "undefined") module.exports = PalItems;
