// Strange Planet's run replay for the class pages (teacher, projector, race):
// a site's map drawn exactly as the student's page draws it (planet_map.js),
// and the rover driving the route of a run from /planet/overview's "runs".
// Needs planet_render.js, planet_map.js, and CALM defined.

const REPLAY_REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
const DANCE_MS = 900, DANCE_REST = 700;   // a dance at the beacon, then a breather

// A run's route and its marks together, one object a frame, as the student
// page has them: {r, c, e, kn} from "path", and d, p, g, m, x, fl, k, sun from
// "marks" (a run saved before marks were kept has only the route).
function replayFrames(run) {
  return run.path.map(([r, c, e, kn], k) => ({r, c, e, kn, ...((run.marks || [])[k] || {})}));
}

// The map as it is at frame i: drilled rock and opened gates are ground now,
// and pushed boulders have moved (or filled a crater). As the student page's mapAt().
function replayMapAt(map, frames, i) {
  const changed = frames.slice(0, i + 1).filter(f => f.g || f.m);
  if (!changed.length) return map;
  const rows = map.map(row => [...row]);
  for (const f of changed) {
    if (f.g) rows[f.g[0]][f.g[1]] = ".";
    for (const [r, c, ch] of f.m || []) rows[r][c] = ch;
  }
  return rows.map(row => row.join(""));
}

