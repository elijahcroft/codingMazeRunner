// Pixel Pals: the stage. It draws at 320 by 180 and scales up with hard edges,
// so scenes, pals and sparkles all share the same chunky pixels. The student
// page and the projector both use this one file.
"use strict";

const PalStage = (() => {
  const W = 320, H = 180, FLOOR = 158;
  const spotX = spot => 26 + spot * 26.8;
  // In the Hang out, y runs from the back of the ground (0) to the front (1). The ground is
  // deep, like a little stage set: a pal at the back stands higher up the picture and is
  // drawn smaller, and grows as it walks to the front. Everything that turns a depth into
  // a spot on the screen (or a click back into a depth) goes through these.
  const GROUND_TOP = 104, GROUND_DEEP = 66, FAR = .64;
  const groundOf = m => GROUND_TOP + m.y * GROUND_DEEP;
  const depthAt = screenY => Math.max(0, Math.min(1, (screenY - GROUND_TOP) / GROUND_DEEP));
  const scaleAt = y => FAR + (1 - FAR) * Math.max(0, Math.min(1, y));
  // In the Hang out the stage is drawn at twice the picture's size (`sharp`), so a pal at the
  // back keeps even pixels: its pixel size is rounded to a whole number of half pixels. A
  // crowd is drawn at the picture's own size, which slow laptops need with that many pals,
  // and so is everything outside the Hang out.
  const snapScale = (y, px, sharp) => { const s = scaleAt(y), n = sharp * px; return n >= 4 ? Math.max(1, Math.round(n * s)) / n : s; };
  // Calm mode: fewer bits flying about, and nothing shakes or flashes.
  let calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  try { const saved = localStorage.getItem("pixelCalm"); if (saved !== null) calm = saved === "1"; } catch (_) {}

  // ---- Sounds, made on the spot so there are no files to load -------------------
  const SFX = (() => {
    let ac = null, muted = false, voice = 420;
    try { muted = localStorage.getItem("pixelMute") === "1"; } catch (_) {}
    const wake = () => {
      if (!ac) { try { ac = new (window.AudioContext || window.webkitAudioContext)(); } catch (_) { return null; } }
      if (ac.state === "suspended") ac.resume();
      return ac;
    };
    const tone = (freq, at, length, type = "square", volume = .05, slide = 0) => {
      const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime + at;
      o.type = type;
      o.frequency.setValueAtTime(freq, t);
      if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(30, freq + slide), t + length);
      g.gain.setValueAtTime(volume, t);
      g.gain.exponentialRampToValueAtTime(.0005, t + length);
      o.connect(g).connect(ac.destination);
      o.start(t);
      o.stop(t + length + .02);
    };
    const notes = (list, gap, length = .12, type = "square") => list.forEach((f, i) => tone(f, i * gap, length, type));
    // C4 to B4, then C2 is the next C up, like the top of Twinkle Twinkle.
    const NOTE_FREQ = {C: 262, D: 294, E: 330, F: 349, G: 392, A: 440, B: 494, C2: 523};
    const SOUNDS = {
      ding: () => notes([988, 1319], .07, .25, "triangle"),
      boing: () => tone(180, 0, .22, "square", .05, 520),
      pop: () => tone(700, 0, .07, "square", .05, -500),
      tada: () => notes([523, 659, 784, 1047], .09, .22),
      meow: () => { tone(620, 0, .14, "sawtooth", .03, 260); tone(880, .14, .24, "sawtooth", .03, -420); },
      drum: () => { tone(120, 0, .14, "sine", .14, -70); tone(120, .2, .14, "sine", .14, -70); },
      gavel: () => [0, .22, .44].forEach(at => { tone(520, at, .05, "square", .05, -380); tone(90, at, .1, "sine", .12, -40); }),
      bell: () => [0, .16, .32, .48].forEach(at => { tone(1320, at, .12, "triangle", .06); tone(1980, at, .1, "sine", .03); }),
      jingle: () => [0, .14, .28, .5, .64, .78].forEach(at => { tone(2093, at, .07, "triangle", .05); tone(2637, at + .02, .06, "sine", .03); }),
      // 🐾 pet voices, soft and short
      woof: () => { tone(330, 0, .09, "square", .03, -120); tone(300, .13, .1, "square", .03, -120); },
      peep: () => notes([1568, 1760], .08, .07, "triangle"),
      oink: () => { tone(200, 0, .12, "sawtooth", .03, 60); tone(180, .15, .12, "sawtooth", .03, 60); },
      ribbit: () => { tone(140, 0, .06, "square", .03, 40); tone(160, .08, .1, "square", .03, 60); },
      hoot: () => { tone(420, 0, .18, "sine", .06, -40); tone(400, .26, .22, "sine", .06, -40); },
      squeak: () => tone(1300, 0, .08, "triangle", .04, 500),
      roar: () => tone(160, 0, .3, "sawtooth", .03, 260),
      chime: () => notes([1047, 1319, 1568, 2093], .06, .25, "triangle"),
      whoosh: () => tone(220, 0, .3, "sawtooth", .025, 900),
      yay: () => notes([659, 784, 988, 1319, 988, 1319], .07, .1),
      bells: () => { notes([1319, 1047, 1319, 1047, 1319, 1047], .24, .55, "sine"); },
      // Here Comes the Bride. It's 170 years old, so it's anyone's to play.
      march: () => {
        const C = 262, E = 330, F = 349, G = 392, A = 440, Bb = 466;
        const tune = [[C, 1], [F, .75], [F, .25], [F, 2], [C, 1], [G, .75], [E, .25], [F, 2],
                      [C, 1], [F, .75], [Bb, .25], [Bb, 1], [A, .75], [G, .25], [F, 1], [E, .75], [F, .25], [G, 2]];
        let at = 0;
        for (const [freq, beats] of tune) {
          tone(freq, at, beats * .42, "triangle", .08);
          tone(freq * 2, at, beats * .3, "sine", .025);
          at += beats * .46;
        }
        [0, 2, 4, 6].forEach(i => tone(F / 2, i * .92, .8, "sine", .06));
      },
      jig: () => { notes([523, 659, 784, 659, 880, 784, 659, 784, 523, 659, 784, 659, 988, 880, 784, 1047], .112, .1, "triangle");
                   [0, 4, 8, 12].forEach(i => tone(131, i * .112, .1, "sine", .07)); },
      nope: () => notes([233, 196], .13, .18, "triangle"),
      step: () => tone(150, 0, .04, "square", .018),
      blip: () => tone(voice * (.9 + Math.random() * .25), 0, .05, "triangle", .035),
      jump: () => tone(300, 0, .16, "square", .03, 420),
      eat: () => notes([330, 262, 330], .09, .06),
      click: () => tone(900, 0, .03, "square", .02),
      clap: () => { tone(1800, 0, .05, "sawtooth", .025, -1200); tone(1500, .04, .05, "sawtooth", .02, -1000); },
      five: () => { tone(1400, 0, .06, "sawtooth", .04, -900); notes([784, 1047, 1319], .06, .12, "triangle"); },
      gift: () => notes([523, 659, 784, 1047, 1319, 1568], .07, .18, "triangle"),
      party: () => { notes([523, 523, 523, 659, 784, 659, 784, 1047, 1047, 1319], .13, .16); [0, 4, 8].forEach(i => tone(131, i * .13, .2, "sine", .08)); },
      fanfare: () => notes([392, 523, 659, 784, 659, 784, 1047], .1, .2, "triangle"),
      // ⭐ pixel_joy.js: a coin landing, the prize wheel's tick, and a level up
      coin: () => { tone(1319, 0, .06, "square", .025); tone(1976, .05, .16, "square", .025); },
      tick: () => tone(1500, 0, .025, "square", .02),
      levelup: () => { notes([523, 659, 784, 1047, 784, 1047, 1319, 1568], .085, .2, "triangle");
                       [0, 4].forEach(i => tone(131 * (i ? 1.5 : 1), i * .085, .5, "sine", .08)); },
      jackpot: () => { notes([784, 988, 1175, 1568, 1175, 1568, 1976, 2349], .07, .18, "square"); tone(196, 0, .6, "sine", .1); },
      // Happy Birthday, in C. "To you" goes UP to the high C and D, "dear Ana" leaps to the
      // high G, and the last line is up there too, so it needs the octave above NOTE_FREQ.
      birthday: () => {
        const N = NOTE_FREQ, D5 = 587, E5 = 659, F5 = 698, G5 = 784;
        const tune = [[N.G, .75], [N.G, .25], [N.A, 1], [N.G, 1], [N.C2, 1], [N.B, 2],
                      [N.G, .75], [N.G, .25], [N.A, 1], [N.G, 1], [D5, 1], [N.C2, 2],
                      [N.G, .75], [N.G, .25], [G5, 1], [E5, 1], [N.C2, 1], [N.B, 1], [N.A, 2],
                      [F5, .75], [F5, .25], [E5, 1], [N.C2, 1], [D5, 1], [N.C2, 2]];
        let at = 0;
        for (const [freq, beats] of tune) {
          const length = Math.max(.16, beats * .17);
          tone(freq, at, length, "triangle", .055);
          tone(freq * 2, at, length * .5, "sine", .016);
          at += beats * .2;
        }
      },
    };
    return {
      wake,
      /** Each pal has its own pitch to talk at. */
      voiceAt(pitch) { voice = pitch; },
      play(name) { if (!muted && wake() && SOUNDS[name]) SOUNDS[name](); },
      /** A soft note: one of C, D, E, F, G, A, B or the high C2. rests are silent. */
      note(name, beats = 1) {
        if (muted || !wake() || !NOTE_FREQ[name]) return;
        const length = Math.min(1.1, Math.max(.18, beats * .34));
        tone(NOTE_FREQ[name], 0, length, "triangle", .04);
        tone(NOTE_FREQ[name] * 2, 0, length * .55, "sine", .012);
      },
      /** A note that climbs with each one in a row, for stars and combos. */
      climb(n) { if (!muted && wake()) notes([1, 1.5].map(k => 523 * 2 ** (Math.min(n, 14) / 12) * k), .06, .16, "triangle"); },
      /** 🪙 A coin landing, a little higher for each one in a burst. */
      coinUp(i) {
        if (muted || !wake()) return;
        const k = 2 ** (Math.min(i, 12) / 12);
        tone(1319 * k, 0, .06, "square", .022);
        tone(1976 * k, .05, .14, "square", .022);
      },
      /** 🎨 A soft bell for each square painted, up a happy five-note scale and back, so a stroke plays a tune. */
      plink(n) {
        if (muted || !wake()) return;
        const scale = [523, 587, 659, 784, 880, 1047, 1175, 1319, 1568, 1760], k = n % 18, i = k < 10 ? k : 18 - k;
        tone(scale[i], 0, .16, "sine", .03);
        tone(scale[i] * 2, 0, .07, "triangle", .008);
      },
      get muted() { return muted; },
      /** Whether sound will stay silent until the page is clicked (browsers need a gesture). */
      get locked() { return !muted && (!ac || ac.state !== "running"); },
      /** Try to turn sound on after a click. Resolves true once it can play. */
      unlock() {
        const c = wake();
        if (!c) return Promise.resolve(false);
        return Promise.resolve(c.state === "running" ? undefined : c.resume())
          .then(() => c.state === "running").catch(() => false);
      },
      toggle() {
        muted = !muted;
        try { localStorage.setItem("pixelMute", muted ? "1" : "0"); } catch (_) {}
        return muted;
      },
    };
  })();

  // ---- Little drawings ------------------------------------------------------------
  const PROP_ART = {
    star: {rows: ["......kk......", ".....kyyk.....", ".....kyyk.....", "kkkkkyyyykkkkk", "kyyyyyyyyyyyyk", ".kyyyyyyyyyyk.",
                  "..kyyyyyyyyk..", "..kyyyyyyyyk..", ".kyyyyyyyyyyk.", ".kyyykkkkyyyk.", "kyykk....kkyyk", "kkk........kkk"], ink: {k: "#1b1530", y: "#ffd93b"}},
    gem:  {rows: ["...kkkkkkkk...", "..kbbwwbbbbk..", ".kbbwwbbbbbbk.", "kbbbbbbbbbbbbk", "kkkkkkkkkkkkkk", ".kbbbbbbbbbbk.",
                  "..kbbbbbbbbk..", "...kbbbbbbk...", "....kbbbbk....", ".....kbbk.....", "......kk......"], ink: {k: "#1b1530", b: "#35d0bd", w: "#ffffff"}},
    cake: {rows: ["......kk......", "......ry......", "....kkkkkk....", "..kkwwwwwwkk..", ".kwwwwwwwwwwk.", ".kpwpwpwpwpwk.",
                  ".kppppppppppk.", ".kppppppppppk.", ".kbbbbbbbbbbk.", ".kbbbbbbbbbbk.", ".kkkkkkkkkkkk."], ink: {k: "#1b1530", w: "#ffffff", p: "#ff8fc7", b: "#c68642", r: "#e8294f", y: "#ffd93b"}},
    ball: {rows: ["....kkkkkk....", "..kkrrrwwrkk..", ".krrrrwwwrrrk.", ".krrrrrrrrrrk.", "kwwwwwwwwwwwwk", "kwwwwwwwwwwwwk",
                  "kbbbbbbbbbbbbk", "kbbbbbbbbbbbbk", ".kbbbbbbbbbbk.", ".kbbbbbbbbbbk.", "..kkbbbbbbkk..", "....kkkkkk...."], ink: {k: "#1b1530", r: "#e8294f", w: "#ffffff", b: "#2f6fe4"}},
  };
  // 🛹 Rides, 🪽 things for the back and more to wear are in pixel_items.js. (A test may load this file on its own.)
  const MORE = typeof PalItems === "undefined" ? {RIDES: {}, BACKS: {}, WEAR: {}, FACE_BELOW: {}} : PalItems;
  // Things to wear in the Hang out. Hats sit on the head, and faces on the eyes.
  const WEAR_ART = {
    party: {rows: ["....y....", "...kpk...", "...kpk...", "..kpypk..", "..kpypk..", ".kpypypk.", ".kpypypk.", "kpypypypk", "kkkkkkkkk"], ink: {k: "#1b1530", p: "#ff5fa2", y: "#ffd93b"}},
    tophat: {rows: ["..kkkkkkkk..", "..kddddddk..", "..kddddddk..", "..kddddddk..", "..krrrrrrk..", "kkkkkkkkkkkk", "kddddddddddk", "kkkkkkkkkkkk"], ink: {k: "#1b1530", d: "#3a3358", r: "#e8294f"}},
    flower: {rows: ["..pp.pp..", ".pppppp..", "..pyyp...", "pppyypppp", ".ppyypp..", "..pppp...", "...gg....", "..ggg...."], ink: {p: "#ff8fc7", y: "#ffd93b", g: "#2fa84f"}},
    bow: {rows: ["rr.....rr", "rrrr.rrrr", "rrrrkrrrr", "rrrr.rrrr", "rr.....rr"], ink: {r: "#e8294f", k: "#8f1d3a"}},
    cap: {rows: ["...kkkkkk...", "..kbbbbbbk..", ".kbbwwbbbbk.", ".kbbbbbbbbk.", "kkkkkkkkkkkk", "........kbbk", "........kkkk"], ink: {k: "#1b1530", b: "#2f6fe4", w: "#ffffff"}},
    wizard: {rows: [".....k.....", "....kpk....", "...kpypk...", "...kpppk...", "..kpppypk..", "..kpypppk..", ".kpppppppk.", ".kpppyppyk.", "kkkkkkkkkkk"], ink: {k: "#1b1530", p: "#7a3fe4", y: "#ffd93b"}},
    crown: {rows: ["k...k...k", "ky.kyk.yk", "kyykyykyk", "kyyyyyyyk", "kyryyyryk", "kkkkkkkkk"], ink: {k: "#8a5a00", y: "#ffd93b", r: "#e8294f"}},
    shades: {rows: ["kkkkk.kkkkk", "kdddkkkdddk", "kdwdk.kdwdk", ".kkk...kkk."], ink: {k: "#1b1530", d: "#3a3358", w: "#9a96a8"}},
    heartglasses: {rows: [".pp.pp.pp.pp.", "pppppp.pppppp", ".pppp...pppp.", "..pp.....pp.."], ink: {p: "#ff5fa2"}},
    moustache: {rows: ["..kk...kk..", ".kkkk.kkkk.", "kkkkkkkkkkk", "kk..k.k..kk"], ink: {k: "#4a2c1d"}},
    // from the shop
    beanie: {rows: ["...www...", "...www...", "..rrrrr..", ".yyyyyyy.", "ggggggggg", "bbbbbbbbb", "kkkkkkkkk"], ink: {w: "#ffffff", r: "#ff5fa2", y: "#ffd93b", g: "#35d0bd", b: "#7ab8ff", k: "#3a3358"}},
    bunny: {rows: [".kk...kk.", "kwwk.kwwk", "kwpk.kpwk", "kwpk.kpwk", "kwpk.kpwk", "kwpk.kpwk", "kwwk.kwwk", ".kk...kk."], ink: {k: "#3a3358", w: "#ffffff", p: "#ff8fc7"}},
    kittyband: {rows: ["k.......k", "kk.....kk", "kpk...kpk", "kppk.kppk", "kkkkkkkkk", "rrrrrrrrr"], ink: {k: "#f2a33a", p: "#fff2a6", r: "#ff5fa2"}},
    pawglasses: {rows: [".k.k...k.k.", "kkkkk.kkkkk", "kwwwkkkwwwk", "kwkwk.kwkwk", ".kkk...kkk."], ink: {k: "#c2258c", w: "#ffc9e3"}},
    puppyears: {rows: [".kkk.....kkk.", "kdddk...kdddk", "kdddk...kdddk", "kddk.....kddk", "kddk.....kddk", ".kk.......kk."], ink: {k: "#3a2418", d: "#a0683e"}},
    pawcrown: {rows: ["k...k...k", "ky.kyk.yk", "kyykyykyk", "kypypypyk", "kyypppyyk", "kyypppyyk", "kkkkkkkkk"], ink: {k: "#8a5a00", y: "#ffd93b", p: "#ff7fa5"}},
    catears: {rows: ["k.......k", "kk.....kk", "kpk...kpk", "kppk.kppk", "kkkkkkkkk"], ink: {k: "#3a3358", p: "#ff8fc7"}},
    pirate: {rows: ["...kkkkk...", "..kkkkkkk..", ".kkkwkwkkk.", ".kkkkwkkkk.", "kkkkwkwkkkk", "kkkkkkkkkkk", "yyyyyyyyyyy"], ink: {k: "#1b1530", w: "#ffffff", y: "#ffd93b"}},
    halo: {rows: [".yyyyyyy.", "yy.....yy", ".yyyyyyy.", ".........", "........."], ink: {y: "#ffd93b"}},
    starglasses: {rows: ["..y.......y..", ".yyy.....yyy.", "yyyyykkkyyyyy", ".yyy.....yyy.", "..y.......y.."], ink: {y: "#ffd93b", k: "#8a5a00"}},
    frog: {rows: [".ggg...ggg.", "gwwwg.gwwwg", "gwkwgggwkwg", "ggggggggggg", "gdddddddddg", "ggggggggggg"], ink: {g: "#5cc96a", w: "#ffffff", k: "#1b1530", d: "#2fa84f"}},
    witch: {rows: [".....kk....", "....kpk....", "....kpk....", "...kpppk...", "...kpppk...", "..kpppppk..", "..kgggggk..", "kkkkkkkkkkk"], ink: {k: "#1b1530", p: "#5a3a8c", g: "#8ee06b"}},
    flowercrown: {rows: [".p...y...b.", "pyp.yoy.bwb", ".p...y...b.", "ggggggggggg"], ink: {p: "#ff8fc7", y: "#ffd93b", o: "#ff9a3c", b: "#7ab8ff", w: "#ffffff", g: "#2fa84f"}},
    unicorn: {rows: ["..w..", "..y..", ".py..", ".yp..", ".pyp.", ".ypy.", "pypyp", "kkkkk"], ink: {w: "#ffffff", y: "#ffd93b", p: "#ff8fc7", k: "#c5a3ff"}},
    monocle: {rows: [".........kkk.", "........kwwwk", "........kwwwk", ".........kkk.", "...........y.", "............y"], ink: {k: "#8a5a00", w: "#d6f4ff", y: "#ffd93b"}},
    heromask: {rows: ["rrrrrrrrrrrrr", "rr...rrr...rr", "rr...r.r...rr", ".rrrr...rrrr."], ink: {r: "#2f6fe4"}},
    // from gift boxes
    tiara: {rows: ["....p....", "...ypy...", "y..yyy..y", "yy.yby.yy", "yyyyyyyyy"], ink: {p: "#ff5fa2", y: "#ffd93b", b: "#7ab8ff"}},
    chef: {rows: ["..ooo.oo..", ".owwwowwo.", "owwwwwwwwo", ".owwwwwwo.", "..owwwwo..", "..owwwwo..", "..oooooo.."], ink: {o: "#9a96a8", w: "#ffffff"}},
    cowboy: {rows: ["...bbbbb...", "..bbbdbbb..", "..bbbbbbb..", "..rrrrrrr..", "b.bbbbbbb.b", "bbbbbbbbbbb", ".bbbbbbbbb."], ink: {b: "#a0673a", d: "#7a4a26", r: "#e8294f"}},
    headphones: {rows: ["...kkkkk...", "..k.....k..", ".k.......k.", "k.........k", "pp.......pp", "pp.......pp", "pp.......pp"], ink: {k: "#3a3358", p: "#ff5fa2"}},
    roundglasses: {rows: [".kkk...kkk.", "kwwwkkkwwwk", "kwwwk.kwwwk", ".kkk...kkk."], ink: {k: "#4a2c1d", w: "#d6f4ff"}},
    clownnose: {rows: [".rr.", "rwrr", "rrrr", ".rr."], ink: {r: "#e8294f", w: "#ffffff"}},
    blush: {rows: ["pp.......pp", "pp.......pp"], ink: {p: "#e8406f"}},
    beret: {rows: ["....r......", "..rrrrrr...", ".rrrrrrrrr.", "rrrrrrrrrrr", ".ddddddddd."], ink: {r: "#e8294f", d: "#8f1d3a"}},
    pixelshades: {rows: ["kkkkkkkkkkk", "kwkkk.kwkkk", ".kkk...kkk."], ink: {k: "#1b1530", w: "#ffffff"}},
    propeller: {rows: ["rrrr.k.bbbb", "....kkk....", "..kkyyykk..", ".kyyryyyyk.", "kyyyyyyyyyk", "kkkkkkkkkkk"], ink: {k: "#1b1530", r: "#e8294f", b: "#2f6fe4", y: "#ffd93b"}},
    gradcap: {rows: ["....kkk....", "kkkkkkkkkkk", "..kkkkkkk.y", "..kkkkkkk.y", "..kkkkkkk.y"], ink: {k: "#1b1530", y: "#ffd93b"}},
    viking: {rows: ["w.........w", "ww.......ww", ".w.ggggg.w.", "..ggggggg..", ".ggggggggg.", "yyyyyyyyyyy"], ink: {w: "#fff2dc", g: "#9a96a8", y: "#c98a2e"}},
    sprout: {rows: ["gg...gg", "gggdggg", ".ggdgg.", "...d...", "...d..."], ink: {g: "#5cc96a", d: "#2fa84f"}},
    freckles: {rows: ["o.o.....o.o", ".o.......o."], ink: {o: "#c4703a"}},
    loophat: {rows: ["...kkkk...", "..k....k..", ".k..kk..k.", ".k.k..k.k.", "kkkkkkkkkk"], ink: {k: "#2f6fe4"}},
    spiralhat: {rows: ["....kkk....", "...k...k...", "..k.kk..k..", "..k.k...k..", "...k...k...", "kkkkkkkkkkk"], ink: {k: "#7a3fe4"}},
    notehat: {rows: ["ppppppppppp", "..pp...pp..", "..pp...pp..", "..pp...pp..", ".pppp.pppp.", ".pppp.pppp.", "kkkkkkkkkkk"], ink: {p: "#ff5fa2", k: "#7a3fe4"}},
    pianohat: {rows: ["wwwwwwwwwww", "wkwkwkwkwkw", "wwwwwwwwwww", "wwwwwwwwwww", "kkkkkkkkkkk"], ink: {w: "#ffffff", k: "#1b1530"}},
    wordhat: {rows: ["...........", "ppp.bbb.ggg", "ppp.bbb.ggg", "kkkkkkkkkkk", "kwwwwwwwwwk", "kkkkkkkkkkk"], ink: {p: "#ff5fa2", b: "#7ab8ff", g: "#8ee06b", k: "#1b1530", w: "#ffffff"}},
    bookhat: {rows: ["..wwwwwww..", ".wkkkwkkkw.", "wwwwwwwwwww", "kwwwwwwwwwk", "kkkkkkkkkkk"], ink: {w: "#fff2dc", k: "#8f1d3a"}},
    boxhat: {rows: ["..p.....p..", ".ppp...ppp.", "..ppppppp..", "..rrrrrrr..", ".rrryyyrrr.", "..rrrrrrr.."], ink: {p: "#ff5fa2", r: "#e8294f", y: "#ffd93b"}},
    thinkcap: {rows: ["....y......", "...yk......", "..kkkkkkk..", ".kbbbbbbbk.", "kbbwbbbbbbk", "kkkkkkkkkkk", "....kkkk..."], ink: {y: "#ffd93b", k: "#1b1530", b: "#4a6cf0", w: "#ffffff"}},
    bulbhat: {rows: ["...yyyyy...", "..yyywyyy..", "..yyyyyyy..", "...yyyyy...", "....ggg....", "....kkk...."], ink: {y: "#ffe14a", w: "#ffffff", g: "#9aa3b5", k: "#1b1530"}},
    detectivehat: {rows: ["...bbbbb...", "..bbbbbbb..", "..bbbbbbb..", "kkkkkkkkkkk", ".bbbbbbbbb.", "...........", ], ink: {b: "#8a6a4a", k: "#3a2a1a"}},
    rockethat: {rows: ["....r....", "...rrr...", "...wbw...", "...www...", "..rwwwr..", ".rrwwwrr.", "...oyo..."], ink: {r: "#e8294f", w: "#f2f2f8", b: "#7ab8ff", o: "#ff9a3c", y: "#ffd93b"}},
    speedgoggles: {rows: [".kkkk.kkkk.", "kbbwbkbbwbk", "kbbbbkbbbbk", ".kkkk.kkkk."], ink: {k: "#1b1530", b: "#4fd0c8", w: "#ffffff"}},
    captaincap: {rows: ["...wwwww...", "..wwwyyww..", ".wwwwyywww.", ".bbbbbbbbb.", "kkkkkkkk..."], ink: {w: "#ffffff", y: "#ffd93b", b: "#1b3a8a", k: "#1b1530"}},
    teamband: {rows: ["rr.......bb", "yy.......gg"], ink: {r: "#e8294f", y: "#ffd93b", b: "#4aa8f0", g: "#4fd08a"}},
    checkcap: {rows: ["..kwkwkwk..", ".kwkwkwkwk.", "kwkwkwkwkwk", "rrrrrrrrrrr", "rrrrrrr...."], ink: {k: "#1b1530", w: "#ffffff", r: "#e8294f"}},
    champshades: {rows: ["yyyyyyyyyyy", "ykkkyyykkky", ".ykky.ykky."], ink: {y: "#ffd93b", k: "#1b1530"}},
    magnifier: {rows: ["..kkk.......", ".kwwwk......", "kwwbwwk.....", ".kwwwk......", "..kkkoo.....", ".....oo....."], ink: {k: "#1b1530", w: "#d6f4ff", b: "#ffffff", o: "#a06a3a"}},
    gridhat: {rows: ["kkkkkkkkkkk", "kgkwkgkwkgk", "kkkkkkkkkkk", "kwkgkwkgkwk", "kkkkkkkkkkk"], ink: {k: "#1b1530", g: "#4fd08a", w: "#ffffff"}},
    pixelcheeks: {rows: ["pp.......pp", "pp.......pp"], ink: {p: "#ff8fc7"}},
    abacushat: {rows: ["kkkkkkkkkkk", "k.r..b..g.k", "kkkkkkkkkkk", "k..y..p..ok", "kkkkkkkkkkk", "kwwwwwwwwwk"], ink: {k: "#6a4a30", r: "#e8294f", b: "#7ab8ff", g: "#5bc84b", y: "#ffd93b", p: "#ff5fa2", o: "#ff9a3c", w: "#c98a4a"}},
    scorehat: {rows: ["kkkkkkkkkkk", "kgkgkkgggkk", "kgkgkkkgkkk", "kgggkkgggkk", "kkkkkkkkkkk", "..k.....k.."], ink: {k: "#1b1530", g: "#5bf08b"}},
    cardhat: {rows: ["..y.....y..", ".yyy...yyy.", "kkkkkkkkkkk", "kwwkwwkwwwk", "kwrkwbkwgwk", "kkkkkkkkkkk"], ink: {y: "#ffd93b", k: "#1b1530", w: "#ffffff", r: "#e8294f", b: "#7ab8ff", g: "#5bc84b"}},
    filehat: {rows: ["..wwwwwww..", "..wkkkkkw..", ".ooooooooo.", "oooooyoooo.", "ooooooooooo", "kkkkkkkkkkk"], ink: {w: "#fff2dc", k: "#1b1530", o: "#c98a4a", y: "#ffd93b"}},
    bubblehat: {rows: [".kkkkkkkkk.", "kwwwwwwwwwk", "kwbwwbwwbwk", "kwwwwwwwwwk", ".kkkkkwkkk.", "......kk..."], ink: {k: "#1b1530", w: "#ffffff", b: "#4a6cf0"}},
    quotehat: {rows: ["..pp...pp..", "..pp...pp..", "...p....p..", "..p....p...", "kkkkkkkkkkk"], ink: {p: "#ff5fa2", k: "#7a3fe4"}},
    tilehat: {rows: ["yyy.yyy.yyy", "yky.yky.yky", "yyy.yyy.yyy", "kkkkkkkkkkk"], ink: {y: "#f3d08a", k: "#6a4a30"}},
    swaphat: {rows: ["..r........", ".rrrrrrrr..", "..r........", "........b..", "..bbbbbbbb.", "........b.."], ink: {r: "#e8294f", b: "#4aa8f0"}},
    baskethat: {rows: ["...kkkkk...", "..k.....k..", ".ooooooooo.", "oyoyoyoyoyo", "ooooooooooo", ".ooooooooo."], ink: {k: "#6a4a30", o: "#c98a4a", y: "#e0b070"}},
    helpergoggles: {rows: [".kkk...kkk.", "kgggkkkgggk", "kgwgk.kgwgk", ".kkk...kkk."], ink: {k: "#1b1530", g: "#5bc84b", w: "#ffffff"}},
    dialhat: {rows: ["....kkk....", "...kwwwk...", "..kwwrwwk..", "..kwwrwwk..", "...kwwwk...", "kkkkkkkkkkk"], ink: {k: "#1b1530", w: "#d0d6e0", r: "#e8294f"}},
    slidershades: {rows: ["kkkkkkkkkkk", "kbbbkkkbbbk", ".kkk...kkk."], ink: {k: "#1b1530", b: "#7a3fe4"}},
    ringhat: {rows: ["..rrwwwrr..", ".r.......r.", "w.........w", ".r.......r.", "..rrwwwrr.."], ink: {r: "#e8294f", w: "#ffffff"}},
    safetygoggles: {rows: [".ooo...ooo.", "obbbooobbbo", ".ooo...ooo."], ink: {o: "#ff9a3c", b: "#bfe8ff"}},
    arcadecap: {rows: ["...ppppp...", "..ppppppp..", ".ppgpppypp.", ".ppppppppp.", "kkkkkkkkkk."], ink: {p: "#7a3fe4", g: "#5bf08b", y: "#ffd93b", k: "#1b1530"}},
    joystickhat: {rows: ["....rrr....", "....rrr....", ".....k.....", ".....k.....", "..kkkkkkk..", ".kbbbbbbbk.", "kkkkkkkkkkk"], ink: {r: "#e8294f", k: "#1b1530", b: "#4a6cf0"}},
    shellhat: {rows: ["w.w.w.w.w.w", "wwwwwwwwwww", "wwwsswwwsww", ".wwwwwwwww."], ink: {w: "#fff6e0", s: "#ffd93b"}},
    chickhat: {rows: ["....yyy....", "...yykyy...", "...yyyyoo..", "..yyyyyy...", "..yyyyyyy.."], ink: {y: "#ffe14a", k: "#1b1530", o: "#ff9a3c"}},
    returnhat: {rows: ["oo.......oo", "ooo.....ooo", ".ooo...ooo.", "..ooo.ooo..", "...oyyyo...", "....ooo...."], ink: {o: "#ff9a3c", y: "#ffd93b"}},
    // 👗 Dress Up: showy things from the new chapter's gift boxes.
    showhat: {rows: ["...y....", "..yry...", ".yyyyy..", "yyryyyy.", "yyyyyyy.", "kkkkkkk."],
              ink: {y: "#ffd93b", r: "#e8294f", k: "#8a5a00"}},
    diva: {rows: ["y..y.y..y", "yy.yyy.yy", ".yyyyyyy.", "..yyyyy.."], ink: {y: "#ffd93b"}},
    // unlocked by reaching a goal
    gemcrown: {rows: ["k...k...k", "kb.kpk.gk", "kyykyykyk", "kyyyyyyyk", "kbyryygyk", "kkkkkkkkk"], ink: {k: "#8a5a00", y: "#ffd93b", r: "#e8294f", b: "#7ab8ff", g: "#35d0bd", p: "#ff5fa2"}},
    fishhat: {rows: ["...oooo...o", ".oooooooooo", "owkoooyooo.", ".oooooooooo", "...oooo...o"], ink: {o: "#ff9a3c", w: "#ffffff", k: "#1b1530", y: "#ffd93b"}},
    goldshades: {rows: ["yyyyy.yyyyy", "ykkkyyykkky", "ykwky.ykwky", ".yyy...yyy."], ink: {y: "#ffd93b", k: "#1b1530", w: "#9a96a8"}},
    dragon: {rows: ["g.........g", "gg.......gg", ".gg.....gg.", ".ggg...ggg.", "..gg...gg.."], ink: {g: "#9a7ae4"}},
    astro: {rows: ["...wwwww...", "..wbbbbbw..", ".wbbcbbbbw.", ".wbbbbbbbw.", "wwwwwwwwwww", "wrwwwwwwwrw"], ink: {w: "#f5f2ff", b: "#2f3a72", c: "#ffffff", r: "#e8294f"}},
    jarhat: {rows: [".kkkkkkk.", ".kyyyyyk.", "kbbbbbbbk", "kbbrdbbbk", "kbbrrbbgk", "kkkkkkkkk"], ink: {k: "#2c3f6b", y: "#ffd93b", b: "#cdeeff", r: "#e8294f", d: "#1b1530", g: "#5bc84b"}},
    bugcrown: {rows: ["k...k...k", "kr.kgk.bk", "kyykyykyk", "kyyyyyyyk", "kryygyybk", "kkkkkkkkk"], ink: {k: "#2c6b2f", y: "#ffd93b", r: "#e8294f", g: "#5bc84b", b: "#7ab8ff"}},
    captain: {rows: ["..nnnnnnn..", ".nnnnynnnnn", "nnnnyyynnnn", "wwwwwwwwwww", "kkkkkkkkkkk", ".kkkkkk...."], ink: {n: "#2f3a72", y: "#ffd93b", w: "#ffffff", k: "#1b1530"}},
    // ✨ fancy, from the shop
    sunhat: {rows: ["...yyyyy...", "..yyyyyyy..", "..rrrrrwr..", "yyyyyyyyyyy", ".yyyyyyyyy."], ink: {y: "#f2d27a", r: "#ff5fa2", w: "#ffffff"}},
    princess: {rows: ["....w......", "....pw.....", "...ppp.....", "...pwp.....", "..ppppp....", "..pwpppw...", ".ppppppp.w.", ".ppwpppppww", "pppppppp.ww", "yyyyyyyyy.w"], ink: {p: "#ff8fc7", w: "#fff2fb", y: "#ffd93b"}},
    starmask: {rows: [".pypppppyp.", "pp..ppp..pp", "pp..pyp..pp", ".ppp...ppp."], ink: {p: "#c5a3ff", y: "#ffd93b"}},
    diamondtiara: {rows: ["....b....", "...bwb...", "w..bbb..w", "ww.cwc.ww", "ccccccccc"], ink: {b: "#9fe6ff", w: "#ffffff", c: "#c9d4e8"}},
    royalcrown: {rows: ["y....w....y", "yy..yyy..yy", "yyy.yry.yyy", "yyyyyyyyyyy", "ybyygyyryby", "ddddddddddd"], ink: {y: "#ffd93b", d: "#c98a2e", r: "#e8294f", b: "#7ab8ff", g: "#35d0bd", w: "#ffffff"}},
    // ❄️ winter
    bobble: {rows: [".....w.....", "....www....", "...bbbbb...", "..bwbwbwb..", ".bbbbbbbbb.", "wwwwwwwwwww"], ink: {b: "#2f6fe4", w: "#ffffff"}},
    earmuffs: {rows: ["...kkkkk...", "..k.....k..", ".k.......k.", "pp.......pp", "ppp.....ppp", "ppp.....ppp", ".p.......p."], ink: {k: "#9a96a8", p: "#ff8fc7"}},
    snowbeanie: {rows: ["....www....", "...wwwww...", "..bbbbbbb..", ".bwbwbwbwb.", "bbbbbbbbbbb", "wwwwwwwwwww"], ink: {w: "#ffffff", b: "#5b8def"}},
    frostglasses: {rows: ["bbbbb.bbbbb", "bwccbbbwccb", "bccwb.bccwb", ".bbb...bbb."], ink: {b: "#5b8def", c: "#bfe9ff", w: "#ffffff"}},
    snowmanhat: {rows: ["...kkk...", "...kkk...", "..kkkkk..", "..wwwww..", ".wwkwkww.", ".wwwowww.", "..wwwww..", ".wwwwwww.", ".wwwkwww.", "..wwwww.."], ink: {k: "#1b1530", w: "#ffffff", o: "#ff9a3c"}},
    frostcrown: {rows: ["w...c...w", "c..wcw..c", "cw.ccc.wc", "ccccccccc", "cbcbcbcbc", "ccccccccc"], ink: {w: "#ffffff", c: "#9fd8ee", b: "#5b8def"}},
    santa: {rows: ["....rrr....", "...rrrrrr..", "..rrrrrrrww", ".rrrrrrr.ww", "wwwwwwwwwww", "wwwwwwwwwww"], ink: {r: "#e8294f", w: "#ffffff"}},
    antlers: {rows: ["b.b.....b.b", ".bb.....bb.", "..b.....b..", "..bb...bb.."], ink: {b: "#a0673a"}},
    // 🎉 The class party meter's Bubble helmet: a glass dome you can see the pal through.
    bubblehelmet: {rows: ["..bbbbbbb..", ".bww.....b.", "bw........b", "b.........b", "b.........b", ".b.......b.", "..bbbbbbb.."],
                   ink: {b: "#3f8fc8", w: "#ffffff"}},
  };
  // Sparkles are a few colours that fly off a pal while it moves.
  const SPARKLE_INK = {goldspark: ["#ffd93b", "#fff2a6"], heartspark: ["#ff5fa2", "#ffc9e3"], rainbow: ["#ff5fa2", "#ffd93b", "#35d0bd", "#7ab8ff", "#c5a3ff"],
                       icespark: ["#7ab8ff", "#d6f4ff", "#ffffff"], leafspark: ["#35d0bd", "#8ee06b", "#eaffd6"],
                       galaxyspark: ["#7a3fe4", "#c5a3ff", "#2f6fe4", "#ffffff"], candyspark: ["#ff8fc7", "#ffffff", "#7ab8ff"],
                       firespark: ["#ff9a3c", "#ffd93b", "#e8294f"], codespark: ["#3ddc84", "#b8f5c8", "#ffffff"], petalspark: ["#ff8fc7", "#ffc9e3", "#fff2fb"], bubblespark: ["#d6f4ff", "#7ab8ff", "#ffffff"], friendspark: ["#ff5fa2", "#ffd93b", "#8ee06b", "#7ab8ff"],
                       superspark: ["#ffd93b", "#ffffff", "#ff9a3c", "#ffd93b"],
                       chestspark: ["#ffd93b", "#c98a2e", "#fff2a6"], musicspark: ["#c2258c", "#7a3fe4", "#ffffff"],
                       butterflyspark: ["#ff9fb5", "#ffd27a", "#c7b4f0", "#8ee06b"], snowspark: ["#ffffff", "#d6f4ff", "#9fd8ee"], auroraspark: ["#3ddc84", "#35d0bd", "#7a3fe4", "#c5a3ff"],
                       loopspark: ["#35d0bd", "#7ab8ff", "#ffffff"],
                       notespark: ["#7a3fe4", "#ff5fa2", "#ffd93b", "#ffffff"],
                       letterspark: ["#ff5fa2", "#7ab8ff", "#ffd93b", "#8ee06b"],
                       givespark: ["#ff9a3c", "#ffd93b", "#7ab8ff", "#ffffff"],
                       cardspark: ["#ffffff", "#e8294f", "#1b1530", "#ffd93b"],
                       zapspark: ["#ffe14a", "#ffffff", "#7ab8ff"],
                       findspark: ["#ffd93b", "#ffffff", "#ff5fa2"],
                       zipspark: ["#ffd93b", "#fff2a6", "#7ab8ff"], teamspark: ["#e8294f", "#ffd93b", "#4aa8f0", "#4fd08a"],
                       finishspark: ["#ffffff", "#1b1530", "#ffd93b"],
                       numberspark: ["#5bf08b", "#7ab8ff", "#ffd93b", "#ff5fa2"], gridspark: ["#4fd08a", "#2fb56f", "#ffffff"],
                       chatspark: ["#ffffff", "#4a6cf0", "#ff5fa2"], swapspark: ["#f3d08a", "#e8294f", "#4aa8f0"],
                       helperspark: ["#c98a4a", "#5bc84b", "#ffd93b"], dialspark: ["#d0d6e0", "#e8294f", "#7a3fe4"],
                       safespark: ["#e8294f", "#ffffff", "#4fd08a"], gamespark: ["#5bf08b", "#ff5fa2", "#ffd93b", "#4a6cf0"],
                       hatchspark: ["#fff6e0", "#ffe14a", "#ff9a3c"],
                       glamspark: ["#ff5fa2", "#ffd93b", "#c5a3ff", "#ffffff"], pawspark: ["#8a5a3c", "#ffb3c8", "#ffffff", "#d9a066"],
                       bonespark: ["#ffffff", "#f3ead2", "#d9a066"], ladyspark: ["#e8294f", "#1b1530", "#ffffff"]};
  Object.assign(SPARKLE_INK, MORE.SPARKLES || {});
  const FRIEND_INK = {cat: "#ffc266", bunny: "#c5a3ff", kid: "#7ab8ff", bean: "#8ee06b"};
  const FRIEND_ART = {cat: "Cat", bunny: "Bunny", kid: "Kid", bean: "Bean"};
  // 🐾 Pets (pixel.py PETS): one chibi template, drawn by ~/pixel-night5/pets_art.py. 14 wide, 16 tall.
  const PET_ART = {"puppy":{"rows":["..............","..............","..............","..............","kkkkkkkkkkkkkk","kEkHHHHHHHHkEk","kEHHHHHHHHHHEk","kEHHeHHHHeHHEk",".kHcHHmmHHcHk.","..kHHHHHHHHkk.","...kBBBBBBk.H.","..kBBBBBBBBkk.","..kBBbbbbBBk..","..kBBbbbbBBk..","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#d9a066","E":"#8a5a3c","H":"#d9a066","b":"#fff3dc","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#1b1530"}},"kitten":{"rows":["..............","..............","..k........k..","..kpk....kpk..","..kHkkkkkkHk..","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kHcHHmmHHcHk.","..kHHHHHHHHkk.","...kBBBBBBk.Bk","..kBBBBBBBBkBk","..kBBbbbbBBkBk","..kBBbbbbBBk..","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#9aa3b5","H":"#9aa3b5","b":"#ffffff","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#ff8fc7","p":"#ff8fc7"}},"bunny":{"rows":["...kk....kk...","..kHpk..kpHk..","..kHpk..kpHk..","..kHpk..kpHk..","...kkkkkkkk...","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kHcHHmmHHcHk.","..kHHHHHHHHk..","...kBBBBBBk...","..kBBBBBBBBk..","..kBBbbbbBBkbk","..kBBbbbbBBkk.","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#ffffff","H":"#ffffff","b":"#ffe6ef","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#ff8fc7","p":"#ff8fc7"}},"hamster":{"rows":["..............","..............","..............","..kk......kk..",".kpkkkkkkkkpk.","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kbcbbmmbbcbk.","..kbbbbbbbbk..","...kBBBBBBk...","..kBBBBBBBBk..","..kBBbbbbBBk..","..kBBbbbbBBk..","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#f0a95a","H":"#f0a95a","b":"#fff3dc","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#1b1530","p":"#ff8fc7"}},"chick":{"rows":["..............","..............","......k.......",".....kHk......","...kkkkkkkk...","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kHcHmmmmHcHk.","..kHHHHHHHHk..","...kBBBBBBk...",".kBBBBBBBBBBk.",".kBBBbbbbBBBk.","..kBBbbbbBBk..","...kBBBBBBk...","....oo..oo...."],"ink":{"B":"#ffd93b","H":"#ffd93b","b":"#fff7c2","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#ff9a3b","o":"#ff9a3b"}},"frog":{"rows":["..............","..............","..............","..kkk....kkk..",".kwwwkkkkwwwk.",".kwekHHHHkwek.",".kHHHHHHHHHHk.",".kHHHHHHHHHHk.",".kHcmmmmmmcHk.","..kHHHHHHHHk..","...kBBBBBBk...","..kBBBBBBBBk..","..kBBbbbbBBk..","..kBBbbbbBBk..","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#5bc84b","H":"#5bc84b","b":"#c8f0a0","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#e8294f","w":"#ffffff"}},"turtle":{"rows":["..............","..............","..............","..............","...kkkkkkkk...","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kHcHHmmHHcHk.","..kHHHHHHHHk..","..kkkkkkkkkk..",".kBbBbBbBbBbk.","kHkbBbBbBbBkHk","kHkBbBbBbBbkHk",".kkkkkkkkkkkk.","..kHk....kHk.."],"ink":{"B":"#3e9a4a","H":"#8ed06b","b":"#7ccf63","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#2a6a30"}},"piggy":{"rows":["..............","..............","..............","..kk......kk..","..kpkkkkkkpk..","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kHcHrrrrHcHk.","..kHHrrrkHHk..","...kBBBBBBk...","..kBBBBBBBBkBk","..kBBbbbbBBkk.","..kBBbbbbBBk..","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#ffb3c8","H":"#ffb3c8","b":"#ffd6e2","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","p":"#ff7fa5","r":"#ff7fa5"}},"fox":{"rows":["..............","..............","..k........k..","..kpk....kpk..","..kHkkkkkkHk..","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kwcwwmmwwcwk.","..kwwwwwwwwk..","...kBBBBBBk.k.","..kBBBBBBBBkBk","..kBBbbbbBBkBk","..kBBbbbbBBkBw","...kBkkkkBk.kk","...kk....kk..."],"ink":{"B":"#f07a2a","H":"#f07a2a","b":"#ffffff","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#1b1530","p":"#1b1530","w":"#ffffff"}},"panda":{"rows":["..............","..............","..kkk....kkk..",".kEEEk..kEEEk.",".kEEkkkkkkEEk.","..kHHHHHHHHk..",".kHddHHHHddHk.",".kHdeHHHHedHk.",".kHcHHmmHHcHk.","..kHHHHHHHHk..","...kBBBBBBk...","..kBBBBBBBBk..","..kBBbbbbBBk..","..kBBbbbbBBk..","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#1b1530","E":"#1b1530","H":"#ffffff","b":"#ffffff","c":"#ff8fc7","d":"#1b1530","e":"#ffffff","k":"#1b1530","m":"#1b1530"}},"penguin":{"rows":["..............","..............","..............","..............","...kkkkkkkk...","..kHHHHHHHHk..",".kHHwwHHwwHHk.",".kHwewwwwewHk.",".kHcwwmmwwcHk.","..kHwwwwwwHk..","...kBBBBBBk...","..kBBBBBBBBk..","..kBBbbbbBBk..","..kBBbbbbBBk..","...kBkkkkBk...","...oo....oo..."],"ink":{"B":"#2a3a5c","H":"#2a3a5c","b":"#ffffff","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#ff9a3b","o":"#ff9a3b","w":"#ffffff"}},"owl":{"rows":["..............","..............","..............","..kk......kk..","..kHkkkkkkHk..","..kHHHHHHHHk..",".kHwwwHHwwwHk.",".kHwewHHwewHk.",".kHwwwmmwwwHk.","..kHHHHHHHHk..","...kBBBBBBk...","..kBBBBBBBBk..","..kBBbbbbBBk..","..kBBbbbbBBk..","...kBkkkkBk...","...oo....oo..."],"ink":{"B":"#a0723e","H":"#a0723e","b":"#e8d2a8","e":"#1b1530","k":"#1b1530","m":"#ffb02e","o":"#ffb02e","w":"#ffffff"}},"axolotl":{"rows":["..............","..............","..............","..............","g..kkkkkkkk..g",".gkHHHHHHHHkg.","gkHHHHHHHHHHkg",".kHHeHHHHeHHk.","gkHcHHmmHHcHkg","..kHHHHHHHHk..","...kBBBBBBk...","..kBBBBBBBBk..","..kBBbbbbBBk..","..kBBbbbbBBk..","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#ffa8c8","H":"#ffa8c8","b":"#ffd6e4","c":"#ff8fc7","e":"#1b1530","g":"#ff5f9a","k":"#1b1530","m":"#c2457a"}},"koala":{"rows":["..............","..............",".kkk......kkk.","kEEEk....kEEEk","kEEEkkkkkkEEEk",".kkHHHHHHHHkk.",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kHcHmmmmHcHk.","..kHHHmmHHHk..","...kBBBBBBk...","..kBBBBBBBBk..","..kBBbbbbBBk..","..kBBbbbbBBk..","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#a8a8b8","E":"#e8e8f0","H":"#a8a8b8","b":"#e8e8f0","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#3a3358"}},"unicorn":{"rows":["......kk......","......ky......","..k..kyyk..k..","..kpk.kk.kuk..","..kHkkkkkkHk..",".pkHHHHHHHHku.","ukHHHHHHHHHHkp","pkHHeHHHHeHHk.","ukHcHHmmHHcHk.","..kHHHHHHHHk..","...kBBBBBBk...","..kBBBBBBBBku.","..kBBbbbbBBkp.","..kBBbbbbBBku.","...kBkkkkBk.p.","...kk....kk..."],"ink":{"B":"#ffffff","H":"#ffffff","b":"#fff0f7","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#ff8fc7","p":"#ff8fc7","u":"#9ad2ff","y":"#ffd93b"}},"dragon":{"rows":["..............","..............","..kk......kk..","..kyk....kyk..","..kHkkkkkkHk..","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kHcHHmmHHcHk.","..kHHHHHHHHk..","k..kBBBBBBk..k","okkBBBBBBBBkko","ookBBbbbbBBkoo","k.kBBbbbbBBkBk","...kBkkkkBk.k.","...kk....kk.k."],"ink":{"B":"#5bc84b","H":"#5bc84b","b":"#ffe08a","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#2a6a30","o":"#ff7fa5","y":"#ffd93b"}},"starcat":{"rows":["............y.","...........yyy","..k........ky.","..kpk....kpk..","..kHkkkkkkHk..","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kHcHHmmHHcHk.","..kHHHyHHHHk..","...kBBBBBBk.yk","..kBBBBByBBkBk","..kBybbbbBBkBk","..kBBbbbbBBkk.","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#8f7bff","H":"#8f7bff","b":"#c9beff","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#ffd93b","p":"#ffd93b","y":"#ffd93b"}},"slime":{"rows":["..............","..............","..............","..............","..............","......kkk.....","....kkrrrkk...","...krwrrrrrk..","..koooooooook.","..kyyeyyyeyyk.",".kgcggmmgggcgk",".kgggggggggggk",".kuuuuuuuuuuuk",".kvvvvvvvvvvvk","..kkkkkkkkkkk.",".............."],"ink":{"c":"#ff8fc7","e":"#1b1530","g":"#5bd08b","k":"#1b1530","m":"#1b1530","o":"#ffa040","r":"#ff5f7a","u":"#7ab8ff","v":"#c5a3ff","w":"#ffffff","y":"#ffd93b"}},"polarbear":{"rows":["..............","..............","..kkk....kkk..",".kEEEk..kEEEk.",".kEEkkkkkkEEk.","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kHcHmmmmHcHk.","..kHHHmmHHHk..","...kBBBBBBk...","..kBBBBBBBBk..","..kBBbbbbBBk..","..kBBbbbbBBk..","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#f6f8ff","E":"#dfe6f4","H":"#f6f8ff","b":"#e2e9f6","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#1b1530"}},"arcticfox":{"rows":["..............","..............","..k........k..","..kpk....kpk..","..kHkkkkkkHk..","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kwcwwmmwwcwk.","..kwwwwwwwwk..","...kBBBBBBk.k.","..kBBBBBBBBkBk","..kBBbbbbBBkBk","..kBBbbbbBBkBp","...kBkkkkBk.kk","...kk....kk..."],"ink":{"B":"#ffffff","H":"#ffffff","b":"#e8f0fb","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","m":"#1b1530","p":"#bcd0ea","w":"#e8f0fb"}},"snowowl":{"rows":["..............","..............","..............","..kk......kk..","..kHkkkkkkHk..","..kHHHHHHHHk..",".kHwwwHHwwwHk.",".kHwewHHwewHk.",".kHwwwmmwwwHk.","..kHHHHHHHHk..","...kBBBBBBk...","..kBdBBBBdBk..","..kBBdbbdBBk..","..kBBbbbbBBk..","...kBkkkkBk...","...oo....oo..."],"ink":{"B":"#ffffff","H":"#ffffff","b":"#eef3fb","d":"#9aa3b5","e":"#1b1530","k":"#1b1530","m":"#ffb02e","o":"#ffb02e","w":"#fff7c2"}},"reindeer":{"rows":[".ak........ka.","aak........kaa",".aak......kaa.","..kak....kak..","..kHkkkkkkHk..","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kHcHHrrHHcHk.","..kHHHHHHHHk..","...kBBBBBBk...","..kBBBBBBBBk..","..kBBbbbbBBk..","..kBBbbbbBBk..","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#b07a4a","H":"#b07a4a","a":"#7a5230","b":"#f0dcc0","c":"#ff8fc7","e":"#1b1530","k":"#1b1530","r":"#e8294f"}},"phoenixchick":{"rows":["......y.......",".....yry......","....yrrry.....","....kkrkk.....","..kkHHHHHHkk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kHcHmmmmHcHk.","..kHHHHHHHHk..","...kBBBBBBk...","yrkBBBBBBBBkry","yrkBBbbbbBBkry",".ykBBbbbbBBky.","..kBBBBBBBBk..","...kkkkkkkk...","....oo..oo...."],"ink":{"B":"#ff7a2f","H":"#ff9a3c","b":"#ffd93b","c":"#ff5f7a","e":"#1b1530","k":"#1b1530","m":"#ffd93b","o":"#ffb02e","r":"#e8452f","y":"#ffd93b"}},"crystalfox":{"rows":["..............","......g.......","..k..ggg...k..","..kpk.g..kpk..","..kHkkkkkkHk..","..kHHHHHHHHk..",".kHHHHHHHHHHk.",".kHHeHHHHeHHk.",".kwcwwmmwwcwk.","..kwwwwwwwwk..","...kBBBBBBk.k.","..kBBBBBBBBkBk","..kBBbbbbBBkBk","..kBBbbbbBBkBg","...kBkkkkBk.kg","...kk....kk..."],"ink":{"B":"#8fd8f0","H":"#8fd8f0","b":"#ffffff","c":"#ff8fc7","e":"#1b1530","g":"#c5a3ff","k":"#1b1530","m":"#1b1530","p":"#4fd0ea","w":"#e6fbff"}},"galaxybunny":{"rows":["...kk....kk...","..kHpk..kpHk..","..kHpk..kpHk..","..kHpk..kpHk..","...kkkkkkkk...","..kHHHHsHHHk..",".kHsHHHHHHHHk.",".kHHeHHHHeHHk.",".kHcHHmmHHcHk.","..kHHHHHHsHk..","...kBBBBBBk...","..kBsBBBBBBk..","..kBBbbbbBBkbk","..kBBbbsbBBkk.","...kBkkkkBk...","...kk....kk..."],"ink":{"B":"#3a2f8a","H":"#4a3fa8","b":"#8a6fe8","c":"#ff8fd6","e":"#fff6c8","k":"#1b1530","m":"#ff8fd6","p":"#ff8fd6","s":"#ffd93b"}}};
  const PET_SPRITES = {};
  const PET_VOICE = {puppy: "woof", kitten: "meow", bunny: "squeak", hamster: "squeak", chick: "peep", frog: "ribbit", turtle: "pop",
                     piggy: "oink", fox: "woof", panda: "squeak", penguin: "peep", owl: "hoot", axolotl: "blip", koala: "squeak",
                     unicorn: "chime", dragon: "roar", starcat: "chime", slime: "boing",
                     polarbear: "squeak", arcticfox: "woof", snowowl: "hoot", reindeer: "ding"};
  // 💕 What a pet's love wins it, drawn over the pet's picture at [column, row] of its 14 by 16 art.
  // 🎀 A collar is a band across the neck (row 10 of the pet's art), and the bell collar has a bell.
  const PET_COLLARS = {red: ["#e8294f"], blue: ["#2f6fe4"], pink: ["#ff5fa2"], bell: ["#e8294f", "#ffd93b"], gold: ["#ffd93b", "#fff2a6"],
                       rainbow: ["#ff5fa2", "#ffd93b", "#35d0bd", "#7ab8ff", "#c5a3ff", "#ff9a3c"],
                       diamond: ["#8ff0ff", "#ffffff", "#4fd0ea", "#e6fbff"], galaxy: ["#251a5a", "#ff8fd6", "#ffd93b", "#8ff0ff", "#b98af0"]};
  const PET_DRESS = {
    bow: {at: [0, 2], sprite: rowsSprite(["pp.pp", "pprpp", "pp.pp"], {p: "#ff5fa2", r: "#c2258c"})},
    crown: {at: [4, 1], sprite: rowsSprite(["y.yy.y", "yyyyyy", "yryyry"], {y: "#ffd93b", r: "#e8294f"})},
  };
  function petPicture(kind, scale = 1, shiny = false) {
    const key = kind + "@" + scale + (shiny ? "*" : ""), art = PET_ART[kind];
    if (!art) return null;
    // ✨ A shiny pet has a golden outline.
    return PET_SPRITES[key] || (PET_SPRITES[key] = rowsSprite(art.rows, shiny ? Object.assign({}, art.ink, {k: "#c98a2e"}) : art.ink, scale));
  }

  // 🍓 How big a pet is drawn at each step of growing up (pixel_magic.py PET_GROW), in screen pixels a square.
  const PET_ZOOM = [2, 2.5, 3, 4, 4], LEGEND = 4, PET_WING = ["....ww.", "..wwwww", ".wwwwyw", "wwwyyww", ".wwwwww", "...www.", "....w.."];
  const PET_GLOW = ["#ffd93b", "#ff8fc7", "#7ab8ff", "#8ee06b", "#ffffff"];
  let petWing = null;
  /** A pet with all it wears, its feet at 0, 0, at 2 pixels a square. Scale it for its size. A rider goes
   *  between its two parts: "back" is a Legend's glow and wings, and "front" is the pet. */
  function petBody(g, p, now, still, part) {
    const art = petPicture(p.kind, 2, p.shiny), top = -art.height + 2;
    if ((p.stage || 0) >= LEGEND && part !== "front") {        // a glow, and wings behind it
      petWing = petWing || rowsSprite(PET_WING, {w: "#ffffff", y: "#ffe58a"});
      const beat = still ? 0 : Math.sin(now / 160) * .35, light = g.createRadialGradient(0, -14, 4, 0, -14, 26);
      light.addColorStop(0, "#fff3a8cc"); light.addColorStop(1, "#ffd93b00");
      g.fillStyle = light; g.beginPath(); g.arc(0, -14, 26, 0, 7); g.fill();
      for (const side of [-1, 1]) {
        g.save(); g.translate(side * 9, -14); g.scale(-side, 1); g.rotate(-.2 + beat);
        g.fillStyle = "#b98a1e"; g.drawImage(petWing, -14.5, -9, 15, 15); g.restore();
      }
    }
    if (part === "back") return;
    g.drawImage(art, -art.width / 2, top);
    const collar = p.collar && PET_COLLARS[p.collar];
    if (collar) {
      const left = -art.width / 2 + 4 * 2;
      for (let c = 0; c < 6; c++) { g.fillStyle = collar[c % collar.length]; g.fillRect(left + c * 2, top + 20, 2, 2); }
      if (p.collar === "bell") { g.fillStyle = "#1b1530"; g.fillRect(-2, top + 21, 4, 4); g.fillStyle = "#ffd93b"; g.fillRect(-1, top + 22, 2, 2); }
    }
    const hat = p.hat && WEAR_SPRITES[p.hat];
    if (hat) g.drawImage(hat, -hat.width, top + 10 - hat.height * 2, hat.width * 2, hat.height * 2);
    for (const key of p.dress || []) {
      const d = PET_DRESS[key];
      if (hat && key === "crown") continue;     // a hat on top hides the tiny crown
      if (d) g.drawImage(d.sprite, 0, 0, d.sprite.width, d.sprite.height, -art.width / 2 + d.at[0] * 2, top + d.at[1] * 2, d.sprite.width * 2, d.sprite.height * 2);
    }
  }

  function sprite(w, h) {
    const cv = document.createElement("canvas");
    cv.width = w; cv.height = h;
    return cv;
  }
  const KEEP_POSES = 80;             // pictures of poses kept for each pal (see picture() in puppet)
  const scratches = new Map();      // one small canvas for each size, shared by every pal's new poses
  function scratch(wide) {
    let one = scratches.get(wide);
    if (!one) {
      const small = sprite(wide, wide), sg = small.getContext("2d");
      scratches.set(wide, one = {small, sg, px: sg.createImageData(wide, wide)});
    }
    return one;
  }
  function rowsSprite(rows, ink, scale = 1) {
    const cv = sprite(rows[0].length * scale, rows.length * scale), g = cv.getContext("2d");
    rows.forEach((row, y) => Array.from(row).forEach((ch, x) => {
      if (ch === ".") return;
      g.fillStyle = ink[ch];
      g.fillRect(x * scale, y * scale, scale, scale);
    }));
    return cv;
  }

  // ---- A pal made of moving parts --------------------------------------------------
  // Each frame gets its own rig, built the first time it's needed. Pictures of poses
  // are kept, because a pose comes round again and again.
  function puppet(pal, scale, seed = 1) {
    const frames = pal.frames.map(PixelArt.decode), rigs = [], kept = new Map();
    const rigOf = i => rigs[i] || (rigs[i] = PixelRig.build(frames[i] || frames[0], pal.size, pal.palette, i === 0 ? pal.marks || "" : ""));
    const lifeline = PixelRig.life(seed);
    let rgbaKept = null;
    function colours() {       // the palette as RGBA bytes, worked out once by letting a canvas read each colour
      if (rgbaKept) return rgbaKept;
      const cv = sprite(1, 1), g = cv.getContext("2d", {willReadFrequently: true});
      rgbaKept = pal.palette.map(c => {
        g.clearRect(0, 0, 1, 1); g.fillStyle = "#0000"; g.fillStyle = c; g.fillRect(0, 0, 1, 1);
        return g.getImageData(0, 0, 1, 1).data;
      });
      return rgbaKept;
    }
    function picture(i, pose) {
      const rig = rigOf(i), tidy = PixelRig.tidy(pose), key = i + JSON.stringify(tidy);
      let cv = kept.get(key);
      if (cv) { kept.delete(key); kept.set(key, cv); return cv; }        // used again: it goes to the back of the queue
      const out = PixelRig.render(rig, frames[i] || frames[0], tidy), wide = rig.wide;
      // One pixel a square, then blown up in one go: a square at a time was hundreds of
      // fillRects for every new pose, and with a whole class walking that was most of a frame.
      const {small, sg, px} = scratch(wide), rgba = colours();
      px.data.fill(0);
      for (let n = 0; n < out.length; n++) {
        if (out[n] < 0 || !rgba[out[n]]) continue;
        px.data.set(rgba[out[n]], n * 4);
      }
      sg.putImageData(px, 0, 0);
      // 🧠 A walking pal makes new poses all the time (hundreds a minute), so only the last
      // KEEP_POSES are kept, and the oldest one's canvas is painted over for the new pose:
      // keeping 500 of them each was a lot of memory for a class of pals on a Chromebook.
      if (kept.size >= KEEP_POSES) {
        const [oldKey, old] = kept.entries().next().value;
        kept.delete(oldKey);
        if (old.width === wide * scale) cv = old;
      }
      cv = cv || sprite(wide * scale, wide * scale);
      const g = cv.getContext("2d");
      g.clearRect(0, 0, cv.width, cv.height);
      g.imageSmoothingEnabled = false;
      g.drawImage(small, 0, 0, wide * scale, wide * scale);
      kept.set(key, cv);
      return cv;
    }
    const names = pal.names || [];
    return {rigOf, picture, lifeline, scale, frames: frames.length, names,
            // Where the picture goes so the feet land on (x, base).
            draw(g, i, pose, x, base, {flip = false, squeeze = 1, size = 1, tilt = 0} = {}) {
              const rig = rigOf(i), img = picture(i, pose), s = scale * size, w = rig.wide * s;
              g.save();
              g.translate(Math.round(x), Math.round(base));
              if (tilt) g.rotate(tilt);
              g.scale((flip ? -1 : 1) * squeeze, 1);
              g.drawImage(img, -(rig.pad + rig.axis + .5) * s, -(rig.pad + rig.feet + 1) * s, w, w);
              g.restore();
            }};
  }
  // What a pal looks like right now, from what it's doing and how it feels.
  function livePose(rig, lifeline, t, {move, moveT, jump, mood, talk, aim, facing}) {
    const p = move ? Object.assign({}, PixelRig.pose(move, move === "jump" ? jump : moveT, rig))
                   : Object.assign({}, PixelRig.pose("idle", t, rig));
    const face = mood && PixelRig.MOODS[mood];
    if (face && !p.eyes) Object.assign(p, face);
    if (!p.eyes || p.eyes === "open") {
      const glance = lifeline.eyes(t, aim || (face && face.look));
      if (glance.eyes === "shut") p.eyes = "shut"; else if (!p.eyes) p.eyes = "open";
      if (!p.look) p.look = glance.look;
    }
    if (aim) {                     // the head turns with the eyes
      const k = Math.max(1, Math.round(rig.size / 16));
      p.headX = (p.headX || 0) + aim[0] * k;
      p.headY = (p.headY || 0) + aim[1] * k;
    }
    if (talk) p.mouth = Math.floor(t * 8) % 2 ? "open" : p.mouth;
    return p;
  }

  // ---- Scenes: each one is drawn once and kept ----------------------------------------
  function dots(g, list, size = 1) { for (const [x, y] of list) g.fillRect(x, y, size, size); }
  function seeded(n) { let s = n; return () => (s = s * 16807 % 2147483647) / 2147483647; }
  function hill(g, y, height, width, shift, colour) {
    g.fillStyle = colour;
    for (let x = 0; x < W; x++) g.fillRect(x, y - Math.round(Math.sin((x + shift) / width) * height), 1, H);
  }
  function cloud(g, x, y, colour = "#ffffff") {
    g.fillStyle = colour;
    g.fillRect(x + 6, y, 18, 4); g.fillRect(x, y + 4, 32, 6); g.fillRect(x + 10, y - 3, 8, 3);
  }
  function tree(g, x, y) {
    g.fillStyle = "#6e4426"; g.fillRect(x + 6, y + 18, 5, 16);
    g.fillStyle = "#1f8a4c"; g.fillRect(x, y + 6, 18, 14); g.fillRect(x + 3, y, 12, 24);
    g.fillStyle = "#35b868"; g.fillRect(x + 3, y + 4, 8, 6);
  }
  function pine(g, x, y) {
    g.fillStyle = "#5a3b24"; g.fillRect(x + 7, y + 26, 4, 6);
    for (let i = 0; i < 4; i++) {
      g.fillStyle = "#14633a"; g.fillRect(x + 6 - i * 2, y + i * 7, 6 + i * 4, 7);
      g.fillStyle = "#ffffff"; g.fillRect(x + 6 - i * 2, y + i * 7, 6 + i * 4, 2);
    }
  }
  const SCENE_ART = {
    wedding(g) {
      g.fillStyle = "#bfe6ff"; g.fillRect(0, 0, W, H);
      g.fillStyle = "#e3f4ff"; g.fillRect(0, 60, W, 50);
      cloud(g, 26, 20); cloud(g, 250, 14); cloud(g, 110, 34, "#f6fbff");
      hill(g, 118, 12, 46, 20, "#a7e3a0");
      hill(g, 130, 7, 30, 120, "#7fd38d");
      tree(g, 14, 94); tree(g, 288, 92);
      g.fillStyle = "#59c170"; g.fillRect(0, 140, W, 40);
      // The path down the middle.
      for (let y = 140; y < H; y++) {
        const half = 14 + (y - 140) * .9;
        g.fillStyle = y % 6 < 3 ? "#ffd3e6" : "#ffc2dc";
        g.fillRect(160 - half, y, half * 2, 1);
      }
      // The arch, with flowers all the way round.
      g.fillStyle = "#ffffff";
      g.fillRect(118, 62, 7, 84); g.fillRect(195, 62, 7, 84);
      for (let a = 0; a <= 28; a++) {
        const t = Math.PI * a / 28, x = 160 - Math.cos(t) * 40, y = 62 - Math.sin(t) * 34;
        g.fillStyle = "#ffffff"; g.fillRect(x - 3, y - 3, 7, 7);
      }
      const rnd = seeded(23), bloom = ["#ff8fc7", "#ff5fa2", "#ffd93b", "#ffffff", "#c5a3ff"];
      for (let a = 0; a <= 40; a++) {
        const t = Math.PI * a / 40, x = 160 - Math.cos(t) * 40, y = 62 - Math.sin(t) * 34;
        g.fillStyle = bloom[Math.floor(rnd() * bloom.length)];
        g.fillRect(x - 3 + rnd() * 5, y - 3 + rnd() * 5, 3, 3);
      }
      for (let y = 66; y < 144; y += 3) for (const x of [118, 124, 195, 201]) {
        g.fillStyle = bloom[Math.floor(rnd() * bloom.length)];
        g.fillRect(x + rnd() * 3 - 1, y, 3, 3);
      }
      // A heart hanging in the arch.
      g.fillStyle = "#ff5fa2";
      for (const [x, y, w] of [[153, 70, 5], [160, 70, 5], [152, 72, 15], [153, 75, 13], [155, 77, 9], [157, 79, 5], [159, 81, 1]]) g.fillRect(x, y, w, 2);
      // Chairs for the guests.
      for (const side of [0, 1]) for (let i = 0; i < 3; i++) {
        const x = side ? 216 + i * 26 : 80 - i * 26;
        g.fillStyle = "#ffffff"; g.fillRect(x, 128, 16, 3); g.fillRect(x, 118, 3, 20); g.fillRect(x + 13, 130, 3, 8);
        g.fillStyle = "#ff8fc7"; g.fillRect(x, 116, 4, 4);
      }
      // Flags along the top.
      for (let x = 6; x < W; x += 22) {
        g.fillStyle = ["#ff8fc7", "#ffd93b", "#7ab8ff", "#c5a3ff"][(x - 6) / 22 % 4];
        for (let i = 0; i < 8; i++) g.fillRect(x + i, 4 + Math.floor(x / 22) % 2 * 2, 16 - i * 2, 1);
      }
      for (let i = 0; i < 40; i++) { g.fillStyle = bloom[i % 5]; g.fillRect(rnd() * W, 146 + rnd() * 32, 2, 2); }
    },
    stage(g) {
      g.fillStyle = "#2a1140"; g.fillRect(0, 0, W, H);
      g.fillStyle = "#3b1a59"; g.fillRect(44, 20, W - 88, 130);
      const rnd = seeded(7); g.fillStyle = "#6a4a8c";
      for (let i = 0; i < 26; i++) g.fillRect(50 + rnd() * (W - 100), 26 + rnd() * 100, 1, 1);
      for (const side of [0, 1]) for (let i = 0; i < 6; i++) {
        const x = side ? W - 8 - i * 8 : i * 8, tuck = Math.max(0, 5 - i) * 5;
        g.fillStyle = i % 2 ? "#a81c3f" : "#d42a52";
        g.fillRect(x, 0, 8, 150 - (5 - i) * 2 + tuck / 5);
      }
      for (let i = 0; i < 20; i++) { g.fillStyle = i % 2 ? "#a81c3f" : "#d42a52"; g.fillRect(i * 16, 0, 16, 14 + (i % 2) * 4); }
      g.fillStyle = "#ffd93b"; g.fillRect(0, 14, W, 2);
      g.fillStyle = "#b66f30"; g.fillRect(0, 150, W, 30);
      g.fillStyle = "#94551f"; for (let x = 0; x < W; x += 40) g.fillRect(x, 150, 1, 30);
      g.fillStyle = "#d18a45"; g.fillRect(0, 150, W, 2);
    },
    park(g) {
      g.fillStyle = "#8fd8ff"; g.fillRect(0, 0, W, H);
      g.fillStyle = "#ffe066"; g.fillRect(264, 18, 20, 20); g.fillRect(260, 22, 28, 12);
      cloud(g, 34, 22); cloud(g, 150, 38); cloud(g, 214, 14);
      hill(g, 112, 16, 40, 0, "#7fd38d");
      hill(g, 128, 9, 26, 90, "#59c170");
      tree(g, 40, 92); tree(g, 248, 86); tree(g, 136, 100);
      g.fillStyle = "#49ad5f"; g.fillRect(0, 140, W, 40);
      g.fillStyle = "#e5c98f"; g.fillRect(0, 150, W, 16);
      g.fillStyle = "#cdae70"; g.fillRect(0, 150, W, 1); g.fillRect(0, 165, W, 1);
      const rnd = seeded(11); g.fillStyle = "#ff8fc7";
      for (let i = 0; i < 16; i++) g.fillRect(rnd() * W, 169 + rnd() * 9, 2, 2);
      g.fillStyle = "#ffd93b";
      for (let i = 0; i < 16; i++) g.fillRect(rnd() * W, 169 + rnd() * 9, 2, 2);
    },
    beach(g) {
      g.fillStyle = "#ffd9a8"; g.fillRect(0, 0, W, 50);
      g.fillStyle = "#ffbf8f"; g.fillRect(0, 50, W, 40);
      g.fillStyle = "#ff7a55"; g.fillRect(140, 60, 44, 30); g.fillRect(146, 54, 32, 6);
      for (let i = 0; i < 6; i++) { g.fillStyle = i % 2 ? "#1aa7c9" : "#22bfdc"; g.fillRect(0, 88 + i * 8, W, 8); }
      g.fillStyle = "#fff"; dots(g, [[30, 100], [90, 110], [200, 96], [270, 118], [150, 124]], 6);
      g.fillStyle = "#f6dfa3"; g.fillRect(0, 136, W, 44);
      g.fillStyle = "#e7c982"; const rnd = seeded(5); for (let i = 0; i < 60; i++) g.fillRect(rnd() * W, 140 + rnd() * 38, 2, 1);
      g.fillStyle = "#8a5a2c"; for (let i = 0; i < 8; i++) g.fillRect(262 + i, 70 + i * 10, 5, 12);
      g.fillStyle = "#2fa84f"; g.fillRect(238, 62, 58, 7); g.fillRect(250, 56, 34, 6); g.fillRect(232, 68, 12, 8); g.fillRect(288, 68, 12, 8);
    },
    night(g) {
      g.fillStyle = "#141238"; g.fillRect(0, 0, W, H);
      g.fillStyle = "#211e55"; g.fillRect(0, 70, W, 70);
      const rnd = seeded(3); g.fillStyle = "#ffffff";
      for (let i = 0; i < 70; i++) g.fillRect(rnd() * W, rnd() * 100, rnd() > .8 ? 2 : 1, 1);
      g.fillStyle = "#fff2a6"; g.fillRect(250, 20, 24, 24); g.fillRect(246, 24, 32, 16);
      g.fillStyle = "#141238"; g.fillRect(258, 16, 24, 24);
      for (let i = 0; i < 12; i++) {
        const h = 26 + rnd() * 44, x = i * 28;
        g.fillStyle = "#0c0b26"; g.fillRect(x, 146 - h, 26, h);
        g.fillStyle = "#ffd93b";
        for (let w = 0; w < 5; w++) g.fillRect(x + 4 + (rnd() * 18 | 0), 146 - h + 4 + (rnd() * (h - 8) | 0), 3, 3);
      }
      g.fillStyle = "#2c2a55"; g.fillRect(0, 146, W, 34);
      g.fillStyle = "#3b3970"; g.fillRect(0, 146, W, 2);
    },
    snowy(g) {
      g.fillStyle = "#cfe9ff"; g.fillRect(0, 0, W, H);
      g.fillStyle = "#e7f4ff"; g.fillRect(0, 40, W, 60);
      hill(g, 116, 22, 50, 40, "#ffffff");
      pine(g, 26, 92); pine(g, 70, 104); pine(g, 232, 96); pine(g, 280, 88);
      g.fillStyle = "#f4faff"; g.fillRect(0, 138, W, 42);
      g.fillStyle = "#d6e8f7"; const rnd = seeded(9); for (let i = 0; i < 30; i++) g.fillRect(rnd() * W, 142 + rnd() * 36, 6, 1);
      g.fillStyle = "#ffffff"; g.fillRect(150, 118, 18, 18); g.fillRect(153, 104, 12, 14);
      g.fillStyle = "#1b1530"; dots(g, [[156, 108], [161, 108], [158, 122], [158, 128]], 2);
      g.fillStyle = "#ff8a2a"; g.fillRect(158, 111, 7, 2);
    },
    candy(g) {
      g.fillStyle = "#ffd3ec"; g.fillRect(0, 0, W, H);
      g.fillStyle = "#ffe9f6"; g.fillRect(0, 60, W, 40);
      cloud(g, 40, 24, "#fff"); cloud(g, 216, 18, "#c5f2ff");
      hill(g, 118, 14, 34, 10, "#c5a3ff");
      for (const [x, y, a, b] of [[60, 76, "#ff5fa2", "#ffffff"], [240, 70, "#35d0bd", "#ffffff"], [160, 92, "#ffd93b", "#ff8a2a"]]) {
        g.fillStyle = "#ffffff"; g.fillRect(x - 2, y + 14, 4, 60);
        for (let r = 16; r > 0; r -= 4) { g.fillStyle = r % 8 ? a : b; g.fillRect(x - r, y - r / 2, r * 2, r); g.fillRect(x - r / 2, y - r, r, r * 2); }
      }
      g.fillStyle = "#a2642f"; g.fillRect(0, 140, W, 40);
      for (let x = 0; x < W; x += 16) { g.fillStyle = ["#ff5fa2", "#ffffff", "#7ab8ff"][(x / 16) % 3]; g.fillRect(x, 140, 16, 6 + (x / 16 % 2) * 4); }
      const rnd = seeded(13);
      for (let i = 0; i < 40; i++) { g.fillStyle = ["#ffd93b", "#ff8fc7", "#8ee06b", "#ffffff"][i % 4]; g.fillRect(rnd() * W, 152 + rnd() * 26, 3, 1); }
    },
    space(g) {
      g.fillStyle = "#07061c"; g.fillRect(0, 0, W, H);
      const rnd = seeded(17);
      for (let i = 0; i < 110; i++) { g.fillStyle = ["#ffffff", "#c5a3ff", "#7ab8ff"][i % 3]; g.fillRect(rnd() * W, rnd() * 140, rnd() > .85 ? 2 : 1, 1); }
      g.fillStyle = "#ff8a2a"; g.fillRect(232, 24, 40, 40); g.fillRect(224, 32, 56, 24);
      g.fillStyle = "#d9651a"; g.fillRect(232, 40, 44, 6); g.fillRect(226, 52, 40, 4);
      g.fillStyle = "#ffe0a8"; g.fillRect(212, 42, 80, 3);
      g.fillStyle = "#35d0bd"; g.fillRect(40, 40, 18, 18); g.fillRect(36, 44, 26, 10);
      g.fillStyle = "#8c8aa8"; g.fillRect(0, 142, W, 38);
      g.fillStyle = "#a8a6c4"; g.fillRect(0, 142, W, 3);
      g.fillStyle = "#6c6a88"; dots(g, [[30, 154], [110, 166], [190, 150], [260, 168], [80, 150]], 7);
    },
    castle(g) {
      g.fillStyle = "#b9a7ff"; g.fillRect(0, 0, W, H);
      g.fillStyle = "#d5c8ff"; g.fillRect(0, 50, W, 60);
      cloud(g, 24, 26); cloud(g, 250, 16);
      g.fillStyle = "#8f83bd"; g.fillRect(90, 60, 140, 84);
      for (const x of [70, 150, 230]) {
        g.fillStyle = "#a79bd6"; g.fillRect(x, 34, 22, 110);
        g.fillStyle = "#e8294f"; g.fillRect(x - 3, 28, 28, 6); g.fillRect(x + 2, 20, 18, 8); g.fillRect(x + 7, 12, 8, 8);
        g.fillStyle = "#ffd93b"; g.fillRect(x + 8, 60, 6, 10);
      }
      for (let x = 92; x < 228; x += 14) { g.fillStyle = "#8f83bd"; g.fillRect(x, 54, 8, 6); }
      g.fillStyle = "#3b2a6a"; g.fillRect(146, 110, 28, 34); g.fillRect(150, 104, 20, 6);
      g.fillStyle = "#59c170"; g.fillRect(0, 144, W, 36);
      g.fillStyle = "#49ad5f"; g.fillRect(0, 144, W, 2);
    },
  };
  const sceneCache = {};
  function sceneArt(name) {
    if (!sceneCache[name]) {
      const cv = sprite(W, H);
      SCENE_ART[name](cv.getContext("2d"));
      sceneCache[name] = cv;
    }
    return sceneCache[name];
  }

  // ---- One stage on the page -----------------------------------------------------------
  const SOUND = SFX, HUSH = {play() {}, note() {}, climb() {}, voiceAt() {}};
  function create(canvas, host, {quiet = false} = {}) {
    const SFX = quiet ? HUSH : SOUND;          // a quiet stage, for the projector's small one that plays all lesson
    let sharp = 1;
    canvas.width = W; canvas.height = H;
    const g = canvas.getContext("2d");
    g.imageSmoothingEnabled = false;
    function sharpen(k) {
      if (k === sharp) return;
      sharp = k;
      canvas.width = W * k; canvas.height = H * k;
    }
    let names = [], palW = 64, palVoice = 420, pup = null, palScale = 4, friendPups = {}, started = performance.now();
    let crowd = 0;
    let state, sparks = [], bubbles = {}, run = 0, rate = 1, loop = 0, livePal = null, pace = 1;     // pace: .5 when the page asks for slow shows

    function fresh() {
      return {scene: "stage", x: spotX(2), spot: 2, y: 0, frame: 0, flip: false, squeeze: 1, tilt: 0,
              size: 1, visible: true, shakeX: 0, napping: false,
              move: null, moveFrom: 0, jump: 0, mood: null, talk: false, aim: null,
              wear: {}, sparkAt: 0,
              friend: null, crew: [], pet: null,
              marks: [], props: {}, score: null, weather: null};
    }

    // 🐾 pet("puppy") on the Code stage: it trots behind the pal and does pet_trick()s.
    function paintShowPet(s, now) {
      const p = s.pet, art = petPicture(p.kind, 2);
      if (!art) return;
      if (!p.walking) {
        const side = s.flip ? 1 : -1, want = Math.max(18, Math.min(W - 18, s.x + side * 44));
        p.x += (want - p.x) * .08;
        if (Math.abs(want - p.x) > 1) p.flip = want < p.x; else p.flip = s.x < p.x;
      }
      const trick = p.trick && now - p.trick.from < 1300 ? p.trick.name : null, tt = trick ? (now - p.trick.from) / 1300 : 0;
      const hop = calm ? 0 : trick === "hop" ? Math.abs(Math.sin(tt * Math.PI * 2)) * 18
                : p.walking ? Math.abs(Math.sin(now / 95)) * 3 : 0;
      const run = trick === "fetch" ? Math.sin(tt * Math.PI) * 60 * (p.x < s.x ? -1 : 1) : 0;
      const x = Math.round(p.x + run), base = FLOOR + 4;
      g.fillStyle = "#00000022";
      g.beginPath(); g.ellipse(x, base, 11, 3, 0, 0, Math.PI * 2); g.fill();
      if (trick === "fetch") {
        const out = tt < .5, bx = out ? p.x + (p.x < s.x ? -1 : 1) * 70 * Math.min(1, tt / .35) : x, by = out ? base - 8 - Math.sin(Math.min(1, tt / .35) * Math.PI) * 34 : base - 14;
        g.fillStyle = "#1b1530"; g.fillRect(Math.round(bx) - 3, Math.round(by) - 3, 6, 6);
        g.fillStyle = "#c8f03c"; g.fillRect(Math.round(bx) - 2, Math.round(by) - 2, 4, 4);
      }
      const spun = trick === "spin" && !calm && Math.floor(tt * 8) % 2 === 1;
      g.save(); g.translate(x, base - Math.round(hop)); g.scale(p.flip !== spun ? -1 : 1, trick === "nap" ? .86 : 1);
      g.drawImage(art, -art.width / 2, -art.height + 2);
      g.restore();
    }
    function setPal(pal) {
      livePal = pal;
      palScale = Math.max(1, Math.floor(68 / pal.size));
      // Small pals squeak and big ones rumble a bit, and no two sound quite alike.
      palVoice = 300 + (pal.frames[0].length * 7 + pal.frames[0].replace(/\./g, "").length * 13) % 320;
      palW = pal.size * palScale;
      pup = puppet(pal, palScale, pal.frames[0].length + pal.palette.length * 7);
      names = pal.names || [];
    }

    function friendPup(kind) {
      if (!friendPups[kind]) {
        const pal = {size: 16, palette: ["#1b1530", FRIEND_INK[kind]], frames: [PixelArt.encode(PixelArt.fromRows(PixelArt.STARTERS[FRIEND_ART[kind]]).map(n => n === PixelArt.INK ? 0 : n < 0 ? -1 : 1))]};
        friendPups[kind] = puppet(pal, 3, kind.length * 37);
      }
      return friendPups[kind];
    }

    function paint() {
      const s = state;
      g.setTransform(sharp, 0, 0, sharp, 0, 0);
      g.imageSmoothingEnabled = false;
      if (s.soft) g.clearRect(0, 0, W, H); else g.drawImage(sceneArt(s.scene), 0, 0);
      if (s.weather === "rain") { g.fillStyle = "rgba(20,30,70,.25)"; g.fillRect(0, 0, W, H); }
      if (s.weather === "sun") { g.fillStyle = "rgba(255,230,120,.16)"; g.fillRect(0, 0, W, H); }
      for (const spot of s.marks) {
        const x = spotX(spot);
        g.fillStyle = "rgba(255,240,170,.3)";
        g.beginPath(); g.moveTo(x - 6, 0); g.lineTo(x + 6, 0); g.lineTo(x + 24, FLOOR + 6); g.lineTo(x - 24, FLOOR + 6); g.fill();
        g.fillStyle = "rgba(255,240,170,.75)"; g.fillRect(x - 24, FLOOR + 2, 48, 5);
      }
      for (const [spot, prop] of Object.entries(s.props)) {
        const img = PROPS[prop], bob = Math.round(Math.sin(performance.now() / 260 + +spot) * 2);
        g.drawImage(img, Math.round(spotX(+spot) - img.width / 2), FLOOR - img.height - 8 + bob);
      }
      const now = performance.now(), t = (now - started) / 1000;
      for (const m of s.crew) {
        const fp = friendPup(m.kind), rig = fp.rigOf(0);
        const pose = livePose(rig, fp.lifeline, t + 3 + m.kind.length, {move: m.move, moveT: t + m.kind.length * .17, talk: m.talk});
        fp.draw(g, 0, pose, m.x, FLOOR + 4 - m.y, {flip: m.x > s.x});
      }
      if (s.pet) paintShowPet(s, now);
      if (s.room) { g.save(); g.translate(-Math.round(s.camX), 0); paintRoom(now, t); }
      if (s.visible && pup) {
        const rig = pup.rigOf(s.frame);
        const pose = livePose(rig, pup.lifeline, t, {move: s.move, moveT: (now - s.moveFrom) / 1000, jump: s.jump,
                                                     mood: s.mood, talk: s.talk, aim: s.aim});
        const base = FLOOR + 4 - s.y;
        pup.draw(g, s.frame, pose, s.x + s.shakeX, base, {flip: s.flip, squeeze: s.squeeze, size: s.size, tilt: s.tilt});
        if (s.wear && Object.keys(s.wear).length) drawWear({pup, frame: s.frame, x: s.x + s.shakeX, flip: s.flip,
                                                            size: s.size, squeeze: s.squeeze, wear: s.wear, wearArt: {}}, base);
      }
      paintCrowd();
      for (const p of sparks) {
        g.globalAlpha = Math.min(1, p.life / 300);
        if (p.img) g.drawImage(p.img, Math.round(p.x), Math.round(p.y));
        else { g.fillStyle = p.colour; g.fillRect(Math.round(p.x), Math.round(p.y), p.w || 2, p.h || 2); }
      }
      g.globalAlpha = 1;
      if (s.room) g.restore();
      if (s.score !== null) {
        g.fillStyle = "#1b1530"; g.fillRect(4, 4, 52, 15);
        g.fillStyle = "#ffd93b"; g.font = "bold 12px monospace"; g.textBaseline = "top";
        g.fillText(`★ ${s.score}`, 9, 6);
      }
      placeBubbles();
    }

    // ---- The Hang out: every pal moves on its own, whenever someone taps ----------
    const ROOM_LASTS = {wave: 1400, dance: 2400, cheer: 1400, nap: 3200, jump: 620, spin: 560};
    const MOVE_SOUND = {jump: "jump", dance: "jig", cheer: "yay", wave: "ding", spin: "whoosh", nap: "pop"};
    let hooks = {}, stars = [];

    const BUDDY_SPOTS = [[-34, .12], [34, .12], [-58, -.1]];
    const CARD_ICONS = {case: "📜", order: "🍕", lesson: "📚", checkup: "🩺", wish: "🎁"};     // pixel.py CARD_ICONS
    const DUST = {pizza: "#e3c9a4", school: "#d8b98a", doctor: "#cfe6ee", workshop: "#c99a66", park: "#d9c594", wedding: "#fbd3e0", beach: "#e9d29a", night: "#5d8f88", snowy: "#ffffff", village: "#ffffff", cavern: "#8f7fd0",
                  candy: "#ffcfe2", space: "#a798dc", sea: "#e2c88e", petpark: "#d9c594", market: "#eadcc0", street: "#eadcc0", artpark: "#9bd085", court: "#c08550", museum: "#e2d6c0", funpark: "#e9cfa8", home: "#d9b98a"};
    const worldW = () => (state.places || ["park"]).length * W;
    const clampX = x => Math.max(8, Math.min(worldW() - 8, x)), clampY = y => Math.max(0, Math.min(1, y));
    function placedThing(p) {
      const look = p.look || {};
      return {placed: true, id: p.id, x: p.x, y: p.y, mine: p.mine, coded: !!p.coded, pup: puppet(p.pal, p.scale || Math.max(1, Math.round(38 / p.pal.size)), p.id + 1),
              frame: look.frame || 0, size: look.size || 1, hidden: !!look.hidden, wear: look.wear || {}, queue: null, queueAt: 0, act: null, actFrom: 0, actMs: 0, grew: 1};
    }
    // 💻 A ✏️ home thing with code stands in the home like a coded drawing, so a click makes it go.
    // Its number is MADE_ROW (server.py) + its number in the home. It's the size it's painted at.
    const MADE_ROW = 100000, MADE_SIZES = [1, 1.4, 1.9];
    function madeSync() {
      const home = state.home, want = new Map();
      if (!state.placed) return;
      if (home) for (const i of home.items || []) if (i.coded && i.art) want.set(MADE_ROW + i.id, i);
      state.placed = state.placed.filter(p => !p.made || want.has(p.id));
      for (const [id, i] of want) {
        const at = state.placed.findIndex(p => p.id === id), had = state.placed[at];
        const key = JSON.stringify([i.x, i.y, i.art, i.size, i.look, home.mine]);
        if (had && (had.madeKey === key || had.queue)) continue;
        const grid = 16 / Math.max(16, (i.art && i.art.size) || 16);     // a 32 grid thing is as big as a 16 grid one, with finer squares
        const scale = Math.max(1, Math.round(3 * grid * (MADE_SIZES[i.size === undefined ? 1 : i.size] || 1.4)));
        const th = Object.assign(placedThing({id, x: i.x, y: i.y, mine: !!home.mine, coded: true, pal: madePal(i.art), look: i.look, scale}),
                                 {made: true, madeKey: key});
        if (had) state.placed[at] = th; else state.placed.push(th);
      }
    }
    // A thing someone drew and coded plays the steps of one click, one after another.
    const THING_SIZES = [1, 1.35, 1.7];
    function thingStep(th, s, now, sound) {
      th.act = s.do === "note" && s.name === "rest" ? "rest" : s.do; th.actFrom = now; th.actMs = s.ms;
      if (s.do === "say") { bubble(th.key || "t" + th.id, s.text, Math.min(5200, 1300 + s.text.length * 55)); if (sound) SFX.play("blip"); }
      else if (s.do === "sound") { if (sound) SFX.play(s.name); }
      else if (s.do === "wear") {
        if (s.key === "none") { if (s.slot) delete th.wear[s.slot]; else th.wear = {}; }
        else if (s.slot) th.wear = Object.assign({}, th.wear, {[s.slot]: s.key});
        pop(th.x, roomBase(th) - 20, ["#ffffff", "#ffd93b", "#ff8fc7"], 8);
        if (sound) SFX.play(s.key === "none" ? "whoosh" : "ding");
      }
      else if (s.do === "note") {
        bubble("t" + th.id, "🎵 " + s.name, Math.max(500, s.ms || 400));
        if (sound && s.name !== "rest") SFX.note(s.name, s.beats || 1);
      }
      else if (s.do === "size") { th.grew = THING_SIZES[th.size - 1] || 1; th.size = s.to; if (sound) SFX.play("boing"); }
      else if (s.do === "hide" || s.do === "appear") { th.hidden = s.do === "hide"; pop(th.x, roomBase(th) - 20, ["#ffffff", "#c5a3ff"]); if (sound) SFX.play("whoosh"); }
      else if (s.do === "pose") { th.frame = s.frame; pop(th.x, roomBase(th) - 24, ["#ffd93b", "#ffffff"], 8); if (sound) SFX.play("click"); }
      else if (s.do === "hearts" || s.do === "stars" || s.do === "confetti") { roomFx(s.do, th.x); if (sound) SFX.play(FX_SOUND[s.do]); }
      else if (MOVE_SOUND[s.do] && sound) SFX.play(MOVE_SOUND[s.do]);
    }
    function stepThings(now, list = state.placed) {
      for (const th of list) {
        if (!th.queue || now < th.queueAt) continue;
        const s = th.queue.shift();
        if (!s) { th.queue = null; th.act = null; continue; }
        thingStep(th, s, now, th.qSound);
        th.queueAt = now + s.ms;
      }
    }
    function paintThing(th, now, t) {
      const held = Math.min(1, (now - th.actFrom) / (th.actMs || 1)), act = held < 1 ? th.act : null;
      let frame = th.frame, size = THING_SIZES[th.size - 1] || 1;
      if (act === "play") frame = Math.floor(held * th.pup.frames * 2) % th.pup.frames;
      if (act === "size") size = th.grew + (size - th.grew) * held;
      const rig = th.pup.rigOf(frame);
      if (rig.empty) return;
      const hop = act === "jump" ? Math.sin(held * Math.PI) * 30
                : act === "note" && !calm ? Math.sin(held * Math.PI) * 7 : 0;
      const squeeze = act === "spin" ? Math.cos(held * Math.PI * 4) : 1;
      const shake = act === "shake" ? Math.sin(held * Math.PI * 10) * 3 : 0;
      if (th.hidden) {
        if (!th.mine && act !== "hide") return;      // the owner still sees a faint one, to click it back
        g.globalAlpha = act === "hide" ? 1 - held * (th.mine ? .75 : 1) : .25;
      } else if (act === "appear") g.globalAlpha = held;
      const base = roomBase(th) - hop;
      th.pup.draw(g, frame, livePose(rig, th.pup.lifeline, t + th.id * 1.7, {}), th.x + shake, base, {squeeze, size});
      if (th.wear && Object.keys(th.wear).length) drawWear({pup: th.pup, frame, x: th.x + shake, flip: false, size, squeeze, wear: th.wear, wearArt: {}}, base);
      g.globalAlpha = 1;
      if (th.coded && !calm && !th.queue && Math.sin(t * 2 + th.id) > .97) sparks.push({x: th.x - 10 + Math.random() * 20, y: roomBase(th) - 10 - Math.random() * 30, vy: -.3, vx: 0, colour: "#ffd93b", w: 2, h: 2, life: 500});
    }
    function roomBuddy(m, pal, i) {
      const x = clampX(m.x + BUDDY_SPOTS[i][0]), y = clampY(m.y + BUDDY_SPOTS[i][1]);
      return {buddy: true, x, y, tx: x, ty: y, flip: false, walking: false, wanderAt: 0, seat: m.seat * 10 + i,
              pup: puppet(pal, Math.max(1, Math.round(30 / pal.size)), m.seat * 10 + i + 1)};
    }
    function roomMember(m, you) {
      const member = makeMember(m, you);
      member.buddies = buddiesOf(member, m.buddies || []);
      member.pet = petOf(member, m.pet);
      member.bolt = boltOf(member, m.bolt);
      return member;
    }
    // 🤖 Bolt goes along on the other side from a pet. It does its student's code, and says words like a pal.
    function boltOf(member, bolt) {
      if (!bolt) return null;
      const x = clampX(member.x + 34), y = clampY(member.y - .02);
      return {boltOf: member, stage: bolt.stage, x, y, tx: x, ty: y, flip: false, walking: false, queue: null, queueAt: 0, sound: false, act: null, actFrom: 0, actMs: 1, hop: 0};
    }
    const BOLT_SPARKS = {lights: ["#ff5f7a", "#ffd93b", "#3ddc84", "#7ab8ff"], bubbles: ["#d6f4ff", "#8ed6ec", "#ffffff"], rainbow: ["#ff5f7a", "#ffa95c", "#ffd93b", "#62c97a", "#5aa9f0", "#b98af0"],
                         galaxy: ["#b98af0", "#35ffd8", "#ff8fd6", "#ffffff"]};
    function boltStep(b, s, now) {
      const top = roomBase(b) - 44;
      b.act = s.do === "power" ? s.name : s.do; b.actFrom = now; b.actMs = s.ms;
      if (s.do === "say") { bubble("b" + b.boltOf.seat, s.text, Math.min(5200, 1300 + s.text.length * 55)); if (b.sound) SFX.play("blip"); }
      else if (s.do === "note") { floatUp("🎵 " + s.name, b.x, top); if (b.sound && s.name !== "rest") SFX.note(s.name, s.beats || 1); }
      else if (s.do === "sound") { if (b.sound) SFX.play(s.name); }
      else if (s.do === "hearts" || s.do === "stars" || s.do === "confetti") { roomFx(s.do, b.x); if (b.sound) SFX.play(FX_SOUND[s.do]); }
      else if (s.do === "power") {
        if (s.name === "ring") floatUp("🔔 ding dong!", b.x, top);
        else if (s.name === "beep") floatUp("🔊 beep!", b.x, top);
        else if (s.name === "fireworks") { pop(b.x - 24, top - 40, ["#ff5f7a", "#ffd93b", "#ffffff"], 26); pop(b.x + 26, top - 56, ["#7ab8ff", "#35d0bd", "#ffffff"], 26); }
        else if (BOLT_SPARKS[s.name]) pop(b.x, top + 24, BOLT_SPARKS[s.name], 24);
        if (b.sound) SFX.play({ring: "bells", beep: "blip", lights: "ding", fly: "whoosh", bubbles: "pop", fireworks: "yay", rainbow: "chime", galaxy: "chime"}[s.name]);
      } else if (b.sound && MOVE_SOUND[s.do]) SFX.play(MOVE_SOUND[s.do]);
    }
    function stepBolt(m, b, dt, now) {
      const lo = state.home ? Math.floor(m.x / W) * W + 14 : 8, hi = state.home ? lo + W - 28 : worldW() - 8;
      let side = m.flip ? -1 : 1;
      if (m.x + side * 34 < lo || m.x + side * 34 > hi) side = -side;
      const tx = m.x + side * 34, ty = clampY(m.y - .02), gx = tx - b.x, gy = ty - b.y, far = Math.hypot(gx, gy * GROUND_DEEP);
      b.walking = far > 2;
      if (far > 400) { b.x = tx; b.y = ty; }            // its pal went through a door or to another place
      else if (b.walking) {
        const go = Math.min(1, dt * (far > 80 ? .16 : .1) / far);
        b.x += gx * go; b.y += gy * go;
        if (Math.abs(gx) > 1) b.flip = gx < 0;
      }
      if (b.queue && now >= b.queueAt) {
        const s = b.queue.shift();
        if (!s) b.queue = b.act = null;
        else { boltStep(b, s, now); b.queueAt = now + s.ms; }
      }
      const ink = !calm && b.act && now - b.actFrom < b.actMs && BOLT_SPARKS[b.act];
      if (ink && Math.random() < .3) sparks.push({x: b.x - 16 + Math.random() * 32, y: roomBase(b) - 4 - Math.random() * 40, vy: -.35, vx: 0, colour: ink[Math.floor(Math.random() * ink.length)], w: 2, h: 2, life: 800});
      if (!calm && b.stage === 6 && Math.random() < .03) sparks.push({x: b.x - 14 + Math.random() * 28, y: roomBase(b) - Math.random() * 40, vy: -.1, vx: 0, colour: BOLT_SPARKS.galaxy[Math.floor(Math.random() * 4)], w: 2, h: 2, life: 700});
    }
    function paintBolt(b, now) {
      const held = b.act ? Math.min(1, (now - b.actFrom) / b.actMs) : 1, act = held < 1 ? b.act : null, base = Math.round(roomBase(b)), x = Math.round(b.x);
      const art = PalItems.bolt(b.stage, (b.stage === 2 || b.stage === 4 || b.stage === 6 ? now % 260 < 130 : now % 3400 < 130) || act === "lights" && now % 200 < 100 ? 1 : 0);
      b.hop = act === "jump" ? Math.sin(held * Math.PI) * 24 : act === "fly" ? Math.sin(held * Math.PI) * (calm ? 24 : 46) : calm ? 0
            : b.boltLost ? Math.abs(Math.sin(now / 500)) * 3 : b.walking ? Math.abs(Math.sin(now / 95)) * 2 : 0;
      const sway = act === "dance" && !calm ? Math.sin(held * Math.PI * 6) * 4 : 0;
      g.fillStyle = "#234a3526";
      g.beginPath(); g.ellipse(x, base + 1, Math.max(5, 11 - b.hop / 4), 2.5, 0, 0, Math.PI * 2); g.fill();
      g.save(); g.translate(x + Math.round(sway), base - Math.round(b.hop)); g.scale((b.flip ? -1 : 1) * (act === "spin" && !calm ? Math.cos(held * Math.PI * 4) || .1 : 1), 1);
      g.drawImage(art, -art.width, -art.height * 2 + 2, art.width * 2, art.height * 2);
      g.restore();
      if (b.boltLost) {          // a "!" over the lost one, so it's easy to spot
        const y = base - 60 - (calm ? 0 : Math.round(Math.abs(Math.sin(now / 350)) * 5));
        g.fillStyle = "#1b1530"; g.fillRect(x - 4, y - 1, 8, 16);
        g.fillStyle = "#ffd93b"; g.fillRect(x - 2, y + 1, 4, 7); g.fillRect(x - 2, y + 10, 4, 3);
      }
    }
    // 🤝 A secret handshake: both pals do their own half, then cheer.
    function playShake(a, b, halves, sound, now) {
      [a, b].forEach((m, i) => {
        m.rest = m.restNext = null; m.moodBefore = m.mood;
        m.queue = halves[i].slice(); m.queueAt = now + 800; m.qSound = sound;
        m.trail = m.bigFinish = true; m.perform = false;
      });
    }
    // 🐾 A pet trots along just behind its pal, a little nearer the front.
    function petOf(member, pet) {
      if (!pet || !PET_ART[pet.kind]) return null;
      const x = clampX(member.x - 42), y = clampY(member.y - .03);
      return {petOf: member, kind: pet.kind, name: pet.name, dress: pet.dress || [], hat: pet.hat || null, shiny: !!pet.shiny, collar: pet.collar || null, stage: pet.stage || 0, ride: !!pet.ride, x, y, tx: x, ty: y, flip: false, walking: false,
              hopAt: performance.now() + 1500 + Math.random() * 4000, hopFrom: 0, loveUntil: 0, seed: member.seat * 7};
    }
    const buddiesOf = (member, pals) => pals.map((pal, i) => Object.assign(roomBuddy(member, pal, i), {host: member}));
    // More than 11 pals in one place and everyone is drawn smaller. It's decided from the whole list,
    // so a student arriving into a crowd sees the same sizes as everyone else.
    let crowded = false;
    const memberPuppet = (pal, seat) => puppet(pal, Math.max(1, Math.round((crowded ? 32 : 46) / pal.size)), seat + 1);
    function makeMember(m, you) {
      return {seat: m.seat, name: m.name, x: m.x, y: m.y, tx: m.x, ty: m.y, flip: false, mood: m.mood, move: null, moveFrom: 0, until: 0,
              talkUntil: 0, me: m.seat === you, rest: m.rest || null, restNext: null, wear: m.wear || {}, wearArt: m.wear_art || {}, holdArt: m.hold || null, size: m.pal.size, queue: null, spotUntil: 0, trail: false, sparked: 0,
              crown: !!m.crown, lv: m.lv || 1, title: m.title || "", card: m.card || null, belt: m.belt || "", magic: null, sleepy: !!m.sleepy, pal: m.pal, pup: memberPuppet(m.pal, m.seat), concealed: !!m.concealed, tucked: !!m.tucked, playing: !!m.playing, role: m.role || "", prop: !!m.prop, hid: !!m.hid, team: m.team || "", pose: m.pose || null};
    }
    function roomStart(data, you) {
      roomStop();
      state.visible = false;
      state.soft = true;
      state.scene = data.scene || state.scene;
      crowded = data.members.length > 11;
      sharpen(crowded ? 1 : 2);
      state.room = data.members.map(m => roomMember(m, you));
      state.camX = 0;
      state.placed = (data.placed || []).map(placedThing);
      state.you = you;
      stars = (data.shower || []).map(fallingStar);
    }
    function roomSync(rows, you) {
      if (!state.room) return;
      if ((rows.length > 11) !== crowded) {        // the crowd grew past 11 or shrank back: resize everyone
        crowded = rows.length > 11;
        sharpen(crowded ? 1 : 2);
        for (const m of state.room) m.pup = memberPuppet(m.pal, m.seat);
      }
      const seats = new Set(rows.map(r => r.seat));
      for (const m of state.room) if (!seats.has(m.seat)) { clearTag(m); clearBubble("s" + m.seat); }
      state.room = state.room.filter(m => seats.has(m.seat));
      let missing = false;
      for (const row of rows) {
        let m = state.room.find(m => m.seat === row.seat);
        if (!m && !row.pal) { missing = true; continue; }        // a pal this screen hasn't been sent yet: ask for everyone
        if (!m) { m = roomMember(row, you); state.room.push(m); }
        if (row.playing || m.playing) {
          m.x = row.x; m.y = row.y; m.tx = row.tx ?? row.x; m.ty = row.ty ?? row.y;
          m.queue = null; m.trail = false; m.spotUntil = 0; m.fiveWith = 0;
          m.rest = m.restNext = m.toyNext = null;
          clearBubble("s" + m.seat);
        }
        if ("hold" in row) m.holdArt = row.hold || null;
        if ("pose" in row) m.pose = row.pose || null;      // 📸
        m.concealed = !!row.concealed; m.tucked = !!row.tucked; m.playing = !!row.playing; m.role = row.role || ""; m.prop = !!row.prop; m.hid = !!row.hid; m.team = row.team || "";
        if (m.concealed && m.tag) m.tag.style.display = "none";
      }
      return missing;
    }
    /** Which pal on this stage is yours. It's only known once you've joined. */
    function roomYou(you) {
      state.you = you;
      for (const m of state.room || []) {
        m.me = m.seat === you;
        if (m.tag) m.tag.classList.toggle("me", m.me);
      }
    }
    function roomStop() {
      sharpen(1);
      if (state && state.room) for (const m of state.room) clearTag(m);
      if (state) state.room = null;
      for (const q of gameProps) if (q.tag) q.tag.remove();
      gameProps = [];
      stars = [];
      for (const key of Object.keys(bubbles)) if (key.startsWith("s")) clearBubble(key);
    }
    function clearTag(m) { if (m.tag) m.tag.remove(); clearBubble("b" + m.seat); }
    const roomBase = groundOf;
    function setMove(m, name, now) {
      m.move = name; m.moveFrom = now; m.until = now + ROOM_LASTS[name]; m.bigHop = false;
    }
    function fallingStar(s) { return {id: s.id, x: s.x, delay: s.delay, born: performance.now(), asked: false}; }
    const STAR_FALL = 1800, STAR_REST = roomBase({y: .5}) - 8;
    function starY(star, now) {
      const t = (now - star.born - star.delay) / STAR_FALL;
      return t < 0 ? -20 : Math.min(STAR_REST, -20 + (STAR_REST + 20) * Math.min(1, t * t));
    }
    // One step of a My Move, played by this pal on every screen.
    function moveStep(m, s, now, sound) {
      if (s.do === "walk") { m.tx = s.x; }
      else if (s.do === "play") { playToy(m, m.toyPlays, now); }
      else if (s.do === "sound") { if (sound) SFX.play(s.name); }
      else if (s.do === "say") { say(m, s.text, now, sound); }
      else if (s.do === "note") {
        bubble("s" + m.seat, "🎵 " + s.name, Math.max(500, s.ms || 400));
        if (sound && s.name !== "rest") SFX.note(s.name, s.beats || 1);
      }
      else if (s.do === "feel") { m.mood = s.mood === "calm" ? null : s.mood; }
      else if (ROOM_LASTS[s.do]) { setMove(m, s.do, now); if (sound) SFX.play(MOVE_SOUND[s.do]); }
      else if (s.do === "hearts" || s.do === "stars" || s.do === "confetti") { roomFx(s.do, m.x); if (sound) SFX.play(FX_SOUND[s.do]); }
    }
    function say(m, text, now, sound) {
      const ms = Math.min(5200, 1300 + text.length * 55);
      bubble("s" + m.seat, text, ms);
      m.talkUntil = now + Math.min(ms, 300 + text.length * 70);
      if (sound) { SFX.voiceAt(300 + m.seat * 53 % 320); SFX.play("blip"); }
    }
    function endMove(m, now) {
      m.queue = null;
      m.trail = false;
      m.mood = m.moodBefore;
      if (m.bigFinish) {
        roomFx("confetti", m.x);
        if (m.qSound) SFX.play("fanfare");
        setMove(m, "cheer", now);
      }
      if (hooks.moveEnded) hooks.moveEnded(m);
    }
    // 🎢 In the Fun Park: the ride a pal is on, and where its seat is in the world right now.
    const PARK_ON = typeof PalPark !== "undefined", MAGIC_ON = typeof PalMagic !== "undefined";
    const riding = m => PARK_ON && m.rest && m.rest.startsWith("ride:") && PalPark.seats[m.rest.slice(5)] ? m.rest.slice(5) : null;
    const parkLeft = () => Math.max(0, (state.places || []).indexOf("funpark")) * W;
    function rideSeat(m) {
      const n = state.room.filter(p => p.rest === m.rest).sort((a, b) => a.seat - b.seat).indexOf(m);
      const at = PalPark.seat(riding(m), n);
      return Object.assign(at, {n, x: at.x + parkLeft()});
    }
    // 🚂 A friend's Code train: each pal who hopped on gets a car behind the engine, linked one after another.
    const trainName = m => { const r = m.rest || m.restNext; return r && r.startsWith("train:") ? r : null; };
    function trainDriver(m) {
      const r = trainName(m), d = r && state.room.find(p => p.seat === +r.slice(6));
      return d && d !== m && d.wear && d.wear.ride === "codetrain" && !d.rest && !d.playing && !d.prop ? d : null;
    }
    function trainSpot(m, d) {
      const n = state.room.filter(p => trainName(p) === trainName(m)).sort((a, b) => a.seat - b.seat).indexOf(m);
      return {x: d.x - (d.flip ? -1 : 1) * rideZoom(d) * (27 + n * 25), y: d.y};      // the engine's back is 14 squares behind its seat, a car is 24 and a hitch 1
    }
    function trainStep(m, now) {
      const d = trainDriver(m);
      if (!d) { if (trainName(m)) m.rest = m.restNext = null; return; }       // the train went away: off you get
      const at = trainSpot(m, d);
      m.tx = at.x; m.ty = at.y;
      if (m.rest || Math.hypot(at.x - m.x, (at.y - m.y) * GROUND_DEEP) < 30) { m.x = at.x; m.y = at.y; }      // in the car, it goes where the train goes
      if (!m.rest) return;
      m.flip = d.flip;
      if (d.move === "walk" && (!m.move || m.move === "walk")) { if (m.move !== "walk") m.moveFrom = now; m.move = "walk"; m.until = now + 200; }
    }
    function roomStep(dt, now) {
      for (const m of state.room) {
        if (trainName(m)) trainStep(m, now);
        const gx = m.tx - m.x, gy = m.ty - m.y, far = Math.hypot(gx, gy * GROUND_DEEP);
        if (far > 1) {
          const go = Math.min(1, dt * (rideOf(m) && !m.queue ? .14 : .085) / far);     // 🛹 a ride is faster
          m.x += gx * go; m.y += gy * go;
          if (Math.abs(gx) > 1) m.flip = gx < 0;
          if (!m.move || m.move === "walk") { if (m.move !== "walk") m.moveFrom = now; m.move = "walk"; m.until = now + 200; }
        } else if (m.fiveWith) {
          const other = state.room.find(x => x.seat === m.fiveWith);
          m.fiveWith = 0;
          if (other) {
            highFive(m, other, now);
            if (m.fiveShake) playShake(m, other, m.fiveShake, m.me || other.me || !!hooks.everySound, now);
          }
          m.fiveShake = null;
        } else if (m.giveTo) {
          const other = state.room.find(x => x.seat === m.giveTo.seat), img = m.giveTo.img;
          m.giveTo = null;
          if (other) handOver(m, other, img, now);
        }
        if (m.gotAt && now >= m.gotAt) {        // 🎁 the present lands
          m.gotAt = 0;
          setMove(m, "jump", now);
          pop(m.x, roomBase(m) - 30, ["#ff8fc7", "#ffd93b", "#ffffff"], 18);
          floatUp("🎁", m.x, roomBase(m) - 70, "combo");
          if (m.me || hooks.everySound) SFX.play("gift");
        }
        if (m.eat) eatStep(m, now);
        if (far <= 1 && m.restNext) { m.rest = m.restNext; m.restNext = null; if (riding(m)) { m.move = null; m.thrillAt = now + 1200; if (m.me || hooks.everySound) SFX.play("ding"); } }
        if (m.magic && now - m.magic.from > m.magic.ms) m.magic = null;
        if (riding(m) && now > (m.thrillAt || 0)) {        // 🎢 a happy shout now and then
          const at = rideSeat(m);
          m.thrillAt = now + 7000 + m.seat * 137 % 3000;
          floatUp(PalPark.THRILL[riding(m)], at.x, at.y - 30, "thrill");
        }
        if (far <= 1 && m.toyNext) {
          if (m.toySteps) {        // 🔧 someone's own code for this toy
            m.moodBefore = m.mood; m.queue = m.toySteps.slice(); m.queueAt = now + 150; m.qSound = m.toySound;
            m.trail = m.bigFinish = m.perform = false; m.toyPlays = m.toyNext;
          } else playToy(m, m.toyNext, now);
          m.toyNext = null;
        }
        if (m.move && now > m.until) m.move = null;
        if (m.queue && now >= m.queueAt) {
          const s = m.queue.shift();
          if (!s) endMove(m, now);
          else { moveStep(m, s, now, m.qSound); m.queueAt = now + s.ms; }
        }
        // 🛹 A ride leaves its own trail.
        const ridden = rideOf(m);
        if (ridden && ridden.trail && m.move === "walk" && !calm && !m.concealed && !m.tucked && now > (m.dustAt || 0)) {
          m.dustAt = now + 60;
          sparks.push({x: m.x + (m.flip ? 1 : -1) * (12 + Math.random() * 10), y: roomBase(m) - (ridden.hover || 0) - 2 - Math.random() * 10, vy: -.08 - Math.random() * .12,
                       vx: (m.flip ? .3 : -.3) * Math.random(), colour: ridden.trail[Math.floor(Math.random() * ridden.trail.length)], w: 2, h: 2, life: 620});
        }
        // A little puff of dust (or sand, or snow) from the feet now and then while walking.
        if (m.move === "walk" && !calm && !m.concealed && !m.tucked && now > (m.dustAt || 0)) {
          m.dustAt = now + 230;
          const ground = DUST[(state.places || [])[Math.floor(m.x / W)]] || DUST.park, k = scaleAt(m.y);
          for (let i = 0; i < 2; i++) sparks.push({x: m.x + (Math.random() - .5) * 10 * k, y: roomBase(m) - 1 - Math.random() * 2, vy: -.12 - Math.random() * .1,
                                                   vx: (m.flip ? .25 : -.25) * (1 + Math.random()), colour: ground, w: 2, h: 1, life: 380});
        }
        const sparkle = m.trail ? ["#ffd93b", "#ffffff", "#ff8fc7"] : SPARKLE_INK[m.wear.sparkle];
        if (!m.playing && sparkle && now > m.sparked && !calm && (m.trail || m.move)) {
          m.sparked = now + (m.trail ? 45 : 110);
          const i = Math.floor(Math.random() * sparkle.length);
          sparks.push({x: m.x - 12 + Math.random() * 24, y: roomBase(m) - Math.random() * 44 - (m.hop || 0), vy: -.3 - Math.random() * .4, vx: 0, colour: sparkle[i], w: 2, h: 2, life: 650});
        }
        // ⭐ From level 10 a pal twinkles now and then, even standing still, in its name tag's colours.
        const glow = m.lv >= TAG_TIERS[2][0] ? SPARKLE_INK.galaxyspark : m.lv >= TAG_TIERS[1][0] ? SPARKLE_INK.rainbow : null;
        if (glow && !calm && !m.concealed && !m.tucked && !m.hid && now > (m.glowAt || 0)) {
          m.glowAt = now + (m.lv >= TAG_TIERS[2][0] ? 260 : 450);
          sparks.push({x: m.x - 14 + Math.random() * 28, y: roomBase(m) - 6 - Math.random() * 46 - (m.hop || 0), vy: -.15, vx: 0,
                       colour: glow[Math.floor(Math.random() * glow.length)], w: 2, h: 2, life: 900});
        }
      }
      if (state.bell && now >= state.bell.queueAt) {
        const s = state.bell.queue.shift();
        if (!s || !state.home) state.bell = null;
        else { boltStep(state.bell, s, now); state.bell.queueAt = now + s.ms; }
      }
      for (const m of state.room) { stepBuddies(m, dt, now); if (m.pet) stepPet(m, m.pet, dt, now); if (m.bolt) stepBolt(m, m.bolt, dt, now); }
      syncHomePets();
      for (const p of homePets) stepHomePet(p, dt, now);
      petsMeet(now);
      stepThings(now);
      stepThings(now, gameProps);
      const mine = state.room.find(m => m.me);
      if (mine && hooks.tick) hooks.tick(mine);
      // The camera follows your pal, unless the page has its own idea (the projector does).
      // A page can keep it to part of the world (a home's Treetop is only seen from in it).
      const span = !state.camera && mine && hooks.span && hooks.span(mine);
      // 🐾 In a Pet race, your camera runs with your pet.
      const racing = mine && mine.pet && state.game && state.game.kind === "petrace" && state.game.phase === "playing" && state.game.joined.includes(mine.seat);
      // 🚪 A page can ask for one room or place at a time: the camera rests on the screen your pal is in,
      // and slides over to the next one when your pal walks through.
      const snap = !racing && mine && hooks.snap && hooks.snap(mine);
      const aim = Math.max(span ? span[0] : 0, Math.min((span ? span[1] : worldW()) - W, state.camera ? state.camera() : racing ? mine.pet.x - W / 3 : mine ? riding(mine) ? parkLeft() : snap ? Math.floor(Math.max(0, mine.x) / W) * W : mine.x - W / 2 : state.camX));
      state.camX = Math.abs(aim - state.camX) > W * 1.5 || state.camSnap ? aim : state.camX + (aim - state.camX) * Math.min(1, dt * .006);
      state.camSnap = false;
      if (mine && !mine.playing && hooks.caught) for (const star of stars) {
        if (!star.asked && Math.abs(star.x - mine.x) < 24 && starY(star, now) > STAR_REST - 50) { star.asked = true; hooks.caught(star.id); }
      }
    }
    // Buddies wander near their pal. Each screen picks its own wandering, which is fine:
    // it's only company, and nobody can click them.
    function stepBuddies(m, dt, now) {
      m.buddies.forEach((b, i) => {
        if (now > b.wanderAt || Math.abs(b.tx - m.tx) > 60) {
          b.wanderAt = now + 2000 + Math.random() * 3500;
          const roam = calm || m.rest || m.restNext ? 0 : 1, [sx, sy] = BUDDY_SPOTS[i];
          b.tx = clampX(m.tx + sx + roam * (Math.random() - .5) * 30);
          b.ty = clampY(m.ty + sy + roam * (Math.random() - .5) * .25);
        }
        const gx = b.tx - b.x, gy = b.ty - b.y, far = Math.hypot(gx, gy * GROUND_DEEP);
        b.walking = far > 1;
        if (!b.walking) return;
        const go = Math.min(1, dt * .085 / far);
        b.x += gx * go; b.y += gy * go;
        if (Math.abs(gx) > 1) b.flip = gx < 0;
      });
    }
    function stepPet(m, p, dt, now) {
      // 🐾 In a Pet race the pet runs its lane: from the start line to the flag, as far as the server says.
      const g = state.game;
      if (g && g.kind === "petrace" && (g.phase === "playing" || g.phase === "results") && g.joined.includes(m.seat)) {
        const tx = 30 + ((g.pos || {})[m.seat] || 0) * 570, ty = m.y, far = Math.abs(tx - p.x);
        p.walking = far > 1;
        p.x += (tx - p.x) * Math.min(1, dt / 160); p.y += (ty - p.y) * Math.min(1, dt / 160);
        p.flip = false;
        return;
      }
      // Jumping through the Pet Park's hoop, it runs at the hoop's depth, so it goes through the ring.
      if (p.trick && p.trick.at != null && p.trick.deep != null && now - p.trick.from < 2200) { p.y += (p.trick.deep + .02 - p.y) * Math.min(1, dt / 120); return; }
      // Behind the pal: to its left when it faces right. At the edge of the world, or of a room
      // at home, it goes on the other side.
      // It trails where its pal is now (not where it's going), so it never runs ahead.
      const lo = state.home ? Math.floor(m.x / W) * W + 14 : 8, hi = state.home ? lo + W - 28 : worldW() - 8;
      const away = 30 + petZoom(p) * 6;
      let side = m.flip ? 1 : -1;
      if (m.x + side * away < lo || m.x + side * away > hi) side = -side;
      p.tx = Math.max(lo, Math.min(hi, m.x + side * away)); p.ty = clampY(m.y - .03);
      const gx = p.tx - p.x, gy = p.ty - p.y, far = Math.hypot(gx, gy * GROUND_DEEP);
      p.walking = far > 2;
      if (p.walking) {
        const go = Math.min(1, dt * (far > 80 ? .16 : .1) / far);    // it hurries to catch up
        p.x += gx * go; p.y += gy * go;
        if (Math.abs(gx) > 1) p.flip = gx < 0;
      } else if (Math.abs(m.x - p.x) > 2) p.flip = m.x < p.x;      // waiting, it looks at its pal
      if (!calm && !p.walking && now > p.hopAt) {
        const park = (state.places || [])[Math.floor(p.x / W)] === "petpark" && !state.home;     // 🐾 happier in the Pet Park
        p.hopFrom = now; p.hopAt = now + (park ? 1200 + Math.random() * 1800 : 3000 + Math.random() * 5000);
      }
    }
    function paintPet(p, now) {
      // Just grown: it stretches up to its new size.
      const up = p.grewAt && now - p.grewAt < 900 && !calm ? 1 + Math.sin((now - p.grewAt) / 900 * Math.PI * 3) * .18 * (1 - (now - p.grewAt) / 900) : 1;
      const m = p.petOf || {}, size = petZoom(p) / 2 * up;
      if (!PET_ART[p.kind]) return;
      const base = Math.round(roomBase(p));
      const party = ["dance", "cheer", "jump"].includes(m.move) && now < m.until;
      const long = p.trick && (p.trick.name === "fetch" || p.trick.at != null) ? 2200 : 1300;
      const trick = p.trick && now - p.trick.from < long ? p.trick : null, tt = trick ? (now - trick.from) / long : 0;
      // 🐾 Through the hoop: run to it, leap through, land on the far side, then trot back.
      const hoop = trick && trick.at != null;
      if (hoop && !trick.dir) trick.dir = trick.at >= trick.x0 ? 1 : -1;
      const hoopX = hoop ? (tt < .6 ? trick.x0 + (trick.at + trick.dir * 26 - trick.x0) * Math.min(1, tt / .6)
                                    : trick.at + trick.dir * 26 + (p.x - trick.at - trick.dir * 26) * Math.min(1, (tt - .6) / .4)) : 0;
      const leap = hoop && tt < .6 ? Math.max(0, 1 - Math.abs(hoopX - trick.at) / 24) : 0;
      // 🎾 Fetch: the ball flies off in front, the pet runs after it and brings it back.
      const fetching = trick && trick.name === "fetch";
      if (fetching && !trick.dir) trick.dir = p.petOf ? (p.x >= p.petOf.x ? 1 : -1) : (p.flip ? -1 : 1);     // away from its pal
      const dir = fetching ? trick.dir : 1;
      const run = fetching ? Math.sin(Math.min(1, Math.max(0, (tt - .15) / .85)) * Math.PI) * 70 * dir : 0;
      const hop = hoop ? Math.sin(leap * Math.PI / 2) * 15 : calm ? 0 : trick && trick.name === "hop" ? Math.abs(Math.sin(tt * Math.PI * 2)) * 16
                : p.walking ? Math.abs(Math.sin(now / 95 + p.seed)) * 3
                : party ? Math.abs(Math.sin(now / 150)) * 6
                : now - p.hopFrom < 420 ? Math.sin((now - p.hopFrom) / 420 * Math.PI) * 7 : 0;
      const x = Math.round(hoop ? hoopX : p.x + run);
      if (p.stage >= LEGEND && !calm && Math.random() < .09)
        sparks.push({x: x - 18 + Math.random() * 36, y: base - 4 - Math.random() * 40, vy: -.2, vx: 0, colour: PET_GLOW[Math.floor(Math.random() * PET_GLOW.length)], w: 2, h: 2, life: 800});
      const sleepy = m.move === "nap" && now < m.until || m.rest === "sit" || trick && trick.name === "nap" || now < (p.napUntil || 0);
      const turned = trick && trick.name === "spin" && !calm ? Math.floor(tt * 8) % 2 === 1 : false;
      g.fillStyle = "#234a3526";
      g.beginPath(); g.ellipse(x, base + 1, Math.max(4, 10 * size - hop / 2), 2.5 * size, 0, 0, Math.PI * 2); g.fill();
      const back = fetching && tt > .55;     // running home, it faces its pal
      if (fetching) {      // the ball: thrown in an arc, then carried back in the pet's mouth
        const out = tt < .5, bx = out ? p.x + dir * 80 * Math.min(1, tt / .35) : x + (back ? -dir : dir) * 9;
        const by = out ? base - 6 - Math.sin(Math.min(1, tt / .35) * Math.PI) * 30 : base - 12 - hop;
        g.fillStyle = "#1b1530"; g.fillRect(Math.round(bx) - 3, Math.round(by) - 3, 6, 6);
        g.fillStyle = "#c8f03c"; g.fillRect(Math.round(bx) - 2, Math.round(by) - 2, 4, 4);
      }
      const facing = hoop ? (trick.dir < 0) !== (tt >= .6) : fetching ? (dir < 0) !== back : p.flip !== turned;
      g.save(); g.translate(x, base - Math.round(hop)); g.scale((facing ? -1 : 1) * size, (sleepy ? .88 : 1) * size);
      petBody(g, p, now, calm);
      g.restore();
      if (p.shiny && !calm && Math.random() < .07)
        sparks.push({x: x - 13 + Math.random() * 26, y: base - 2 - Math.random() * 30, vy: -.12, vx: 0, colour: Math.random() < .5 ? "#ffd93b" : "#fff2a6", w: 2, h: 2, life: 650});
      if ((p.dress || []).includes("sparkle") && !calm && Math.random() < .05)
        sparks.push({x: x - 12 + Math.random() * 24, y: base - 4 - Math.random() * 26, vy: -.15, vx: 0, colour: Math.random() < .5 ? "#ffd93b" : "#ffffff", w: 2, h: 2, life: 600});
      if (now < p.loveUntil && !calm && Math.random() < .08)
        sparks.push({x: x - 6 + Math.random() * 12, y: base - 30, vy: -.4, vx: (Math.random() - .5) * .3, colour: "#ff5fa2", w: 2, h: 2, life: 700});
    }
    // 🐾 The pets at home wander about the room they live in. Each screen picks its own wandering.
    let homePets = [], homePetKey = "";
    function syncHomePets() {
      const h = state.home, list = (h && h.pets) || [];
      const key = h ? h.name + "|" + list.map(p => p.kind + p.name + p.room + (p.dress || []).join("") + (p.hat || "") + (p.shiny ? "*" : "") + (p.collar || "") + (p.stage || 0)).join(",") + "|" + h.rooms.map(r => r.at).join(";") : "";
      if (key === homePetKey) return;
      homePetKey = key;
      homePets = list.map((p, i) => {
        const room = h.rooms[p.room] || h.rooms[0], left = (room ? PalHang.slotOf(room) : 0) * W;
        const x = left + 70 + (i * 97) % 190, y = .25 + (i * .37) % .65;
        return {homePet: true, kind: p.kind, name: p.name, dress: p.dress || [], hat: p.hat || null, shiny: !!p.shiny, collar: p.collar || null, stage: p.stage || 0, left, x, y, tx: x, ty: y, flip: i % 2 === 1, walking: false,
                hopAt: performance.now() + 2000 + i * 900, hopFrom: 0, loveUntil: 0, seed: i * 3, wanderAt: 0};
      });
    }
    function stepHomePet(p, dt, now) {
      if (now < p.napUntil) return;
      if (now > p.wanderAt) {
        p.wanderAt = now + 2500 + Math.random() * 5000;
        // 🛏️ A pet bed in its room: now and then it goes for a nap in it.
        const bed = ((state.home && state.home.items) || []).find(i => i.key === "petbed" && i.x >= p.left && i.x < p.left + W);
        if (bed && Math.random() < .35) { p.tx = bed.x; p.ty = bed.y; p.toBed = true; }
        else if (Math.random() < .6) { p.tx = p.left + 40 + Math.random() * (W - 80); p.ty = .15 + Math.random() * .8; p.toBed = false; }
      }
      const gx = p.tx - p.x, gy = p.ty - p.y, far = Math.hypot(gx, gy * GROUND_DEEP);
      p.walking = far > 2;
      if (!p.walking && p.toBed) { p.toBed = false; p.napUntil = now + 6000 + Math.random() * 6000; p.wanderAt = p.napUntil; if (!calm) floatUp("💤", p.x, roomBase(p) - 30); }
      if (p.walking) {
        const go = Math.min(1, dt * .045 / far);
        p.x += gx * go; p.y += gy * go;
        if (Math.abs(gx) > 1) p.flip = gx < 0;
      } else if (!calm && now > p.hopAt) { p.hopFrom = now; p.hopAt = now + 3000 + Math.random() * 6000; }
    }
    // Two pets close together say hello: a hop and a heart, now and then.
    const petMet = new Map();
    function petsMeet(now) {
      if (calm) return;
      const pets = [...homePets, ...state.room.map(m => m.pet).filter(Boolean)];
      for (let i = 0; i < pets.length; i++) for (let j = i + 1; j < pets.length; j++) {
        const a = pets[i], b = pets[j];
        if (a.walking || b.walking || Math.abs(a.x - b.x) > 34 || Math.abs(a.y - b.y) > .2) continue;
        const key = (a.seed + ":" + a.kind) + "|" + (b.seed + ":" + b.kind);
        if (now - (petMet.get(key) || 0) < 20000) continue;
        petMet.set(key, now);
        a.hopFrom = b.hopFrom = now;
        floatUp("💕", (a.x + b.x) / 2, roomBase(a) - 38);
      }
    }
    function patHomePet(p) {
      const now = performance.now();
      p.loveUntil = now + 1400; p.hopFrom = now;
      floatUp("💕 " + p.name, p.x, roomBase(p) - 40);
      SFX.play(PET_VOICE[p.kind] || "pop");
    }
    function highFive(a, b, now) {
      a.flip = a.x > b.x; b.flip = !a.flip;
      setMove(a, "jump", now); setMove(b, "jump", now);
      state.x = (a.x + b.x) / 2;
      pictureRain(HEART, 12);
      if (a.me || b.me || hooks.everySound) SFX.play("five");
    }
    // ✏️ Things drawn on the Make grid: held, eaten, and handed over. Two screen pixels a square.
    const MADE_SCALE = 2;
    const madeSprite = art => madeWorldPicture(art, MADE_SCALE);
    // Beside the pal, on the side it faces, about halfway up.
    function besidePal(m, img, rig, base, up = .45) {
      const px = m.pup.scale, way = m.flip ? -1 : 1, tall = (rig.feet - rig.top + 1) * px;
      return {x: Math.round(m.x + way * (px * m.size * .3 + img.width / 2) - img.width / 2), y: Math.round(base - tall * up - img.height / 2)};
    }
    function drawHold(m, base, rig, now) {
      if (!m.holdArt || m.eat || rig.empty) return;
      const img = madeSprite(m.holdArt), at = besidePal(m, img, rig, base);
      const t = m.tossAt ? (now - m.tossAt) / 900 : 1;
      if (t >= 1) m.tossAt = 0;
      g.drawImage(img, at.x, at.y - (t < 1 ? Math.round(Math.sin(t * Math.PI) * (calm ? 14 : 40)) : 0));
    }
    // A snack goes in three bites: a bite off the far side each time, then the word.
    const EAT_MS = 2100;
    function drawEat(m, base, rig, now) {
      if (!m.eat || rig.empty) return;
      const img = m.eat.img, at = besidePal(m, img, rig, base, .62), left = 1 - Math.min(3, Math.floor((now - m.eat.from) / (EAT_MS / 4))) / 4;
      const w = Math.max(1, Math.round(img.width * left)), way = m.flip ? -1 : 1;
      // The bitten side is the one nearest the mouth.
      const sx = way > 0 ? img.width - w : 0;
      g.drawImage(img, sx, 0, w, img.height, way > 0 ? at.x + img.width - w : at.x, at.y, w, img.height);
    }
    function eatStep(m, now) {
      const bite = Math.floor((now - m.eat.from) / (EAT_MS / 4));
      if (bite !== m.eat.bite && bite >= 1 && bite <= 3) {
        m.eat.bite = bite;
        m.talkUntil = now + 300;
        pop(m.x + (m.flip ? -10 : 10), roomBase(m) - 30, m.eat.crumbs, 6);
        if (m.eat.sound) SFX.play("eat");
      }
      if (now - m.eat.from >= EAT_MS) {
        say(m, m.eat.word, now, m.eat.sound);
        pop(m.x, roomBase(m) - 40, ["#ff8fc7", "#ffc9e3"], 10);
        setMove(m, "cheer", now);
        m.eat = null;
      }
    }
    function handOver(a, b, img, now) {
      a.flip = a.x > b.x; b.flip = !a.flip;
      const flight = 700, frames = flight / 16, gravity = .06;
      sparks.push({x: a.x - img.width / 2, y: roomBase(a) - 40, vx: (b.x - a.x) / frames, vy: -gravity * frames / 2, g: gravity, img, life: flight});
      b.gotAt = now + flight;
      setMove(a, "wave", now);
    }
    // ---- 🛹 What a pal rides. Games, sitting down and reading come first: the ride waits. ----
    const petZoom = p => (state.game && state.game.kind === "petrace" && state.game.phase === "playing" ? 2 : PET_ZOOM[p.stage || 0] * (crowded ? .75 : 1));
    // 🐾 A grown-up pet can be ridden. It goes under its pal, so it isn't drawn walking behind as well.
    const PET_RIDES = [{}, {}].map((_, i) => ({pet: true, sit: true, w: 14, h: 16, seat: [7, 6], hover: i ? 6 : 0, trail: i ? PET_GLOW : null}));
    const rideOf = m => {
      if (m.rest && !m.playing && trainDriver(m)) return MORE.RIDES.traincar;
      if (m.pet && m.pet.ride && !m.playing && !m.rest && !m.prop && m.move !== "nap") return PET_RIDES[m.pet.stage >= LEGEND ? 1 : 0];
      const key = (m.tryOn && performance.now() < m.tryOn.until && m.tryOn.slot === "ride" ? m.tryOn.key : m.wear && m.wear.ride);
      return key && MORE.RIDES[key] && !m.playing && !m.rest && !m.prop && m.move !== "nap" ? MORE.RIDES[key] : null;
    };
    const rideKey = m => m.rest && trainDriver(m) ? "traincar" : m.tryOn && performance.now() < m.tryOn.until && m.tryOn.slot === "ride" ? m.tryOn.key : m.wear.ride;
    // How big a square of a ride is: a bit finer than a hat's.
    const rideZoom = m => m.rest && trainDriver(m) ? rideZoom(trainDriver(m)) : m.pet && rideOf(m) && rideOf(m).pet ? petZoom(m.pet) : Math.max(1, Math.round(m.pup.scale * m.size / 16)) > 2 ? 2 : 1.5;
    /** How high a ride lifts its pal's feet off the ground. */
    function rideLift(m, r, now) {
      const going = m.move === "walk", z = rideZoom(m);
      const bob = calm ? 0 : r.bounce ? Math.abs(Math.sin(now / 170)) * r.bounce * (going ? 1 : .25) : r.hover ? Math.sin(now / 420 + m.seat) * 2 : going && r.sit ? Math.abs(Math.sin(now / 110)) * 2 : 0;
      return {bob, lift: (r.h - r.seat[1]) * z + (r.hover || 0) + bob};
    }
    function drawRide(m, r, base, now, part) {
      const z = rideZoom(m), going = m.move === "walk", fly = r.hover > 5;
      if (r.pet) {
        g.save(); g.translate(Math.round(m.x), Math.round(base)); g.scale((m.flip ? -1 : 1) * z / 2, z / 2);
        petBody(g, m.pet, now, calm, part);
        g.restore();
        return;
      }
      const frame = r.frames && !calm && (going || fly) ? Math.floor(now / (going ? 130 : 260)) % r.frames : 0;
      const img = MORE.ride(rideKey(m), frame), w = Math.round(img.width * z), h = Math.round(img.height * z);
      g.save();
      g.translate(Math.round(m.x), Math.round(base));
      if (m.flip) g.scale(-1, 1);
      g.drawImage(img, -Math.round((r.seat[0] + 1) * z), -h + Math.round(z), w, h);
      g.restore();
    }
    // ---- 🪽 On a pal's back, behind it ----
    function bodyOf(rig, size) {       // how far the body reaches each side of its middle, halfway down
      if (!rig.reach) {
        let left = size, right = 0;
        for (let y = Math.round(rig.headTop + (rig.feet - rig.headTop) * .35); y <= rig.headTop + (rig.feet - rig.headTop) * .7; y++)
          for (let x = 0; x < size; x++) if (rig.part[y * size + x]) { left = Math.min(left, x); right = Math.max(right, x); }
        rig.reach = right >= left ? Math.max(2, Math.min(rig.axis + .5 - left, right + .5 - rig.axis)) : size / 4;
      }
      return rig.reach;
    }
    function drawBack(m, base, now) {
      const key = m.tryOn && now < m.tryOn.until && m.tryOn.slot === "back" ? m.tryOn.key : m.wear.back, b = key && MORE.BACKS[key];
      const rig = m.pup.rigOf(m.frame || 0);
      if (!b || rig.empty) return;
      const px = m.pup.scale, zoom = Math.max(1, Math.round(px * m.size / 16)), way = m.flip ? -1 : 1, x = Math.round(m.x);
      const z = zoom > 2 ? 2 : 1.5;       // a bit finer than a hat, so wings don't hide the pals beside it
      const top = rig.headTop == null ? rig.top : rig.headTop, tall = (rig.feet - top + 1) * px, reach = bodyOf(rig, m.size) * px;
      const img = MORE.back(key, b.frames && !calm ? Math.floor(now / 140) % b.frames : 0), moving = m.move && m.move !== "nap";
      if (b.kind === "wings") {
        const flap = calm ? 1 : .82 + Math.sin(now / (b.fast ? 45 : moving ? 110 : 260)) * .18;
        const w = Math.max(2, Math.round(img.width * z * flap)), h = Math.round(img.height * z), y = Math.round(base - tall * .5 - (b.root + 1) * z), off = Math.round(reach * .45);
        g.drawImage(img, x + off, y, w, h);
        g.save(); g.translate(x - off, 0); g.scale(-1, 1); g.drawImage(img, 0, y, w, h); g.restore();
      } else if (b.kind === "cape") {
        const w = Math.round(reach * 2.7), h = Math.round(tall * .62), sway = calm ? 0 : Math.round(Math.sin(now / (moving ? 120 : 500)) * (moving ? 3 : 1));
        g.drawImage(img, x - Math.round(w / 2) - way * (moving ? 4 : 0) + sway, Math.round(base - tall * .62 - 2), w, h);
      } else if (b.kind === "tails") {
        const sway = calm ? 0 : Math.round(Math.sin(now / 420) * 2);
        g.drawImage(img, x - Math.round(img.width * z / 2) + sway, Math.round(base - img.height * z - z), img.width * z, img.height * z);
      } else if (b.kind === "float") {
        const bob = calm ? 0 : Math.round(Math.sin(now / 500) * 2);
        g.drawImage(img, x - way * Math.round(reach * .6) - Math.round(img.width * z / 2), Math.round(base - tall * .55 - img.height * z + bob), img.width * z, img.height * z);
      } else {        // a pack, on the side away from where it's looking
        const w = img.width * z, h = img.height * z;
        g.drawImage(img, Math.round(x - way * reach * (b.big ? .35 : .75) - w / 2), Math.round(base - tall * .42 - h / 2), w, h);
      }
    }
    function drawWear(m, base) {
      const rig = m.pup.rigOf(m.frame || 0);
      if (rig.empty) return;
      const px = m.pup.scale, zoom = Math.max(1, Math.round(px * m.size / 16)), way = m.flip ? -1 : 1;
      const squeeze = Math.max(.05, Math.abs(m.squeeze == null ? 1 : m.squeeze));
      const place = (key, cx, y, under) => {
        const own = !WEAR_SPRITES[key] && (m.wearArt || {})[key === m.wear.hat ? "hat" : "face"];
        const img = own ? ownWearSprite(own) : WEAR_SPRITES[key];
        if (!img) return;
        // A drawn one is shrunk to the scale of the shop's things: 16 squares across is as wide as a 16 square pal.
        const fit = own ? 16 / own.size : 1, w = Math.max(1, Math.round(img.width * zoom * fit * squeeze)), h = Math.max(1, Math.round(img.height * zoom * fit));
        g.drawImage(img, Math.round(m.x + way * (cx - rig.axis - .5) * px * squeeze - w / 2), Math.round(base + (y - rig.feet - 1) * px - (under ? h : h / 2)), w, h);
      };
      const eyes = rig.eyes;
      if (m.wear.face && eyes.length) {
        const cx = eyes.reduce((sum, e) => sum + (e.left + e.right + 1) / 2, 0) / eyes.length;
        const cy = eyes.reduce((sum, e) => sum + (e.top + e.bottom + 1) / 2, 0) / eyes.length;
        const below = Object.assign({moustache: [2, 6], clownnose: [1, 10], blush: [1, 9]}, MORE.FACE_BELOW)[m.wear.face];     // these sit under the eyes
        place(m.wear.face, cx, below ? cy + Math.max(below[0], m.size / below[1]) : cy);
      }
      if (m.wear.hat) place(m.wear.hat, rig.axis + .5, (rig.headTop == null ? rig.top : rig.headTop) + 1, true);
    }
    // 🎂 The birthday crown sits above any hat, so it shows even after a fashion show.
    function drawBirthdayHat(m, base) {
      const rig = m.pup.rigOf(m.frame || 0);
      if (rig.empty) return;
      const px = m.pup.scale, zoom = Math.max(1, Math.round(px * m.size / 16));
      const w = Math.max(1, Math.round(BIRTHDAY_HAT.width * zoom)), h = Math.max(1, Math.round(BIRTHDAY_HAT.height * zoom));
      const top = base + ((rig.headTop == null ? rig.top : rig.headTop) - rig.feet - 1) * px - h;
      g.drawImage(BIRTHDAY_HAT, Math.round(m.x - w / 2), Math.round(top), w, h);
    }
    // 📸 The pose's emoji beside the head, so a pal with no arms still shows its pose.
    const POSE_ICONS = {peace: "✌️", star: "🌟", cool: "😎", silly: "🤪", love: "💖", strong: "💪", wow: "😮", shy: "🙈"};
    function drawPoseIcon(m, base, rig) {
      if (rig.empty || !POSE_ICONS[m.pose]) return;
      const top = base + ((rig.headTop == null ? rig.top : rig.headTop) - rig.feet - 1) * m.pup.scale;
      g.save();
      g.font = "12px system-ui, 'Apple Color Emoji', 'Segoe UI Emoji', 'Noto Color Emoji', sans-serif";
      g.textAlign = "center"; g.textBaseline = "middle";
      g.fillText(POSE_ICONS[m.pose], Math.round(m.x + m.pup.scale * m.size * .32 + 5), Math.round(top + 2));
      g.restore();
    }
    // An open book held in front of the tummy, sized to the pal.
    function drawBook(m, rig) {
      const tall = (rig.feet - rig.top + 1) * m.pup.scale, half = Math.max(5, Math.round(tall * .24)), high = Math.round(half * 1.2);
      const x = Math.round(m.x), y = Math.round(roomBase(m) - tall * .42);
      g.fillStyle = "#e8558f"; g.fillRect(x - half - 1, y - 1, half * 2 + 2, high + 2);
      g.fillStyle = "#fffdf6"; g.fillRect(x - half, y, half * 2, high);
      g.fillStyle = "#c9b8a0"; g.fillRect(x, y, 1, high);
    }
    // A buddy joins in with its pal's dance, nap, wave or cheer, and sits when it sits.
    // Which drawn frame a pal in the Hang out shows: its walk frames in turn while it walks,
    // its jump frame while it jumps, and its first frame otherwise. Same rule as the stage.
    function roomFrame(pup, move, now) {
      if (move === "walk") {
        const walk = pup.names.map((n, i) => n === "walk" ? i : -1).filter(i => i >= 0);
        if (walk.length) return [0, ...walk][Math.floor(now / 170) % (walk.length + 1)];
      }
      if (move === "jump" && pup.names.includes("jump")) return pup.names.indexOf("jump");
      return 0;
    }
    function paintBuddy(b, now, t) {
      const m = b.host;
      const copied = m.move === "nap" ? "sleep" : ["dance", "wave", "cheer"].includes(m.move) ? m.move : null;
      const move = b.walking ? "walk" : copied || (m.rest ? "sit" : null), frame = roomFrame(b.pup, move, now), rig = b.pup.rigOf(frame);
      const pose = livePose(rig, b.pup.lifeline, t + b.seat * 1.3, {move, moveT: copied && !b.walking ? (now - m.moveFrom) / 1000 : t + b.seat, mood: m.mood});
      b.pup.draw(g, frame, pose, b.x, roomBase(b), {flip: b.flip});
    }
    // A prop is drawn like the scenery: one drawing pixel is one scene pixel, with a one pixel
    // edge in a deep shade of its own colour (the same rule the Hang out uses for its trees and
    // bushes), so it blends in with the things around it.
    function propSprite(m) {
      if (m.propArt && m.propArt.pal === m.pal) return m.propArt.art;
      const pup = puppet(m.pal, 1), rig = pup.rigOf(0);
      let art = null;
      if (!rig.empty) {
        const img = pup.picture(0, {}), w = img.width + 2, h = img.height + 2, cv = sprite(w, h), c = cv.getContext("2d", {willReadFrequently: true});
        c.drawImage(img, 1, 1);
        const data = c.getImageData(0, 0, w, h), d = data.data, from = new Uint8ClampedArray(d);
        const solid = i => from[i * 4 + 3] >= 200;
        for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) {
          if (solid(i)) continue;
          const n = y + 1 < h && solid(i + w) ? i + w : y && solid(i - w) ? i - w : x && solid(i - 1) ? i - 1 : x + 1 < w && solid(i + 1) ? i + 1 : -1;
          if (n < 0) continue;
          d[i * 4] = from[n * 4] * .36 + 10; d[i * 4 + 1] = from[n * 4 + 1] * .28 + 6; d[i * 4 + 2] = from[n * 4 + 2] * .42 + 26; d[i * 4 + 3] = 255;
        }
        c.putImageData(data, 0, 0);
        let left = w, right = 0;     // how wide the bottom row is, for the shadow
        const feetRow = rig.pad + rig.feet + 1;
        for (let x = 0; x < w; x++) if (solid(feetRow * w + x)) { left = Math.min(left, x); right = Math.max(right, x); }
        art = {cv, axis: rig.pad + rig.axis + 1.5, feet: rig.pad + rig.feet + 2, feetWide: right >= left ? right - left + 1 : rig.wide / 2};
      }
      m.propArt = {pal: m.pal, art};
      return art;
    }
    // ---- Prop Hunt: the props out in the world. The server sends one shuffled list with no
    // names, so this screen can't tell a friend from a look-alike either. Kept between polls
    // so a squeak can play on one.
    const PROP_SCALE = 2;
    let gameProps = [];
    function syncGameProps() {
      const g = state.game, rows = (g && g.kind === "prop" && g.props) || [];
      const old = new Map(gameProps.map(q => [q.id, q])), ids = new Set(rows.map(r => r.id));
      for (const q of gameProps) if (!ids.has(q.id)) { clearBubble(q.key); if (q.tag) q.tag.remove(); }
      gameProps = rows.map(r => Object.assign(old.get(r.id) || {gprop: true, id: r.id, key: "g" + r.id, queue: null, queueAt: 0, act: null,
                                                                  actFrom: 0, actMs: 0, size: 1, grew: 1}, {x: r.x, y: r.y, pal: r.pal}));
    }
    function paintGameProp(q, now, t) {
      const art = propSprite(q), game = state.game;
      if (!art) return;
      const held = Math.min(1, (now - q.actFrom) / (q.actMs || 1)), act = held < 1 ? q.act : null;
      const reveal = game.phase === "results" && (game.reveal || []).find(r => r.id === q.id);
      const hop = (act === "jump" ? Math.sin(held * Math.PI) * 16 : 0) + (reveal && !calm ? Math.abs(Math.sin(t * 4 + q.id)) * 5 : 0);
      const shake = act === "shake" ? Math.sin(held * Math.PI * 10) * 2.5 : 0, squeeze = act === "spin" ? Math.cos(held * Math.PI * 4) : 1;
      const x = Math.round(q.x + shake), base = Math.round(roomBase(q));
      g.fillStyle = "#234a3526";       // the same soft shadow the hiding places have
      g.beginPath(); g.ellipse(x, base + 2, art.feetWide * PROP_SCALE / 2 + 3, Math.max(2, art.feetWide / 4), 0, 0, Math.PI * 2); g.fill();
      if (game.mine === q.id) {         // only you are told which one is you
        g.strokeStyle = "#ffd27a"; g.lineWidth = 1.5;
        g.beginPath(); g.ellipse(x, base + 2, art.feetWide * PROP_SCALE / 2 + 6, Math.max(3, art.feetWide / 3), 0, 0, Math.PI * 2); g.stroke();
      }
      if ((game.checked || []).includes(q.id)) g.globalAlpha = .45;       // the seeker already looked here
      g.save(); g.translate(x, base - hop); g.scale(PROP_SCALE * squeeze, PROP_SCALE);
      g.drawImage(art.cv, -art.axis, -art.feet);
      g.restore();
      g.globalAlpha = 1;
      if (reveal && host) {
        if (!q.tag) { q.tag = document.createElement("div"); q.tag.className = "tag reveal"; host.appendChild(q.tag); }
        q.tag.textContent = reveal.by + (reveal.seeker ? "'s decoy" : reveal.found ? " 🔎" : " 🏆");
        q.tag.style.display = "";
        q.tag.style.left = (x - state.camX) / W * 100 + "%";
        q.tag.style.top = (base - art.feet * PROP_SCALE - 14 - hop) / H * 100 + "%";
      } else if (q.tag) q.tag.style.display = "none";
    }
    function paintRoom(now, t) {
      // Hiding places are painted on the soft canvas underneath. Going from the back to the
      // front, each one cuts its own shape out of the pals already drawn, so a pal standing
      // behind a hiding place is hidden by it and a pal in front of it is not.
      // The trees, benches and the rest standing in the world do the same: the Hang out's
      // painter says where they are, and each one hides the part of any pal behind it.
      // Not in Prop Hunt: a prop behind a hiding place would vanish, and nobody could find it.
      const propRound = state.game && state.game.kind === "prop" && state.game.phase !== "lobby";
      const covers = typeof PalHang === "undefined" || propRound ? [] : (state.cover || []).map(c => ({cover: c, y: c.y}));
      const scenery = typeof PalHang === "undefined" || propRound ? [] : (state.scenery || []).map(p => ({scenery: p, y: p.y}));
      let mine = null;
      syncGameProps();
      for (const m of [...scenery, ...covers, ...state.placed, ...gameProps, ...homePets, ...(state.lostBolt && !state.home ? [state.lostBolt] : []), ...state.room.flatMap(p => [p, p.pet, p.bolt, ...p.buddies].filter(Boolean))].sort((a, b) => a.y - b.y)) {
        if (m.scenery) {
          g.save(); g.globalCompositeOperation = "destination-out";
          PalHang.cutScenery(g, m.scenery);
          g.restore();
          continue;
        }
        if (m.cover) {
          // Your own hidden pal ducks down behind its hiding place, with just the top peeking over.
          // Nobody else is sent where you are, so only you see this.
          const me = state.game && state.game.hiding === m.cover.key && state.room.find(p => p.me && p.tucked);
          if (me) {
            const rig = me.pup.rigOf(0), feet = roomBase(m), tall = (rig.feet - rig.top + 1) * me.pup.scale;
            g.save();
            g.beginPath(); g.rect(m.cover.x - 60, 0, 120, feet); g.clip();
            if (!rig.empty) me.pup.draw(g, 0, livePose(rig, me.pup.lifeline, t, {}), m.cover.x, feet + Math.max(0, tall - PalHang.coverHigh(m.cover) - 6));
            g.restore();
          }
          g.save(); g.globalCompositeOperation = "destination-out";
          PalHang.cutCover(g, m.cover);
          g.restore();
          continue;
        }
        if (m.placed) { inDepth(m, m.pup.scale, () => paintThing(m, now, t)); continue; }
        if (m.gprop) { paintGameProp(m, now, t); continue; }
        if (m.homePet) { inDepth(m, petZoom(m), () => paintPet(m, now)); continue; }
        if (m.boltLost) { inDepth(m, 2, () => paintBolt(m, now)); continue; }
        if (m.boltOf) { const o = m.boltOf; if (!o.playing && !o.concealed && !o.tucked && !o.prop && !o.hidden) inDepth(m, 2, () => paintBolt(m, now)); continue; }
        if (m.petOf) {
          // Pets sit out games, except one: 👗 the pet walks the runway with its pal.
          const o = m.petOf, g = state.game, runway = !!(g && (g.kind === "fashion" && g.phase === "runway" && g.walker === o.seat
                                                              || g.kind === "petrace" && g.joined.includes(o.seat)));
          if (!runway && rideOf(o) && rideOf(o).pet) { m.x = m.tx = o.x; m.y = m.ty = o.y; continue; }
          if ((!o.playing || runway) && !o.concealed && !o.prop && !o.hidden) inDepth(m, petZoom(m), () => paintPet(m, now));
          continue;
        }
        if (m.buddy) { if (!m.host.playing && !m.host.concealed && !m.host.prop) inDepth(m, m.pup.scale, () => paintBuddy(m, now, t)); continue; }
        if (m.concealed) { if (m.tag) m.tag.style.display = "none"; continue; }
        if (m.prop) {          // prop hunt: the drawing turned into a piece of the scenery, no face, no tag
          const art = propSprite(m);
          if (art) inDepth(m, 1, () => {
            const x = Math.round(m.x), base = Math.round(roomBase(m));
            g.fillStyle = "#234a3526";     // the same soft shadow the hiding places have
            g.beginPath(); g.ellipse(x, base + 2, Math.max(6, art.feetWide / 2 + 3), Math.max(2, art.feetWide / 8), 0, 0, Math.PI * 2); g.fill();
            g.save(); g.translate(x, base); g.scale(m.flip ? -1 : 1, 1);
            g.drawImage(art.cv, -art.axis, -art.feet);
            g.restore();
          });
          if (m.me && host) placeTag(m); else if (m.tag) m.tag.style.display = "none";
          continue;
        }
        if (m.tucked) {
          if (m.me && host) placeTag(m);
          continue;
        }
        if (riding(m)) { paintRider(m, now, t); continue; }
        m.seatAt = null;
        const frame = roomFrame(m.pup, rideOf(m) && m.move === "walk" ? null : m.move, now), rig = m.pup.rigOf(frame), held = (now - m.moveFrom) / ROOM_LASTS[m.move];
        const ridden = rideOf(m);
        const moveName = ridden && (!m.move || m.move === "walk") ? (ridden.sit ? "sit" : null) : m.move === "nap" ? "sleep" : m.move === "spin" ? null : m.move || (m.pose ? "pose_" + m.pose : m.rest);
        const pose = livePose(rig, m.pup.lifeline, t + m.seat * 1.3, {move: moveName, moveT: (now - m.moveFrom) / 1000, jump: Math.min(1, held || 0),
                                                                       mood: m.mood, talk: now < m.talkUntil});
        const up = m.move === "jump" ? Math.sin(Math.min(1, held) * Math.PI) * (m.bigHop ? 90 : 44) : 0;
        const under = ridden ? rideLift(m, ridden, now) : {bob: 0, lift: 0}, rideBase = roomBase(m) - up - (ridden && ridden.hover || 0) - under.bob;
        const hop = up + under.lift;
        m.hop = hop;
        m.k = snapScale(m.y, m.pup.scale, sharp);
        const drawPal = () => inDepth(m, m.pup.scale, () => {
        const squeeze = m.move === "spin" ? Math.cos(held * Math.PI * 4) : 1;
        if (m.team) {          // ⚽ Pal ball: a small ring under each player's pal, Blue or Orange
          const ring = m.team === "blue" ? "#3f7ddc" : "#e8832f";
          g.save();
          g.beginPath(); g.ellipse(m.x, roomBase(m) + 2, 12, 4.2, 0, 0, Math.PI * 2);
          g.fillStyle = ring + "55"; g.fill();
          g.strokeStyle = ring; g.lineWidth = 2.4; g.stroke();
          g.restore();
        }
        if (ridden && (ridden.under || ridden.pet)) drawRide(m, ridden, rideBase, now, "back");
        if (Math.abs(squeeze) > .4) drawBack(m, roomBase(m) - hop, now);
        m.pup.draw(g, frame, pose, m.x, roomBase(m) - hop, {flip: m.flip, squeeze});
        if (ridden && !ridden.under) drawRide(m, ridden, rideBase, now, "front");
        if (Math.abs(squeeze) > .4) drawWear(m, roomBase(m) - hop);
        if (Math.abs(squeeze) > .4) { drawHold(m, roomBase(m) - hop, rig, now); drawEat(m, roomBase(m) - hop, rig, now); }
        if (m.crown) drawBirthdayHat(m, roomBase(m) - hop);
        if (m.rest === "read" && !m.move && !m.pose && !rig.empty) drawBook(m, rig);
        if (m.pose && !m.move) drawPoseIcon(m, roomBase(m) - hop, rig);
        });
        // A soft shadow on the ground under the pal. It stays down when the pal jumps, and shrinks.
        if (!rig.empty) inDepth(m, m.pup.scale, () => {
          const wide = ridden ? Math.max(m.pup.scale * m.size * .44, ridden.w * rideZoom(m) * .4) * Math.max(.4, 1 - up / 110) : m.pup.scale * m.size * .44 * Math.max(.4, 1 - hop / 110);
          g.fillStyle = "rgba(27, 21, 48, .2)";
          g.beginPath(); g.ellipse(Math.round(m.x), roomBase(m) + 1, wide, Math.max(1.5, wide * .3), 0, 0, Math.PI * 2); g.fill();
        });
        if (m.magic && MAGIC_ON && now >= m.magic.from) {
          PalMagic.draw(g, m.magic.key, {x: m.x, base: roomBase(m), t: now - m.magic.from, ms: m.magic.ms, big: m.magic.big, seed: m.magic.seed, calm,
                                         name: m.hid ? "Secret pal" : m.name, tall: rig.empty ? 40 : (rig.feet - (rig.headTop == null ? rig.top : rig.headTop) + 1) * m.pup.scale * m.k}, drawPal);
        } else drawPal();
        if (m.me && !m.magic) mine = {m, drawPal};
        if (host) placeTag(m);
      }
      // Your own pal never gets lost: behind a tree or a bench, a see-through copy of it shows
      // where it is. Only on your own screen, and only when something really stands in front.
      if (mine && scenery.some(({scenery: p}) => p.y > mine.m.y && p.y <= 1 && p.x < mine.m.x + 20 && p.x + p.mask.width > mine.m.x - 20
                                               && p.top < roomBase(mine.m) - 4 && p.top + p.mask.height > roomBase(mine.m) - 50)) {
        g.save(); g.globalAlpha = .45; mine.drawPal(); g.restore();
      }
      for (const star of stars) {
        const y = starY(star, now);
        if (y < -10) continue;
        const bob = calm ? 0 : Math.round(Math.sin(now / 220 + star.id) * 2);
        g.drawImage(PROPS.star, Math.round(star.x - PROPS.star.width / 2), Math.round(y) + bob);
      }
    }
    // 🎢 A pal on a Fun Park ride sits in its seat, with the front of the seat over its legs.
    function paintRider(m, now, t) {
      const key = riding(m), at = rideSeat(m), rig = m.pup.rigOf(0), size = at.size * 40 / Math.max(24, m.pup.scale * m.size);
      m.seatAt = {x: at.x, y: at.y + 4};
      g.save();
      g.translate(at.x, at.y); g.rotate(at.tilt || 0); g.scale(size, size); g.translate(-m.x, -roomBase(m));
      const flip = !!at.flip, was = m.flip;
      m.flip = flip;
      if (!rig.empty) {
        m.pup.draw(g, 0, livePose(rig, m.pup.lifeline, t + m.seat * 1.3, {move: key === "wheel" ? "sit" : "cheer", moveT: t + m.seat, mood: m.mood || "happy"}), m.x, roomBase(m), {flip});
        drawWear(m, roomBase(m));
      }
      m.flip = was;
      g.restore();
      g.save(); g.translate(parkLeft(), 0);
      PalPark.over(g, key, at.n);
      g.restore();
      if (host) placeTag(m);
    }
    // Draws one pal (or a buddy, or a drawing someone put out) at the size its depth gives
    // it, growing from its feet, so everything worked out for a full-size pal still fits.
    function inDepth(m, px, draw) {
      const k = snapScale(m.y, px, sharp);
      if (k === 1) return draw();
      const x = Math.round(m.x), base = Math.round(roomBase(m));
      g.save();
      g.translate(x, base); g.scale(k, k); g.translate(-x, -base);
      try { draw(); } finally { g.restore(); }
    }
    function placeTag(m) {
      if (!m.tag) {
        m.tag = document.createElement("div");
        m.tag.className = "tag" + (m.me ? " me" : "");
        m.titleText = "";
        m.tag.textContent = m.name;
        m.tagText = m.name;
        host.appendChild(m.tag);
      }
      const x = (m.seatAt ? m.seatAt.x : m.x) - state.camX;
      // A tag off the picture needs no work at all; it is picked up again when it
      // slides back in. Writing the same words every frame makes the page lay the
      // whole room out again 60 times a second, so only write when they change.
      if (x < -30 || x > W + 30 || (m.hid && !m.me)) {
        if (m.tag.style.display !== "none") m.tag.style.display = "none";
        return;
      }
      if (m.tag.style.display === "none") m.tag.style.display = "";
      const team = m.team === "blue" ? "🔵 " : m.team === "orange" ? "🟠 " : "";
      const level = m.lv > 1 ? `⭐${m.lv} ` : "";        // ⭐ the pal's level (pixel_joy.js)
      // 🎭 the part this pal plays while it sits on a seat that has one: "👩‍🍳 Chef", "⚖️ Judge"
      const part = m.rest === "sit" && !state.home && typeof PalHang !== "undefined" && PalHang.partAt ? PalHang.partAt(state.places || [], m.x, m.y) : "";
      if (m.titleText !== m.title) {          // 🏷️ the title under the name
        m.titleText = m.title;
        m.tag.dataset.title = m.title || "";
      }
      const words = m.tucked && m.me ? "You · Hidden" : m.hid && m.me ? "You · Name hidden" : (m.sleepy ? "😴 " : "") + team + level + m.name + (m.belt ? " " + m.belt : "") + (m.role ? " · " + m.role : "") + (part ? " · " + part : "");
      if (m.tagText !== words) {
        m.tag.textContent = words; m.tagText = words;
        const tier = TAG_TIERS.filter(([at]) => m.lv >= at).pop();
        for (const [, cls] of TAG_TIERS) m.tag.classList.toggle(cls, !!tier && tier[1] === cls);
      }
      m.tag.style.left = x / W * 100 + "%";
      m.tag.style.top = (m.seatAt ? m.seatAt.y : roomBase(m) + 2) / H * 100 + "%";
    }
    // ⭐ Name tags dress up with the pal's level: gold at 5, rainbow at 10, galaxy at 20 (pixel_joy.js TIERS).
    const TAG_TIERS = [[5, "lv-gold"], [10, "lv-rainbow"], [20, "lv-galaxy"]];
    /** Words that float up from a spot on the stage: claps, combos, new friends. */
    function floatUp(text, x, y, kind = "") {
      const onScreen = x - (state.room ? state.camX : 0);
      if (!host || onScreen < -20 || onScreen > W + 20) return;
      const el = document.createElement("div");
      el.className = "float " + kind;
      el.textContent = text;
      el.style.left = Math.max(6, Math.min(94, onScreen / W * 100)) + "%";
      el.style.top = y / H * 100 + "%";
      host.appendChild(el);
      setTimeout(() => el.remove(), 1500);
    }
    function roomFx(name, x) {
      state.x = x;
      if (name === "hearts") pictureRain(HEART, 18);
      else if (name === "stars") pictureRain(TWINKLE, 16);
      else if (name === "confetti") burst(i => ({x: x - W / 2 + Math.random() * W, y: -Math.random() * 60, vx: (Math.random() - .5), vy: 1 + Math.random() * 1.4,
                                                 colour: ["#ff5fa2", "#ffd93b", "#35d0bd", "#7ab8ff", "#c5a3ff"][i % 5], w: 3, h: 3, life: 2400}), 90);
      else if (name === "petals") burst(i => ({x: x - W / 2 + Math.random() * W, y: -Math.random() * 90, vx: .4 + Math.random() * .6, vy: .6 + Math.random() * .7,
                                               colour: ["#ff8fc7", "#ffc9e3", "#ffffff"][i % 3], w: 3, h: 2, life: 3200}), 70);
      else if (name === "bouquet") sparks.push({x: x - 8, y: GROUND_TOP - 20, vx: x < W / 2 ? 1.3 : -1.3, vy: -3.4, g: .075, img: BOUQUET, life: 1900});
      else if (name === "cake") sparks.push({x: x - 14, y: GROUND_TOP - 8, vy: 0, img: PROPS.cake, life: 6000});
      else if (name === "march" || name === "bells") burst(i => ({x: x - 130 + Math.random() * 260, y: GROUND_TOP - 10 - Math.random() * 40, vy: -.5, vx: (Math.random() - .5) * .4, img: NOTE, life: 1700}), name === "march" ? 14 : 8);
    }
    const TOY_FX = {
      splash: {ink: ["#8ed6e0", "#d9f4f7", "#ffffff"], sound: "whoosh", word: "Splash!"}, bounce: {ink: ["#ffd93b", "#ff8fc7"], sound: "boing", word: "Boing!", jump: true},
      apples: {ink: ["#e8553f", "#f2b56b"], sound: "pop", word: "Apples!", fall: true}, bells: {ink: ["#ffd93b", "#ffffff"], sound: "bells", word: "Ding dong!"},
      cake: {ink: ["#ff8fa8", "#fffdf6"], sound: "tada", word: "Yum!"}, petals: {ink: ["#ff8fc7", "#ffc9e3"], sound: "whoosh", word: "So pretty!", fall: true},
      sand: {ink: ["#e9cf95", "#f8ecc9"], sound: "pop", word: "Sand castle!"}, coconut: {ink: ["#8a6a4a", "#62b083"], sound: "drum", word: "Bonk!", fall: true},
      sparks: {ink: ["#ffa95c", "#ffe39a"], sound: "whoosh", word: "Whoosh!"}, fireflies: {ink: ["#fff2a0", "#fff8c8"], sound: "ding", word: "Glowy!"},
      stars: {ink: ["#ffd93b", "#ffffff", "#c5a3ff"], sound: "ding", word: "Wow, stars!"}, snow: {ink: ["#ffffff", "#d6ecfa"], sound: "whoosh", word: "Brrr!", fall: true},
      candy: {ink: ["#ff8fa8", "#ffd27a", "#8fd0c8"], sound: "yay", word: "Sweet!", fall: true}, rocket: {ink: ["#ffa95c", "#ffe39a", "#ffffff"], sound: "fanfare", word: "Blast off!"},
      bubbles: {ink: ["#d6f4ff", "#7ab8ff", "#ffffff"], sound: "blip", word: "Bubbles!"},
      gavel: {ink: ["#a8723f", "#f2c14e", "#ffffff"], sound: "gavel", word: "Order! Order!"}, case: {ink: ["#fff3d0", "#e0c88e", "#cfe3d6"], sound: "whoosh", word: "📜 A new case!"},
      // 🎭 the play-pretend places (pixel.py PLACE_CARDS)
      order: {ink: ["#ffd27a", "#e8294f", "#ffffff"], sound: "ding", word: "🍕 A new order!"}, oven: {ink: ["#ff9a3c", "#ffd93b", "#e8294f"], sound: "tada", word: "🔥 Pizza's ready!"},
      lesson: {ink: ["#ffffff", "#ffe39a", "#b8f5c8"], sound: "whoosh", word: "📚 Class time!"}, schoolbell: {ink: ["#ffd93b", "#fff2a6"], sound: "bell", word: "🔔 Ring ring!"},
      checkup: {ink: ["#ffffff", "#ff8fa8", "#9fd2ef"], sound: "blip", word: "🩺 Check-up!"}, plaster: {ink: ["#ff8fa8", "#ffffff", "#ffd27a"], sound: "pop", word: "🩹 All better!", move: "cheer"},
      wish: {ink: ["#e8294f", "#2fa84f", "#ffd93b"], sound: "ding", word: "🎁 A Christmas wish!"}, sleigh: {ink: ["#ffffff", "#ffd93b", "#e8294f"], sound: "jingle", word: "🔔 Jingle jingle!"},
      // The things in a home (pixel.py FURNITURE "toy").
      pop: {ink: ["#ff8fa8", "#7ab8ff", "#ffd27a"], sound: "pop", word: "Pop!"}, glow: {ink: ["#ffe39a", "#fff6c8"], sound: "click", word: "Click!"},
      hug: {ink: ["#ff8fc7", "#ffc9e3"], sound: "ding", word: "Big hug!"}, snack: {ink: ["#ff8fa8", "#ffd27a", "#8fd0c8"], sound: "eat", word: "Yum yum!"},
      quack: {ink: ["#ffd93b", "#ffffff"], sound: "blip", word: "Quack!", jump: true}, book: {ink: ["#7ab8ff", "#ff8fa8", "#ffd27a"], sound: "whoosh", word: "Once upon a time..."},
      cook: {ink: ["#ffa95c", "#ffe39a", "#ffffff"], sound: "pop", word: "Cooking!"}, dressup: {ink: ["#ff8fc7", "#b9a4e8", "#ffd27a"], sound: "tada", word: "New look!"},
      zzz: {ink: ["#c5a3ff", "#ffffff"], sound: "ding", word: "Zzz...", move: "nap"}, tv: {ink: ["#7fc8dc", "#ffd93b", "#ff8fa8"], sound: "blip", word: "Cartoons!"},
      wheee: {ink: ["#8fd0c8", "#ffffff"], sound: "whoosh", word: "Wheee!", jump: true}, treasure: {ink: ["#ffe14a", "#ffd93b", "#ffffff"], sound: "fanfare", word: "Treasure!", fall: true},
      blub: {ink: ["#8ed6e0", "#d9f4f7"], sound: "blip", word: "Blub blub!"}, drums: {ink: ["#ff5f7a", "#ffd93b"], sound: "drum", word: "Ba-dum tss!", move: "dance"},
      notes: {ink: ["#27324f", "#b9a4e8", "#ffd27a"], sound: "bells", word: "La la la!", move: "dance"}, party: {ink: ["#ff8fa8", "#8fd0c8", "#ffd27a", "#c5a3ff"], sound: "party", word: "Party time!", fall: true, move: "dance"},
      arcade: {ink: ["#ff5f7a", "#ffd93b", "#8fd0c8"], sound: "blip", word: "High score!"}, beep: {ink: ["#7fc8dc", "#c9c9e8"], sound: "blip", word: "Beep boop!", jump: true},
      cheer: {ink: ["#ffd93b", "#ffe14a", "#ffffff"], sound: "fanfare", word: "I'm a star!"}, magic: {ink: ["#ff8fc7", "#c5a3ff", "#7ab8ff", "#ffffff"], sound: "tada", word: "Magic!", fall: true},
      paint: {ink: ["#ff5f7a", "#ffd93b", "#7ab8ff", "#62b083"], sound: "pop", word: "Splat! Art!"},
      woof: {ink: ["#ff8fc7", "#ffc9e3"], sound: "blip", word: "Woof woof!", jump: true}, meow: {ink: ["#ff8fc7", "#ffffff"], sound: "meow", word: "Meow!"},
      spin: {ink: ["#7ab8ff", "#62b083", "#ffffff"], sound: "whoosh", word: "Round and round!", move: "spin"},
      boo: {ink: ["#ffffff", "#c5a3ff", "#4a3570"], sound: "boing", word: "Boo!", jump: true}, roar: {ink: ["#62b865", "#ffd93b", "#ffffff"], sound: "roar", word: "ROAR!"},
      hoot: {ink: ["#a0744a", "#f0dcb8"], sound: "hoot", word: "Hoo hoo!"},
      admire: {ink: ["#ffd93b", "#ff8fc7", "#ffffff"], sound: "ding", word: "Somebody made this!"},
    };
    // A toy goes off for everyone, once the pal has walked over to it.
    function playToy(m, name, now) {
      const fx = TOY_FX[name], base = roomBase(m);
      if (name === "bubbles") burst(i => ({x: m.x - 20 + Math.random() * 40, y: base - 8 - Math.random() * 12,
                                           vx: (Math.random() - .5) * .5, vy: -.8 - Math.random() * 1.2,
                                           g: -.004, img: PROPS.bubble, life: 1500 + Math.random() * 900}), 24);
      else if (fx.fall) burst(i => ({x: m.x - 34 + Math.random() * 68, y: base - 90 - Math.random() * 30, vx: 0, vy: 1 + Math.random(), g: .04, colour: fx.ink[i % fx.ink.length], w: 3, h: 3, life: 1500}), 30);
      else if (fx.rise) burst(i => ({x: m.x - 30 + Math.random() * 60, y: base - 8 - Math.random() * 20, vx: (Math.random() - .5) * .3, vy: -.5 - Math.random() * .6, colour: fx.ink[i % fx.ink.length], w: 4, h: 4, life: 1900}), 24);
      else pop(m.x, base - 28, fx.ink, 30);
      if (name === "rocket") sparks.push({x: m.x - 12, y: base - 60, vy: -2.6, img: PROPS.rocket, life: 2400});
      floatUp(fx.word, m.x, base - 74);
      if (CARD_ICONS[name] && m.toyText) say(m, CARD_ICONS[name] + " " + m.toyText, now, m.toySound);      // ⚖️ 🍕 📚 🩺 🎁 the card to act out, the same on every screen
      setMove(m, fx.jump ? "jump" : fx.move || "cheer", now);
      m.bigHop = !!fx.jump;
      if (m.toySound) SFX.play(fx.sound);
    }
    const FX_SOUND = {hearts: "ding", stars: "ding", confetti: "yay", petals: "whoosh", bouquet: "whoosh", bells: "bells", march: "march", cake: "tada"};
    /** One thing that happened in the room. `sound` is off for other people's taps. */
    // 🖼️ The class mural: a snapshot replaces it; a batch event patches just the
    // squares that changed, so a busy class still sends one small message.
    const MURAL_WHO = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
    function applyMural(e) {
      if (e.mural) { state.mural = e.mural; return; }
      const m = state.mural;
      if (!m || !Array.isArray(e.cells) || !m.grid) return;
      const grid = m.grid.split(""), who = (m.who || "").split("");
      for (const cell of e.cells) {
        const [i, ch, by] = cell;
        if (!(i >= 0 && i < grid.length)) continue;
        grid[i] = ch;
        if (ch === ".") who[i] = ".";
        else if (by) {
          let slot = m.names.indexOf(by);
          if (slot < 0 && m.names.length < MURAL_WHO.length) { m.names.push(by); slot = m.names.length - 1; }
          who[i] = slot >= 0 ? MURAL_WHO[slot] : ".";
        }
      }
      m.grid = grid.join(""); m.who = who.join("");
    }

    function roomApply(e, sound) {
      if (e.kind === "mural") { applyMural(e); return; }
      if (e.kind === "museum") { state.museum = e.wall || []; return; }     // 🏛️ the frames on the Museum's wall
      if (e.kind === "market") { state.market = e.stalls || []; return; }   // 🛒 who sells at the Market's stalls, and what
      if (!state.room) return;
      const m = state.room.find(x => x.seat === e.seat), now = performance.now();
      if (e.kind === "join") {
        if (!state.room.some(x => x.seat === e.member.seat)) state.room.push(roomMember(e.member, state.you));
      } else if (e.kind === "pose") {             // 📸 a pose for the class photo, or every pose gone after it
        if (e.clear) for (const x of state.room) x.pose = null;
        else if (m) {
          m.pose = e.name || null;
          pop(m.x, roomBase(m) - 34, ["#ffd93b", "#ffffff", "#ff8fc7"], 10);
          if (sound) SFX.play("pop");
        }
      } else if (e.kind === "leave" && m) {
        clearTag(m);
        clearBubble("s" + m.seat);
        state.room = state.room.filter(x => x !== m);
      } else if (e.kind === "walk" && m) {
        m.tx = e.x; m.ty = e.y; m.fiveWith = 0; m.rest = m.restNext = m.toyNext = null;
        if (m.queue) endMove(m, now);
      } else if (e.kind === "toy" && m) {
        m.tx = e.x; m.ty = e.y; m.fiveWith = 0; m.rest = m.restNext = null; m.toyNext = e.name; m.toySteps = e.steps || null; m.toyText = e.text || null; m.toySound = sound;
        if (m.queue) endMove(m, now);
      } else if (e.kind === "go" && m) {
        m.x = m.tx = e.x; m.y = m.ty = e.y; m.rest = m.restNext = m.toyNext = null;
        if (e.snap && m.me) state.camSnap = true;     // up or down a ladder: no sliding past the rooms between
        for (const b of m.buddies) { b.x = b.tx = clampX(e.x + (b.seat % 2 ? 30 : -30)); b.y = b.ty = e.y; }
        if (m.pet) { m.pet.x = m.pet.tx = clampX(e.x - 42); m.pet.y = m.pet.ty = clampY(e.y - .03); }
        pop(m.x, roomBase(m) - 28, ["#ffffff", "#ffd93b", "#c5a3ff"]);
        if (sound) SFX.play("whoosh");
      } else if (e.kind === "place") {
        const thing = placedThing(Object.assign({}, e.item, {mine: e.seat === state.you}));
        state.placed.push(thing);
        pop(thing.x, roomBase(thing) - 20, ["#ff8fc7", "#ffd93b", "#35d0bd"]);
        if (sound) SFX.play("pop");
      } else if (e.kind === "unplace") {
        state.placed = state.placed.filter(p => !e.ids.includes(p.id));
      } else if (e.kind === "recode") {
        const at = state.placed.findIndex(p => p.id === e.item.id);
        if (at >= 0) state.placed[at] = placedThing(Object.assign({}, e.item, {mine: state.placed[at].mine}));
      } else if (e.kind === "poke") {
        const th = state.placed.find(p => p.id === e.piece);
        if (th) { th.queue = e.steps.slice(); th.queueAt = now; th.qSound = sound || hooks.everySound; }
      } else if (e.kind === "found" && m) {
        pop(m.x, roomBase(m) - 28, ["#7ab8ff", "#ffffff", "#ff8fc7"]);
        floatUp("💎", m.x, roomBase(m) - 70, "combo");
        if (sound) SFX.play("gift");
      } else if (e.kind === "cast" && m) {
        m.flip = false;
        floatUp("🎣", m.x, roomBase(m) - 70, "combo");
        if (sound) SFX.play("whoosh");
      } else if (e.kind === "fished" && m) {
        pop(m.x, roomBase(m) - 40, ["#8ed6e0", "#d9f4f7", "#ffffff"]);
        floatUp(e.icon, m.x, roomBase(m) - 74, "combo");
        setMove(m, "cheer", now);
        if (sound) SFX.play("gift");
      } else if (e.kind === "float" && e.text) {
        const x = m ? m.x : (e.x || W / 2), y = m ? roomBase(m) - 74 : 80;
        floatUp(e.text, x, y, e.combo ? "combo" : "");
      } else if (e.kind === "rest" && m) {
        m.tx = e.x; m.ty = e.y; m.fiveWith = 0; m.rest = null; m.restNext = e.name;
        if (m.queue) endMove(m, now);
        if (sound) SFX.play("pop");
      } else if (e.kind === "move" && m) {
        setMove(m, e.name, now);
        if (sound) SFX.play(MOVE_SOUND[e.name]);
      } else if (e.kind === "feel" && m) {
        m.mood = e.name === "calm" ? null : e.name;
        if (sound) SFX.play("pop");
      } else if (e.kind === "say" && m) {
        say(m, e.text, now, sound);
      } else if (e.kind === "sleepy" && m) {       // 🔋 its battery is empty, or coding woke it up
        if (m.sleepy && !e.on) { pop(m.x, roomBase(m) - 30, ["#ffd93b", "#58c27d", "#ffffff"], 20); floatUp("🔋 Awake!", m.x, roomBase(m) - 70, "combo"); }
        m.sleepy = e.on;
      } else if (e.kind === "levelup" && m) {      // ⭐ a level up: stars for everyone, and the new number on the tag
        m.lv = e.level;
        roomFx("stars", m.x);
        floatUp(`⭐ Level ${e.level}!`, m.x, roomBase(m) - 70, "combo");
        if (sound) SFX.play("chime");
        if (!m.move && !m.playing) setMove(m, "cheer", now);        // the pal cheers, and its pet hops for joy
        if (m.pet) { m.pet.loveUntil = now + 1400; m.pet.hopFrom = now; }
      } else if (e.kind === "fx") {
        // 🎂 In Calm, a birthday party keeps its cake and banner but skips the flying confetti.
        if (!(e.birthday && calm && (e.name === "confetti" || e.name === "petals"))) roomFx(e.name, e.x || W / 2);
        if (sound) SFX.play(FX_SOUND[e.name]);
      } else if (e.kind === "pal" && m) {
        m.size = e.pal.size;
        m.pal = e.pal;
        m.pup = memberPuppet(e.pal, m.seat);
        m.buddies = buddiesOf(m, e.buddies);
        pop(m.x, roomBase(m) - 28, ["#ff8fc7", "#ffd93b", "#ffffff"]);
        if (sound) SFX.play("pop");
      } else if (e.kind === "pet" && m) {
        const was = m.pet;
        m.pet = petOf(m, e.pet);
        if (m.pet && was) { m.pet.x = was.x; m.pet.y = was.y; m.pet.flip = was.flip; }
        if (m.pet) pop(m.pet.x, roomBase(m.pet) - 14, ["#ffd93b", "#ffffff", "#ff8fc7"], 12);
        if (sound) SFX.play("pop");
      } else if (e.kind === "petgrow" && m) {        // 🍓 it ate a grow berry
        const was = m.pet;
        m.pet = petOf(m, e.pet);
        if (!m.pet) return;
        if (was) { m.pet.x = was.x; m.pet.y = was.y; m.pet.flip = was.flip; }
        m.pet.hopFrom = now; m.pet.loveUntil = now + 1400;
        if (e.grew) m.pet.grewAt = now;
        pop(m.pet.x, roomBase(m.pet) - 20, e.grew ? PET_GLOW : ["#ff5f7a", "#ff9fb4", "#62c97a"], e.grew ? 40 : 12);
        floatUp(e.grew ? `🍓 ${m.pet.name} grew! ${e.word}!` : "🍓 Yum!", m.pet.x, roomBase(m.pet) - 22 * petZoom(m.pet), e.grew ? "combo" : "");
        if (sound) SFX.play(e.grew ? "levelup" : PET_VOICE[m.pet.kind] || "pop");
      } else if (e.kind === "bolt" && m) {
        const was = m.bolt;
        m.bolt = boltOf(m, e.bolt);
        if (m.bolt && was) Object.assign(m.bolt, {x: was.x, y: was.y, flip: was.flip});
        if (e.found) { m.tx = e.x; m.ty = e.y; }
        if (!m.bolt) return;
        if (e.steps) { m.bolt.queue = e.steps.slice(); m.bolt.queueAt = now + (e.grew ? 900 : 150); m.bolt.sound = sound || !!hooks.everySound; }
        if (e.found || e.grew) {
          pop(m.bolt.x, roomBase(m.bolt) - 20, ["#ffd93b", "#ffffff", "#3ddc84", "#7ab8ff"], 34);
          floatUp(e.found ? "🤖 Found!" : "🤖 It grew!", m.bolt.x, roomBase(m.bolt) - 60, "combo");
          if (sound || hooks.everySound) SFX.play("tada");
        }
      } else if (e.kind === "cavenote") {       // 💎 a crystal in the cave sings, for everyone who's in there
        state.caveSung = [...(state.caveSung || []).filter(s => now - s.at < 900), {n: e.crystal, at: now}];
        const me = state.room.find(x => x.seat === state.you), cave = (state.places || []).indexOf("cavern");
        if (hooks.everySound || me && Math.floor(me.x / W) === cave) SFX.note(["C", "D", "E", "F", "G", "A", "B", "C2"][e.crystal], 1);
      } else if (e.kind === "cavecrystal" && m) {
        pop(m.x, roomBase(m) - 40, ["#ffffff", "#b98af0", "#8ff0ff", "#ffd93b"], 40);
        floatUp("💎", m.x, roomBase(m) - 70, "combo");
        if (sound || hooks.everySound) SFX.play("jackpot");
      } else if (e.kind === "bell") {           // 🔔 a doorbell does its student's code
        state.bell = {boltOf: {seat: "door"}, x: e.x, y: .04, queue: e.steps.slice(), queueAt: now + 500, sound: true};
      } else if (e.kind === "shake" && m) {
        m.rest = m.restNext = null; m.moodBefore = m.mood;
        m.queue = e.steps.slice(); m.queueAt = now + 200; m.qSound = sound;
        m.trail = m.bigFinish = m.perform = false;
      } else if (e.kind === "patted" && m && m.pet) {
        m.pet.loveUntil = now + 1400;
        m.pet.hopFrom = now;
        floatUp("💕 " + m.pet.name, m.pet.x, roomBase(m.pet) - 40);
        if (sound || e.by === state.you) SFX.play(PET_VOICE[m.pet.kind] || "pop");
      } else if (e.kind === "pettrick" && m && m.pet) {
        m.pet.trick = {name: e.name, from: now, at: e.at, deep: e.deep, x0: m.pet.x};
        const top = roomBase(m.pet) - 40;
        if (e.name === "love") { m.pet.loveUntil = now + 1600; floatUp("💕", m.pet.x, top); }
        else if (e.name === "nap") floatUp("💤", m.pet.x, top);
        else if (e.name === "spin") floatUp("🌀", m.pet.x, top);
        if (sound) SFX.play(e.name === "hop" ? "jump" : e.name === "nap" ? "ding" : e.name === "spin" || e.name === "fetch" ? "whoosh" : "pop");
      } else if (e.kind === "petshow" && m && m.pet) {
        // 🎓 Pet school: the routine its student coded, one trick after another. A number is a rest, in beats.
        const pet = m.pet;
        floatUp("🎓", pet.x, roomBase(pet) - 46);
        let wait = 0;
        for (const n of (e.names || []).slice(0, 16)) {
          if (typeof n === "number") { wait += Math.min(3, n) * 500; continue; }
          setTimeout(() => {
            if (m.pet !== pet) return;
            const at = performance.now();
            pet.trick = {name: n, from: at, x0: pet.x};
            if (n === "love") { pet.loveUntil = at + 1600; floatUp("💕", pet.x, roomBase(pet) - 40); }
            else if (n === "nap") floatUp("💤", pet.x, roomBase(pet) - 40);
            else if (n === "spin") floatUp("🌀", pet.x, roomBase(pet) - 40);
            if (sound) SFX.play(n === "hop" ? "jump" : n === "nap" ? "ding" : n === "spin" || n === "fetch" ? "whoosh" : "pop");
          }, wait);
          wait += n === "fetch" ? 2300 : 1400;
        }
      } else if (e.kind === "hatched" && m) {
        pop(m.x, roomBase(m) - 20, e.shiny ? ["#ffd93b", "#fff2a6", "#ffffff"] : ["#fff3dc", "#ffd93b", "#ff8fc7", "#7ab8ff"], e.shiny ? 50 : 30);
        floatUp(e.shiny ? "✨ SHINY! ✨" : "🐣", m.x, roomBase(m) - 74, "combo");
        if (sound) SFX.play("tada");
      } else if (e.kind === "squeak" || e.kind === "propfound") {
        syncGameProps();
        const q = gameProps.find(q => q.id === e.piece);
        if (q && e.kind === "squeak") {
          q.queue = e.steps.slice(); q.queueAt = now; q.qSound = true;     // a squeak is meant to be heard
          floatUp("❗", q.x, roomBase(q) - 44, "combo");
        } else if (q) {
          pop(q.x, roomBase(q) - 16, ["#ffd93b", "#ffffff", "#ff8fc7", "#35d0bd"], calm ? 10 : 34);
          floatUp("🎉 Found!", q.x, roomBase(q) - 50, "combo");
          if (state.you || hooks.everySound) SFX.play("tada");
        }
      } else if (e.kind === "prop" && m) {
        m.prop = !!e.on;
        if (m.tag) m.tag.style.display = m.prop && !m.me ? "none" : "";
        pop(m.x, roomBase(m) - 28, ["#ffffff", "#d3d0dc"]);
        if (sound) SFX.play("pop");
      } else if (e.kind === "name" && m) {
        m.name = e.name; m.hid = !!e.hid;
        if ("title" in e) m.title = e.title;
        if (m.tag && !m.me) m.tag.style.display = m.hid ? "none" : "";
      } else if (e.kind === "card" && m) {        // 🗂️
        m.card = e.card;
      } else if (e.kind === "belt" && m) {        // 🪐 a new planet on the name tag
        m.belt = e.belt;
        floatUp(`🪐 ${e.belt} ${e.name}`, m.x, roomBase(m) - 70, "combo");
        if (sound) SFX.play("pop");
      } else if (e.kind === "title" && m) {
        m.title = e.title;
        if (e.title) floatUp(`🏷️ ${e.title}`, m.x, roomBase(m) - 70, "combo");
        if (sound) SFX.play("pop");
      } else if (e.kind === "magic" && m && MAGIC_ON) {        // 🪄
        m.magic = {key: e.key, big: e.big, from: now, ms: e.ms, seed: e.seed || 0};
        m.rest = m.restNext = null;
        if (PalMagic.MOVE[e.key]) { setMove(m, PalMagic.MOVE[e.key], now); m.until = now + Math.min(e.ms, PalMagic.MOVE[e.key] === "dance" ? e.ms : 1400); }
        if (e.key === "k" || e.key === "u") for (const p of state.room) if (p !== m && !p.playing && !riding(p) && Math.abs(p.x - m.x) < 110) {        // the pals near it join in
          if (e.key === "u") { setMove(p, "dance", now); p.until = now + e.ms - 400; }
          else setTimeout(() => { if (state.room && state.room.includes(p)) setMove(p, "jump", performance.now()); }, Math.abs(p.x - m.x) * 7);
        }
        if (sound || hooks.everySound || e.big) SFX.play(PalMagic.SOUND[e.key] || "tada");
      } else if (e.kind === "fireworks") {        // 🎆 over the Fun Park, for everyone who's there
        const left = parkLeft(), roll = n => { const s = Math.sin(n * 91.7 + e.seed) * 9973; return s - Math.floor(s); };
        for (let i = 0; i < (calm ? 5 : 12); i++) setTimeout(() => {
          if (!state.room) return;
          const x = left + 30 + roll(i) * 260, y = 16 + roll(i + 40) * 44, ink = [["#ff5f7a", "#ffc0cb"], ["#ffd93b", "#ffffff"], ["#4aa8f0", "#d0e8ff"], ["#4fd08a", "#e0ffe8"], ["#b98af0", "#f0e0ff"]][i % 5];
          burst(k => { const a = k / 30 * Math.PI * 2, v = 1 + (k % 3) * .55; return {x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, g: .018, colour: ink[k % 2], w: 2, h: 2, life: 1500}; }, 30);
          const here = state.room.find(p => p.me);
          if (hooks.everySound || here && Math.abs(here.x - left - W / 2) < W) SFX.play(i % 3 ? "pop" : "drum");
        }, i * 420);
      } else if (e.kind === "crown" && m) {
        m.crown = !!e.on;
        if (sound) SFX.play(e.on ? "tada" : "pop");
      } else if (e.kind === "wear" && m) {
        m.wear = e.wear;
        m.wearArt = e.wear_art || {};
        if (sound) SFX.play("pop");
      } else if (e.kind === "hold" && m) {
        m.holdArt = e.art || null;
        m.tossAt = 0;
        if (e.art) pop(m.x + (m.flip ? -14 : 14), roomBase(m) - 30, ["#ffd93b", "#ffffff"], 8);
        if (sound) SFX.play("pop");
      } else if (e.kind === "toss" && m) {
        m.tossAt = now;
        if (sound) SFX.play("boing");
      } else if (e.kind === "give" && m) {
        m.tx = e.x; m.ty = e.y; m.fiveWith = 0; m.rest = m.restNext = null;
        if (m.queue) endMove(m, now);
        m.giveTo = {seat: e.other, img: madeSprite(e.art)};
      } else if (e.kind === "eat" && m) {
        m.rest = m.restNext = null;
        m.eat = {img: madeSprite(e.art), from: now, word: e.word, bite: 0, sound,
                 crumbs: [...new Set(e.art.rows.join("").replace(/\./g, ""))].slice(0, 3).map(ch => e.art.palette["0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ".indexOf(ch)])};
      } else if (e.kind === "mymove" && m) {
        m.moodBefore = m.mood;
        m.rest = m.restNext = null;
        m.queue = e.steps.slice();
        m.queueAt = now + 250;
        m.qSound = sound;
        m.trail = e.loop;
        m.bigFinish = e.big;
        m.perform = !!e.perform;
        m.spotUntil = now + e.ms + 700;
        m.claps = 0;
        if (sound) SFX.play("tada");
      } else if (e.kind === "clap" && m) {
        m.claps = e.claps;
        floatUp(calm ? "👏" : ["👏", "👏👏", "🙌"][e.claps % 3], m.x - 22 + Math.random() * 44, roomBase(m) - 56, "clap");
        if (sound || hooks.everySound) SFX.play("clap");
      } else if (e.kind === "react" && m) {
        const emoji = ["👏", "😍", "✨"].includes(e.emoji) ? e.emoji : "👏";
        floatUp(emoji, m.x - 14 + Math.random() * 28, roomBase(m) - 62, "combo");
        pop(m.x, roomBase(m) - 34, ["#ff8fc7", "#ffd93b", "#ffffff"], 14);
        if (sound || hooks.everySound) SFX.play(emoji === "👏" ? "clap" : "ding");
      } else if (e.kind === "five" && m) {
        m.tx = e.x; m.ty = e.y; m.fiveWith = e.other; m.fiveShake = e.shake || null; m.rest = m.restNext = null;
        if (m.queue) endMove(m, now);
      } else if (e.kind === "shower") {
        stars = e.stars.map(fallingStar);
        if (hooks.everySound || state.you) SFX.play("gift");
      } else if (e.kind === "shower_end") {
        stars = [];
      } else if (e.kind === "catch") {
        const star = stars.find(s => s.id === e.star);
        stars = stars.filter(s => s.id !== e.star);
        const x = star ? star.x : m ? m.x : W / 2;
        pop(x, STAR_REST, ["#ffd93b", "#fff2a6", "#ffffff"], 14);
        if (m) floatUp(e.combo > 1 ? `×${e.combo}` : "+1", x, STAR_REST - 14, e.combo > 1 ? "combo" : "");
        if (sound) SFX.climb(e.combo);
      } else if (e.kind === "party") {
        for (const pal of state.room) { pal.move = "dance"; pal.moveFrom = now; pal.until = now + 8000; }
        for (const pet of [...homePets, ...state.room.map(m => m.pet).filter(Boolean)]) { pet.loveUntil = now + 4000; pet.hopFrom = now; }     // 🐾 the pets party too
        roomFx("confetti", state.camX + W / 2);
        setTimeout(() => { if (state.room) roomFx("confetti", state.camX + W / 2); }, 1400);
        if (state.you || hooks.everySound) SFX.play("party");
      }
    }

    // The audience: a row of heads along the front of the theatre.
    function paintCrowd() {
      if (state.scene !== "stage") return;
      const colours = ["#2a1140", "#35174f", "#2f1447"];
      for (let i = 0; i < 16; i++) {
        const hop = crowd > 0 ? Math.abs(Math.sin(performance.now() / 110 + i * 1.3)) * 5 : 0;
        const x = i * 22 - 4, y = 166 - hop + (i % 2) * 3;
        g.fillStyle = colours[i % 3];
        g.fillRect(x + 3, y, 14, 10); g.fillRect(x, y + 8, 20, 12);
      }
    }

    // However many hands are on the button, there's always a stage left to see.
    function burst(make, count) { for (let i = 0; i < (calm ? Math.min(count, 6) : count) && sparks.length < 220; i++) sparks.push(make(i)); }
    function step(dt) {
      for (const p of sparks) {
        p.x += (p.vx || 0) * dt / 16; p.y += (p.vy || 0) * dt / 16;
        p.vy += (p.g || 0) * dt / 16;
        p.life -= dt;
      }
      sparks = sparks.filter(p => p.life > 0 && p.y < H + 8);
      const ink = state.wear && SPARKLE_INK[state.wear.sparkle];
      if (ink && state.visible && !calm) {
        const now = performance.now();
        if (now > (state.sparkAt || 0)) {
          state.sparkAt = now + 120;
          sparks.push({x: state.x - 16 + Math.random() * 32, y: FLOOR - 10 - Math.random() * 46,
                       vy: -.25 - Math.random() * .35, vx: 0, colour: ink[Math.floor(Math.random() * ink.length)],
                       w: 2, h: 2, life: 650});
        }
      }
      if (crowd > 0) crowd -= dt;
    }

    // ⚡ On Draw, or on Code with the Hang out's stage hidden, nobody sees this canvas: the pals
    // still walk (step), but the picture isn't painted. In the Hang out the pals are painted 30
    // times a second, like the world behind them (pixel_hangout.js): at 60 a slow laptop had
    // no time left between frames, and the pals slid against the ground as the camera moved.
    let last = 0, seen = true, painted = 0;
    if (window.IntersectionObserver) new IntersectionObserver(es => { seen = es[es.length - 1].isIntersecting; }).observe(canvas);
    function frameLoop(now) {
      loop = requestAnimationFrame(frameLoop);
      const dt = Math.min(50, now - (last || now));
      step(dt);
      if (state.room) roomStep(dt, performance.now());
      last = now;
      if (!seen || state.room && now - painted < 30) return;
      painted = now;
      paint();
    }

    // ---- Speech bubbles, in page text so they stay sharp ---------------------------------
    function bubble(who, text, ms) {
      if (!host) return;
      if (bubbles[who]) bubbles[who].el.remove();
      const el = document.createElement("div");
      el.className = "bubble" + (who === "pal" ? "" : " friend");
      el.textContent = text;
      host.appendChild(el);
      bubbles[who] = {el, until: performance.now() + ms};
      placeBubbles();      // in place before it's first seen, not one frame later at the left edge
    }
    // Every frame, so it reads the sizes once and only writes what changed: reading a bubble's
    // width right after moving another one made the browser lay the page out again for each bubble.
    let hostW = 0, hostSeen = false;
    function placeBubbles() {
      const now = performance.now();
      if (host && !hostSeen) {        // its width, kept up to date without asking for it every frame
        hostSeen = true; hostW = host.clientWidth;
        if (typeof ResizeObserver === "function") new ResizeObserver(() => { hostW = host.clientWidth; }).observe(host);
      }
      for (const who of Object.keys(bubbles)) {
        const b = bubbles[who];
        if (now <= b.until && b.hostW !== hostW) { b.hostW = hostW; b.w = b.el.offsetWidth; }
      }
      for (const who of Object.keys(bubbles)) {
        const b = bubbles[who];
        if (now > b.until) { b.el.remove(); delete bubbles[who]; continue; }
        const thing = who[0] === "t" ? (state.placed || []).find(p => "t" + p.id === who) : who[0] === "g" && gameProps.find(q => q.key === who);
        const bot = who === "bdoor" ? state.bell : who[0] === "b" && ((state.room || []).find(c => c.bolt && "b" + c.seat === who) || {}).bolt;
        const inRoom = (state.room || []).find(c => "s" + c.seat === who) || thing || bot;
        const m = inRoom || state.crew.find(c => c.kind === who);
        const x = (m ? m.x : state.x) - (inRoom ? state.camX : 0);
        const show = x < -30 || x > W + 30 ? "none" : "";
        if (b.show !== show) { b.show = show; b.el.style.display = show; if (!show) b.hostW = -1; }      // showing again: measure it next frame (hidden, it had no width)
        const half = hostW && b.w ? b.w / 2 / hostW * 100 + 1 : 16;      // a wide bubble stays inside the picture
        const left = Math.max(Math.max(16, half), Math.min(Math.min(84, 100 - half), x / W * 100));
        const tall = m ? (bot ? 44 : 64) * (inRoom ? scaleAt(m.y) : 1) : palW * state.size;
        const floor = inRoom ? roomBase(inRoom) + 6 : FLOOR;
        const top = Math.max(2, (floor - tall - 12 - (m ? m.hop || (inRoom ? 0 : m.y) : state.y)) / H * 100);
        if (b.left !== left) { b.left = left; b.el.style.left = left + "%"; }
        if (b.top !== top) { b.top = top; b.el.style.top = top + "%"; }
      }
    }
    function clearBubbles() {
      for (const who of Object.keys(bubbles)) bubbles[who].el.remove();
      bubbles = {};
    }

    // ---- Timing --------------------------------------------------------------------------
    function sleep(ms, token) {
      return tween(ms, token, () => {});
    }
    // Time runs faster once `rate` goes up, even halfway through a move.
    function tween(ms, token, each) {
      return new Promise(resolve => {
        let done = 0, last = performance.now();
        const tick = now => {
          done += (now - last) * rate;
          last = now;
          if (token !== run) { resolve(); return; }      // a newer move took over
          const t = Math.min(1, done / ms);
          each(t);
          if (t >= 1) resolve(); else requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      });
    }

    // A pal who has drawn its own walk frames uses them. Everyone else uses legs.
    const walkFrames = () => names.map((n, i) => n === "walk" ? i : -1).filter(i => i >= 0);
    async function babble(ms, t) {
      let said = -1;
      await tween(ms, t, u => {
        const n = Math.floor(u * ms / 95);
        if (n !== said) { said = n; if (rate <= 1) SFX.play("blip"); }
      });
    }
    async function moving(name, ms, t) {
      state.move = name;
      state.moveFrom = performance.now();
      await sleep(ms, t);
      if (t === run) state.move = null;
    }

    function fall(kind, count, colours) {
      burst(() => ({x: Math.random() * W, y: -Math.random() * 90, vx: kind === "snow" ? (Math.random() - .5) * .5 : -.5,
                    vy: kind === "snow" ? .7 + Math.random() * .6 : 4, colour: colours[0],
                    w: kind === "snow" ? 2 : 1, h: kind === "snow" ? 2 : 5, life: 2600}), count);
    }
    function pictureRain(img, count) {
      const s = state;
      burst(() => ({x: s.x - 40 + Math.random() * 80, y: FLOOR - 20 - Math.random() * 40, vx: (Math.random() - .5) * 1.4,
                    vy: -1 - Math.random() * 1.6, g: .012, img, life: 1300 + Math.random() * 500}), count);
    }
    function pop(x, y, colours, count = 22) {
      burst(i => ({x, y, vx: (Math.random() - .5) * 4, vy: -Math.random() * 3.2, g: .1,
                   colour: colours[i % colours.length], w: 3, h: 3, life: 900}), count);
    }

    // ---- What each step looks like --------------------------------------------------------
    const PLAY = {
      async walk(s, t) {
        const from = state.x, to = spotX(s.to), squares = Math.max(1, Math.round(Math.abs(to - from) / 26.8) || s.by || 0);
        if (to !== from) state.flip = to < from;
        const drawn = walkFrames(), rest = state.frame;
        if (!drawn.length) { state.move = "walk"; state.moveFrom = performance.now(); }
        let beat = -1;
        await tween(170 * squares, t, u => {
          state.x = from + (to - from) * u;
          const n = Math.floor(u * squares * 2);
          if (n !== beat) {
            beat = n;
            SFX.play("step");
            if (drawn.length) state.frame = [rest, ...drawn][n % (drawn.length + 1)];
          }
        });
        if (t !== run) return;
        state.move = null;
        state.spot = s.to;
        state.frame = rest;
      },
      async jump(s, t) {
        const named = names.indexOf("jump"), rest = state.frame;
        if (named >= 0) state.frame = named;
        state.move = "jump";
        state.jump = 0;
        await tween(110, t, u => { state.jump = u * .2; });
        SFX.play("jump");
        await tween(400, t, u => { state.jump = .2 + u * .65; state.y = Math.sin(u * Math.PI) * 46; });
        state.y = 0;
        await tween(110, t, u => { state.jump = .85 + u * .15; });
        if (t !== run) return;
        state.move = null;
        state.frame = rest;
      },
      async giggle(s, t) { SFX.play("boing"); pictureRain(HEART, 5); await moving("giggle", 760, t); },
      async wave(s, t) { SFX.play("ding"); await moving("wave", 1200, t); },
      async dance(s, t) { SFX.play("jig"); await moving("dance", 1800, t); },
      async cheer(s, t) { SFX.play("yay"); await moving("cheer", 1200, t); },
      async look(s, t) {
        const way = {left: [-1, 0], right: [1, 0], up: [0, -1], down: [0, 1]}[s.way] || null;
        // Facing the other way, its left is the stage's right.
        state.aim = way && state.flip ? [-way[0], way[1]] : way;
        SFX.play("click");
        await sleep(420, t);
      },
      async feel(s, t) {
        state.mood = s.mood;
        SFX.play("pop");
        await tween(260, t, u => { state.y = Math.sin(u * Math.PI) * 5; });
        state.y = 0;
      },
      async spin(s, t) {
        SFX.play("whoosh");
        await tween(560, t, u => { state.squeeze = Math.cos(u * Math.PI * 4); });
        state.squeeze = 1;
      },
      async shake(s, t) {
        await tween(420, t, u => { state.shakeX = Math.sin(u * 30) * 4 * (1 - u); });
        state.shakeX = 0;
      },
      async size(s, t) {
        const from = state.size, to = [1, 1.5, 2][s.to - 1];
        SFX.play("pop");
        await tween(300, t, u => { state.size = from + (to - from) * u; });
      },
      async hide(s, t) {
        SFX.play("pop");
        pop(state.x, FLOOR - 30, ["#ffffff", "#d3d0dc", "#c5a3ff"]);
        state.visible = false;
        await sleep(300, t);
      },
      async appear(s, t) {
        SFX.play("pop");
        state.visible = true;
        pop(state.x, FLOOR - 30, ["#ffffff", "#ffd93b", "#ff8fc7"]);
        await sleep(300, t);
      },
      async pose(s, t) {
        state.frame = s.frame;
        SFX.play("pop");
        await tween(220, t, u => { state.y = Math.sin(u * Math.PI) * 6; });
        state.y = 0;
      },
      async play(s, t) {
        if (pup.frames < 2) { await moving("happy", 500, t); return; }     // nothing to flip through
        const fps = livePal.speed || 6;
        for (let i = 0; i < pup.frames; i++) {
          state.frame = i;
          await sleep(1000 / fps, t);
        }
        state.frame = 0;
      },
      async wait(s, t) { await sleep(450 * s.beats, t); },
      async say(s, t) {
        const ms = Math.min(5200, 900 + s.text.length * 55);     // long enough to read
        bubble("pal", s.text, ms / rate);
        SFX.voiceAt(palVoice);
        state.talk = true;
        await babble(Math.min(ms, 300 + s.text.length * 70), t);
        state.talk = false;
        await sleep(Math.max(0, ms - (300 + s.text.length * 70)), t);
      },
      async friend_say(s, t) {
        const m = member(s.who);
        if (!m) return;
        const ms = Math.min(5200, 900 + s.text.length * 55);     // long enough to read
        bubble(m.kind, s.text, ms / rate);
        SFX.voiceAt(palVoice * (1.2 + (m.kind.length % 4) * .12));
        m.talk = true;
        await babble(Math.min(ms, 300 + s.text.length * 70), t);
        m.talk = false;
        await sleep(Math.max(0, ms - (300 + s.text.length * 70)), t);
      },
      async friend(s, t) {
        if (s.pal) friendPups[s.kind] = puppet(s.pal, Math.max(1, Math.floor(48 / s.pal.size)), s.kind.length * 41 + 3);
        if (s.stand_in) friendPups[s.kind] = friendPup(s.stand_in);
        // Friends line up from the far side of the stage, so there's room for each.
        const right = state.spot <= 7, slot = state.crew.length;
        const home = spotX(right ? 9.5 - slot * 1.9 : .5 + slot * 1.9), edge = right ? W + 40 : -40;
        const m = {kind: s.kind, x: edge, y: 0, move: "walk", talk: false};
        state.crew.push(m);
        state.friend = s.kind;
        await tween(520, t, u => { m.x = edge + (home - edge) * u; });
        m.move = null;
      },
      async friend_jump(s, t) {
        const m = member(s.who);
        if (!m) return;
        SFX.play("jump");
        await tween(430, t, u => { m.y = Math.sin(u * Math.PI) * 40; });
        m.y = 0;
      },
      async pet(s, t) {
        if (s.kind === "none") {
          const p = state.pet;
          if (!p) return;
          const from = p.x, edge = from < W / 2 ? -30 : W + 30;
          p.walking = true;
          await tween(460, t, u => { p.x = from + (edge - from) * u; });
          state.pet = null;
          return;
        }
        const was = state.pet, edge = state.x < W / 2 ? -30 : W + 30;
        const p = state.pet = {kind: s.kind, x: was ? was.x : edge, walking: true, flip: false, trick: null};
        if (was) { pop(p.x, FLOOR - 14, ["#ffd93b", "#ffffff"], 10); SFX.play("pop"); p.walking = false; return; }
        const home = Math.max(18, Math.min(W - 18, state.x + (state.flip ? 1 : -1) * 44));
        p.flip = home < edge;
        SFX.play("boing");
        await tween(560, t, u => { p.x = edge + (home - edge) * u; });
        p.walking = false;
      },
      async pet_trick(s, t) {
        const p = state.pet;
        if (!p) return;
        p.trick = {name: s.name, from: performance.now()};
        SFX.play(s.name === "hop" ? "jump" : s.name === "nap" ? "ding" : s.name === "love" ? "pop" : "whoosh");
        if (s.name === "love") pictureRain(HEART, 6);
        await sleep(1300, t);
      },
      async bye(s, t) {
        const m = member(s.who);
        if (!m) return;
        const from = m.x, edge = from < W / 2 ? -40 : W + 40;
        m.move = "walk";
        await tween(460, t, u => { m.x = from + (edge - from) * u; });
        state.crew = state.crew.filter(c => c !== m);
        state.friend = state.crew.length ? state.crew[state.crew.length - 1].kind : null;
        clearBubble(m.kind);
      },
      async everyone(s, t) {
        const move = {dance: "dance", wave: "wave", cheer: "cheer", jump: "happy"}[s.move];
        SFX.play(s.move === "dance" ? "jig" : "yay");
        for (const m of state.crew) m.move = move;
        await moving(move, 1800, t);
        for (const m of state.crew) m.move = null;
      },
      async hearts(s, t) { SFX.play("ding"); pictureRain(HEART, 16); await sleep(800, t); },
      async stars(s, t) { SFX.play("ding"); pictureRain(TWINKLE, 16); await sleep(800, t); },
      async confetti(s, t) {
        SFX.play("yay");
        burst(i => ({x: Math.random() * W, y: -Math.random() * 60, vx: (Math.random() - .5) * 1, vy: 1 + Math.random() * 1.4,
                     colour: ["#ff5fa2", "#ffd93b", "#35d0bd", "#7ab8ff", "#c5a3ff"][i % 5], w: 3, h: 3, life: 2400}), 90);
        await sleep(1000, t);
      },
      async rain(s, t) { fall("rain", 90, ["#7ab8ff"]); await sleep(1000, t); },
      async snow(s, t) { fall("snow", 70, ["#ffffff"]); await sleep(1000, t); },
      async sound(s, t) { SFX.play(s.name); await sleep(260, t); },
      async note(s, t) {
        const ms = 400 * (s.beats || 1);
        bubble("pal", "🎵 " + s.name, ms / rate);
        if (s.name !== "rest") SFX.note(s.name, s.beats || 1);
        if (calm) { await sleep(ms, t); return; }        // 🌿 Calm: the bubble, no bob
        await tween(200, t, u => { state.y = Math.sin(u * Math.PI) * 7; });
        state.y = 0;
        await sleep(ms - 200, t);
      },
      async wear(s, t) {
        // A quick change on the Code stage. It is pretend: it never touches the Hang out.
        if (s.key === "none") {
          if (s.slot) delete state.wear[s.slot]; else state.wear = {};
        } else if (s.slot) {
          state.wear = Object.assign({}, state.wear, {[s.slot]: s.key});
        }
        SFX.play(s.key === "none" ? "whoosh" : "ding");
        pop(state.x, FLOOR - palW * .9, ["#ffffff", "#ffd93b", "#ff8fc7"], 10);
        await sleep(450, t);       // a short beat, so every change is seen
      },
      async scene(s, t) {
        await tween(170, t, u => { canvas.style.filter = `brightness(${1 - u * .8})`; });
        state.scene = s.name;
        await tween(170, t, u => { canvas.style.filter = `brightness(${.2 + u * .8})`; });
        canvas.style.filter = "";
      },
      async eat(s, t) {
        SFX.play("eat");
        pictureRain(PROPS.cake, 1);
        state.talk = true;
        await tween(420, t, u => { state.squeeze = 1 + Math.sin(u * 18) * .08; });
        state.talk = false;
        state.squeeze = 1;
      },
      async nap(s, t) {
        const was = state.tilt;
        state.move = "sleep";
        state.moveFrom = performance.now();
        await tween(260, t, u => { state.tilt = u * .32; });
        burst(i => ({x: state.x + 14, y: FLOOR - 50, vx: .3, vy: -.5, img: ZED, life: 900 + i * 350}), 3);
        await sleep(1200, t);
        await tween(260, t, u => { state.tilt = (1 - u) * .32; });
        if (t !== run) return;
        state.move = null;
        state.tilt = was;
      },
      async noop() {},
      async snooze(s, t) {
        burst(i => ({x: state.x + 14, y: FLOOR - 50, vx: .3, vy: -.5, img: ZED, life: 900 + i * 350}), 2);
        await sleep(1800, t);
      },
      async put(s, t) {
        SFX.play("pop");
        state.props[s.at] = s.prop;
        await sleep(160, t);
      },
      async take(s, t) {
        const prop = state.props[s.at];
        delete state.props[s.at];
        if (prop) {
          SFX.play("ding");
          const x = spotX(s.at);
          sparks.push({x: x - 7, y: FLOOR - 26, vy: -1.6, img: PROPS[prop], life: 620});
        }
        await sleep(160, t);
      },
      async point(s, t) {
        state.score = s.score;
        SFX.play("ding");
        await sleep(200, t);
      },
      async mark(s) { state.marks.push(s.at); },
      async place(s) { state.spot = s.at; state.x = spotX(s.at); },
      async weather(s, t) { state.weather = s.kind; SFX.play("whoosh"); await sleep(300, t); },
      async event(s, t) {
        SFX.play("click");
        pop(state.x, FLOOR - 40, ["#ffffff", "#ffd93b"], 10);
        await sleep(320, t);
      },
    };
    // The friend a step means: the named one, or else the newest.
    function member(who) { return who ? state.crew.find(c => c.kind === who) : state.crew[state.crew.length - 1]; }
    function clearBubble(who) { if (bubbles[who]) { bubbles[who].el.remove(); delete bubbles[who]; } }

    return {
      setPal,
      homePets: () => homePets, patHomePet,
      fresh() {
        run++; rate = 1;
        roomStop();
        state = fresh();
        sparks = []; crowd = 0;
        clearBubbles();
        canvas.style.filter = "";
        if (!loop) loop = requestAnimationFrame(frameLoop);
      },
      /** Play steps in order. Resolves true if they all ran, false if stopped. */
      async play(steps, options = {}) {
        const token = ++run;
        rate = pace;
        // Whatever was going on stops here, wherever it had got to.
        Object.assign(state, {move: null, y: 0, tilt: 0, squeeze: 1, shakeX: 0, talk: false});
        for (const m of state.crew) Object.assign(m, {move: null, talk: false, y: 0});
        clearBubbles();
        for (const s of steps) {
          if (token !== run) return false;
          if (options.onStep) options.onStep(s);
          const fn = PLAY[s.do];
          if (fn) await fn(s, token);
        }
        return token === run;
      },
      /** Do one move straight away, for pals who are being poked. */
      act(name) {
        const token = ++run;
        rate = 1;
        const fn = PLAY[name];
        return fn ? fn({mood: name}, token) : Promise.resolve();
      },
      /** Look towards this point on the stage (0 to W), or stop. */
      aim(x, y) {
        if (x === null) { state.aim = null; return; }
        const gx = x - state.x, gy = y - (FLOOR - palW / 2);
        state.aim = [Math.abs(gx) > 14 ? Math.sign(gx) * (state.flip ? -1 : 1) : 0, Math.abs(gy) > 22 ? Math.sign(gy) : 0];
      },
      /** Shows a ride or a thing for the back on your own pal for a little while, on this screen only. */
      tryOn(slot, key, ms = 5000) {
        const mine = state.room && state.room.find(m => m.me);
        if (mine) { mine.tryOn = {slot, key, until: performance.now() + ms}; pop(mine.x, roomBase(mine) - 24, ["#ffd93b", "#ffffff", "#ff8fc7"], 16); }
        return !!mine;
      },
      roomStart, roomApply, roomStop, roomYou, roomSync, madeSync,
      /** What the page wants to know about: `caught(star)`, `moveEnded(pal)`, `everySound`. */
      roomHooks(h) { hooks = h; },
      /** Is this point on the stage on the pal? */
      touching(x, y) {
        return Math.abs(x - state.x) < palW / 2 + 6 && y > FLOOR - palW - state.y - 6 && y < FLOOR + 8 - state.y;
      },
      get state() { return state; },
      hurry() { rate = 6; },
      /** Shows at half speed (true) or the usual speed, from the next one on. */
      slow(on) { pace = on ? .5 : 1; },
      stop() { run++; clearBubbles(); },
      cheer() { crowd = 2400; SFX.play("yay"); pictureRain(HEART, 10); },
      sigh() { SFX.play("nope"); },
      get spot() { return state ? state.spot : 2; },
    };
  }

  const HEART = rowsSprite([".kk.kk.", "krrkrrk", "krrrrrk", ".krrrk.", "..krk..", "...k..."], {k: "#1b1530", r: "#ff5fa2"});
  const TWINKLE = rowsSprite(["...y...", "...y...", "..yyy..", "yyyyyyy", "..yyy..", "...y...", "...y..."], {y: "#ffd93b"}, 2);
  const NOTE = rowsSprite(["..kkk", "..k.k", "..k..", "kkk..", "kkk.."], {k: "#c2258c"}, 2);
  const BOUQUET = rowsSprite(["..pyp..", ".pyrpy.", "pyrpypy", ".prypr.", "..ggg..", "..ggg..", "...g..."], {p: "#ff8fc7", y: "#ffd93b", r: "#ff5fa2", g: "#2fa84f"}, 2);
  const ZED = rowsSprite(["kkkkk", "...k.", "..k..", ".k...", "kkkkk"], {k: "#1b1530"});
  const WEAR_SPRITES = {};
  for (const [key, {rows, ink}] of Object.entries(WEAR_ART)) WEAR_SPRITES[key] = rowsSprite(rows, ink);
  for (const key of Object.keys(MORE.WEAR)) WEAR_SPRITES[key] = MORE.wear(key);
  // 🎂 A birthday crown with three little candles. It is only drawn on the birthday
  // child for the rest of the day; it is not a gift or a shop thing.
  const BIRTHDAY_HAT = rowsSprite(["r...r...r", "w...w...w", "k..kyk..k", "ky.kyk.yk", "kyykyykyk", "kyyyyyyyk", "kkkkkkkkk"],
                                  {r: "#e8294f", w: "#fffdf6", k: "#8a5a00", y: "#ffd93b"});
  // Sparkles get a little star in their own colours.
  for (const [key, ink] of Object.entries(SPARKLE_INK)) {
    const dots = {};
    ink.forEach((c, i) => { dots["abcde"[i]] = c; });
    const at = ["....a....", "...aba...", "c..aba..d", ".aabbbaa.", "abbbbbbba", ".aabbbaa.", "e..aba..c", "...aba...", "....a...."];
    WEAR_SPRITES[key] = rowsSprite(at.map(r => r.replace(/[cde]/g, ch => (dots[ch] ? ch : "."))), dots);
  }
  /** A small picture of something to wear. `own` is the picture of one a student drew. */
  function wearPicture(key, own) { return WEAR_SPRITES[key] || (MORE.RIDES[key] || MORE.BACKS[key] ? MORE.picture(key) : own ? ownWearSprite(own) : null); }
  // ✏️ A student's own drawing, worn: {size, palette, rows}, one sprite each, kept.
  const OWN_WEAR = new Map();
  function ownWearSprite(art) {
    const key = JSON.stringify(art);
    if (!OWN_WEAR.has(key)) {
      const ink = {};
      art.palette.forEach((c, i) => { ink["0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"[i]] = c; });
      if (OWN_WEAR.size > 200) OWN_WEAR.clear();
      OWN_WEAR.set(key, rowsSprite(art.rows, ink));
    }
    return OWN_WEAR.get(key);
  }
  // ✏️ A thing from the Make grid, `scale` screen pixels a square.
  /** A ✏️ Make picture as a one-frame drawing, standing on its bottom row (server.py made_pal). */
  function madePal(art) {
    const rows = art.rows, size = Math.max(rows.length, ...rows.map(r => r.length)), left = Math.floor((size - rows[0].length) / 2);
    const grid = Array(size - rows.length).fill(".".repeat(size)).concat(rows.map(r => ".".repeat(left) + r + ".".repeat(size - left - r.length)));
    return {size, palette: art.palette, frames: [grid.join("")]};
  }
  function madePicture(art, scale = 2) {
    const key = scale + JSON.stringify(art);
    if (!OWN_WEAR.has(key)) {
      const ink = {};
      art.palette.forEach((c, i) => { ink["0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"[i]] = c; });
      if (OWN_WEAR.size > 200) OWN_WEAR.clear();
      OWN_WEAR.set(key, rowsSprite(art.rows, ink, scale));
    }
    return OWN_WEAR.get(key);
  }
  /** A ✏️ Make picture at the size of a 16 square one: `scale` screen pixels a 16-grid square.
   *  A 32 grid thing (Make's grid since the bigger canvas) gets half-size squares, so it's as
   *  big in the world as before, with more detail. Old 12 and 16 grid things are unchanged. */
  function madeWorldPicture(art, scale) {
    const s = scale * 16 / Math.max(16, art.size || 16);
    if (Number.isInteger(s)) return madePicture(art, s);
    const key = "w" + s + JSON.stringify(art);
    if (!OWN_WEAR.has(key)) {
      const src = madePicture(art, Math.ceil(s));
      const cv = sprite(Math.max(1, Math.round(art.rows[0].length * s)), Math.max(1, Math.round(art.rows.length * s))), g = cv.getContext("2d");
      g.imageSmoothingEnabled = false;
      g.drawImage(src, 0, 0, cv.width, cv.height);
      if (OWN_WEAR.size > 200) OWN_WEAR.clear();
      OWN_WEAR.set(key, cv);
    }
    return OWN_WEAR.get(key);
  }
  const PROPS = {};
  for (const [key, {rows, ink}] of Object.entries(PROP_ART)) PROPS[key] = rowsSprite(rows, ink, 2);
  PROPS.rocket = rowsSprite(["...rr...", "..rwwr..", "..wwww..", "..wbbw..", "..wbbw..", "..wwww..", ".rwwwwr.", "rrwwwwrr", "r.oyyo.r", "...oo..."],
                            {r: "#ff8fa8", w: "#f5f2ff", b: "#7fc8dc", o: "#ffa95c", y: "#ffe39a"}, 2);
  PROPS.bubble = rowsSprite(["..ww..", ".w..w.", "w.g..w", "w....w", ".w..w.", "..ww.."], {w: "#d6f4ff", g: "#ffffff"});

  // Keeps a stage up to date with the Hang out. The server holds each request until
  // there's news, so a tap shows up everywhere straight away.
  // `loc` is for the class screen: which home to look into, or 0 for outside.
  function follow(stage, {id = "", everySound = false, onState = () => {}, loc = () => 0} = {}) {
    let after = -1, going = true, asked = null, wait = null;
    (async () => {
      while (going) {
        const where = loc();
        if (where !== asked) { asked = where; after = -1; }
        wait = new AbortController();
        const url = `/pixel/room?after=${after}&wait=1${id ? "&id=" + encodeURIComponent(id) : ""}${where ? "&loc=" + where : ""}`;
        const data = await fetch(url, {signal: wait.signal}).then(r => r.json()).catch(() => null);
        if (!going) return;
        if (loc() !== asked) continue;        // the screen moved while waiting: ask again for the new place
        if (!data) { await new Promise(r => setTimeout(r, 1500)); continue; }
        stage.state.places = data.places;
        stage.state.game = data.game;
        stage.state.cover = data.cover || [];
        stage.state.home = data.home || null;
        stage.state.island = data.island || null;      // 🏝️
        if (data.mural) stage.state.mural = data.mural;     // the full picture comes with a snapshot; later events patch it
        if (data.museum) stage.state.museum = data.museum;
        if (data.market) stage.state.market = data.market;
        if ("my_stall" in data) stage.state.myStall = data.my_stall;     // 🏪 which stall is mine, to sign it "Your stall"
        if (data.members) stage.roomStart(data, data.you);
        stage.madeSync();
        for (const e of data.events) stage.roomApply(e, everySound || e.seat === data.you);
        const missing = data.game_members && stage.roomSync(data.game_members, data.you);
        stage.roomYou(data.you);
        onState(data);
        after = data.open && !missing ? data.seq : -1;
        if (!data.open) await new Promise(r => setTimeout(r, 2000));
      }
    })();
    const stop = () => { going = false; };
    stop.now = () => wait && wait.abort();     // stop waiting and ask again straight away
    return stop;
  }

  return {create, puppet, livePose, follow, sceneArt, wearPicture, madePicture, madeWorldPicture, madePal, petPicture, petBody, PET_ZOOM, petSize: stage => PET_ZOOM[stage || 0], PET_ART, groundOf, depthAt, scaleAt, HEART, PROPS, SFX, W, H, GROUND_TOP, GROUND_DEEP,
          get calm() { return calm; },
          set calm(on) { calm = on; try { localStorage.setItem("pixelCalm", on ? "1" : "0"); } catch (_) {} }};
})();

if (typeof module !== "undefined") module.exports = PalStage;
