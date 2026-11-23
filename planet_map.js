// Strange Planet's map, drawn the same on the student page and the class
// screens: the ground, rock and craters of each zone, and the things lying on
// it (samples, crystals, gifts, flags, keys, gates, belts, boulders, paint).
// Needs planet_render.js (hash, roundRect, WORLDS) and CALM defined.

// Halloween night's zones: their own ground, never a garage map look.
const SPOOKY_ZONES = ["street", "hollow", "woods"];
function spooky(zone) { return SPOOKY_ZONES.includes(zone); }

// ---- Seeded noise, so every square's texture is the same on every redraw -------
function shade(hex, f) {
  const n = parseInt(hex.slice(1), 16);
  const ch = s => Math.max(0, Math.min(255, Math.round(((n >> s) & 255) * f)));
  return `rgb(${ch(16)},${ch(8)},${ch(0)})`;
}

// ---- What each zone's ground looks like -------------------------------------------
const GROUND = {
  practice: {ground: "#6f9a4f", rock: "#3d5a2e", bed: "#1a2a14"},
  garden: {ground: "#8a9b52", rock: "#56603a", bed: "#20240f"},
  rink: {ground: "#7f8fa8", rock: "#44506a", bed: "#1c2230"},
  lookout: {ground: "#5f9a8a", rock: "#2f5249", bed: "#14241f"},
  forks: {ground: "#b39a62", rock: "#5e4c2c", bed: "#272012"},
  lane: {ground: "#b58aa0", rock: "#5d3a52", bed: "#241520"},
  radio: {ground: "#8f86b8", rock: "#453d6b", bed: "#1c1833"},
  breezy: {ground: "#86b48c", rock: "#3f6650", bed: "#16281f"},
  kite: {ground: "#7fa9c4", rock: "#3a5a74", bed: "#142330"},
  landing: {ground: "#b5683f", rock: "#5a3125", bed: "#2e1912"},
  ice: {ground: "#8e7f93", rock: "#4b4157", bed: "#231d2b"},
  wind: {ground: "#c39457", rock: "#6a4628", bed: "#2f2014"},
  crumble: {ground: "#8f7c70", rock: "#4b3f3a", bed: "#211b19"},
  solar: {ground: "#d0a868", rock: "#76552f", bed: "#2d2112"},
  portals: {ground: "#716a8c", rock: "#3c3655", bed: "#1a1729"},
  signal: {ground: "#a8936a", rock: "#5b4a33", bed: "#272016"},
  hops: {ground: "#9a8a9e", rock: "#4e4258", bed: "#211a26"},
  belts: {ground: "#8d8f94", rock: "#46484f", bed: "#1b1c21"},
  drill: {ground: "#b8946a", rock: "#5e4632", bed: "#2a1d12"},
  gates: {ground: "#8a9a86", rock: "#424d43", bed: "#1a201b"},
  relay: {ground: "#b08a72", rock: "#5a4335", bed: "#281c15"},
  push: {ground: "#a08f7d", rock: "#4f4339", bed: "#231c16"},
  laser: {ground: "#7f7a96", rock: "#3e3a52", bed: "#191726"},
  cargo: {ground: "#9aa07e", rock: "#4a4f3a", bed: "#1e2117"},
  tour: {ground: "#a7866a", rock: "#53402f", bed: "#241b13"},
  uncharted: {ground: "#7d8c84", rock: "#3d4945", bed: "#18201d"},
  // 🚀 Star Voyage. Paint Planet is a pale canvas, so the paint stands out.
  paint: {ground: "#d9d0e6", rock: "#6d5b8f", bed: "#251c3a", seam: "rgba(90,70,120,.14)",
          grit: ["rgba(120,90,160,.12)", "rgba(255,255,255,.25)"], stars: "rgba(255,216,74,.6)"},
  murals: {ground: "#c9d3dc", rock: "#4f6070", bed: "#18212a", seam: "rgba(60,80,100,.16)",
           grit: ["rgba(60,80,100,.12)", "rgba(255,255,255,.28)"], stars: "rgba(94,230,255,.5)"},
  zoo: {ground: "#d6e4c8", rock: "#5d7a4a", bed: "#1b2616", seam: "rgba(70,100,60,.14)",
        grit: ["rgba(70,100,60,.12)", "rgba(255,255,255,.3)"], stars: "rgba(255,216,74,.5)"},
  studio: {ground: "#e3dccf", rock: "#7a5a46", bed: "#2b1f1a", seam: "rgba(110,80,60,.14)",
           grit: ["rgba(120,90,70,.12)", "rgba(255,255,255,.3)"], stars: "rgba(255,138,216,.5)"},
  // Halloween night: moonlit streets, then a dark hollow.
  street: {ground: "#4b4060", rock: "#231b33", bed: "#0e0a18", edge: "#ff9a3c", rim: "#ff9a3c",
           grit: ["rgba(255,154,60,.22)", "rgba(10,6,20,.3)"], stars: "rgba(255,210,150,.55)"},
  hollow: {ground: "#33402f", rock: "#191c22", bed: "#07080c", edge: "#9cff6b", rim: "#b98cff",
           grit: ["rgba(156,255,107,.2)", "rgba(10,6,20,.35)"], stars: "rgba(185,140,255,.6)"},
  woods: {ground: "#2e3a3c", rock: "#121a17", bed: "#06090a", edge: "#c08cff", rim: "#7dff5a",
          grit: ["rgba(125,255,90,.18)", "rgba(192,140,255,.22)", "rgba(6,9,10,.35)"], stars: "rgba(192,140,255,.6)"},
};
const GRIT = ["rgba(30,10,20,.14)", "rgba(255,240,220,.10)"];
// `world` is the map look from the garage; the student page leaves it out and
// gets its own `look`, the class screens pass the look of whoever is driving.
function palette(zone, world = look.world) { return (spooky(zone) ? null : WORLDS[world]) || GROUND[zone] || GROUND.landing; }
// One square as a 4 by 4 of blocks, each a slightly different shade.
function blocks(g, x, y, cell, r, c, color, spread) {
  const w = cell / 4;
  for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) {
    g.fillStyle = shade(color, 1 - spread / 2 + hash(r * 4 + j, c * 4 + i, 77) * spread);
    g.fillRect(x + i * w, y + j * w, w + .5, w + .5);
  }
}

