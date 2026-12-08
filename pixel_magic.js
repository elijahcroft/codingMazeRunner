// Pixel Pals: 🪄 how the magic looks (the tricks whole chapters win; see pixel_magic.py).
// Each trick has any of: under(g, c) behind the pal, over(g, c) in front of it, and body(c), which
// says how the pal itself changes. c is {x, base, t, ms, big, seed, name, tall, calm}: where its feet
// are, milliseconds so far, how long it lasts, whether it's SUPER, and how tall the pal is.
"use strict";

const PalMagic = (() => {
  const GOLD = ["#ffd93b", "#fff2a6", "#ffffff"], RAIN = ["#ff5f7a", "#ffb03a", "#ffe14a", "#4fd08a", "#4aa8f0", "#a06ff0"];
  const env = c => Math.max(0, Math.min(1, c.t / 350, (c.ms - c.t) / 350));
  const ease = u => u * u * (3 - 2 * u);
  const rnd = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
  function oval(g, x, y, rx, ry, c) { g.fillStyle = c; g.beginPath(); g.ellipse(x, y, Math.max(.3, rx), Math.max(.3, ry), 0, 0, 7); g.fill(); }
  function ring(g, x, y, rx, ry, c, w) { g.strokeStyle = c; g.lineWidth = w; g.beginPath(); g.ellipse(x, y, Math.max(.3, rx), Math.max(.3, ry), 0, 0, 7); g.stroke(); }
  const box = (g, x, y, w, h, c) => { g.fillStyle = c; g.fillRect(Math.round(x), Math.round(y), w, h); };
  function shape(g, pts, c) { g.fillStyle = c; g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); g.fill(); }
  function star(g, x, y, r, c) { box(g, x - r, y, r * 2 + 1, 1, c); box(g, x, y - r, 1, r * 2 + 1, c); if (r > 1) box(g, x - 1, y - 1, 3, 3, c); }
  function glow(g, x, y, r, c, a = 1) {
    const f = g.createRadialGradient(x, y, 0, x, y, r);
    f.addColorStop(0, c); f.addColorStop(1, c.slice(0, 7) + "00");
    g.save(); g.globalAlpha *= a; g.fillStyle = f; g.fillRect(x - r, y - r, r * 2, r * 2); g.restore();
  }
  function rows(list, inks, scale = 1) {
    const cv = document.createElement("canvas");
    cv.width = list[0].length * scale; cv.height = list.length * scale;
    const g = cv.getContext("2d");
    list.forEach((r, y) => Array.from(r).forEach((ch, x) => { if (ch !== ".") { g.fillStyle = inks[ch]; g.fillRect(x * scale, y * scale, scale, scale); } }));
    return cv;
  }
  let kept = {};
  const keep = (key, make) => kept[key] || (kept[key] = make());
  const SNACKS = [
    [["..kkkkk..", ".kbbbbbk.", "kbyyyyybk", "kyyryyyyk", ".kyyyryk.", "..kyyyk..", "...kyk...", "....k...."], {k: "#1b1530", b: "#c9803a", y: "#ffd93b", r: "#e8294f"}],      // pizza
    [["..kkkk..", ".kppppk.", "kpwppypk", "kppkkppk", "kpykkwpk", "kopppbok", ".kooook.", "..kkkk.."], {k: "#1b1530", p: "#ff8fc7", w: "#ffffff", y: "#ffd93b", b: "#4aa8f0", o: "#e0a15c"}],      // doughnut
    [["...kk...", "..kgk...", ".kkkkkk.", "krrkrrrk", "krwrrrrk", "krrrrrrk", ".krrrrk.", "..kkkk.."], {k: "#1b1530", g: "#4fd08a", r: "#e8294f", w: "#ffc0cb"}],      // apple
    [["..kkkk..", ".kccctk.", "kcbccctk", "kcccbcck", "kbccccck", "kcccbctk", ".kcccck.", "..kkkk.."], {k: "#4a2c1d", c: "#d9a06a", b: "#5a3320", t: "#b9804a"}],      // cookie
    [["..kkkk..", ".kwwwwk.", "kwpwwwwk", "kwwwwpwk", "kkkkkkkk", ".kooook.", "..kook..", "...kk..."], {k: "#1b1530", w: "#fff6fb", p: "#ff8fc7", o: "#e0a15c"}],      // ice cream
  ];
  const snack = i => keep("snack" + i % 5, () => rows(...SNACKS[i % 5], 2));
  // What a disguise can be.
  const THINGS = [
    [["....kkkk.....", "...kggggkkk..", "...kgdggkggk.", "kkkkggggkgdk.", "kggkgdggkggk.", "kgdkggggkggk.", "kgggggggggk..", ".kkkggdgkkk..", "...kggggk....", "..kkkkkkkk...", "..kpooooppk..", "...kpoopk....", "...kkkkkk...."], {k: "#17301f", g: "#3fa85a", d: "#2b7d42", p: "#8a4f2d", o: "#d9814a"}],      // cactus
    [["kkkkkkkkkkkkk", "kbbbbyyybbbbk", "kbddbyyybddbk", "kbbbbyyybbbbk", "kkkkkyyykkkkk", "kbbbbyyybbbbk", "kbbbbyyybbbbk", "kbbbbbbbbbbbk", "kbddbbbbbddbk", "kbbbbbbbbbbbk", "kkkkkkkkkkkkk"], {k: "#6a4428", b: "#c9905a", d: "#a9744f", y: "#ffe9b0"}],      // box
    [["....kkkkk....", "..kkrrrrrkk..", ".krrwwrrrwrk.", "krrwwwrrrrrrk", "krrrwrrrwwrrk", "krwrrrrwwwrrk", "kkkkkkkkkkkkk", "...kccccck...", "...kccccck...", "...kccccck...", "...kccccck...", "....kkkkk...."], {k: "#1b1530", r: "#e8294f", w: "#ffffff", c: "#fff0d8"}],      // mushroom
    [["....kkkkk....", "....khhhk....", "...kkkkkkk...", "...kwwwwwk...", "...kwwwwwk...", "...kwwowwk...", "..kwwwwwwwk..", ".kwwwwkwwwwk.", ".kwwwwwwwwwk.", ".kwwwwkwwwwk.", "..kwwwwwwwk..", "...kkkkkkk..."], {k: "#27324f", w: "#ffffff", o: "#ff8f3f", h: "#e8294f"}],      // snowman
    [["......y......", "......r......", ".....kwk.....", "....kkwkk....", "...kpppppk...", "..kpwpppwpk..", "..kkkkkkkkk..", ".kccccccccck.", "kcpcpcpcpcpck", "kccccccccccck", "kkkkkkkkkkkkk"], {k: "#8a4f2d", p: "#ff8fc7", w: "#ffffff", c: "#fff0d8", y: "#ffd93b", r: "#e8294f"}],      // cake
  ];
  const thing = n => keep("thing" + n % 5, () => rows(...THINGS[n % 5], 4));
  function sparkle(g, c, n, w, h, inks) {       // a scatter of twinkles round the pal
    for (let i = 0; i < n; i++) {
      const life = (c.t / 900 + rnd(i + c.seed)) % 1, step = Math.floor(c.t / 900 + rnd(i + c.seed));
      star(g, c.x + (rnd(i * 3 + step * 7) - .5) * w, c.base - rnd(i * 5 + step * 11) * h - life * 8, life < .5 ? 2 : 1, inks[i % inks.length]);
    }
  }

  const SPELLS = {
    a: {
      under(g, c) {
        const k = env(c), n = c.big ? 3 : 1;
        for (let i = 0; i < n; i++) {
          const sway = c.calm ? 0 : Math.sin(c.t / 700 + i * 2) * (n > 1 ? 34 : 14), top = c.x + (i - (n - 1) / 2) * 60 + sway;
          const f = g.createLinearGradient(0, 0, 0, c.base);
          const ink = n > 1 ? ["#ff8fc7", "#ffe14a", "#7ad0ff"][i] : "#fff2a6";
          f.addColorStop(0, ink + "ee"); f.addColorStop(1, ink + "44");
          g.save(); g.globalAlpha *= k * .75; g.fillStyle = f;
          g.beginPath(); g.moveTo(top - 5, 0); g.lineTo(top + 5, 0); g.lineTo(c.x + 30, c.base + 2); g.lineTo(c.x - 30, c.base + 2); g.fill();
          oval(g, c.x, c.base + 1, 32, 7, ink); g.restore();
        }
      },
      over(g, c) { g.save(); g.globalAlpha *= env(c); sparkle(g, c, c.big ? 12 : 7, 60, 60, GOLD); g.restore(); },
    },
    h: {
      body: c => ({dy: ease(env2(c, 900)) * (c.big ? 56 : 40) + (c.calm ? 0 : Math.sin(c.t / 400) * 4 * env2(c, 900)), tilt: c.calm ? 0 : Math.sin(c.t / 600) * .1}),
      over(g, c) {
        const k = env2(c, 900), up = ease(k) * (c.big ? 56 : 40), n = c.big ? 5 : 3;
        for (let i = 0; i < n; i++) {
          const x = c.x + (i - (n - 1) / 2) * 13 + (c.calm ? 0 : Math.sin(c.t / 500 + i) * 2), y = c.base - c.tall - up - 18 - (i % 2) * 7;
          g.strokeStyle = "#1b153099"; g.lineWidth = 1; g.beginPath(); g.moveTo(x, y + 8); g.lineTo(c.x, c.base - c.tall - up + 3); g.stroke();
          g.save(); g.globalAlpha *= Math.min(1, k * 2);
          oval(g, x, y, 7, 8.5, "#1b1530"); oval(g, x, y, 6, 7.5, c.big ? RAIN[i] : ["#ff5f7a", "#ffd93b", "#4aa8f0"][i]); oval(g, x - 2, y - 3, 1.6, 2, "#ffffffbb");
          g.restore();
        }
      },
    },
    b: {
      body(c) { const u = bounce(c); return {dy: Math.sin(u.p * Math.PI) * (c.big ? 96 : 72) * env(c), squash: u.p < .08 || u.p > .92 ? .82 : 1.06}; },
      under(g, c) {
        const u = bounce(c);
        if (u.n > 0 && u.p < .6) for (const [d, i] of c.big ? [[0, 0], [8, 2]] : [[0, 0]])
          { g.save(); g.globalAlpha *= 1 - u.p / .6; ring(g, c.x, c.base + 1, 14 + u.p * 50 + d, 4 + u.p * 12 + d / 4, RAIN[(u.n + i) % 6], 2.4); g.restore(); }
      },
    },
    m: {
      under(g, c) {
        const n = c.big ? 30 : 16;
        for (let i = 0; i < n; i++) {
          const u = (c.t - i * (c.ms - 1200) / n) / 1200;
          if (u < 0 || u > 1) continue;
          const x = c.x - 150 + rnd(i + c.seed) * 60 + u * 260, y = 4 + rnd(i * 7 + c.seed) * 40 + u * 52, ink = c.big ? RAIN[i % 6] : GOLD[i % 2];
          for (let k = 10; k >= 1; k--) { g.globalAlpha = (1 - k / 11) * .8; box(g, x - k * 6, y - k * 1.3 - 1, 6, 3, ink); }
          g.globalAlpha = 1;
          star(g, x, y, 5, "#ffffff"); star(g, x, y, 3, ink);
        }
      },
      over(g, c) { g.save(); g.globalAlpha *= env(c); sparkle(g, c, 6, 50, 56, GOLD); g.restore(); },
    },
    d: {
      body: c => ({filter: `hue-rotate(${Math.round(c.t / (c.calm ? 30 : 9)) % 360}deg) saturate(1.6)`}),
      under(g, c) {
        const k = ease(Math.min(1, c.t / 900)) * env(c), r = c.big ? 62 : 46;
        g.save(); g.globalAlpha *= env(c) * .85; g.lineWidth = c.big ? 4 : 3;
        RAIN.forEach((ink, i) => { g.strokeStyle = ink; g.beginPath(); g.ellipse(c.x, c.base, r - i * g.lineWidth, (r - i * g.lineWidth) * 1.25, 0, Math.PI, Math.PI + Math.PI * k); g.stroke(); });
        g.restore();
      },
      over(g, c) { if (c.big) { g.save(); g.globalAlpha *= env(c); sparkle(g, c, 10, 80, 70, RAIN); g.restore(); } },
    },
    e: {
      under: (g, c) => parade(g, c, false), over: (g, c) => parade(g, c, true),
    },
    t: {
      body: c => ({size: 1 + ease(env2(c, 700)) * (c.big ? 2 : 1.25)}),
      under(g, c) {
        const u = c.t / 700;
        if (u < 1.2) for (let i = 0; i < 12; i++) oval(g, c.x + (rnd(i) - .5) * 40 * (1 + u * 2), c.base - rnd(i + 5) * 6, 5 * (1.2 - u), 3 * (1.2 - u), "#ffffffaa");
        if (c.big) glow(g, c.x, c.base - 60, 90, "#ffe14a", env(c) * .55);
      },
    },
    l: {
      body(c) {
        const n = c.big ? 4 : 2, out = [], k = ease(env2(c, 600));
        for (let i = 1; i <= n; i++) for (const d of [-1, 1]) out.push({dx: d * i * (c.big ? 26 : 34) * k, dy: c.calm ? 0 : Math.abs(Math.sin(c.t / 220 + i)) * 5, alpha: k, flip: d < 0});
        return {clones: out};
      },
      over(g, c) { if (c.t < 500) for (let i = 0; i < 8; i++) star(g, c.x + (rnd(i) - .5) * 120 * c.t / 500, c.base - 20 - rnd(i * 3) * 30, 2, "#ffffff"); },
    },
    v: {
      over(g, c) {
        const k = env(c), word = (c.name || "").slice(0, 16);
        g.save();
        g.font = `900 ${c.big ? 17 : 14}px ui-rounded, Nunito, system-ui, sans-serif`;
        g.textAlign = "center"; g.textBaseline = "middle";
        const fit = Math.min(1, 150 / Math.max(1, g.measureText(word).width)), w = g.measureText(word).width * fit + 18, h = c.big ? 28 : 24, y = c.base - c.tall - 26;
        const x = c.x;
        g.globalAlpha *= k;
        glow(g, x, y, w * .75, c.big ? "#ffe14a" : "#ff8fc7", .5);
        box(g, x - w / 2 - 2, y - h / 2 - 2, Math.round(w) + 4, h + 4, "#1b1530"); box(g, x - w / 2, y - h / 2, Math.round(w), h, "#3a1f6b");
        const bulbs = Math.floor(w / 8);
        for (let i = 0; i <= bulbs; i++) for (const side of [-1, 1]) {
          const on = c.calm || (i + Math.floor(c.t / 180)) % 2 === 0;
          oval(g, x - w / 2 + i * w / bulbs, y + side * h / 2, 2, 2, on ? (c.big ? RAIN[i % 6] : "#ffe14a") : "#8a6a2a");
        }
        g.translate(x, y); g.scale(fit, fit);
        g.fillStyle = c.big ? RAIN[Math.floor(c.t / 250) % 6] : "#ff8fc7"; g.fillText(word, 0, 1.5);
        g.fillStyle = "#ffffff"; g.fillText(word, 0, 0);
        g.restore();
      },
    },
    w: {
      body: c => ({filter: "grayscale(1) sepia(1) hue-rotate(120deg) saturate(6) brightness(1.15)", alpha: c.calm ? .8 : .62 + Math.sin(c.t / 70) * .12 + (Math.floor(c.t / 130) % 9 === 0 ? -.25 : 0), dy: 3}),
      under(g, c) {
        const k = env(c);
        g.save(); g.globalAlpha *= k * .55;
        shape(g, [[c.x - 12, c.base + 3], [c.x + 12, c.base + 3], [c.x + 30, c.base - c.tall - 12], [c.x - 30, c.base - c.tall - 12]], "#35ffd833");
        ring(g, c.x, c.base + 2, 22, 5, "#35ffd8", 2); ring(g, c.x, c.base + 2, 15, 3.4, "#b8fff2", 1.2);
        g.restore();
      },
      over(g, c) {
        g.save(); g.globalAlpha *= env(c) * .8;
        g.font = "bold 8px monospace"; g.textAlign = "center";
        const n = c.big ? 22 : 12;
        for (let i = 0; i < n; i++) { const u = (c.t / 1600 + rnd(i)) % 1; g.globalAlpha = env(c) * (1 - u); g.fillStyle = i % 3 ? "#35ffd8" : "#ffffff"; g.fillText(rnd(i * 9 + c.seed) < .5 ? "0" : "1", c.x + (rnd(i * 3) - .5) * (c.big ? 100 : 64), c.base - u * (c.tall + 26)); }
        g.globalAlpha = env(c) * .28;
        for (let y = 0; y < c.tall; y += 3) box(g, c.x - 22, c.base - y - 2, 44, 1, "#06323a");
        g.restore();
      },
    },
    r: {
      body: c => ({hide: c.t > 250 && c.t < c.ms - 250}),
      over(g, c) {
        const in_ = c.t < 500 ? c.t / 500 : c.t > c.ms - 500 ? (c.ms - c.t) / 500 : 1;
        if (c.t > 250 && c.t < c.ms - 250) {
          const img = thing(c.seed + (c.big ? Math.floor(c.t / 1600) : 0)), hop = c.calm ? 0 : Math.max(0, Math.sin(c.t / 300)) * 4, w = img.width, h = img.height;
          oval(g, c.x, c.base + 1, w * .4, 3, "#1b153033");
          g.drawImage(img, Math.round(c.x - w / 2), Math.round(c.base - h - hop + 1));
          const ey = Math.round(c.base - h * .5 - hop), blink = c.t % 2600 < 130;
          for (const d of [-6, 3]) { box(g, c.x + d - 1, ey - 1, 6, blink ? 3 : 8, "#1b1530"); box(g, c.x + d, ey, 4, blink ? 1 : 6, "#ffffff"); if (!blink) box(g, c.x + d + (Math.sin(c.t / 700) > 0 ? 2 : 0), ey + 2, 2, 3, "#1b1530"); }
        }
        if (in_ < 1) for (let i = 0; i < 10; i++) oval(g, c.x + (rnd(i) - .5) * 60 * in_, c.base - rnd(i + 3) * 46, 9 * (1 - in_), 7 * (1 - in_), i % 2 ? "#ffffff" : "#e6d9ff");
      },
    },
    k: {
      under(g, c) {
        const n = c.big ? 4 : 2;
        for (let i = 0; i < n; i++) {
          const u = (c.t - i * 260) / 1300;
          if (u < 0 || u > 1) continue;
          g.save(); g.globalAlpha *= 1 - u;
          ring(g, c.x, c.base + 1, 10 + u * 150, 3 + u * 40, c.big ? RAIN[i + 1] : "#ffd93b", 5 * (1 - u) + 1); ring(g, c.x, c.base + 1, 6 + u * 140, 2 + u * 37, "#ffffff", 1.5);
          g.restore();
        }
      },
      body: c => ({squash: c.t < 250 ? .75 : 1}),
      over(g, c) { if (c.t < 700) for (let i = 0; i < 14; i++) { const a = rnd(i) * 7, u = c.t / 700; star(g, c.x + Math.cos(a) * 60 * u, c.base - 14 + Math.sin(a) * 30 * u, 3 * (1 - u) + 1, RAIN[i % 6]); } },
    },
    c: {
      body: c => ({squeeze: c.calm ? 1 : Math.cos(c.t / 90), dy: ease(env2(c, 900)) * 20}),
      under: (g, c) => wind(g, c, 0), over: (g, c) => wind(g, c, 1),
    },
    j: {
      over(g, c) {
        const n = c.big ? 70 : 34;
        for (let i = 0; i < n; i++) {
          const from = rnd(i + c.seed) * (c.ms - 1700), u = (c.t - from) / 1000;
          if (u < 0 || u > 1.6) continue;
          const x = c.x + (rnd(i * 5 + c.seed) - .5) * (c.big ? 190 : 120), land = c.base + (rnd(i * 11) - .4) * 14, img = snack(i + c.seed);
          const y = u < 1 ? -10 + (land + 10) * u * u : land - Math.sin(Math.min(1, (u - 1) / .4) * Math.PI) * 10;
          g.save(); g.globalAlpha *= Math.min(1, (1.6 - u) * 4);
          g.translate(x, y - img.height / 2); g.rotate(c.calm || u > 1 ? 0 : u * 5 * (i % 2 ? 1 : -1));
          g.drawImage(img, -img.width / 2, -img.height / 2); g.restore();
        }
      },
    },
    s: {
      body: c => ({filter: "grayscale(1) sepia(1) saturate(5) hue-rotate(-8deg) brightness(1.12)", dy: 14 * ease(env2(c, 500)), still: true}),
      under(g, c) {
        const k = ease(env2(c, 500)), w = c.big ? 30 : 25;
        if (c.big) { glow(g, c.x, c.base - 34, 70, "#ffe14a", env(c) * .7); g.save(); g.globalAlpha *= env(c) * .35; for (let i = 0; i < 10; i++) { const a = i * .628 + (c.calm ? 0 : c.t / 1800); shape(g, [[c.x, c.base - 34], [c.x + Math.cos(a) * 80, c.base - 34 + Math.sin(a) * 80], [c.x + Math.cos(a + .2) * 80, c.base - 34 + Math.sin(a + .2) * 80]], "#fff2a6"); } g.restore(); }
        const top = c.base - 14 * k;
        box(g, c.x - w, top, w * 2, 16 * k + 2, "#1b1530"); box(g, c.x - w + 1, top + 1, w * 2 - 2, 16 * k, "#c9a0f0"); box(g, c.x - w + 1, top + 1, w * 2 - 2, 3, "#efe0ff");
        if (k > .9) star(g, c.x, top + 9, 4, "#ffd93b");
      },
      over(g, c) { g.save(); g.globalAlpha *= env(c); sparkle(g, c, c.big ? 16 : 9, 56, 74, GOLD); g.restore(); },
    },
    n: {
      under: (g, c) => planets(g, c, false), over: (g, c) => planets(g, c, true),
    },
    u: {
      under(g, c) {
        const k = env(c), cols = c.big ? 9 : 5;
        g.save(); g.globalAlpha *= k;
        for (let r = 0; r < 3; r++) for (let i = 0; i < cols; i++) {
          const beat = c.calm ? 0 : Math.floor(c.t / 420), ink = RAIN[(i * 2 + r + beat) % 6], w = 17 + r * 2, x = c.x + (i - (cols - 1) / 2) * w, y = c.base - 8 + r * 7;
          shape(g, [[x - w / 2 + 1, y], [x + w / 2 - 1, y], [x + w / 2, y + 6], [x - w / 2, y + 6]], "#1b1530"); shape(g, [[x - w / 2 + 2, y + 1], [x + w / 2 - 2, y + 1], [x + w / 2 - 1.4, y + 5], [x - w / 2 + 1.4, y + 5]], ink);
        }
        const by = 26, bx = c.x;                // the ball
        g.strokeStyle = "#cfd6e8"; g.lineWidth = 1; g.beginPath(); g.moveTo(bx, 0); g.lineTo(bx, by - 9); g.stroke();
        oval(g, bx, by, 10, 10, "#1b1530"); oval(g, bx, by, 9, 9, "#b9c4e0");
        for (let i = 0; i < 12; i++) box(g, bx - 7 + (i % 4) * 4, by - 6 + Math.floor(i / 4) * 4, 3, 3, (c.calm ? i : i + Math.floor(c.t / 200)) % 3 ? "#e6ecfa" : RAIN[i % 6]);
        if (!c.calm) for (let i = 0; i < 6; i++) { const a = .5 + i * .42 + Math.sin(c.t / 900) * .25; g.globalAlpha = k * .22; shape(g, [[bx, by], [bx + Math.cos(a) * 150, by + Math.sin(a) * 150], [bx + Math.cos(a + .14) * 150, by + Math.sin(a + .14) * 150]], RAIN[i]); }
        g.restore();
      },
      over(g, c) {
        g.save();
        for (let i = 0; i < (c.big ? 9 : 5); i++) { const u = (c.t / 1500 + i / 5) % 1; g.globalAlpha = env(c) * (1 - u); const x = c.x + (rnd(i) - .5) * 90 + Math.sin(u * 8) * 5, y = c.base - 20 - u * 60, ink = RAIN[i % 6]; box(g, x, y - 8, 2, 9, "#1b1530"); box(g, x, y - 8, 5, 2, "#1b1530"); oval(g, x - 1, y + 1, 3, 2.2, ink); }
        g.restore();
      },
    },
    p: {
      under: (g, c) => letters(g, c, false), over: (g, c) => letters(g, c, true),
    },
    f: {
      under: (g, c) => cards(g, c, false), over: (g, c) => cards(g, c, true),
    },
    o: {
      under(g, c) { glow(g, c.x, c.base - 30, 64, c.big ? "#b98af0" : "#7ab8ff", env(c) * (.35 + .35 * flash(c))); },
      over: (g, c) => lightning(g, c),
    },
    y: {
      over: (g, c) => fountain(g, c),
    },
    z: {
      over: (g, c) => magnet(g, c),
    },
    q: {
      over: (g, c) => zips(g, c),
    },
    i: {
      under: (g, c) => balloons(g, c, false), over: (g, c) => balloons(g, c, true),
    },
    x: {
      under(g, c) { glow(g, c.x, 40, 90, c.big ? "#b98af0" : "#4aa8f0", env(c) * .35); },
      over: (g, c) => fireworks(g, c),
    },
    g: {
      under(g, c) { glow(g, c.x, c.base - 30, 60, c.big ? "#b98af0" : "#ff8f3f", env(c) * .6); },
      over(g, c) {
        const u = c.t / (c.ms - 600), img = dragon(c), k = c.big ? 4 : 3, w = img.width * k, h = img.height * k;
        if (u > 1) return;
        const swoop = u * 2 % 1, way = u < .5 ? 1 : -1, x = c.x + way * (-220 + swoop * 440), y = 24 + Math.sin(swoop * Math.PI) * (c.calm ? 10 : 34) - h / 2;
        for (let i = 0; i < 16; i++) { const bx = x - way * (w * .3 + i * 7), ink = c.big ? RAIN[i % 6] : ["#ff5f3a", "#ffb03a", "#ffe14a"][i % 3]; g.save(); g.globalAlpha *= 1 - i / 16; box(g, bx, y + h * .55 + Math.sin(c.t / 90 + i) * 5, 5, 5, ink); g.restore(); }
        g.save(); g.translate(x, y); g.scale(way, 1); g.imageSmoothingEnabled = false; g.drawImage(img, -w / 2, 0, w, h); g.restore();
        sparkle(g, c, c.big ? 14 : 8, 80, 70, c.big ? RAIN : ["#ffb03a", "#ffe14a", "#ffffff"]);
      },
    },
    // The chapters after 🏁 Big Challenge.
    wt: {
      under: (g, c) => bubbles(g, c, false), over: (g, c) => bubbles(g, c, true),
    },
    hp: {
      over(g, c) { const k = env(c); g.save(); g.globalAlpha = k; sparkle(g, c, c.big ? 30 : 18, c.big ? 170 : 120, 100, c.big ? RAIN : GOLD); g.restore(); },
    },
    df: {
      under: (g, c) => notes(g, c, false), over: (g, c) => notes(g, c, true),
    },
    gr: {
      over: (g, c) => pixelRain(g, c),
    },
    op: {
      over(g, c) {
        const k = env(c), pulse = c.calm ? 0 : Math.sin(c.t / 260) * 3;
        glow(g, c.x, c.base - 26, 52 + pulse, c.big ? "#ffd93b" : "#7ab8ff", k * .35);
        ring(g, c.x, c.base - 26, (34 + pulse) * k, (40 + pulse) * k, c.big ? "#ffd93b" : "#bfe3ff", 2);
        sparkle(g, c, 6, 70, 70, ["#ffffff", "#bfe3ff"]);
      },
    },
    gl: {
      under: (g, c) => loopStars(g, c, false), over: (g, c) => loopStars(g, c, true),
    },
    cl: {
      under: (g, c) => chicks(g, c, false), over: (g, c) => chicks(g, c, true),
    },
    pp: {
      under(g, c) { glow(g, c.x, c.base - 40, 80, c.big ? "#ffd93b" : "#b98af0", env(c) * .4); },
      over(g, c) {
        const k = ease(env(c)), n = c.big ? 9 : 7, top = c.base - 78;
        for (let i = 0; i < n; i++) {
          const a = Math.PI * (i / (n - 1)), x = c.x + Math.cos(a) * 18 * k, y = top - Math.sin(a) * 10 - (c.calm ? 0 : Math.sin(c.t / 300 + i) * 2);
          g.save(); g.globalAlpha = k; star(g, x, y, i % 2 ? 2 : 3, c.big ? RAIN[i % 6] : GOLD[i % 3]); g.restore();
        }
        if (c.big) fireworks(g, c);
      },
    },
  };
  // 🫧 bubbles drift up round the pal and pop at the top
  function bubbles(g, c, front) {
    const n = c.big ? 16 : 10, k = env(c);
    g.save();
    for (let i = 0; i < n; i++) {
      if ((i % 2 === 0) !== front) continue;
      const rise = ((c.calm ? .3 : 1) * c.t / 2600 + rnd(i * 5 + c.seed)) % 1, r = 3 + rnd(i * 7) * (c.big ? 6 : 4);
      const x = c.x + (rnd(i * 11 + c.seed) - .5) * (c.big ? 180 : 120) + Math.sin(c.t / 500 + i) * 5, y = c.base - rise * (c.base + 20);
      g.globalAlpha = k * Math.min(1, (1 - rise) * 5) * .9;
      ring(g, x, y, r, r, c.big ? RAIN[i % 6] : "#bfe3ff", 1.5); oval(g, x - r / 3, y - r / 3, r / 4, r / 4, "#ffffff");
    }
    g.restore();
  }
  // 🎵 music notes go round the pal, bobbing up and down
  function notes(g, c, front) {
    const n = c.big ? 8 : 5, k = ease(env2(c, 600));
    g.save(); g.font = `900 ${c.big ? 18 : 15}px ui-rounded, Nunito, system-ui, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle";
    for (let i = 0; i < n; i++) {
      const a = (c.calm ? .25 : 1) * c.t / 700 + i * Math.PI * 2 / n, near = Math.sin(a) >= 0;
      if (near !== front) continue;
      const x = c.x + Math.cos(a) * 46 * k, y = c.base - 30 + Math.sin(a) * 10 - Math.sin(c.t / 260 + i) * 6 * (c.calm ? 0 : 1), mark = i % 2 ? "♪" : "♫";
      g.globalAlpha = k * (near ? 1 : .6);
      g.fillStyle = "#1b1530"; for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) g.fillText(mark, x + dx, y + dy);
      g.fillStyle = c.big ? RAIN[i % 6] : ["#ff8fc7", "#7ab8ff", "#ffd93b"][i % 3]; g.fillText(mark, x, y);
    }
    g.restore();
  }
  // 🟩 little squares fall like rain round the pal, in rows, the way a grid fills up
  function pixelRain(g, c) {
    const n = c.big ? 36 : 22, life = c.calm ? 2600 : 1300, k = env(c);
    g.save();
    for (let i = 0; i < n; i++) {
      const at = c.t + i * life / n, round = Math.floor(at / life), u = at % life / life;
      const x = c.x + Math.round((rnd(i * 17 + round * 5 + c.seed) - .5) * (c.big ? 20 : 14)) * 8, y = -10 + u * (c.base + 14);
      g.globalAlpha = k * Math.min(1, (1 - u) * 4);
      box(g, x - 1, y - 1, 7, 7, "#1b1530"); box(g, x, y, 5, 5, c.big ? RAIN[(i + round) % 6] : ["#4fd08a", "#7be0a2", "#2fb56f"][i % 3]);
    }
    g.restore();
  }
  // 💫 stars fly a loop-the-loop round the pal
  function loopStars(g, c, front) {
    const n = c.big ? 10 : 6, k = ease(env2(c, 600));
    g.save();
    for (let i = 0; i < n; i++) {
      const a = (c.calm ? .3 : 1) * c.t / 420 + i * Math.PI * 2 / n, near = Math.sin(a * 2) >= 0;
      if (near !== front) continue;
      const x = c.x + Math.sin(a) * 50 * k, y = c.base - 32 + Math.sin(a * 2) * 22 * k;
      g.globalAlpha = k * (near ? 1 : .55);
      star(g, x, y, near ? 3 : 2, c.big ? RAIN[i % 6] : GOLD[i % 3]);
    }
    g.restore();
  }
  // 🐣 little chicks hop in a ring round the pal
  function chicks(g, c, front) {
    const n = c.big ? 7 : 4, k = ease(env2(c, 600));
    g.save();
    for (let i = 0; i < n; i++) {
      const a = (c.calm ? .2 : .6) * c.t / 1000 + i * Math.PI * 2 / n, near = Math.sin(a) >= 0;
      if (near !== front) continue;
      const hop = c.calm ? 0 : Math.abs(Math.sin(c.t / 220 + i * 1.7)) * 8, x = c.x + Math.cos(a) * 52 * k, y = c.base - 4 + Math.sin(a) * 8 - hop;
      g.globalAlpha = k;
      oval(g, x, y, 7, 6, "#1b1530"); oval(g, x, y, 6, 5, "#ffe14a"); oval(g, x + (Math.cos(a) > 0 ? 3 : -3), y - 3, 3.5, 3, "#ffe14a");
      box(g, x + (Math.cos(a) > 0 ? 4 : -5), y - 4, 1, 1, "#1b1530"); box(g, x + (Math.cos(a) > 0 ? 6 : -8), y - 3, 2, 1, "#ff8f3f");
    }
    g.restore();
  }
  function env2(c, ms) { return Math.max(0, Math.min(1, c.t / ms, (c.ms - c.t) / ms)); }
  function bounce(c) { const each = c.big ? 900 : 760, n = Math.floor(c.t / each); return {n, p: c.t % each / each}; }
  function parade(g, c, front) {
    const kinds = typeof PalStage === "undefined" ? [] : Object.keys(PalStage.PET_ART), n = c.big ? 9 : 5;
    for (let i = 0; i < n; i++) {
      const a = (c.calm ? .25 : 1) * c.t / 750 + i * Math.PI * 2 / n, near = Math.sin(a) >= 0;
      if (near !== front || !kinds.length) continue;
      const img = PalStage.petPicture(kinds[(i * 3 + c.seed) % kinds.length], 2), x = c.x + Math.cos(a) * (c.big ? 62 : 46), y = c.base + Math.sin(a) * 9 + (near ? 4 : -2) - (c.calm ? 0 : Math.abs(Math.sin(c.t / 110 + i)) * 6);
      if (!img) continue;
      g.save(); g.globalAlpha *= env(c); g.translate(Math.round(x), Math.round(y)); g.scale(Math.sin(a) > 0 ? -1 : 1, 1); g.drawImage(img, -img.width / 2, -img.height); g.restore();
    }
  }
  function wind(g, c, front) {
    const k = ease(env2(c, 900)), n = c.big ? 15 : 11, high = c.tall + (c.big ? 60 : 34);
    g.save(); g.globalAlpha *= k * .9;
    for (let i = 0; i < n; i++) {
      const u = i / (n - 1), y = c.base - u * high, r = 8 + u * (c.big ? 46 : 30), sway = c.calm ? 0 : Math.sin(c.t / 220 + u * 5) * 5 * u, spin = (c.calm ? 0 : c.t / 110) + u * 6;
      g.strokeStyle = c.big ? RAIN[(i + Math.floor(c.t / 200)) % 6] : ["#e8f1ff", "#b9cdf0", "#ffffff"][i % 3]; g.lineWidth = 2.6;
      g.beginPath(); g.ellipse(c.x + sway, y, r, 3 + u * 5, 0, front ? 0 : Math.PI, front ? Math.PI : Math.PI * 2); g.stroke();
      const d = Math.cos(spin) * r, z = Math.sin(spin) >= 0;
      if (z === !!front) box(g, c.x + sway + d, y - 2, 4, 3, ["#8fca6a", "#d9a06a", "#ff8fc7"][i % 3]);
    }
    g.restore();
  }
  function planets(g, c, front) {
    const list = [["#ff8f3f", 6, 0], ["#4aa8f0", 5, 0], ["#ffd9a0", 7, 1], ["#a06ff0", 5, 0], ["#4fd08a", 6, 0], ["#ff7fc8", 5, 1], ["#ffe14a", 4, 0]].slice(0, c.big ? 7 : 4), k = ease(env2(c, 900));
    g.save(); g.globalAlpha *= k;
    if (!front) { ring(g, c.x, c.base - 26, 52 * k, 14 * k, "#ffffff55", 1); if (c.big) ring(g, c.x, c.base - 26, 72 * k, 22 * k, "#ffffff44", 1); for (let i = 0; i < 14; i++) star(g, c.x + (rnd(i) - .5) * 150, c.base - rnd(i * 3) * 100, c.calm || Math.sin(c.t / 300 + i) > 0 ? 1 : 0, "#ffffff"); }
    list.forEach(([ink, r, ringed], i) => {
      const a = (c.calm ? .3 : 1) * c.t / 800 + i * Math.PI * 2 / list.length, near = Math.sin(a) >= 0;
      if (near !== front) return;
      const wide = (c.big && i % 2 ? 72 : 52) * k, x = c.x + Math.cos(a) * wide, y = c.base - 26 + Math.sin(a) * wide * .28, s = r * (near ? 1.25 : .8);
      oval(g, x, y, s + 1, s + 1, "#1b1530"); oval(g, x, y, s, s, ink); oval(g, x - s * .3, y - s * .35, s * .35, s * .3, "#ffffff88");
      if (ringed) ring(g, x, y, s * 1.7, s * .45, "#fff2d0", 1.6);
    });
    g.restore();
  }
  function cards(g, c, front) {        // 🃏 fact cards fly out of a deck and spin round the pal, then fly back
    const n = c.big ? 8 : 5, k = ease(env2(c, 700)), SUIT = ["#e8294f", "#1b1530", "#e8294f", "#1b1530"];
    g.save(); g.globalAlpha *= Math.min(1, k * 1.5);
    for (let i = 0; i < n; i++) {
      const a = (c.calm ? .35 : 1.1) * c.t / 700 + i * Math.PI * 2 / n, near = Math.sin(a) >= 0;
      if (near !== front) continue;
      const wide = (c.big && i % 2 ? 74 : 56) * k, x = c.x + Math.cos(a) * wide, y = c.base - 30 + Math.sin(a) * wide * .3 - (c.calm ? 0 : Math.sin(c.t / 260 + i) * 4);
      const turn = c.calm ? 1 : Math.abs(Math.cos(c.t / 380 + i)), w = Math.max(1.5, 9 * turn * (near ? 1.15 : .85)), h = 13 * (near ? 1.15 : .85);
      box(g, x - w - 1, y - h - 1, w * 2 + 2, h * 2 + 2, "#1b1530");
      box(g, x - w, y - h, w * 2, h * 2, turn > .35 ? "#ffffff" : "#7ab8ff");
      if (turn > .35) { const ink = c.big ? RAIN[i % 6] : SUIT[i % 4]; star(g, x, y, 2, ink); box(g, x - w + 2, y - h + 2, 2, 2, ink); box(g, x + w - 4, y + h - 4, 2, 2, ink); }
    }
    g.restore();
  }
  // ⚡ jagged bolts strike down round the pal, a new one every few beats, in calm mode a slow soft glow only
  function flash(c) { return c.calm ? .5 : Math.max(0, 1 - (c.t % 650) / 300); }      // about 1.5 flashes a second, well under 3
  function lightning(g, c) {
    if (c.calm || env(c) < .2) return;
    const beat = Math.floor(c.t / 650), k = flash(c), bolts = c.big ? 3 : 2;
    if (k <= 0) return;
    g.save(); g.globalAlpha *= k;
    for (let b = 0; b < bolts; b++) {
      const r = n => rnd(beat * 17 + b * 5 + n + c.seed), x0 = c.x + (r(1) - .5) * (c.big ? 150 : 110);
      let x = x0, y = 0;
      const pts = [[x, y]];
      while (y < c.base - 34) { y += 9 + r(pts.length) * 10; x += (r(pts.length + 9) - .5) * 18; pts.push([x, Math.min(y, c.base - 34)]); }
      for (const [w, ink] of [[5, "#1b1530"], [3, c.big ? RAIN[(beat + b) % 6] : "#ffe14a"], [1, "#ffffff"]]) {
        g.strokeStyle = ink; g.lineWidth = w; g.lineJoin = "miter"; g.beginPath(); pts.forEach(([px, py], i) => i ? g.lineTo(px, py) : g.moveTo(px, py)); g.stroke();
      }
    }
    g.restore();
  }
  // 🧲 stars zoom in from all round to the pal, each on its own loop, and pop as they land
  function magnet(g, c) {
    const n = c.big ? 34 : 22, life = c.calm ? 2600 : 1300, k = env2(c, 500);
    glow(g, c.x, c.base - 30, 46, c.big ? "#ff8fc7" : "#ffe14a", k * .45);
    g.save();
    for (let i = 0; i < n; i++) {
      const round = Math.floor((c.t + i * life / n) / life), u = (c.t + i * life / n) % life / life;
      const a = rnd(i * 17 + round * 5 + c.seed) * Math.PI * 2, far = (c.big ? 150 : 110) * (.8 + rnd(i + round * 3) * .4);
      const pull = u * u, x = c.x + Math.cos(a) * far * (1 - pull), y = c.base - 30 + Math.sin(a) * far * .45 * (1 - pull);
      g.globalAlpha = k * Math.min(1, u * 6);
      star(g, x, y, u > .85 ? 5 : 3, c.big ? RAIN[i % 6] : ["#ffd93b", "#ffffff", "#ff5fa2"][i % 3]);
    }
    g.restore();
  }
  // 🌠 stars zip across past the pal, each with a fading tail, on their own loops
  function zips(g, c) {
    const n = c.big ? 14 : 8, life = c.calm ? 2400 : 1100, k = env(c);
    g.save();
    for (let i = 0; i < n; i++) {
      const u = (c.t + i * life / n) % life / life, way = i % 2 ? 1 : -1, y = c.base - 10 - rnd(i * 7 + c.seed) * 90;
      const x = c.x + way * (-170 + u * 340), ink = c.big ? RAIN[i % 6] : GOLD[i % 3];
      for (let j = 0; j < 8; j++) { g.globalAlpha = k * (1 - j / 8) * .7; box(g, x - way * j * 6, y + j * .6, 5, 2, ink); }
      g.globalAlpha = k; star(g, x, y, 3, ink);
    }
    g.restore();
  }
  // 🎈 balloons on strings float up round the pal; the front ones are drawn over it
  function balloons(g, c, front) {
    const n = c.big ? 12 : 7, k = env(c);
    g.save();
    for (let i = 0; i < n; i++) {
      if ((i % 2 === 0) !== front) continue;
      const rise = ((c.calm ? .35 : 1) * c.t / 3200 + rnd(i + c.seed)) % 1, x = c.x + (rnd(i * 3 + c.seed) - .5) * (c.big ? 200 : 130) + Math.sin(c.t / 600 + i) * 4;
      const y = c.base + 10 - rise * (c.base + 40), ink = RAIN[(i + c.seed) % 6];
      g.globalAlpha = k * Math.min(1, (1 - rise) * 4);
      g.strokeStyle = "#ffffff"; g.lineWidth = 1; g.beginPath(); g.moveTo(x, y + 9); g.lineTo(x + Math.sin(c.t / 300 + i) * 2, y + 24); g.stroke();
      oval(g, x, y, 8, 10, "#1b1530"); oval(g, x, y, 7, 9, ink); oval(g, x - 3, y - 4, 2, 3, "#ffffff");
      shape(g, [[x - 2, y + 9], [x + 2, y + 9], [x, y + 12]], ink);
    }
    g.restore();
  }
  // 🎆 rockets go up over the pal and burst into rings of stars
  function fireworks(g, c) {
    const n = c.big ? 5 : 3, life = c.calm ? 3000 : 1600, k = env(c);
    g.save();
    for (let i = 0; i < n; i++) {
      const at = c.t + i * life / n, round = Math.floor(at / life), u = at % life / life;
      const x = c.x + (rnd(i * 13 + round * 7 + c.seed) - .5) * (c.big ? 220 : 150), top = 20 + rnd(i * 5 + round * 3) * 50, ink = RAIN[(i + round) % 6];
      if (u < .35) { g.globalAlpha = k; box(g, x, c.base - (c.base - top) * u / .35, 2, 5, "#fff2a6"); continue; }
      const b = (u - .35) / .65, r = (c.big ? 46 : 32) * ease(Math.min(1, b * 1.6));
      g.globalAlpha = k * (1 - b);
      for (let j = 0; j < 12; j++) { const a = j * Math.PI / 6; star(g, x + Math.cos(a) * r, top + Math.sin(a) * r + b * 10, b < .5 ? 2 : 1, j % 2 ? ink : "#ffffff"); }
    }
    g.restore();
  }
  function fountain(g, c) {          // ⛲ digits shoot up out of the pal and fall back down, like a fountain
    const n = c.big ? 30 : 18, life = c.calm ? 2600 : 1400, k = env2(c, 500);      // always n in the air, each on its own loop
    g.save(); g.font = `900 ${c.big ? 16 : 14}px ui-rounded, Nunito, system-ui, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle";
    for (let i = 0; i < n; i++) {
      const round = Math.floor((c.t + i * life / n) / life), u = (c.t + i * life / n) % life / life, r = rnd(i * 31 + round * 7 + c.seed);
      const side = (r - .5) * (c.big ? 160 : 110), up = (c.big ? 110 : 80) * (.7 + rnd(i * 3 + round) * .5);
      const x = c.x + side * u, y = c.base - 30 - up * 4 * u * (1 - u), digit = String(Math.floor(rnd(i * 13 + round) * 10));
      g.globalAlpha = k * Math.min(1, (1 - u) * 4, u * 8);
      g.fillStyle = "#1b1530"; for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) g.fillText(digit, x + dx, y + dy);
      g.fillStyle = c.big ? RAIN[i % 6] : ["#5bf08b", "#7ab8ff", "#ffd93b"][i % 3]; g.fillText(digit, x, y);
    }
    g.restore();
  }
  function letters(g, c, front) {
    const word = c.big ? "PYTHONRULESFOREVER" : "PYTHON", n = word.length, k = ease(env2(c, 700));
    g.save(); g.font = `900 ${c.big ? 15 : 14}px ui-rounded, Nunito, system-ui, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle";
    for (let i = 0; i < n; i++) {
      const a = (c.calm ? .25 : 1) * c.t / 620 + i * Math.PI * 2 / (c.big ? 6 : n), near = Math.sin(a) >= 0;
      if (near !== front) continue;
      const row = c.big ? Math.floor(i / 6) : 0, x = c.x + Math.cos(a) * (42 + row * 12) * k, y = c.base - 18 - row * 22 + Math.sin(a) * 9 - (c.big ? 0 : 8 + Math.sin(c.t / 500 + i) * 8 * (c.calm ? 0 : 1));
      g.globalAlpha = k * (near ? 1 : .6);
      g.fillStyle = "#1b1530"; for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) g.fillText(word[i], x + dx, y + dy);
      g.fillStyle = RAIN[i % 6]; g.fillText(word[i], x, y);
    }
    g.restore();
  }
  const dragon = c => PalItems.ride(c.big ? "gemdragon" : "dragonride", c.calm ? 0 : Math.floor(c.t / 150) % Math.max(1, (PalItems.RIDES[c.big ? "gemdragon" : "dragonride"] || {}).frames || 1));

  const SOUND = {a: "tada", h: "whoosh", b: "boing", m: "chime", d: "chime", e: "yay", t: "roar", l: "pop", v: "fanfare", w: "blip", r: "pop", k: "drum", c: "whoosh", j: "eat", s: "jackpot", n: "chime", u: "party", p: "ding", g: "roar", f: "pop", y: "chime", o: "whoosh", z: "ding", q: "whoosh", i: "yay", x: "fanfare",
                 wt: "pop", hp: "chime", df: "party", gr: "ding", op: "whoosh", gl: "boing", cl: "yay", pp: "fanfare"};
  const MOVE = {a: "cheer", v: "cheer", l: "dance", u: "dance", d: "dance", g: "cheer", j: "cheer", m: "cheer"};     // what the pal does as it starts
  /** Draws `pal` (a function that paints it at its spot) with a trick on it. */
  function draw(g, key, c, pal) {
    const s = SPELLS[key];
    if (!s) { pal(); return; }
    const b = s.body ? s.body(c) : {};
    if (c.big) { const k = env(c); ring(g, c.x, c.base + 1, 24 * k, 6 * k, "#ffd93b", 2); }
    if (s.under) { g.save(); s.under(g, c); g.restore(); }
    const one = (dx, dy, alpha, flip) => {
      g.save();
      g.translate(c.x + dx, c.base - (b.dy || 0) - dy);
      if (b.tilt) g.rotate(b.tilt);
      const size = b.size || 1, squash = b.squash || 1;
      g.scale(size * (b.squeeze == null ? 1 : Math.abs(b.squeeze) < .15 ? .15 : b.squeeze) * (flip ? -1 : 1) / Math.sqrt(squash), size * squash);
      g.translate(-c.x, -c.base);
      if (b.filter) g.filter = b.filter;
      g.globalAlpha *= (b.alpha == null ? 1 : b.alpha) * alpha;
      pal();
      g.restore();
    };
    if (!b.hide) { for (const k of b.clones || []) one(k.dx, k.dy, k.alpha, k.flip); one(0, 0, 1, false); }
    if (s.over) { g.save(); s.over(g, c); g.restore(); }
    if (c.big) { g.save(); g.globalAlpha *= env(c); sparkle(g, c, 6, 64, 64, GOLD); g.restore(); }
  }
  // 🧰 The treasure chest on the Missions map, as a picture's address.
  const CHEST = [["...kkkkkkkkkkkk...", "..kbbbbbbbbbbbbk..", ".kbdddddddddddbbk.", "kbddddyyyyyyddddbk", "kbddddykkkkyddddbk", "kkkkkkykyykykkkkkk", "kyyyyyykyykyyyyyyk", "kkkkkkykkkkykkkkkk", "kboooooyyyyooooobk", "kboooooooooooooobk", "kbowwoooooooowwobk", "kboooooooooooooobk", "kbyyyyyyyyyyyyyybk", ".kkkkkkkkkkkkkkkk."], {k: "#3a1f12", b: "#8a4f2d", d: "#c9803a", o: "#b9683a", y: "#ffd93b", w: "#d9965a"}];
  const chest = () => keep("chesturl", () => rows(...CHEST, 6).toDataURL());
  return {SPELLS, chest, draw, SOUND, MOVE, snack, thing};
})();

if (typeof module !== "undefined") module.exports = PalMagic;