// The ground and everything lying on it at frame i, in the student page's own
// order and with its own drawings: their map look, cracks, the samples and
// crystals not yet picked up, the gift, the sunlight. `run` needs map,
// zone_key and look; crystals, gift, paint and sun_width when it has them.
function replayMap(g, run, frames, i, cell, now) {
  const zone = run.zone_key || "landing", look = run.look || {};
  const map = replayMapAt(run.map, frames, i), rows = map.length, cols = map[0].length;
  g.drawImage(terrain(map, zone, cell, look.world), 0, 0);
  if (cell >= 14) drawRulers(g, rows, cols, cell);   // too small to read on a crew card's thumbnail
  const visited = new Set(), picked = new Set(), knocked = new Set();
  for (let k = 0; k <= i && k < frames.length; k++) {
    const f = frames[k];
    visited.add(f.r + "," + f.c);
    if (f.p) picked.add(f.p.join(","));
    if (f.kn) knocked.add(f.kn[0] + "," + f.kn[1]);
    if (f.x) drawCrack(g, f.x[0], f.x[1], cell);
  }
  // A run from before marks were kept: what the rover drove over, it picked up.
  const got = run.marks ? picked : visited, f = frames[Math.max(0, Math.min(i, frames.length - 1))] || {};
  const emoji = (text, cx, cy, size) => {
    g.font = `${cell * size}px serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(text, cx, cy);
  };
  map.forEach((row, r) => [...row].forEach((ch, c) => {
    const at = r + "," + c, cx = (c + .5) * cell, cy = (r + .5) * cell;
    if (ch === "h" || ch === "z" || ch === "m") {   // Halloween night's houses
      emoji(ch === "h" ? "🏠" : ch === "z" ? "🏚" : "❓", cx, cy, .7);
      if (ch === "h" && knocked.has(at)) { g.font = `800 ${cell * .4}px system-ui`; g.fillStyle = "#8cf2c6"; g.fillText("✓", cx + cell * .28, cy - cell * .28); }
    }
    else if (ch === "c") { if (!got.has(at)) emoji("🍬", cx, cy, .55); }
    else if (ch === "g") emoji("🪦", cx, cy, .55);
    else if (ch === "*" && run.paint) drawPaint(g, r, c, cell, PAINT[run.paint[r][c]] || "#f6f3ff", got.has(at), now);
    else if (ch === "*" && !got.has(at)) drawSample(g, r, c, cell, now);
    else if (ch === "B") drawBoulder(g, r, c, cell);
    else if (ch === "H") drawHome(g, r, c, cell);
    else if (ch === "P") drawPadGlow(g, r, c, cell, now);
    else if (ch in BELT_WAY) drawBelt(g, r, c, BELT_WAY[ch], cell, now);
    else if (ch === "k" && !visited.has(at)) drawKey(g, r, c, cell, now);
    else if (ch === "D") drawGate(g, r, c, cell);
    else if (ch >= "1" && ch <= "9") drawFlag(g, r, c, Number(ch), f.fl || 1, cell, now);
  }));
  for (const [r, c] of run.crystals || []) if (!visited.has(r + "," + c)) {
    if (spooky(zone)) emoji("🎃", (c + .5) * cell, (r + .5) * cell, .6);
    else drawCrystal(g, r, c, cell, now);
  }
  if (run.gift && !visited.has(run.gift.join(","))) drawGift(g, run.gift[0], run.gift[1], cell, now);
  // Sunlight: in Solar Valley, everything outside the light is in shadow.
  if (zone === "solar" && run.sun_width) {
    g.fillStyle = "rgba(14,8,32,.42)";
    for (let c = 0; c < cols; c++) {
      const band = f.sun != null && (c - f.sun + cols) % cols < run.sun_width;
      for (let r = 0; r < rows; r++) if (!band && map[r][c] !== "+") g.fillRect(c * cell, r * cell, cell, cell);
    }
    if (f.sun != null) for (let k = 0; k < run.sun_width; k++) {
      g.fillStyle = "rgba(255,214,120,.16)"; g.fillRect(((f.sun + k) % cols) * cell, 0, cell, rows * cell);
    }
  }
}
function replayBeacon(g, map, cell, now, reached) {
  for (let r = 0; r < map.length; r++) {
    const c = map[r].indexOf("G");
    if (c >= 0) { drawBeacon(g, r, c, cell, now, reached); return; }
  }
}

// Where the rover is at moment `u` of a route, as the student page's roverAt():
// it rolls (and turns) smoothly between two frames, straight through a pad,
// and up and over for a jump.
const replayAngle = d => (d - 1) * Math.PI / 2;
function replayAt(frames, u, angle) {
  const i = Math.min(frames.length - 1, Math.floor(u)), a = frames[i], b = frames[Math.min(frames.length - 1, i + 1)];
  const k = ease(u - i), step = Math.abs(a.r - b.r) + Math.abs(a.c - b.c);
  let r = a.r, c = a.c, lift = 0;
  if (step === 1 && b.e !== "portal") { r += (b.r - a.r) * k; c += (b.c - a.c) * k; }
  else if (b.e === "portal" && k > .5) { r = b.r; c = b.c; }
  else if (b.e === "jump") { r += (b.r - a.r) * k; c += (b.c - a.c) * k; lift = Math.sin(k * Math.PI); }
  if (a.d != null && b.d != null) {
    let turn = replayAngle(b.d) - replayAngle(a.d);
    if (turn > Math.PI) turn -= 2 * Math.PI;
    if (turn < -Math.PI) turn += 2 * Math.PI;
    angle = replayAngle(a.d) + turn * k;
  } else if (b.r !== a.r || b.c !== a.c) angle = Math.atan2(Math.sign(b.r - a.r), Math.sign(b.c - a.c));
  return {r, c, lift, i, angle};
}

// One stage: play(run) starts a replay, draw(now) paints a frame of it, and
// onFinish(run) is called once when the rover gets to the end of its route.
function replayStage(screen, canvas) {
  const st = {run: null, frames: [], started: 0, step: 200, done: false, held: 0, angle: 0, confetti: [], tick: "", onFinish: null};
  st.play = run => {
    st.run = run; st.frames = replayFrames(run); st.started = performance.now(); st.done = false; st.confetti = [];
    st.angle = st.frames[0] && st.frames[0].d != null ? replayAngle(st.frames[0].d) : 0;
    st.step = Math.max(90, Math.min(320, 3600 / Math.max(1, run.path.length)));
  };
  st.draw = now => {
    const rect = screen.getBoundingClientRect(), dpr = devicePixelRatio || 1;
    if (canvas.width !== Math.round(rect.width * dpr) || canvas.height !== Math.round(rect.height * dpr)) {
      canvas.width = Math.round(rect.width * dpr); canvas.height = Math.round(rect.height * dpr);
    }
    const g = canvas.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, rect.width, rect.height);
    const run = st.run;
    if (!run) return;
    const look = run.look || {}, zone = run.zone_key || "landing";
    // The zone's bedrock all round, so the planet goes on past the map's edge.
    g.fillStyle = bedPattern(g, zone, look.world); g.fillRect(0, 0, rect.width, rect.height);
    const frames = st.frames, map = run.map, rows = map.length, cols = map[0].length;
    const pad = st.pad == null ? 40 : st.pad;
    const cell = Math.max(4, Math.floor(Math.min((rect.width - pad) / cols, (rect.height - pad) / rows, 72)));
    const ox = Math.round((rect.width - cols * cell) / 2), oy = Math.round((rect.height - rows * cell) / 2);
    const total = Math.max(0, frames.length - 1);
    // A frame's time can be a moment before play() was called.
    const u = st.done ? total : Math.max(0, Math.min(total, (now - st.started) / st.step));
    const pos = replayAt(frames, u, st.angle), f = frames[pos.i];
    st.angle = pos.angle;
    g.save(); g.translate(ox, oy);
    replayMap(g, run, frames, pos.i, cell, now);
    drawTrail(g, frames, pos.i, {r: pos.r, c: pos.c}, cell, now, look);
    replayBeacon(g, replayMapAt(map, frames, pos.i), cell, now, f.e === "goal");
    const x = (pos.c + .5) * cell, y = (pos.r + .5) * cell;
    if (f.e === "fell") {   // in a crater: small, tipped and faded, as on the student's page
      g.fillStyle = "rgba(255,111,97,.25)"; g.beginPath(); g.arc(x, y, cell * .55, 0, 7); g.fill();
      drawRover(g, x, y, cell * .62, pos.angle + .6, .55, look, now);
    } else {
      // At the beacon: the student's own victory dance, again and again.
      const party = st.done && run.reached && !REPLAY_REDUCED;
      const u2 = party ? ((now - st.held) % (DANCE_MS + DANCE_REST)) / DANCE_MS : 1;
      const d = dance(u2 < 1 ? look.dance : "none", Math.min(1, u2));
      const lift = Math.max(pos.lift, d.lift);
      if (lift) {   // up in the air: a shadow on the ground
        g.fillStyle = "rgba(10,6,24,.35)"; g.beginPath();
        g.ellipse(x + d.dx * cell, y + d.dy * cell + cell * .3, cell * .4 * (1 - lift * .4), cell * .14, 0, 0, 7); g.fill();
      }
      const rx = x + d.dx * cell, ry = y + d.dy * cell - lift * cell * .6;
      if (d.ring) discoRing(g, x + d.dx * cell, y + d.dy * cell, cell, d.ring, now);
      g.save(); g.translate(rx, ry); g.scale(d.sx || .02, 1);
      drawRover(g, 0, 0, cell * 1.12 * (1 + lift * .25), pos.angle + d.angle, d.alpha, look, now);
      g.restore();
      danceFx(g, rx, ry, cell, d);
    }
    // The pet floats along a little behind.
    if (PETS[look.pet]) {
      const b = replayAt(frames, Math.max(0, u - 1.3), 0);
      drawPet(g, (b.c + .5) * cell + cell * .45, (b.r + .5) * cell - cell * .55, cell * 1.4, look.pet, now);
    }
    // Halloween night's ghosts, floating to and fro (a square a tick, as on the planet).
    for (const gh of run.ghosts || []) {
      const n = gh.path.length, span = 2 * (n - 1) || 1, t = u, k = Math.floor(t), fr = t - k;
      const at = j => { const i = ((gh.start || 0) + j) % span; return gh.path[i < n ? i : span - i]; };
      const a = at(k), b = at(k + 1), gx = (a[1] + (b[1] - a[1]) * fr + .5) * cell, gy = (a[0] + (b[0] - a[0]) * fr + .45) * cell;
      g.globalAlpha = .85; g.font = `${cell * .8}px serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("👻", gx, gy); g.globalAlpha = 1;
    }
    g.restore();
    vignette(g, rect.width, rect.height);
    st.tick = `tick ${Math.round(u)} / ${total}`;
    for (const p of st.confetti) {
      p.x += p.vx; p.y += p.vy; p.r += .1;
      g.save(); g.translate(p.x * rect.width, p.y * rect.height); g.rotate(p.r);
      g.fillStyle = p.c; g.fillRect(-4, -2, 8, 4); g.restore();
    }
    st.confetti = st.confetti.filter(p => p.y < 1.1);
    if (!st.done && u >= total) {
      st.done = true; st.held = now;
      if (run.reached && !REPLAY_REDUCED) for (let i = 0; i < 90; i++)
        st.confetti.push({x: Math.random(), y: -Math.random() * .3, vx: (Math.random() - .5) * .004, vy: .003 + Math.random() * .006,
                          r: Math.random() * 6.3, c: ["#8cf2c6", "#ffd36b", "#ff8ad8", "#b9a3ff", "#ffb547"][i % 5]});
      if (st.onFinish) st.onFinish(run);
    }
  };
  return st;
}

// A rover and its pet, standing still: for a card or a name tag.
function replayAvatar(canvas, look, px) {
  const dpr = devicePixelRatio || 1;
  if (canvas.width !== px * dpr) { canvas.width = px * dpr; canvas.height = px * dpr; }
  const g = canvas.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, px, px);
  drawRover(g, px * .45, px * .55, px * .78, -Math.PI / 2 + .35, 1, look, 0);
  if (look.pet && look.pet !== "nopet") drawPet(g, px * .78, px * .3, px * .55, look.pet, 0);
}