// The planet's still parts, drawn once per map and size: ground, rock, ice,
// craters, sunny ground, pads and the lander.
// A few kept, so a class screen showing several maps at once doesn't redraw them all every frame.
const terrainCache = new Map();
function terrain(map, zone, cell, world = look.world) {
  const key = `${zone}|${world}|${cell}|${map.join("/")}`;
  if (terrainCache.has(key)) return terrainCache.get(key);
  const pal = palette(zone, world), grit = pal.grit || GRIT;
  const rows = map.length, cols = map[0].length;
  const cv = document.createElement("canvas");
  cv.width = cols * cell; cv.height = rows * cell;
  const g = cv.getContext("2d");
  const at = (r, c) => (map[r] && map[r][c]) || "#";
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    const ch = at(r, c), x = c * cell, y = r * cell;
    // Ground everywhere first, each square a little different.
    if (pal.pixel) blocks(g, x, y, cell, r, c, pal.ground, .25);
    else {
      g.fillStyle = shade(pal.ground, .93 + hash(r, c) * .12);
      g.fillRect(x, y, cell, cell);
      for (let k = 0; k < 5; k++) {   // grit
        g.fillStyle = grit[Math.floor(hash(r, c, k + 9) * grit.length)];
        const s = 1 + hash(r, c, k + 20) * cell * .07;
        g.fillRect(x + hash(r, c, k + 1) * cell, y + hash(r, c, k + 5) * cell, s, s);
      }
    }
    const [iceLight, iceDark] = pal.ice || ["#d8f1fb", "#8cc4dc"];
    if (ch === "~" && pal.pixel) {
      blocks(g, x, y, cell, r, c, iceDark, .3);
      g.fillStyle = iceLight; g.fillRect(x + cell / 4, y + cell / 4, cell / 4, cell / 4); g.fillRect(x + cell / 2, y + cell / 2, cell / 4, cell / 4);
    } else if (ch === "~") {
      const grad = g.createLinearGradient(x, y, x + cell, y + cell);
      grad.addColorStop(0, iceLight); grad.addColorStop(1, iceDark);
      g.fillStyle = grad; g.fillRect(x, y, cell, cell);
      g.strokeStyle = "rgba(255,255,255,.65)"; g.lineWidth = Math.max(1, cell / 18);
      g.beginPath();
      const o = hash(r, c, 3) * cell * .3;
      g.moveTo(x + cell * .15 + o, y + cell * .78); g.lineTo(x + cell * .5 + o, y + cell * .3);
      g.moveTo(x + cell * .45 + o * .5, y + cell * .9); g.lineTo(x + cell * .7 + o * .5, y + cell * .55);
      g.stroke();
    } else if (ch === "+") {
      g.fillStyle = "rgba(255,214,120,.38)"; g.fillRect(x, y, cell, cell);
    } else if (ch === "O") {
      const cx = x + cell / 2, cy = y + cell / 2;
      const grad = g.createRadialGradient(cx - cell * .08, cy - cell * .08, cell * .05, cx, cy, cell * .46);
      grad.addColorStop(0, "#07040a"); grad.addColorStop(.7, "#1d1016"); grad.addColorStop(1, "rgba(0,0,0,0)");
      g.fillStyle = grad; g.beginPath(); g.arc(cx, cy, cell * .46, 0, 7); g.fill();
      g.strokeStyle = pal.rim || "rgba(255,230,210,.28)"; g.lineWidth = Math.max(1, cell / 12);
      g.beginPath(); g.arc(cx, cy, cell * .42, Math.PI * .15, Math.PI * .95); g.stroke();
    }
  }
  // Tile seams on open ground, faint, so squares can be counted.
  g.strokeStyle = pal.seam || "rgba(40,14,22,.16)"; g.lineWidth = 1;
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    if (at(r, c) !== "#") g.strokeRect(c * cell + .5, r * cell + .5, cell - 1, cell - 1);
  }
  // Rock: a dark plateau that melts into the bedrock around the map, with a
  // lit lip and a cast shadow wherever it meets open ground.
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    if (at(r, c) !== "#") continue;
    const x = c * cell, y = r * cell;
    if (at(r + 1, c) !== "#") { g.fillStyle = "rgba(10,4,12,.34)"; g.fillRect(x, y + cell, cell, cell * .2); }
    if (at(r, c + 1) !== "#") { g.fillStyle = "rgba(10,4,12,.24)"; g.fillRect(x + cell, y, cell * .14, cell); }
  }
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    if (at(r, c) !== "#") continue;
    const x = c * cell, y = r * cell;
    if (pal.pixel) { blocks(g, x, y, cell, r, c, pal.rock, .45); continue; }
    g.fillStyle = shade(pal.rock, .62 + hash(r, c, 2) * .08);
    g.fillRect(x, y, cell + .5, cell + .5);
    if (hash(r, c, 29) < .55) {
      const bx = x + cell * (.3 + hash(r, c, 30) * .4), by = y + cell * (.3 + hash(r, c, 33) * .4);
      const br = cell * (.12 + hash(r, c, 36) * .12);
      g.fillStyle = shade(pal.rock, .82 + hash(r, c, 4) * .14);
      g.beginPath();
      for (let a = 0; a < 7; a++) {
        const ang = a / 7 * Math.PI * 2, rr = br * (.75 + hash(r, c, a + 40) * .35);
        const px = bx + Math.cos(ang) * rr, py = by + Math.sin(ang) * rr;
        a ? g.lineTo(px, py) : g.moveTo(px, py);
      }
      g.fill();
      g.fillStyle = "rgba(255,240,225,.08)";
      g.beginPath(); g.arc(bx - br * .3, by - br * .3, br * .4, 0, 7); g.fill();
    }
  }
  g.strokeStyle = pal.edge || shade(pal.rock, 1.35); g.lineWidth = Math.max(1.5, cell * .06); g.lineCap = "round";
  g.beginPath();
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    if (at(r, c) !== "#") continue;
    const x = c * cell, y = r * cell, k = g.lineWidth / 2;
    if (r + 1 < rows && at(r + 1, c) !== "#") { g.moveTo(x, y + cell - k); g.lineTo(x + cell, y + cell - k); }
    if (r > 0 && at(r - 1, c) !== "#") { g.moveTo(x, y + k); g.lineTo(x + cell, y + k); }
    if (c + 1 < cols && at(r, c + 1) !== "#") { g.moveTo(x + cell - k, y); g.lineTo(x + cell - k, y + cell); }
    if (c > 0 && at(r, c - 1) !== "#") { g.moveTo(x + k, y); g.lineTo(x + k, y + cell); }
  }
  g.stroke();
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    const ch = at(r, c), x = c * cell, y = r * cell, cx = x + cell / 2, cy = y + cell / 2;
    if (ch === "P") {   // a pad: metal disc, glow drawn live
      g.fillStyle = "#4a4466"; g.beginPath(); g.arc(cx, cy, cell * .4, 0, 7); g.fill();
      g.strokeStyle = "#8c80c0"; g.lineWidth = Math.max(1, cell / 16);
      g.beginPath(); g.arc(cx, cy, cell * .4, 0, 7); g.stroke();
      g.beginPath(); g.arc(cx, cy, cell * .22, 0, 7); g.stroke();
    } else if (ch === "S") {   // the lander's footprint
      g.strokeStyle = "rgba(242,234,219,.45)"; g.lineWidth = Math.max(1, cell / 18);
      g.beginPath();
      for (let a = 0; a < 6; a++) {
        const ang = a / 6 * Math.PI * 2 + Math.PI / 6;
        g.lineTo(cx + Math.cos(ang) * cell * .36, cy + Math.sin(ang) * cell * .36);
      }
      g.closePath(); g.stroke();
    }
  }
  terrainCache.set(key, cv);
  if (terrainCache.size > 8) terrainCache.delete(terrainCache.keys().next().value);
  return cv;
}

// A tile of the zone's bedrock, repeated behind the map so the planet goes on
// past the edge instead of ending in a box.
const bedCache = {};
function bedPattern(ctx, zone, world = look.world) {
  const key = `${zone}|${world}`;
  if (!bedCache[key]) {
    const pal = palette(zone, world), cv = document.createElement("canvas");
    cv.width = cv.height = 96;
    const g = cv.getContext("2d");
    g.fillStyle = pal.bed; g.fillRect(0, 0, 96, 96);
    if (pal.pixel) for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) {
      g.fillStyle = shade(pal.bed, .8 + hash(i, j, 5) * .4); g.fillRect(i * 12, j * 12, 12, 12);
    }
    else for (let k = 0; k < 90; k++) {
      const star = pal.stars && hash(k, 7) > .5;
      g.fillStyle = star ? pal.stars : hash(k, 7) > .5 ? "rgba(255,235,220,.05)" : "rgba(0,0,0,.18)";
      const s = star ? .5 + hash(k, 3) * 1.2 : 1 + hash(k, 3) * 4;
      g.beginPath(); g.arc(hash(k, 1) * 96, hash(k, 2) * 96, s, 0, 7); g.fill();
    }
    bedCache[key] = cv;
  }
  return ctx.createPattern(bedCache[key], "repeat");
}

function vignette(ctx, w, h) {
  const grad = ctx.createRadialGradient(w / 2, h / 2, Math.min(w, h) * .35, w / 2, h / 2, Math.max(w, h) * .75);
  grad.addColorStop(0, "rgba(10,6,24,0)"); grad.addColorStop(1, "rgba(10,6,24,.55)");
  ctx.fillStyle = grad; ctx.fillRect(0, 0, w, h);
}

function drawCrack(ctx, r, c, cell) {
  const x = c * cell, y = r * cell;
  ctx.fillStyle = "rgba(20,10,8,.42)"; ctx.fillRect(x, y, cell, cell);
  ctx.strokeStyle = "#1a0f0c"; ctx.lineWidth = Math.max(1.5, cell / 12); ctx.lineJoin = "round";
  ctx.beginPath();
  ctx.moveTo(x + cell * .1, y + cell * (.2 + hash(r, c, 1) * .3)); ctx.lineTo(x + cell * .45, y + cell * .5);
  ctx.lineTo(x + cell * (.3 + hash(r, c, 2) * .2), y + cell * .92);
  ctx.moveTo(x + cell * .45, y + cell * .5); ctx.lineTo(x + cell * .9, y + cell * (.3 + hash(r, c, 3) * .3));
  ctx.stroke();
  ctx.strokeStyle = "rgba(255,220,190,.22)"; ctx.lineWidth = Math.max(1, cell / 30); ctx.stroke();
}

// A boulder: a round grey rock, lit from the top left.
function drawBoulder(ctx, r, c, cell) {
  const cx = (c + .5) * cell, cy = (r + .5) * cell;
  ctx.fillStyle = "rgba(10,6,24,.35)"; ctx.beginPath(); ctx.ellipse(cx, cy + cell * .3, cell * .38, cell * .12, 0, 0, 7); ctx.fill();
  const grad = ctx.createRadialGradient(cx - cell * .12, cy - cell * .14, cell * .05, cx, cy, cell * .42);
  grad.addColorStop(0, "#c9c3cf"); grad.addColorStop(1, "#5f5866");
  ctx.fillStyle = grad; ctx.beginPath(); ctx.arc(cx, cy, cell * .4, 0, 7); ctx.fill();
  ctx.strokeStyle = "rgba(30,20,40,.5)"; ctx.lineWidth = Math.max(1, cell / 20);
  ctx.beginPath(); ctx.moveTo(cx - cell * .15, cy + cell * .05); ctx.lineTo(cx + cell * .05, cy + cell * .18); ctx.stroke();
}
// Home: a landing pad with a 📦 crate on it.
function drawHome(ctx, r, c, cell) {
  const x = c * cell, y = r * cell;
  ctx.fillStyle = "rgba(140,242,198,.25)"; ctx.fillRect(x + 2, y + 2, cell - 4, cell - 4);
  ctx.strokeStyle = "#8cf2c6"; ctx.lineWidth = Math.max(1.5, cell / 14); ctx.strokeRect(x + 3, y + 3, cell - 6, cell - 6);
  // Opaque, or the crate comes out as see-through as the pad.
  ctx.fillStyle = "#fff"; ctx.font = `${Math.round(cell * .5)}px system-ui, sans-serif`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.fillText("📦", x + cell / 2, y + cell / 2 + 1);
}
const BELT_WAY = {"^": 0, ">": 1, "v": 2, "<": 3};
// A belt: a dark track with chevrons that point (and, unless calm, roll) its way.
function drawBelt(ctx, r, c, d, cell, now) {
  const x = c * cell, y = r * cell;
  ctx.fillStyle = "#2c2a33"; ctx.fillRect(x + 1, y + 1, cell - 2, cell - 2);
  ctx.save(); ctx.translate(x + cell / 2, y + cell / 2); ctx.rotate(d * Math.PI / 2);
  ctx.beginPath(); ctx.rect(-cell / 2 + 1, -cell / 2 + 1, cell - 2, cell - 2); ctx.clip();
  const roll = CALM ? 0 : (now / 700 % 1) * cell / 2;
  ctx.strokeStyle = "#ffd36b"; ctx.lineWidth = Math.max(2, cell / 10); ctx.lineCap = "round"; ctx.lineJoin = "round";
  for (let k = -2; k <= 1; k++) {
    const yy = k * cell / 2 + roll + cell * .12;
    ctx.beginPath(); ctx.moveTo(-cell * .22, yy + cell * .12); ctx.lineTo(0, yy - cell * .1); ctx.lineTo(cell * .22, yy + cell * .12); ctx.stroke();
  }
  ctx.restore();
}
function drawKey(ctx, r, c, cell, now) {
  const cx = (c + .5) * cell, cy = (r + .5) * cell + (CALM ? 0 : Math.sin(now / 350 + c) * cell * .04);
  ctx.fillStyle = "rgba(255,211,107,.22)"; ctx.beginPath(); ctx.arc(cx, cy, cell * .4, 0, 7); ctx.fill();
  ctx.strokeStyle = "#ffd36b"; ctx.fillStyle = "#ffd36b"; ctx.lineWidth = Math.max(2, cell / 11);
  ctx.beginPath(); ctx.arc(cx - cell * .14, cy, cell * .12, 0, 7); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(cx - cell * .02, cy); ctx.lineTo(cx + cell * .26, cy); ctx.stroke();
  ctx.fillRect(cx + cell * .12, cy, cell * .05, cell * .12); ctx.fillRect(cx + cell * .2, cy, cell * .05, cell * .09);
}
function drawGate(ctx, r, c, cell) {
  const x = c * cell, y = r * cell;
  ctx.fillStyle = "#5a3b22"; ctx.fillRect(x + 1, y + 1, cell - 2, cell - 2);
  ctx.fillStyle = "#3a2414";
  for (let k = 1; k < 4; k++) ctx.fillRect(x + k * cell / 4 - cell * .03, y + 2, cell * .06, cell - 4);
  ctx.strokeStyle = "#ffd36b"; ctx.lineWidth = Math.max(1.5, cell / 16);
  ctx.strokeRect(x + 2, y + 2, cell - 4, cell - 4);
  ctx.fillStyle = "#ffd36b"; ctx.fillRect(x + cell * .38, y + cell * .45, cell * .24, cell * .2);   // the lock
  ctx.beginPath(); ctx.arc(x + cell * .5, y + cell * .45, cell * .08, Math.PI, 0); ctx.stroke();
}
// A numbered flag: done ones lie flat and grey, the next one waves.
function drawFlag(ctx, r, c, n, next, cell, now) {
  const x = c * cell, y = r * cell, done = n < next;
  if (n === next) { ctx.fillStyle = `rgba(255,111,97,${CALM ? .25 : .18 + .12 * Math.sin(now / 300)})`; ctx.beginPath(); ctx.arc(x + cell / 2, y + cell / 2, cell * .45, 0, 7); ctx.fill(); }
  ctx.strokeStyle = done ? "rgba(242,234,219,.4)" : "#f2eadb"; ctx.lineWidth = Math.max(1.5, cell / 18);
  ctx.beginPath(); ctx.moveTo(x + cell * .3, y + cell * .88); ctx.lineTo(x + cell * .3, y + cell * .12); ctx.stroke();
  const wave = CALM || done ? 0 : Math.sin(now / 250 + n) * cell * .04;
  ctx.fillStyle = done ? "rgba(140,130,150,.6)" : "#ff6f61";
  ctx.beginPath(); ctx.moveTo(x + cell * .3, y + cell * .14); ctx.lineTo(x + cell * .86, y + cell * .3 + wave); ctx.lineTo(x + cell * .3, y + cell * .5); ctx.fill();
  ctx.fillStyle = done ? "rgba(242,234,219,.6)" : "#fffaf0"; ctx.font = `800 ${Math.round(cell * .3)}px system-ui, sans-serif`;
  ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(done ? "✓" : n, x + cell * .5, y + cell * .32 + wave / 2);
}
function drawSample(ctx, r, c, cell, now) {
  const cx = (c + .5) * cell, cy = (r + .5) * cell, glow = CALM ? .5 : .5 + .5 * Math.sin(now / 400 + r + c);
  ctx.fillStyle = `rgba(140,242,198,${.12 + glow * .12})`; ctx.beginPath(); ctx.arc(cx, cy, cell * .4, 0, 7); ctx.fill();
  ctx.fillStyle = "#8cf2c6"; ctx.strokeStyle = "#2b7d5f"; ctx.lineWidth = Math.max(1, cell / 24);
  for (const [dx, hgt, wd] of [[-.12, .34, .1], [.05, .44, .12], [.18, .28, .09]]) {
    ctx.beginPath();
    ctx.moveTo(cx + dx * cell - wd * cell, cy + .18 * cell); ctx.lineTo(cx + dx * cell, cy + (.18 - hgt) * cell);
    ctx.lineTo(cx + dx * cell + wd * cell, cy + .18 * cell); ctx.closePath(); ctx.fill(); ctx.stroke();
  }
}
// 🎨 Paint Planet: a dot of paint waiting, then the square it painted when the
// rover drove over it, so the picture comes out as the rover goes.
const PAINT = {r: "#ff5d5d", o: "#ff9a3c", y: "#ffd84a", g: "#5fd068", b: "#4d8dff", p: "#a368ff",
               k: "#ff8ad8", w: "#f6f3ff", n: "#b07a48", c: "#5ee6ff"};
function drawPaint(ctx, r, c, cell, colour, painted, now) {
  const x = c * cell, y = r * cell, cx = x + cell / 2, cy = y + cell / 2;
  if (painted) {
    ctx.fillStyle = colour; roundRect(ctx, x + cell * .04, y + cell * .04, cell * .92, cell * .92, cell * .16); ctx.fill();
    ctx.strokeStyle = "rgba(40,24,60,.3)"; ctx.lineWidth = Math.max(1, cell / 22); ctx.stroke();
    ctx.fillStyle = "rgba(255,255,255,.28)"; roundRect(ctx, x + cell * .12, y + cell * .1, cell * .76, cell * .18, cell * .09); ctx.fill();
    ctx.fillStyle = "rgba(0,0,0,.14)"; roundRect(ctx, x + cell * .04, y + cell * .78, cell * .92, cell * .18, cell * .09); ctx.fill();
    return;
  }
  const pulse = CALM ? 0 : Math.sin(now / 380 + r * 1.3 + c) * .5 + .5;
  ctx.strokeStyle = colour; ctx.globalAlpha = .35 + pulse * .35; ctx.lineWidth = Math.max(1, cell / 20);
  roundRect(ctx, x + cell * .08, y + cell * .08, cell * .84, cell * .84, cell * .16); ctx.stroke();
  ctx.globalAlpha = 1;
  ctx.fillStyle = colour;                    // a splat: a blob and a few drops
  ctx.beginPath(); ctx.arc(cx, cy, cell * .2, 0, 7); ctx.fill();
  for (let k = 0; k < 4; k++) {
    const a = k * 1.7 + r + c, d = cell * (.27 + (k % 2) * .05);
    ctx.beginPath(); ctx.arc(cx + Math.cos(a) * d, cy + Math.sin(a) * d, cell * (.04 + (k % 3) * .015), 0, 7); ctx.fill();
  }
  ctx.fillStyle = "rgba(255,255,255,.55)"; ctx.beginPath(); ctx.arc(cx - cell * .07, cy - cell * .07, cell * .06, 0, 7); ctx.fill();
}
// A bonus crystal: a violet gem that bobs and catches the light.
function drawCrystal(ctx, r, c, cell, now) {
  const bob = CALM ? 0 : Math.sin(now / 350 + r * 2 + c) * cell * .05;
  const cx = (c + .5) * cell, cy = (r + .5) * cell + bob, s = cell * .3;
  ctx.fillStyle = "rgba(185,163,255,.25)"; ctx.beginPath(); ctx.ellipse(cx, (r + .5) * cell + s * .9, s * .8, s * .3, 0, 0, 7); ctx.fill();
  ctx.shadowColor = "#b9a3ff"; ctx.shadowBlur = cell * .4;
  ctx.fillStyle = "#b9a3ff";
  ctx.beginPath(); ctx.moveTo(cx, cy - s); ctx.lineTo(cx + s * .7, cy - s * .2); ctx.lineTo(cx, cy + s); ctx.lineTo(cx - s * .7, cy - s * .2); ctx.closePath(); ctx.fill();
  ctx.shadowBlur = 0;
  ctx.fillStyle = "#e5dcff";
  ctx.beginPath(); ctx.moveTo(cx, cy - s); ctx.lineTo(cx + s * .7, cy - s * .2); ctx.lineTo(cx, cy - s * .1); ctx.closePath(); ctx.fill();
}
// A mystery gift: a wrapped box that bobs and glows until the rover drives over it.
function drawGift(ctx, r, c, cell, now) {
  const bob = CALM ? 0 : Math.sin(now / 300 + r + c) * cell * .05;
  const cx = (c + .5) * cell, cy = (r + .5) * cell + bob, s = cell * .26;
  ctx.fillStyle = "rgba(255,111,174,.22)"; ctx.beginPath(); ctx.arc(cx, (r + .5) * cell, cell * .45, 0, 7); ctx.fill();
  ctx.shadowColor = "#ffd36b"; ctx.shadowBlur = cell * .35;
  ctx.fillStyle = "#ff6fae"; ctx.fillRect(cx - s, cy - s * .6, s * 2, s * 1.6);
  ctx.shadowBlur = 0;
  ctx.fillStyle = "#ff9fcb"; ctx.fillRect(cx - s * 1.12, cy - s * .9, s * 2.24, s * .45);
  ctx.fillStyle = "#ffd36b"; ctx.fillRect(cx - s * .18, cy - s * .9, s * .36, s * 1.9);
  for (const side of [-1, 1]) { ctx.beginPath(); ctx.ellipse(cx + side * s * .38, cy - s * 1.1, s * .38, s * .22, side * .5, 0, 7); ctx.fill(); }
  ctx.strokeStyle = "rgba(90,20,50,.55)"; ctx.lineWidth = Math.max(1, cell / 30);
  ctx.strokeRect(cx - s, cy - s * .6, s * 2, s * 1.6);
}
function drawPadGlow(ctx, r, c, cell, now) {
  const cx = (c + .5) * cell, cy = (r + .5) * cell, k = CALM ? .5 : .5 + .5 * Math.sin(now / 500 + r * 3 + c);
  ctx.strokeStyle = `rgba(185,163,255,${.35 + k * .4})`; ctx.lineWidth = Math.max(1.5, cell / 14);
  ctx.beginPath(); ctx.arc(cx, cy, cell * (.3 + k * .05), 0, 7); ctx.stroke();
}
function drawBeacon(ctx, r, c, cell, now, reached) {
  const cx = (c + .5) * cell, cy = (r + .5) * cell;
  const rings = CALM ? [0.35] : [0, .5].map(o => ((now / 1600 + o) % 1));
  for (const k of rings) {
    ctx.strokeStyle = `rgba(140,242,198,${(1 - k) * (reached ? .9 : .6)})`; ctx.lineWidth = Math.max(1.5, cell / 14);
    ctx.beginPath(); ctx.arc(cx, cy, cell * (.25 + k * (reached ? 1.4 : .75)), 0, 7); ctx.stroke();
  }
  ctx.fillStyle = "#2a2440"; ctx.beginPath(); ctx.arc(cx, cy, cell * .24, 0, 7); ctx.fill();
  ctx.fillStyle = "#8cf2c6"; ctx.shadowColor = "#8cf2c6"; ctx.shadowBlur = cell * .5;
  ctx.beginPath(); ctx.arc(cx, cy, cell * .12, 0, 7); ctx.fill(); ctx.shadowBlur = 0;
}
// The squares' numbers, x along the top edge and y down the left, written on
// the rock border, so squares can be counted and x() and y() read off the map.
function drawRulers(ctx, rows, cols, cell) {
  const every = cell >= 22 ? 1 : 2;
  ctx.font = `600 ${Math.max(9, Math.min(13, cell * .36))}px ui-monospace, monospace`;
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.fillStyle = "rgba(242,234,219,.62)";
  for (let c = 1; c < cols - 1; c += every) ctx.fillText(c, (c + .5) * cell, cell * .5);
  for (let r = 1; r < rows - 1; r += every) ctx.fillText(r, cell * .5, (r + .5) * cell);
}
