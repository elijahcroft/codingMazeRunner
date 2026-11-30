# Strange Planet: teaching guide (about 6 lessons)

Students drive a rover with Python. Every zone hides **one physics rule**
that nobody explains: ice, wind, crumbling ground, sunlight, portals. They
find it by running code, watching the replay and reading the log, then
write a program that works *with* it. It needs no Python beforehand: Zone 1
teaches commands, `for` and `while` from scratch.

**It is deliberately not the maze game.** The rover never turns: it drives
by compass on open ground (`north()`, `south()`, `east(3)`, `west()`), and
it senses in words (`look("east")` says `"rock"`, `"ice"`, `"crater"`…) and
in coordinates (`x()` and `y()`). Each site is a **mission**, not a maze
exit: collect the samples, reach the beacon, or measure something strange
and `report()` the number to mission control. A student who types maze-game
code (`move()`, `turn_left()`, `wall_ahead()`) gets a message saying what
to write here instead.

The skill you're teaching is as much **experimenting** as coding:
*predict → run → watch → explain → change one thing → run again.*

## Since the first lesson (what students will notice)

**🙌 Build it together: nobody stays stuck** (⚙ Settings: "Build it together when
stuck", on by default). After many misses in a row on a level (5 in easy mode, 10
otherwise, and at least a minute and a half since the first of them, so pressing
Transmit over and over doesn't bring it), the banner offers a gold **🙌 Build it
together** button. The rover then builds the level's own answer with the student: the
code box shows the program as blanks, a card above the buttons says what the current
line does in plain words ("A loop: do the pushed-in lines under it 5 times."), and the
student types it key by key with the same lit-key helper as the practice levels. Short
answers are typed whole. Long ones (more than about 70 characters) give the plain lines
and have the student type the lines that carry the idea: the `for`, `while`, `if` and
`def` lines and the first of each command. **✕ Back to my code** puts their own code back.

A level built this way counts as done, so the next one opens, but it earns **the first
star only**, no class record and no coding badges. Their card on Mission Control shows
"🙌 built with the rover: 5A" until they come back and do the level their own way, which
earns the other stars as usual. It comes before **⏭ Skip for now** (6 misses in easy
mode, 20 otherwise), so the way out of a level that's too hard is a win and a program
they have read and typed, not a hole. It works on every level except Uncharted, the
finale, and levels classmates made. See "Nobody stays stuck" below.

**A student who freezes gets asked.** Misses bring help out, but a student who doesn't
press Transmit has no misses. After 75 seconds with no key or click on a level that
isn't done, once per visit, the banner offers the ways forward (🕹 Try it by hand, 📻 Get
a hint, and 🙌 Build it together when it's open). A little kid in the middle of driving
or typing gets the rover saying what to press instead ("Drive me with the arrows!",
"Press the key that's lit up!").

**A flat battery says the real reason.** A rover that ran flat because it sat driving
into a rock used to be told to charge up first, which sent students the wrong way (one
sent the same idea to Uncharted 79 times). Now it says "the rover was stuck there for 95
ticks, bumping into rock" and to check `look("east")` first; going to and fro over the
same squares until flat says that.

**🌱 The Rover Farm** (⚙ Settings: "Rover Farm", off by default). Every student gets a
farm of their own, where their program is one farm day and a better program earns more.
It has no levels to run out of. See "The Rover Farm" below.

**Your rover is your pupil.** It says what it learned at the beacon ("You taught me
to repeat!"), says which line confused it, says "Ow! Rock!" on its first bump, and
when nobody has touched anything for 30 seconds it asks what to do (three times at
most). The youngest (practice zones with arrows) see *steps*, not *ticks*, on the win card.

**🛠 Students can make levels** (⚙ Settings: "Students can make levels", off by
default). *Make a level* in the Levels screen opens a drawing board: paint rock,
craters, samples, a beacon and a start, name it, press *Test drive*. A level stays
private until its maker beats it with code, so every level can be done, and then it
shows in the Class Workshop for everyone. Four levels each. Names can be up to 24
letters, numbers, spaces, punctuation or emoji. Changing a level takes it
down until it's beaten again. Levels earn no stars, but publishing earns Level Maker and
three classmates beating one earns Crowd Pleaser. Level names show on the class screen:
you can remove any level from Settings. A class level keeps its code on the server, like
any other level.

**The class hears about a new level.** Levels used to sit at the bottom of the Levels
screen, and most were played once or never. Now a level going live puts a note on every
student's screen within a few seconds ("harvey made a level: moo", and pressing it opens
the level). A pink number on the 🗺 Levels button counts the class levels a student hasn't
beaten, the Class Workshop is at the top of the Levels screen, and those levels say NEW.
Beating one offers **🛠 Another class level ▶**. The maker gets a note naming who beat it
("Asher beat your level moo!"), which is the reward for making one. Beating three levels
classmates made earns 🧭 **Level Tester**. Still no stars. The first time students open
the page after this, they get one note for all the levels already made.

**Two levels where a loop is the only way.** After 1B, **1B1 Short Memory** and **1B2
Memory Full** give the rover a memory of 4 and 6 lines, shown above the editor. The long
way doesn't fit: the rover says "My memory is full!", and if the code repeats, the banner
offers the shortcut. Scouting with the arrows still works there: the memory is about the
program, not the hand drive. Most students could finish every other level without a loop, and
most did. Anyone already past them isn't sent back.

**🧠 What your rover knows.** A chip beside the goals counts the big ideas a student
has used in a win (loops, variables, `while`, `if`, `def`, loops in loops, `print`), and
shows the next one to teach. Using a variable earns a new badge, Name Giver.

**🎯 Class challenge.** ⚙ Settings on your page: pick a level and it opens for everyone,
locked or not. Students get a gold chip within seconds, the class screen counts who's
finished it and names them, and the win card says what number they came. Pick *None* to
end it. Handy for "everyone try 1B1 now".

**🏁 Class race.** Press 🏁 Race beside the challenge and put that page on the class screen.
Everyone who has won the challenge is on it, each with their own map. Press 🏁 Start the race:
3, 2, 1, and every rover drives its student's quickest win at once. Tiles light up as they
finish, and the fastest get a gold edge. At the end it names ⚡ Fastest rover (fewest ticks) and
✂️ Shortest program (fewest letters, not counting spaces or comments), and **✂️ Show the
shortest program** puts that code up big to talk through. A win that wasn't sent
during this challenge isn't on it, so a student who won earlier has to Transmit again. It lasts
until you pick a new challenge, so you can pick *None* first.

**🔮 Predict it.** ⚙ Settings → pick a question, and press **📺 Show** beside it for the class
screen. Every student gets the code and four answers: how many squares will the rover drive?
The class screen counts the votes and keeps how they fell hidden, so nobody just copies the
crowd. Press **🎬 Reveal**, here or on the class screen if it's the same browser: the rover drives
it, the right answer lights up and the votes show. There are no names and nothing is earned, so a
wrong guess costs nothing. Ask "why?" before you reveal. Pick *None* to finish. The fifteen
questions run from `east(3)` to loops inside loops and `if` with `look()`, and each answer comes from running the code.
Picking another question while the cards are open brings the new code up on every screen, and a
page that reloads keeps the answer it gave.

**🐛 Bug hunt.** A warm-up, and a challenge with a broken program. ⚙ Settings: pick one. Students
press the gold chip to open the level, then again to load the broken code (Ctrl+Z brings theirs
back). They Transmit to see what goes wrong, and fix it. After 2 misses in a row a 💡 clue names the
kind of mistake. It counts as the challenge, so the race works with it too. Every one is played in `test_team.py`. The answers:

| Level | The bug | The fix |
|---|---|---|
| 1A | A number that's one too small | `east(6)` should be `east(7)` |
| 1A | A wrong direction | The `north()` after `east(7)` should be `south()` |
| 1A | A missing bracket | `east(7` needs its `)` |
| 1B | A loop that stops too soon | `range(3)` should be `range(8)` |
| 1B | A missing colon | `for` line needs its `:` |
| 1B | A line that isn't indented | `south()` needs four spaces, to go inside the loop |
| 1B1 | A number inside the loop | `east()` should be `east(2)` |
| 1C | A loop that checks the wrong thing | `==` on the first `while` should be `!=` |
| 2B | A slide that goes the wrong way | The last `east()` should be `west()` |

**👀 Eyes up, ⏰ 5 minutes, 👋 Stop.** The buttons at the top of your page put that message on every
student's screen within about six seconds, over whatever they're doing, Team Mission and lounge
included. It's a fixed list.

**⏱ Minutes played.** A card says how long a student has played today, and "Today:" under the
crew adds up the class. It counts while the page is open and they've pressed something in the
last 90 seconds, so a laptop left open stops counting. It only counts from now on. **📋 Today's class**, near the bottom of your page, lists everyone
who played today with their minutes, runs, wins, new levels and where they are now, and under
that the class's Team Mission best times. In easy mode "now on" names the practice level
they're really on, not the main route's 1A.

**Rovers have names.** The first win asks; the box is under the rover in the garage.
The name shows on the student's own screen, in the win card and when you click the
rover, and on the rover's tag in the 🛋 Rover Lounge. A student who feels they're
teaching someone tends to try harder for them.

**Shortcuts out of a student's own code.** After a win, code with the same lines over
and over gets a 🪄 box on the win card: "You wrote `east()` 6 times!" Pressing *Teach
your rover a shortcut* makes the copies vanish and leaves a loop, `for i in range(_):`,
with the number for the student to type. Transmit, and the card says how many lines it
saved. Wrong number? The banner says how many times it went round and how many times
they wrote it. The same few lines in places apart get *Name this move* instead: the
student types a word, and it becomes a `def`. Ctrl+Z brings the old code back. On last
term's code this fires on about 7% of wins: most students' programs don't repeat.
A student whose program ends with a `for` that reaches the beacon gets the next step:
*Teach your rover to look* swaps the count for `while not at_beacon():`, until they know `while`.

**Sending the same code after a miss doesn't send it.** The rover replays what happened,
says "Same code, same trip!", and the banner asks for a change. Half of all tries in a
row used to be the same code. After a miss the cursor is back in the code, at the end
of it if the program stopped short.

**Sending the same code after a win doesn't send it either.** The rover replays it on
the student's screen, says "Done it!", and a toast and the banner point at ▶ Next level
(or at changing the code to try for fewer ticks). In the saves, 311 of 378 wins were
followed straight away by the very same code, and each of those runs queued again on the
class screen. Halloween's nightly levels, whose houses change every run, still send it.

**One step at a time.** ⏭ next to Play moves the replay on by one step and lights up
the line that did it.

- **Students type more, and click less.** 1A starts with an empty editor
  (it used to come with `south(2)` typed in), and a command or sensor under
  the editor no longer types itself: pressing `east()` shows "✍️ Type it
  yourself: `east()`" with what it does, and typing it on that line says
  "✅ You typed it!". Autocomplete and the scouted-drive blanks still help.
  A new site still starts with the last site's code ("will it still work
  here?"), as before, unless that code uses a word the new site doesn't have
  (`jump()` after Jump Park used to stop on its first line). An easy-mode
  class gets less carried over: see "Leaving the practice parks" below.
- **✍️ Warm-ups** before the sites that bring in a new idea: 1A (commands),
  1B (`for`), 1C (`while`), 2A (a variable and `report()`), 3B (`if`/`else`),
  4B (`def`), B4 (`elif`) and B5 (a `def` with a number), and for a younger
  class P39 (`while`), P47 (`if`) and P52 (`def`). Over the editor,
  the student types the idea's shape one key at a time: the next key glows,
  a wrong one shakes and names the key to look for ("Shift + 9" for `(`),
  and Tab pushes a line in. Then they change one thing ("make it repeat 8
  times") and it checks. Nothing is sent to the rover, there's a **Skip**,
  and a warm-up done or skipped doesn't come back. None on easy-mode
  practice sites, which have their own letter-by-letter coach.
- **🏗 Builder's Yard**: five side missions whose programs are long (a route
  typed out by hand is 12 to 20 lines): The Comb (`for`), Snake Field (`for`
  plus a 💎 detour), The Spiral (`while` loops inside a `while`, a different
  size for everyone), Hurdles (`if`/`elif`/`else` in a loop, different for
  everyone) and Box Builder (`def box(n):` called with 2, 3 and 4). Each
  opens when the student is past the main site that teaches its idea (1B,
  1B, 1C, 3B, 4B), shows "after 1C" on its locked tile, and is never in the
  way of the main route. Three stars each, which count like any other.
- **Bigger and easier to read**: larger code (16px; 19px with *Bigger
  text*), a wider code column, bigger command buttons, Transmit, goal chips,
  brief and telemetry.

- **Measuring sites have numbered steps,** and everyone's number is their own
  (2A ice length, 3A gust timing, 7A beacon distance; 5A is still 2 for
  everyone). A classmate's number gets "That's the number on someone else's
  planet". Expect "why is mine different?": that's the point, see the
  lesson plan below.
- **1B and 1C show the shape of a loop** in the brief (`for` on 1B, the east
  half of the `while look()` loop on 1C). In the first lesson nobody used
  `for` on 1B or `look()` on 1C.
- **1C's challenge star is 🌍:** the same code must work on all 8 rock runs,
  so a route counted off the map completes the site but misses the star.
- **3B lists the method in three steps** (wait on the tick before a gust, a
  def called before every square, one square at a time). 3B cost 12 to 42
  runs last time.
- **Failure messages read the code:** a copied `tick() % 9` on a planet
  whose gusts come every 7 says so, a copied route says "this code works on
  1 other planet in the class, but yours is different", and `"wall"` or
  `"Rock"` in a look() check names the right word.
- **Your page** shows "hasn't run yet" for students who never pressed
  Transmit, and each student's last 6 tries (code and messages) one click
  away, so you know what they tried before you walk over.
- **Nobody loses anything:** completed sites and stars already earned stay,
  including 1C's old 🧱 star.
- **The editor works like a real one now.** Typing a few letters suggests
  commands, sensors, keywords and the student's own names and variables,
  each with a line saying what it does (Enter or Tab picks one, Esc closes
  the list, Ctrl+Space opens it). Picking `for`, `while`, `if` or `def` at
  the start of a line types its shape (`for i in range():` with the cursor
  in the brackets). Inside `look("`, `jump("`, `drill("` and `distance("`
  the four ways are offered, and after `look("east") == "` the words this
  map can give back. Brackets and quotes close themselves, `else:` and
  `elif` line up with their `if`, Enter in front of `):` finishes the line
  first, and Ctrl+/ turns lines into `#` notes. Inside a command's ( ) a
  tip says what goes there (`east(squares)`), and pointing at a word says
  what it does.
- **Slips show before Transmit:** once the cursor leaves a line, a missing
  `:` or bracket, an unclosed quote, `east 2` without brackets, `=` in an
  `if`, a line pushed in too far (or not pushed in under a `:`), a typo
  like `nroth()` ("did you mean north()?") and the maze game's `move()`
  get a wavy line, a ● in the margin and a few words at the end of the
  line. A ⚠ pill at the bottom of the editor names the first one and goes
  to it. A run's code error is also written on its line.
- **The replay follows the code:** the line that made each move lights up
  green as the rover drives. Clicking a line number jumps the replay to
  when that line ran (again for the next time), and clicking a telemetry
  line jumps to its tick: "what did line 3 do?" now has an answer on the map.
- **Help is easier to find:** after two misses in a row on a site not yet
  done, the 📻 button glows and says "Get a hint" until there are no hints
  left. Transmitting exactly the same code after a miss says "Same code as
  last time: change one thing".
- **Transmit is something you see happen:** dots of light fly from the button
  to the rover, and the button stays down until they land. An empty editor
  sends nothing: the rover asks for its code, and on Practice Park levels the
  arrow buttons stay (a miss there offers them straight away too). Pressing
  Transmit again while the same code is still driving just gets "I'm on it!".
- **More time to enjoy a win:** programs under 10 moves replay more slowly, so
  each line can be seen lighting up. A new win plays the victory dance twice
  before the card, and **Watch again** is on every win card and replays the run.
- **The win card shows the next unlock** (its name and a bar that fills as
  the new stars land, "2 ★ to go"). The buttons under the editor are
  coloured like the code: green commands, blue sensors.
- **Nobody sits stuck without a way on.** A student who hasn't pressed
  Transmit after 45 seconds sees Transmit glow and a line saying to press it
  (half the class never ran in the first lesson). After 8 misses in a row on
  a site, the banner names up to two classmates who cleared it today ("🙋 Ask
  Ada"). After 20, **⏭ Skip for now** opens the next site; the skipped one
  stays in the 🗺 Levels map to come back to, with no stars until it's done.
- **Missed runs that get further say so:** "🔥 Closest yet! 3 of 8 samples
  (before: 1 of 8)" or "4 squares from the beacon (before: 7)", only when a
  miss beats the student's best on that site. Long grinds like 3B now show
  progress before the win.
- **The first lesson's answers are named:** `report(6)` on 2A (and 5 on 3A,
  12 on 7A) says "That was the number before every planet got its own".
- **Clearer slips:** `if x() == 1 east()` on one line says to end it with
  `:` and put the commands under it; a long `for` loop that runs out of time
  says so, instead of blaming a while loop.

## What students see

The planet fills the screen: the rover, its wheel tracks and each zone's
ground, with a compass in the corner and the squares numbered along the top
(x) and down the side (y). Pointing at a square shows its x and y. A
heads-up display shows the tick (plus battery and samples once they
matter), and a timeline under the map marks every slide, gust, portal, fall
and report with an icon, so students can jump straight to them. Code goes in
on the right and is sent with **Transmit** (F5 or Ctrl+Enter). Clicking a
command or sensor under the editor shows how to type it (students type it
themselves), and a dot marks the sensors that are new in the zone. The route along the top shows every site as a
waypoint.

## What keeps them coding

Every reward is for writing better code. Nothing is random, and nothing can be
lost.

- **Three stars per site**: the **mission** (🧪 collect every sample,
  🛰 reach the beacon, or 📡 report the right number), a **challenge** that
  changes from site to site (see the table below), and ✂️ **compact code**
  (that many lines or fewer, which means loops and functions). Stars add up
  across runs, so one run can grab the crystal and another can be compact.
  Going back for the missing star *is* the practice. The line counter above
  the editor turns gold when the code is short enough. Where ✂️ needs a loop,
  `def` or sensor, it leaves up to 2 spare lines over the shortest program,
  but a route counted out by hand still misses it. A student who comes back to
  a completed site, or finishes a run without all three stars, gets a 💡 hint
  for each missing star: the idea that earns it, not the code, and for ✂️ how
  many lines to cut.
- **📡 Field measurements**: the first site of most zones asks a question
  ("how many squares does one `east()` slide on the ice?"). Any way of
  finding the number completes the mission; working it out **in code**,
  like `report(x() - before)`, earns the 🔢 star. A wrong number ends the run
  with "mission control measured something different", so guessing is slow.
  These sites **coach step by step**. Opening one says how to read the
  measurement: x along the top of the map (ice), the battery gauge (sun),
  and on Wind Canyon what a **tick** is, before the rover is ever pushed.
  Each wrong number then gets a tip that goes one step further: first where
  to look, then how to work it out (with made-up numbers), and on the third
  miss the code that measures it. A run with no `report()` gets its own tip
  the first time. Each wind push has its own telemetry line, with the tick
  it came on.
- **The celebration**: the stars pop in one by one, with confetti for a
  perfect run or a class record.
- **Badges** for coding habits: first `for` loop, first `while`, first `if`,
  first function, using `print()`, **fixing a code error**, completing a
  mission after 5 different tries that didn't (**Never Give Up**), class records, all
  crystals, zone masters. They're all listed, with how to earn them, in the
  garage.
- **🧰 Functions**: a student who writes a good `def` can save it and add
  it to their code on any later site with one click. It goes at the top of
  the program, in plain sight, and counts toward the ✂️ line limit like any
  other code. Up to 12 saved functions each; saving one with the same name
  again updates it.
- **The garage** (★ at the top): stars unlock rover paint (Galaxy, Lava,
  Pizza, RGB Gamer...), toppers (party hat, cat ears, wizard hat, shark
  fin, pumpkin...), trails (hearts, paw prints, slime, pixel blocks...) and
  a **map look** that redraws every zone (Moon, Snow Day, Candy Land,
  Volcano, Deep Space). Every map look keeps rock darker than the ground, or
  outlined in a bright colour, so the map stays readable. Personal unlocks
  keep coming all the way to 150 ★ (Ocean, Chrome and Hologram paints,
  headphones, a halo and a rocket, music-note and star-dust trails, Jungle
  and Cloud Kingdom), so the hard zones still pay out. Some unlock **for the
  whole class together** on the class star meter: paints at 30, 90, 180 and
  300 ★, Starry Night at 600, a Fireworks trail at 1000, a UFO at 1600 and
  Legendary paint at 2400. When the class crosses one, the projector shows a
  big **🎉 Class unlock!** card, and every student gets a toast the next time
  their page loads or they transmit.
- **Coding unlocks paint**: some garage items come from a badge, not stars,
  so the coding is the way to get them. Worth telling the class: a `for`
  loop earns the Cheetah paint, an `if` the Zebra, a `while` loop the Robot,
  fixing a code error the Ladybug, and beating a class record the Race Car.
  Silly ones: a mission with `print("moo")` in it earns the Cow paint, and
  `print("sssss")` the Creeper, and `print("six seven")` or `print(67)` the
  Six seven dance. Every locked item in the garage says how to
  get it. Earning every star in a zone (its Master badge) gives a legendary:
  a Frost Crown for the Ice Field, a Hero cape for Wind Canyon, Laser eyes
  for the Laser Range and more.
- **🎨 The Paint Shop** (top of the garage's Paint tab): students paint their
  own rover with code, `paint(x, y, "red")` on a 10 by 7 grid and
  `fill("navy")`, and watch the squares go on one at a time in the order
  their code painted them. Clicking a square writes the `paint()` line for
  it, so younger kids can start by clicking. Loops make stripes, a loop
  inside a loop and an `if` make checkers (there are six examples to load).
  **✓ Wear it** puts it on their rover everywhere, the class screen too, and
  painting with a loop earns 🎨 Pixel Artist. A great five minutes at the
  end of a lesson. If a painting isn't right for the projector, **🧽 Wipe
  paint** on the teacher page takes it off.
- **🛞 Wheels**: a garage slot of its own, from monster tyres and tank treads
  to hover pads and flame wheels.
- **🧩 Full sets**: wearing every piece of a pack (all four Ninja things, say)
  sends the pack's icon circling the rover. The garage says how many pieces
  are on.
- **Ranks**: the ★ button at the top shows a rank icon and a thin bar to the
  next one: Cadet, Rookie Pilot (10 ★), Pilot (25), Navigator (45), Explorer
  (70), Pathfinder (95), Commander (120), Star Captain (145) and Legend
  (every star). Ranking up says so on the celebration card with a fanfare,
  and earns a **🎉 reward to pick**: the garage offers three locked things
  and the student unlocks the one they like best.
  Ranks only show on the student's own screen, never on the projector.
- **Little wins in a run**: clearing a site on its first transmit says
  **🎯 First try!** (5 of those earn the 🎯 Sharpshooter badge). Samples,
  keys and flags picked up close together make a combo: each pick-up sounds
  a step higher and "×2", "×3" floats up over the rover. Unloading at home
  goes ka-ching with "+3 📦". New stars fly from the card into the ★ counter.
  In calm mode none of it moves: the words still appear, without motion.
- **📋 Today's missions**: three small goals a day, the same for the whole
  class, behind the 📋 chip at the end of the goals row. One is progress
  (earn 3 new stars, complete 2 different sites, or a first try), two are
  ideas (a mission with a `while` loop, with `print()`, with your own `def`,
  fixing an error...). Every one but a first try can be done on a site
  already solved, so a student who is stuck still has something to aim for.
  Each one done is a toast; all three is a 🏆 mission day (the first earns
  the Mission Day badge, three unlock the Gold medal topper). They reset at
  midnight on your laptop's clock. An idea mission a student can't do yet
  (a `while` mission for a kid in Practice Park, or three stars on a
  one-star practice level) is swapped for one they can, once at the start
  of their day: an idea they've already used, the one their zone teaches,
  `print()`, fixing an error, or another progress goal. (On a while-and-if
  day, nobody in the parks had finished more than 1 of the 3.)
- **Victory dances**: a fifth garage slot picks what the rover does at the
  beacon: Hop & spin, Happy wiggle (16 ★), Moonwalk (40 ★), Firework
  (75 ★), Backflip (the Triple Star badge), Zoomies (the Never Give Up
  badge, so sticking with a hard site pays off) and Disco spin (a mission
  day). The garage preview shows the dance every few seconds.
- **🏁 Race the record ghost**: once a student has completed a site, its
  replay also shows the class record's rover, see-through and tagged with
  the holder's name and ticks, driving its route step for step. It only
  appears after they've done the site themselves, so it gives no route
  away, and never on per-student planets, where the maps differ.
- **Loadouts on the big screen**: every replay on the class screen and the
  teacher page shows the student's whole look from the garage: paint, hat,
  wheels, glow, pet, their trail behind the rover, their map look's colours
  and their own victory dance at the beacon. (Halloween levels keep their
  spooky streets.)
- **💾 Saved looks**: four slots under the garage preview. Pressing an empty
  one keeps everything the rover has on (Paint Shop painting included);
  pressing a full one puts that whole look back on. ✕ empties a slot.
  🧽 Wipe paint on the teacher page clears a painting from saved looks too.
- **Hide the camera**: a tick box under the garage preview takes the camera
  head off the front of the rover, so more of the paint shows (on the class
  screen too). Untick it to put it back.
- **Wear a badge**: pressing an earned badge in the garage puts its icon
  next to the student's name on the class screen. One at a time; pressing
  it again takes it off. It shows something they did, not a score.
- **Zone cleared**: the last site of a zone gets its own card ("🪂 Landing
  Site cleared!") with a look at the next zone, and the rover cheers ("Beep
  boop! Nailed it!") at every beacon before the card.
- **🎁 Mystery gifts**: one site in each zone has a wrapped gift on the map
  (1A, 2B, 3B, 4C, 5B, 6A, 7B, 8B). A transmitted run that drives over it
  finds a garage item you can't get any other way: Grass Block, Diamond and
  TNT paints, a propeller cap, a pixel sword, a fire trail, and the Neon
  Grid and Blocky World map looks. The mission doesn't have to be finished,
  so a student can write a short program just to grab the gift. Scouting
  by hand drives past it without opening it. On 4C and 7B, where each
  student has their own planet, the gift is a short detour from the route
  on that planet. On 3B, 5B and some 4C planets it's on the way. A small 🎁
  marks open sites that still hide one: on the route bar for the zone
  you're in, and on the 🗺 Levels map for all of them. The garage counts
  them ("3 of 8 found"), and finding all 8 earns the 🎁 **Treasure Hunter**
  badge. In easy mode each practice zone hides one too (P2, P10, P17, P26,
  P34, P43, P47), with a pet, a hat, a paint or a glow you can only find there. **🎲 Surprise me** in the garage picks a random look from
  everything a student has unlocked.
- **The rover talks**: each `print()` shows in a speech bubble over the
  rover during the replay, at the tick it happened, so printing a sensor
  shows *where* it read that value. Clicking the rover makes it beep,
  wiggle and say hello. At a beacon it does a little hop and spin. Calm
  mode keeps it still.
- **Class records**: the fewest ticks on each site, with the holder's name, in
  the corner of the map. Beating one is a big moment. (Field measurements
  have no records: they take a tick or two.)
- **🕹 Scouting**: drive by hand with the arrow keys (or the on-screen
  N, E, S, W buttons) to *feel* the strange physics. Nothing is saved, and
  only code completes a mission. Students who are stuck on "what is the
  rule?" should scout. A scout that falls or runs flat gets the same
  what-happened and 👉 next-step line as a transmitted run. Where the rover
  can jump, space jumps the way it last went, and Shift+space waits. Where it
  can drill, E digs the same way. Before the first move, the next arrow picks
  the way. J or X then an arrow still works.
- **Brute force is allowed, on purpose.** Every site (but Uncharted) can be
  done with a plain list of commands, so nobody is locked out. Scout a
  route by hand (up to 150 moves), then **📋 Use as code** turns it into code
  with **a few words left for the student to finish**: one to three, never
  all of them, cut to their first letter with one `_` per missing letter
  (`for i in r____(2):`, `e___(3)`). `east()` three times becomes
  `east(3)`, a long wait becomes a `for` loop, and a chunk of the route that
  repeats becomes a `for` loop too; `range` is the first word to go, then
  the commands, then `for`. Transmit won't send code with an unfinished
  word in it, and says what to do. That completes the mission; the ✂️ star is
  where loops, sensors and functions pay off, and after a win the card
  suggests one next step ("find a chunk that repeats…"). On Signal Plains
  (7B, 7C) a list of commands still reaches the beacon, but the 🌍 star
  only goes to code that reaches it on every classmate's plain too (8C
  does the same with fields). On Uncharted one program has to reach five
  planets, which is where brute force finally stops working.
- **Sound** (⚙ Settings has a "Sound starts on" switch for the class, and a
  student's own choice with the 🔇 button always wins): every event has a synthesized sound effect. It starts **off**
  (a room of laptop speakers is a lot, and sudden sounds are hard for some
  students); 🔇 at the top turns it on, and each browser remembers.
  Headphones are best in a full room.
- **Replay speed**: the **1×** button beside the timeline cycles 1×, 2×, 4×
  and ½× (each browser remembers). A rover stuck in place, bumping or
  waiting, fast-forwards on its own, so a loop that never ends doesn't
  take half a minute to watch.
- **Calm mode** (tick it on the **?** card): no shaking, confetti, flashing
  or bobbing. It's on by itself when the computer asks for reduced motion.
  The same choice carries to the Rover Farm and the Predict it screen, and
  anything already flying (a star, a signal, a meteor, a speech bubble) stops
  when it is ticked. Worth pointing out to students who find busy screens hard.
- **Bigger text** (also on the **?** card) makes the code and telemetry larger:
  the main editor, the Paint Shop, Team Mission code, the lounge show,
  Predict it code, and the printed lines in the telemetry. The buttons stay
  where they are.
- **The editor helps**: commands, sensors and the student's own functions
  light up when they're spelt right (so `eats()` stays plain), faint
  guides show the indentation, and Ctrl+Z undoes anything. A code error shows
  over the map with a **Go to line** button, and that line turns coral.
- **The help comes off as they go.** Students write more by hand the further
  they get. Each piece goes when a student first reaches that zone, stays off
  even back on old sites, and a ✍️ note says so once:

  | Reached | They now type |
  | --- | --- |
  | Wind Canyon | their own `(`: picking a word adds no brackets, and a chip shows the code instead of typing it |
  | Solar Valley | the closing `)` too, and **📋 Use as code** goes (scouting stays) |
  | Signal Plains | both quotes (the engine still forgives `look(east)`, but the line gets a ⚠) |
  | Conveyor Works | the whole shape, `for i in range(3):`, colon and all |
  | Gate Station | indents, with Tab, and lining up `else:` |
  | Boulder Yard | the spelling: suggestions stop, but Ctrl+Space still lists them |

  The ⚠ slips, tips in the ( ), and Tab stay to the end. The drive-first
  practice sites keep all the help. The list is `TYPE_YOURSELF` in `planet.py`.
- **Written for a child who finds computers hard.** The **?** card starts with
  five plain steps and has two new folds: **What do the words mean?** and
  **Where are the keys?** (`(`, `"`, `:`, Tab and so on). While the replay plays,
  a caption on the map says which line the rover is on and what it's doing. The
  goals are labelled **Your job** and **Extra stars**, and the first two zones
  name the sample, beacon and crater on the map. A mistake says what to type,
  why the rover stopped, and that nothing is broken. The word "Telemetry" is
  now "What the rover did", and "Code error" is now "Line to fix".
- **Help without waiting for you**: after 3 runs in a row that miss the
  mission, the result offers **🕹 Try it by hand** and **📻 Get a hint**. On
  Uncharted, every run says what stopped the other planets ("2 fell in a
  crater · 1 ran flat"), so students know which rule to handle next.

**Project `/planet/show`**: the class star meter with its shared unlocks
(it shows one stage at a time, from the last goal reached to the next two,
so it visibly fills during a lesson),
a card for every student like Python Quest's big screen (their rover in its
garage paint and topper, their site, its map
with their rover where the last run left it, and the code in their editor as
they type), in name order with no individual star counts, so nobody is
ranked in front of the class, and a live feed of first missions, records and
three-star runs. It's a great thing to have on the
board while they work.

| Site | Mission | Challenge star | Compact star |
|---|---|---|---|
| 1A Touchdown | 🧪 3 samples | 💎 grab the crystal (a detour) | 7 lines |
| 1B Crystal Steps | 🧪 8 samples | 🧩 use a function you made with `def` (and call it) | 3 lines |
| 1C Rock Run | 🧪 a sample in front of every rock | 🌍 the same code works on every rock run | 7 lines |
| 2A First Frost | 📡 how far one slide goes | 🔢 work the number out in code | 3 lines |
| 2B Glacier | 🛰 beacon | 💎 crystal in a far corner (one extra slide) | 6 lines |
| 2C Frozen Lake | 🛰 beacon | 🧱 never bump into rock | the student's shortest route + 1 |
| 3A Canyon Floor | 📡 ticks between gusts | 🔢 work the number out in code | 3 lines |
| 3B The Ledge | 🛰 beacon | 💨 never get blown off course | 16 lines |
| 3C Gale Ridge | 🛰 beacon | 💨 never get blown off course | 17 lines |
| 4A Thin Crust | 🛰 beacon, after the sample | ⚡ done in 14 ticks | 5 lines |
| 4B Three Pits | 🛰 beacon, after 3 samples | 🧩 use a function you made | 10 lines |
| 4C Sample Field | 🧪 a sample on every row | 🧱 never bump into rock | 9 lines |
| 5A First Light | 📡 charge from one tick of sun | 🔢 work the number out in code | 4 lines |
| 5B Shadow Steps | 🛰 beacon | ⚡ done in 80 ticks | 14 lines |
| 5C Moving Shadows | 🛰 beacon | 🔋 finish with 30 battery | 7 lines |
| 6A The Pads | 🛰 beacon | 💎 crystal behind a decoy pad | 4 lines |
| 6B Relay | 🛰 beacon | ⚡ done in 8 ticks (a quicker pad) | 5 lines |
| 6C Portal Maze | 🛰 beacon | 🧱 never bump into rock | the student's shortest route + 1 |
| 7A Homing Signal | 📡 how far east the beacon is | 🔢 work the number out in code | 2 lines |
| 7B Open Plain | 🛰 beacon | 🌍 the same code works on all 8 plains | 10 lines |
| 7C Rocky Plain | 🛰 beacon | 🌍 the same code works on all 8 plains | 17 lines |
| 8A The Trench | 🛰 beacon | ⚡ done in 4 ticks (jump all the way) | 3 lines |
| 8B Stepping Stones | 🛰 beacon | 🧩 use a function you made | 4 lines |
| 8C Crater Field | 🛰 beacon | 🌍 the same code works on all 8 fields | 7 lines |
| Uncharted | 🛰 beacon on 5 planets | 1, then 3, then all 5 planets in one run | |

`test_planet.py` checks that every star on every planet can be earned.

## Pre-class checklist (5 minutes)

- [ ] `python3 server.py`. Note the **admin key** in the banner. A server that's already
      running keeps its old pages and rules, so stop it and start it again after any update.
      Mission Control shows a red warning if you've forgotten.
- [ ] Students go to **`http://<ip>:8000/planet`** (the banner prints it).
- [ ] If they've done the maze game, say so out loud: **"This rover never
      turns. North is up."** The Landing Site (3 short sites) is where they
      learn compass driving and `look()`, so nobody skips it.
- [ ] Ask them to join with their **full name**: two students who type the
      same name share one rover and one set of stars. A name made only of
      invisible marks shows as **Player 5**, never as a blank card.
- [ ] Put **`http://localhost:8000/planet/show`** on the projector.
- [ ] Open **`http://localhost:8000/planet/teacher`** (Mission Control) on
      your laptop. At the top, every **Transmit** replays big: the student's
      name and rover, their route on the map, their code, and a stamp for how
      it ended (🎉 mission complete, 💥 fell in, 🐞 code error…) with what the
      game told them. Several runs at once queue up; **Recent runs** replays
      any of them, and so does **▶ Replay** on a student's card. Only you see
      misses: the projector cheers completed missions only. A long program
      scrolls inside its box, so the replay and the numbers below stay put.
- [ ] Under the replay: the numbers (active now, need help, idle), a
      **🙋 Worth a visit** strip (misses in a row: 8+, or 3+ in easy mode, and
      students who haven't pressed Transmit), and **Where everyone is**, zone
      by zone with names. Each student's card says how they're doing
      (🚀 just ran, ✎ typing, ✋ misses in a row, 💤 no run for 3+ min), the
      level they're really on (a practice level in easy mode too), their
      progress, what their last missed run told them, and the ideas they've
      won a level with: 🔁 for loop · 👀 while · 🔀 if · 🧩 def · 🏷 variable, lit
      or dim, so you can see who counted their way through. A card flashes
      green or amber when they run. Sort by **Needs help first**, **Furthest
      along** or **A–Z**, or find a name.
- [ ] The admin key and the three class switches are under **⚙ Settings**.
- [ ] On a card, **Last tries on this level** opens their last 6 tries: how
      each ended, what it told them, and the code, newest first. After
      class, `scores.json` keeps them for every site (`planet` → `tries`).
- [ ] **Level by level** (at the bottom, click to open) is for after class:
      every site someone tried, how many cleared it (and, on a level whose
      answer uses a loop, `while`, `if` or `def`, how many of them used it:
      amber when it's under half, so a level kids count their way through
      stands out), typical runs, who hasn't cleared it, the hints each zone took, and what the game told
      students most often when they missed. Use it to pick where the next
      lesson starts and what to explain on the board. It also names who
      **🙌 built a level with the rover**, and keeps the name after they do
      the level their own way: several names on one level means that level
      is too hard where it is. In easy mode the practice levels are in the
      table too.
- [ ] **📽 Show code** on a student's row puts their last transmitted code
      on the class screen, big and without their name, with "it works ✓" or
      "not working yet: can we fix it?". Good for the end-of-lesson
      discussion. **📽 Stop showing code** at the top brings back the fleet.
      Both need the admin key, like Unlock next.
- [ ] Each time the server starts it copies `scores.json` to
      `scores.json.start-<date>-<time>` and keeps the last 5. To undo a bad
      day, stop the server and copy one back over `scores.json`.
- [ ] On a student laptop, join as "Test" and run the starter on 1A.
- [ ] Decide what to say when a student asks "what's the rule?":
      **"What did your last run show you?"** (see below).

### A class hour using all of it

1. **Warm-up, 5 minutes.** 🔮 Predict it for a question or two, then ⚙ Settings → 🐛 Bug hunt.
2. **The race, 2 minutes.** 🏁 Race on the class screen, then Start the race.
3. **Levels, most of the hour.** Their own route, with 👀 Eyes up when you need the room.
4. **Team Mission, last 15 minutes.** Open it with the switch, and 📺 Watch on the class screen.
5. **Lounge, if there's time.** ⏰ 5 minutes before the end, then 👋 Stop.

## How a site works

Each zone has three sites, and each site has a job:

| Site | Job | What students feel |
|---|---|---|
| **A · Notice** | A 📡 field measurement: the rule shows up, and the mission is to find its number and `report()` it. (Crumbling Crust and the Portal Fields notice it on a normal mission instead.) | "Wait, why did it do *that*? How much?" |
| **B · Use** | Only a program that uses the rule on purpose works. | "So I have to plan around it." |
| **C · Generalise** | The rule's details differ **per student** (a different field, lake, gust timing, sun, or portal wiring). | "My neighbour's code doesn't work on my planet." |

When a student opens a new site, **their code from the last site is
already loaded** and the map says *"The code from your last level is in the box. Will it
still work here?"*
That's deliberate: running the old program on the new ground is how they
notice each rule. Ask them to predict out loud before they press **Transmit**.

**When a run misses**, the banner under the map says what happened and where,
in plain words, then one thing to try (👉). It never asks a question. For example:
*"A belt carried the rover into a crater at x 12, y 5."* 👉 *"Belts carry the
rover the way their arrows point. Jump over a belt you don't want to ride."*
Or, for code that stops short: *"Your code finished before the beacon."* 👉 *"The
beacon is 5 squares east of the rover."* The rover shrugs, says how far is left
("5 more squares!"), and a dot on each square shows the way; a best try yet says
"🔥 Closest yet!" on the map. The exact spot is in the telemetry.
Where the zone's new idea is the way through, the 👉 says so: rock with drills
left suggests `drill("east")`, a locked gate points at the key, and once jump()
has arrived a crater one square wide says where to jump from. A flat battery
says where and when the rover last stood in the sun, with the loop that
charges it, and on Uncharted a gust points at `gust_in()`. It also mentions
bumping into rock (the rover doesn't move when it bumps) and running out of
drills. **Show me** jumps the replay to that moment and rings the rover. Field
measurements still get their step-by-step coach tips, and code errors still say
the line. A while loop that keeps going after the rover stopped moving (often
`east(distance("east"))` driving 0 squares at a trench edge) says where the
rover stopped and why, instead of just "ran too long": the drive that went 0
squares, a way to the target that the code never drives (an `if` with only
east and south), or what its `look()` saw that no branch handles.

In Laser Range the replay keeps the red beam on while the rover drives the
distance it measured, ending in a dot on what it hit.

The command buttons under the code only show sensors for things on the current
map: no key buttons without keys, no cargo buttons without a home. Typing any
unlocked sensor still works.

Copying is pointless on C sites, because the planet underneath is different:
each C site has 8 versions, and a classmate's hand-counted route works on
yours only when you happen to share a version. Explaining *why* your code
works is how to help a neighbour.

## The words to use

| Moment | Say this |
|---|---|
| "What's the rule?" | "What did your last run show you? Drag the timeline under the map back to the exact tick where it went wrong. **Show me** jumps there." |
| They have a guess | "Good. Write it down, then design a run that would prove you wrong." |
| A field measurement | "Can you make the *rover* measure it? Remember `x()` before, drive, then compare." |
| They're changing everything at once | "Change one thing. Transmit. What changed?" |
| They want numbers | "`print()` between commands. The telemetry shows each line with its tick. Pause the replay and that tick's lines light up." |
| They're turning | "Which way is the sample: north, south, east or west? The compass is in the corner." |
| The C site | "Your planet isn't the same as your neighbour's. What's the same about the rule, and what's different?" |

## Lesson plan

| Lesson | Zones | Discussion at the end |
|---|---|---|
| 1 | **Landing Site** (1A–1C) → **Ice Field** (2A–2C) | "How did you measure the slide? Who made the rover measure it?" Everyone's 2A slide is a different length: ask two neighbours to compare numbers, then show that `report(x() - 1)` is right for both. |
| 2 | **Wind Canyon** (3A–3C) → **Crumbling Crust** (4A–4C) | "How did you find *when* the gusts came? What was your evidence?" (Everyone's 3A gusts keep their own time, so the answers differ; the method is the same.) |
| 3 | **Solar Valley** (5A–5C) → **Portal Fields** (6A–6C) | "How did you work out where each portal goes? How many runs did it take?" |
| 4 | **Signal Plains** (7A–7C): steering by coordinates on calm ground → **Crater Hops** (8A–8D): the new `jump()` | "When does your program jump, and how does it know?" |
| 5 | **Conveyor Works** (9A–9E) → **The Quarry** (10A–10E) → **Gate Station** (11A–11E) → **Flag Relay** (12A–12E) | "Which new thing changed your program most, and what stayed the same?" |
| 6 | **Boulder Yard** (13A–13E) → **Laser Range** (14A–14E) → **Cargo Run** (15A–15E) | "Where did a variable or a sum save you from counting?" |
| 7 | **Grand Tour** (16A–16D): everything at once → **Uncharted**: the same 5 planets every run | "Which square was hardest to plan for, and how did your code tell it apart?" |

Fast students will get ahead. That's fine, because each site opens only when
the one before is done. Slow students aren't stuck behind a wall: open the
next site for one student from `/planet/teacher` (type the admin key once,
then **Unlock next**).

## The class screen: one tab for the board

Open **📽 Class screen** once and leave it on the board. It looks after itself:

- **The crew** shows who's here now, not everyone who ever joined, and the
  cards shrink so the whole class fits without scrolling. A kid who arrives
  drops in.
- **It follows the class.** Pick a 🔮 Predict question, press 🏁 Race, switch on
  the 🤝 Team Mission or the 🛋 lounge, and that screen comes up by itself. It
  goes back when you close it. Press **Esc** on the board to go back early.
- **Your messages show on it.** 👀 Eyes up fills the board for 20 seconds. ⏰ 5
  minutes shows for 8, then leaves a countdown in the top corner. 👋 Stop shows
  what the class did today, for 10 minutes or until you press Esc.
- **Quiet moments.** With no run for 40 seconds, it takes turns between 🗺 the
  expedition map and a good run from earlier. The map shows rovers without
  names, so it reads as a crew spread out, not a ranking. A new run always
  takes over straight away.
- **🎲 Spin**, next to Class screen on Mission Control, flicks through the
  rovers in the room and lands on one, with fireworks. That kid gets a note on
  their screen too. Everyone gets a turn before anyone goes twice.
- **A class goal** sets off fireworks over the whole board.

## The screen, kept simple

- The **route bar** at the top shows the zone you're in as a row of dots,
  one per level; every other zone is just its icon (press it to go there,
  a gold dot means every level is done). **🗺 Levels** shows everything.
- The **◀ P6 ▶** arrows beside a level's name step to the level before or
  after. On Uncharted, the last site, there is no after: the ▶ is off rather
  than stepping into Builder's Yard or Star Voyage.
- A status pill on the map only appears when there's news: Driving,
  Beacon reached, Code error and so on.
- An empty code box says what to do: write a command a line (or press one
  under the box), or on practice levels drive first and press 📋 Use as
  code.
- On practice levels the 🧰 Functions button and the line counter stay
  hidden (kids haven't met `def` yet, and practice levels have one star).

## Easy mode: practice zones for a younger class

Turn on **Easy mode** in ⚙ Settings on `/planet/teacher`. Seven practice zones
come before the Landing Site, every level open, and kids drive by hand first
(arrow keys or the buttons on the map), press **📋 Use as code**, finish the
words letter by letter and press **Transmit**:

| Zone | Levels | What's new |
|---|---|---|
| 🛝 Practice Park | P1–P8 | one-square drives, then `east(4)`, then a first `for` loop |
| 🌻 Loop Garden | P9–P16 | corners, a rock to go round, loops with a line after them |
| ⛸ Ice Rink | P17–P24 | one press slides until something stops it |
| 🔮 Pad Park | P25–P30 | magic pads: drive onto one, pop out of its partner; P30 is one drive in a loop |
| 🐸 Jump Park | P31–P38 | `jump("east")` over craters and rocks; while scouting, space (or 🦘 then an arrow, or Shift+arrow) jumps |
| 👀 Look-Out Point | P39–P46 | `look("east")` and `while` loops: the code drives a 🗺 twin map with a longer path too, so a loop that looks beats counting |
| 🔀 Fork Road | P47–P51 | `if` and `else`: a 🗺 twin map with the beacon the other way (on P47 and P48 a crater ⚫ is on the wrong side, so "try one way, then the other" falls in), a `for` loop with an `if` in it, and a path finder that works on any staircase |
| 🎓 Trick School | P52–P57 | `def`: teach the rover a trick, call it, put it in a loop, give it a number |
| 🔢 Number Lab | P58–P63 | variables: name a number, change one number to fit your own field, `n = n + 1` stairs and spirals |

**The typing builds up level by level.** After **Use as code**, each level hides
more of the code. The helper still shows each key, only accepts the right one,
and says when to hold Shift (it assumes a US keyboard):

| Levels | They type | Looks like |
|---|---|---|
| P1–P2 | the end of a word | `e___(3)` |
| P3–P7 | the brackets and what's in them | `e______` |
| P8–P12 | the colon on a loop line | `for i in r________` |
| P13–P16 | the word `for`, and every line (up to 8) | `f__ i in r________` |
| P17–P24 | the whole `for` line | `f__ _ __ r________` |
| P25–P38 | no first letters | `___ _ __ _________` |

Paint Planet and the other drive-first Star Voyage levels stay at the P3–P7 step.

Look-Out Point and Fork Road get the class ready for the Landing Site's
`look()` and `while`. Kids who had already moved on to the Landing Site
before they were added aren't sent back: the zones are open for them, but
they carry on where they were. The same goes for Trick School and Number Lab,
which show a **NEW** tag in Levels until someone tries them.

Look-Out Point, Fork Road, Trick School and Number Lab are typed: there's no
driving by hand first, because the code is the lesson (🕹 Scout is still there
for looking around). Trick School and Number Lab also give all three stars,
not one: the 🧩 or 🔢 star is for using the new idea, and ✂️ is for keeping it short.

**🗺 Twin maps (Look-Out Point and Fork Road).** On these 13 levels the code drives the
student's own map *and* a twin map, and the level only counts when both reach the beacon.
On Look-Out Point the twin's path is always longer than theirs; on Fork Road the beacon is
the other way (and on P47–P48 the wrong way is a crater, so trying both ways falls in). Tabs over the map (🗺 Your map / 🗺 Twin map) show either one before a
run, and after a run each tab replays its own drive with a ✓ or ✗. A route counted off the
map wins one and never both, and the banner says so: "Counting squares fits one map, never
both. Let the rover look and stop by itself" with the loop's first line. A miss there never
says "add a line like south(2)" and doesn't offer Try it by hand, since both lead back to
counting. On Look-Out Point a counted route gets **🪄 Teach your rover to look** instead: each
straight drive becomes that level's while loop, with `while` and `look` left as blanks to type
in with the letter-by-letter helper. On P47 and P48 it's **🪄 Teach your rover to check**: the
drive becomes the level's `if`/`else`, with `if`, `else` and `look` to finish. 🙌 Build it together, hints and Skip work as everywhere else. A student who
cleared one of these levels before it had a twin map, with code that has no `while` or `if`,
sees a small 🗺 on its tile in Levels and gets one toast inviting them back (after their
first 3 wins of the visit, like other news). A first win with an idea shows on the class
screen's ticker as "👀 lucas won with a while loop for the first time!". Why: before this,
1 win in 49 on Look-Out Point used `while`, and none in 27 on Fork Road used `if`.
(`east(50)`, "drive until something stops me", still wins Look-Out levels. That's a real
idea, not counting, so it was left.)

**Leaving the practice parks.** In the parks a level takes about 40 seconds: drive it,
finish the words, Transmit. The first levels where students type the whole program
take a minute or two, and what tripped them there was mostly left-over code, not the
typing. So for an easy-mode class:

- **A new level starts with an empty code box**, unless the level before it is in the same
  zone and its code has an idea in it (a loop, an `if`, a `def`). A while loop carries from
  one Look-Out Point level to the next, and 1B's loop carries to 1B1. A route counted off
  another map doesn't, and nothing carries into the Landing Site.
- **The empty box says how to start**: "Not sure of the way? Press 🕹 Scout and drive it
  first."
- **One miss offers 🕹 Try it by hand** on a level they haven't finished (it used to take
  three). Driving it and pressing 📋 Use as code is the way they already know, with the
  words still to finish. This stops at Solar Valley, where 📋 Use as code goes.

Nothing changes on the practice levels themselves, or for a class without easy mode
(apart from the missing-word rule above).

Wind Canyon has two new levels before The Ledge: **3A1 Hold On!** (`wait()` by
hand) and **3A2 Gust Guard** (the `if tick() % 5 == 4` check), so The Ledge
only adds `def`. Saved games keep their place.

Students find every level in the **🗺 Levels** button at the top left: every
zone in one list that folds (where they are and where they're going start
open), a strip of zone icons to jump along it, and each level as a tile with
its stars, 🔒 for what's still locked,
and **▶ Play next**. The ◀ ▶ arrows beside a level's name go to the level
before or after.

## Schools: easy levels right before the hard part

Thirty-six levels in four zones that every class has, with easy mode on or off:

| Zone | Levels | Comes before | What it teaches |
|---|---|---|---|
| 🧠 Memory Lane | K1–K11 | 1B1 Short Memory (the line limit) | K1–K4 driven by hand, so the loop folds itself up; then typed: how many times, how far, a line after the loop, four moves in a loop |
| 📡 Radio School | R1–R6 | Ice Field | `report()`: send a number, count, read x, take away, `report(x())`, before and after |
| 🍃 Breezy Park | W1–W8 | Wind Canyon | the wind, driven by hand first: let it push you, then ⏳ wait it out |
| 🪁 Kite School | W9–W19 | Wind Canyon | `wait()` in a loop, `tick()`, `%`, `guard()`, then finding a gust with no clock |

**The wind clock** (a row of dots ending in 💨, at the top of the map) fills up by one dot
for every move and blows when it's full. In Kite School it also shows the sum the code does, like
"tick() % 5 is 3". It's on 3A1, 3A2 and 3B too, where the card already says every 5 ticks. It's
off on W19, 3A and 3C, where finding the number is the job.

The **Next level** button goes through a school before the zone it's for, and **Wind Canyon** and
the **Ice Field** open at the same time as their schools, so a quick student can go
straight there from 🗺 Levels. Anyone already inside Wind Canyon or the Ice Field isn't sent back, but can go
and play them. Kite School gives three stars a level, the others one.

**The line limit** shows as memory boxes above the code: each line fills one, and lines that don't
fit are red, with **Teach a shortcut** right there when there's something that repeats. 1B2 holds 8
lines now (the ✂️ star still asks for 6), and its card gives the start of the loop. Memory Lane opens
after 1B, and Next goes 1B → K1 … K11 → 1B1. It's listed after the Landing Site.

**On a 📡 report() level** there's a line above the map with the question mission control is
asking and the steps, with the next one lit up. After a run it also says what the rover saw (like
"started on x 1 and stopped on x 9"), so the sum is the student's job but the
reading isn't a hunt. A wrong number says which number was sent.

## 🚀 Star Voyage: new levels for everyone

Twenty-four new levels that **every student can open straight away**, wherever they are on the
planet, with easy mode on or off. Nothing has to be finished first, and they're off the main
route, so they never hold anyone up. A glowing **🚀 New levels** button at the top of the page
takes a student to the next one they haven't done, and stays until they've done them all. The
first time a student opens the page after this, a pop-up says the new levels have landed. On the
Levels screen they're at the very top.

**🎨 Paint Planet** (6 levels, drive by hand first like a practice park, one star each). Dots of
paint are laid out as a picture, and every dot the rover drives over paints its square. Painting
every dot wins, so the picture comes out as the rover goes: a rainbow, a blue box, a smiley, a
heart, a rocket and a space cat. Driving over bare ground doesn't spoil anything. The later
pictures are big, and the card suggests a snake: across, down one, back, down one, in a loop.
Painting all six earns 🎨 **Planet Painter** and the **Paint Splatter** paint.

**🦋 Picture Zoo** (6 levels, drive by hand first, one star each). More pictures for the youngest,
all animals: a goldfish, a butterfly, a frog, an owl, an octopus and a dinosaur. Each can be
painted by the snake loop (`south()`, then a loop of across, down, back, down), but driving it
by hand is just as good. All six earn 🦋 **Zookeeper** and a pet **Butterfly**.

**🖌 Pattern Studio** (6 levels, typed, three stars). Bigger pictures made of a pattern, where
the extra stars need the idea the level is about: stripes (a loop), a rainbow flag (a name for
the width, `wide = 8`), three hearts (`def heart():`), towers that grow (`n = n + 1`), a spiral
galaxy (`n = n + 2`) and a ringed planet (a snake loop). Painting it dot by dot by hand still
finishes the picture, it just misses a star. Every star earns 🖌 **Pattern Master** and the
legendary **Artist's beret**.

| Level | A program that paints it |
|---|---|
| V1 Rainbow Road | `east(6)` |
| V2 Big Blue Box | `east(4)`, `south(3)`, `west(3)`, `north(2)` |
| V3 Smiley Face | `south()`, `east(6)`, `south(2)`, `east()`, `south()`, `west(6)`, `north()` |
| V4 to V6 | `south()`, then a loop of 3: `east(w)`, `south()`, `west(w)`, `south()`, with w the picture's width (7, 5, 7); V5 and V6 then need one more `east(w)` |
| V7 Stripes | `south()`, then a loop of 2: `east(8)`, `south(2)`, `west(8)`, `south(2)` |
| V8 Rainbow Flag | `wide = 8`, then V4's snake with `wide` in it |
| V9 Three Little Hearts | `def heart():` `south(2)`, `east()`, `south()`, `north()`, `east()`, `north(2)`, `east(2)`, then `heart()` three times |
| V10 Rainbow Towers | `n = 1`, then a loop of 5: `north(n)`, `south(n)`, `east(2)`, `n = n + 1` |
| V11 Spiral Galaxy | `n = 2`, then a loop of 2: `east(n)`, `south(n)`, `n = n + 2`, `west(n)`, `north(n)`, `n = n + 2` |
| V12 Ringed Planet | V4's snake, 11 wide, then one more `east(11)` |

**🔍 Mystery Murals** (6 levels, typed, three stars). The picture is **different for every
student**, so counting squares off your own map fails on a friend's (the 🌍 star runs your code on
every mural). `look("east")` says `"paint"` when there's a dot that way, and `"ground"` once it's
painted, so the rover can look for paint instead of counting. It's the Look-Out Point and Fork Road
ideas (`while` and `if`) put to work. Every star earns 🔍 **Mystery Solver** and the legendary
**Brush strokes** trail.

| Level | The program |
|---|---|
| V13 Paint Trail | `while look("east") == "paint":` then `east()` |
| V14 Paint Tower | the same, north |
| V15 Round the Corner | a while loop east, then one south |
| V16 Mystery Box | four while loops: east, south, west, north |
| V17 Paint Stairs | `while True:` with `if look("east") == "paint": east()` and `else: south()` |
| V18 The Winding Mural | `while True:` with `if`/`elif`/`elif`/`else` for east, south, west and north: wherever the paint is. The path never touches itself, so there's only ever one way to go |

⏭ Skip for now shows after 3 misses in a row, as on Halloween night: everything is open anyway.

## 🛋 The Rover Lounge: somewhere to show off

A room where everyone's rovers hang out together. It's for play, so nothing in it
earns stars or badges, and nothing is counted or ranked. Use it as a treat, like the
last ten minutes of class.

**Opening it:** turn on the **🛋 Rover Lounge** switch under ⚙ Settings on the teacher page. A pink
**🛋 Lounge** button comes up at the top of students' screens within about six
seconds. Turning it off sends everyone back to their level with their code as they
left it. It's always closed after a server restart.

**What students can do:**

- **Drive around.** Click the floor, or use the arrow keys. Everyone sees it move.
- **📯 Honk, 💃 Dance, 👋 Wave.** Their own horn and victory dance from the garage. A
  horn only sounds on that student's own computer, and everyone else sees a 📯, so
  the room stays quiet.
- **Click a rover** to see it up close: its name, the rarest thing it's wearing, its
  pet and its worn badge. Stars never show.
- **Send a cheer.** Five fixed choices (👏 🔥 ⭐ 🤩 ❤️), and no typing, so there's no
  chat to watch.
- **🎤 Take the stage.** Works for everyone. The rover rolls on and spins, does its
  dance, honks and waves. One rover at a time, with a queue.
- **🌀 Spin, 🦘 Jump and the emotes.** Six fixed faces (😂 😎 🥳 🙌 🤖 😴) float up over their
  rover, so there's still no typing.
- **Kick the ball.** Drive into it and it rolls away. Everyone sees the same ball. There's no
  goal and no score.
- **The dance floor.** The tile under a rover lights up as it drives across.
- **🎬 Make your own show.** An extra, only for those who want it. They write a short
  program with `spin()`, `dance()`, `honk()`, `wave()`, `wait()` and the four
  directions, and loops, `if` and `def` all work. **💾 Keep this show** makes it what
  their rover does on stage. A show is one turn, about 20 seconds or 30 moves, and a
  longer one just stops there. A show can't say anything, because there's no word for it.

**Keeping an eye on it:** tags read "Zoomer · Mia", rover name then student. A
student's rover name also shows on their card on the teacher page, with a **🧽 Wipe
name** button beside **🧽 Wipe paint**. Both change the room at once. Rover names
only allow letters, numbers and spaces, which won't stop a rude word, and a student
can type a new name after a wipe. If that keeps happening, close the lounge.

**On the class screen:** **📺 Watch the lounge** comes up on the teacher page while it's open. It
shows the room with no rover of its own.

**Trophies:** the shelf on the wall has one trophy for each Team Mission level, lit up once the class
has finished that level: 🏆 for First Missions, 💎 for Deep Space and 🎨 for Paint Party, half on
each shelf. They stay
after a restart and after 🗺 Back to the hub. A level finished
with 🔓 Open the doors doesn't earn one. They're for the whole class, so no names go on them.

## 🤝 The Team Mission: the whole class on one map, live

Everyone's rover is on the same map at the same moment, and everyone sees every rover and
every boulder move as it happens. There are twenty levels in three chapters: **First Missions**
(the eight your class already finished), **Deep Space** (eight new ones, each with something
new: ice, gems, teleport pads and the dark) and **🎨 Paint Party** (four giant pictures the class
paints together). When enough rovers reach the gold vault, the class
gets a 10 second celebration and everyone rolls onto the next level of the chapter together.
After a chapter's last level they go back to the hub.

**🗺 The Mission Hub.** The mission opens on the hub: a space station with a launch pad for
every level, the trophies and class bests under the ones they've done, and **NEW!** under the
ones they haven't. The class picks where to go by driving onto a pad. When half the class is on
the same pad for 3 seconds, a countdown shows and everyone goes there (after 25 seconds on the hub, a third of the class is enough, so a big class can't get stuck). You can also pick a level
for them from the list beside 📺 Watch (Mission Hub is at the top of it), and **🗺 Back to the
hub** sends them back to choose again.
Nobody has to write code: they drive with the arrow keys, the on-screen arrows, or by clicking
a square, and 🤖 Code my rover is there for anyone who wants it. It earns no stars. All it keeps
is the class's trophies and best times.

**Opening it:** turn on **🤝 Team Mission** under ⚙ Settings on the teacher page. A
**🤝 Team Mission** button comes up at the top of students' screens within about six seconds.
Turning the switch off keeps the mission as it is until you open it again.

**📺 Watch** opens the live map for you or the class screen. Watching doesn't put a rover on it.
A Watch tab goes quiet when you close the mission, and comes back when you open it again.

**What's on each student's screen:**

- **🧭 Next job.** One plain sentence on what the class needs to do now, with gold boxes pulsing
  round those squares on the map. It's personal too: a rover on a plate is told to stay there, a
  rover in the vault is told to wait, and the closest free rover is told the plate is theirs. It follows the game: a door a friend is holding says "Go
  through now!", and wide craters say to fill one row. It's on the class screen too.
- **Shouts.** 🆘 Help, ✋ Holding, 👀 Look, 🪨 Boulder and 🙌 Thanks put a bubble over the rover
  for everyone, by button or the keys 1 to 5. It's a fixed list, so there's no chat to watch,
  and one rover can shout every 2.5 seconds at most.
- **⏱ The clock and the class best.** The first finish sets the time to beat. Finishing with
  🔓 Open the doors doesn't count. Use the level list beside 📺 Watch to try a level again.
- **The win card** gives the time, the squares driven and the boulder pushes, and the map lights
  up everywhere the class drove.
- **🤖 Code my rover.** An extra. It opens a box beside the map, and the program drives their
  rover: `north(3)`, `south()`, `east()`, `west()`, `wait()`, plus `for`, `while`, `if`, `def` and
  variables. `look("east")` says `rock`, `door`, `crater`, `boulder`, `plate`, `vault` or `ground`,
  and on Deep Space levels `ice`, `gem` or `teleport` too.
  So `while look("east") == "ground":` then `east()` drives to the next thing. A program is
  worked out at the moment they press Run, and can do 60 moves. If it would hit something, it
  stops there and names the line. If the map changes on the way, the rover stops and says so.
  Keys or clicks take over at any time. It's handy for a long boulder push. A dotted line shows
  the way the rover is about to go, three buttons add a ready-made loop or check to the code, and
  `print()` shows beside the code, so `print(look("east"))` is a good way to find out what's there.

**The rules to tell the class:**

- Something heavy on a plate opens the door with the same letter.
- A rover on a plate holds the door open only while it stays there, so a friend can go through.
- A boulder pushed onto a plate sinks in and opens the door **for good**, which frees that friend.
- A door with two or three plates needs them all pressed at once.
- A boulder pushed into a crater fills it in, and then you can drive over it.
- Half the rovers need to be in the vault to finish a level, so one kid off doing something
  else can't hold up the class.

**Deep Space adds:**

- ❄️ **Ice.** A rover or a boulder on ice slides until something stops it: rock, a door, a
  boulder, a crater (a rover stops before it; a boulder falls in and fills it), or a square that
  isn't ice. A rover never pushes a boulder by sliding into it: it stops next to it.
- 💎 **Gems.** The first rover over a gem picks it up for the whole class. The 💎 crystal door
  opens for good once every gem is found, so the class has to spread out. The chip beside the
  doors counts them.
- ✨ **Teleport pads.** Drive onto one and you come out on the pad with the same number. A boulder
  pushed onto a pad comes out of the other one still rolling, one square further on (and keeps
  sliding if that's ice).
- 🎨 **Paint Party.** No doors and no vault: the map is a giant picture made of dots of paint,
  and the first rover over a dot paints it. The level is won when every dot is painted, so
  everyone can help, however new they are. Each rover is told which way its own patch of dots
  is, so the class spreads out. A rainbow (235 dots), a smiling sun, a rocket at night and a
  ringed planet. With a whole class it takes a minute or two; with two rovers, several.
- 🔦 **The dark.** On Lights Out and Crystal Caves the map is black except round the rovers, and
  everywhere the class has been stays dimly lit. The more the class spreads out, the more it sees.

**When something goes wrong:**

- *A boulder is stuck.* Drive onto ♻. Every boulder nobody has pushed for 20 seconds goes back
  to where it started, including ones that went into a crater. Filled craters and sunk plates
  stay done, so this can never lose progress.
- *A rover is shut in.* **🏠 Back to the lander** works from anywhere.
- *Time's nearly up.* **🔓 Open the doors** opens every door and fills every crater on the level.
- *The class has done this level.* **⏭ Next level** skips ahead (after a chapter's last level, to
  the hub).
- **🗺 Back to the hub** lets the class choose again. Restarting the server starts on the hub too.

At least two rovers are needed, because some doors can't be opened alone. To try it by yourself
or with a very small class, press **🤖 Helper rover**: it stands on the plate that's needed next.
It doesn't count towards the vault, and a level it helps on earns no trophy or class best. You can
also join from a second computer, or use 🔓 Open the doors.

**Answer keys** (every one is played square by square in `test_team.py`, with two rovers):

1. **Landing Bay.** Push the boulder down onto plate A. One rover stands on plate B, and another
   goes through door B and pushes the boulder back left through the door onto it. Door C needs
   both its plates: push a boulder left onto each.
2. **Four Corners.** Door V has four plates, but there are only three boulders. Push the boulders
   onto three plates (up, up and down), and one rover stands on the fourth so the rest get through.
3. **Crater Crossing.** Push the boulder right into the crater to make a bridge, then push the
   boulder past it up onto plate A, which opens the top lane. Up there, push the boulder up and
   then left onto plate B, which opens the bottom lane. There, push the boulder up onto plate C,
   which opens the top lane again. Each lane then has a boulder to push down onto a plate V.
4. **The Long Road.** Push the boulder a long way right onto plate A, then down through the door.
   Push the boulder on the right into the crater, then the next boulder left onto plate B. Down
   again, push a boulder right onto each C plate.
5. **Three-Step Bridge.** The crater belt is three wide, so three boulders must end up in one row.
   Use the middle row: push the top and bottom boulders into that row first, then along. If they
   go into different rows, use ♻. Over the bridge, push the boulder onto one V plate and stand on
   the other.
6. **The Ring.** One rover stands on plate A. Another goes through door A, gets behind the boulder
   on that row and pushes it back out through the door onto the plate. Push a boulder down into
   a crater to cross to the bottom. There, push the two boulders apart onto the two V plates.
   The third V plate is on the far right of the outer road, with a boulder above it.
7. **Pass It Back.** Three doors in a row, and each one's boulder is on the far side. One rover
   stands on the plate, and the other goes through, pushes the boulder into row with the door,
   and rolls it back through onto the plate. Then the same again at the next door.
8. **The Big Vault.** Push boulders down onto plates A and B. One rover stands on plate D, and
   another goes through door D, pushes the hall's right-hand boulder left, then down through the
   door onto the plate. West: two boulders in one row bridge the double crater (two in different
   rows won't, so use ♻). Door C needs both its plates: push one boulder onto a plate, stand on
   the other, and a friend brings a boulder down through the door. East: swap doors E and F, where
   each door's plate is on the far side of the other door, so one rover stands while the other
   pushes a boulder through. Over the crater, boulder onto plate G. The three V plates are in the
   hall, the top left room and the top right room.

*Deep Space:*

9. **Ice Bowling.** Four ice lanes with a V plate at the end of each, and three boulders. Push a
   boulder into a lane from the landing room and it slides all the way onto the plate. The fourth
   plate needs a rover: drive into the empty lane and you slide to the end and hold it, while
   everyone else goes through door V.
10. **Gem Hunt.** Push the corridor's boulder right onto plate A. In the room behind door A, push
    the boulder left onto plate B. Eight gems are in the six rooms: send people different ways.
    The 💎 door opens when the eighth is found.
11. **Teleport Town.** The rooms only join by teleport pads. Push the top boulder right onto pad 1:
    it comes out in the room next door. Follow it, then push it right two and down two onto a V
    plate. Push the other boulder onto pad 2: it comes out in the room below, where a rover pushes
    it down onto the other V plate. Pad 3 or 4 leads to door V.
12. **Lights Out** (dark). In the room right of the lander, push the boulder left onto plate A.
    Through door A, the boulder in the bottom left room goes down onto a B plate. In the top right
    room, the boulder goes up onto the other B plate. The rooms in the bottom middle are a dead end.
13. **Frozen Lake.** Craters run down the far side of the lake. Push a boulder right through either
    gap in the wall: it slides across and fills the crater in its row. Then rovers can slide over.
    Push a third boulder the same way: it stops on the filled crater, and a rover that slides up
    behind it pushes it on and then onto a V plate. The same in the other row for the second plate.
14. **Crystal Caves** (dark). Push the lander's boulder right onto plate A. Eight gems are hidden in
    the caves: two in the cave below the lander, two in the east cave, two in the cave below that,
    and two up past the gap on the right. Then the 💎 door, and the vault.
15. **Portal Relay.** Push a boulder onto pad 1: it shoots across the ice rink, into pad 2 and out
    into the bottom room. Follow it the same way (pad 1, then slide right into pad 2). Push it right
    onto a V plate. Send a second boulder the same way and push it up onto the other V plate.
16. **The Last Frontier.** Push a boulder onto plate A. Two boulders pushed right through door A, one
    after the other, bridge the double crater. Gems: three on the ice rink above the lander (slide to
    each one: a gem is a square that stops you), one through pad 1, one past the craters and one in
    the room past the gap on the far right. Then the boulder in the crater room goes up onto a V
    plate, one rover stands on the V plate behind the 💎 door, and the rest go through door V.

## 🌱 The Rover Farm: the part that doesn't run out

Levels get used up. On the easy practice levels the class clears about one every 40
seconds, nearly always on the first try, so no amount of new levels keeps up for long. The
farm is built the other way round: there are no levels in it. Every student has a field of
their own, and **their program is one farm day**. The rover picks and plants, the crops sell
for coins, and coins buy a bigger field, a bigger battery, new crops and things for the
yard. A better program earns more, so the reason to learn a loop, an `if` or a `def` is the
student's own farm.

**Opening it:** turn on **🌱 Rover Farm** under ⚙ Settings on the teacher page. A green
**🌱 Farm** button comes up at the top of students' screens within about six seconds, and
takes them to their farm (`/planet/farm`). It stays open after a restart. Turning it off
closes the farm page for everyone and keeps every farm as it was. Turning it back on reopens the
page by itself within a few seconds, even if a student opened it while it was closed. On the
class screen a farm day plays when nothing else is running; switching the farm off stops it
straight away.

**What a student does:**

- Writes a few lines and presses **▶ Run a day**. The rover drives by compass, as on the
  planet, with three new commands: `harvest()`, `plant("berry")` and `dig()`.
- Watches the day play back, with the line that's running lit up. Coins go up as crops are
  picked. Night falls, everything grows, and it's the next day.
- Presses **🔁 Auto** to have the same program run day after day while they watch. They can
  change the code while it runs. Auto stops by itself after 25 days if nobody touches
  the page, so a laptop left alone doesn't farm all lesson. Auto only shows from job 4
  ("They grew!"): the first three jobs each need new code, and in November some students
  ran `harvest()` on Auto for 40 days and never left job 2.
- After each day the result says how close the day came to the job ("📋 Job: 1 of 2
  berries picked today", or what to buy and how many coins are still needed). If the same
  code misses the job three days running, Auto stops and the result says what to change. When
  the job needs new code, the **✍️ Type this** panel opens and glows.
- Spends coins in the **🛒 Shop**. The button shows how many things they can afford.

**Nothing fails and nothing is lost.** Picking a plant too early does nothing but waste a
tick of battery. A flat battery just ends the day, and what was picked still counts. Code
that can't be read doesn't use up a day. A weak program earns a little, a good one earns a
lot, and both are progress.

**What makes them write better code:**

| The farm gives them | So they need |
|---|---|
| 🧠 Memory: the rover remembers 10 lines (more can be bought) | a `for` loop, then a `def` |
| 🔋 Battery: 14 ticks a day, one for each command | no wasted moves, so `if ripe():` |
| A field that grows from 3 by 1 to 8 by 7 | loops inside loops, `width()` and `height()`, or `while look("east") != "fence":` |
| Crops that take 2 to 6 days | `if ripe():` and `if empty():` |
| 🌻 Sun blooms, which only grow with no sun bloom beside them | a chess board: `if (x() + y()) % 2 == 0:` |
| 🌠 Meteors: rocks land in the field at night and stop the rover | `if look("east") == "rock":` then `drill("east")` |
| ✨ Perfect days: no wasted tick pays 50% more | asking before acting, and no `east()` into the fence at the end of a loop |

**The first 15 jobs teach it,** one idea each, on a gold card above the code. A job that
needs code shows it beside the code box under **✍️ Type this**, and each line gets a ✓ as
the student types it. After two days that don't finish the job, **✍️ Put this in my code**
appears. Buying jobs are always affordable by then (a test checks).

| Job | What they do | The idea |
|---|---|---|
| 1 to 4 | pick a berry, drive and pick, plant, run it again | a program is a day you can repeat |
| 5 | buy a bigger field | |
| 6 | the same day as a loop | `for i in range(3):` |
| 7, 8 | buy a battery, farm both rows | two loops, `south()` between them |
| 9, 10 | buy carrots, pick only ripe ones | `if ripe():` and `if empty():` |
| 11, 12 | buy memory, make a trick | `def care():` |
| 13 | a loop that looks | `while look("east") != "fence":` |
| 14 | a meteor lands east of the rover: drill it (this one has a 💎) | `if look("east") == "rock":` and `drill("east")` |
| 15 | a perfect day: 3 or more picked with no tick wasted | `def care():` with `if ripe():` and `if empty():` |
| 16 | buy 🌻 sun blooms (1,200 coins: a few days on 🔁 Auto) | |
| 17 | pick 2 sun blooms in one day, planting every other square | `if empty() and x() % 2 == 1:` |

A student who had already finished the first jobs picks up at the first one they haven't done
the next time they open their farm. Their 📦 order waits, kept as it was, until the last job is
done. Jobs 16 and 17 are there because students were swapping away every sun bloom order
rather than learn the gap.

**🌠 Meteors.** After job 14, on about one night in three, a space rock lands on a random
square of the field (never the rover's start or a golden plant; one night in eight of those
it's a shower of three). A rock blocks the rover: a plain `for` loop that drives into one
bumps against it for the rest of the row. That's the point: a loop that counts needs an `if`
that looks. `look()` says `"rock"`, and `drill("east")` (the same word as on the planet)
cracks it and sells it for 3 times the farm's best crop. One rock in five has a 💎 gem
inside and pays 5 times that. A field never holds more than a fifth of its squares in rock,
and the first field (3 by 1) gets none.

**✨ Perfect days.** A day that picks 3 or more and wastes no tick (no bump at a fence or a
rock, nothing picked too early, nothing planted twice, no drill at nothing) pays 50% more.
A day that misses by 1 to 3 ticks says "So close!". The loops the early jobs show end with
an `east()` into the fence, so the first thing a student finds is that their own loop
wastes a tick. The page also shows a 🔥 count for picks in a row.

**🏆 Class record.** The bottom of the farm shows the class's best farm day and whose it
is. Beating it brings a toast, and when the record changes hands the class screen says so.

After the jobs, the card shows **📦 orders** from the space station ("12 × 🍓 Glowberry"),
one after another, for ever. Every third order brings a **🎁 crate** with something for the
yard that can't be bought (a frog, a dinosaur, a parked UFO, a dragon...). A student who
doesn't like an order presses **🔄 Different order**: it's free, **once a day** (by the
date on your laptop), so a hard order gets a real try. A sun bloom order asks for half as
many as other crops, since only half the field can grow them.

**🗓 Weekly quota.** Under the order sits one quota for the week: the crop that student has
picked least of, enough for a few good days. It can't be swapped. It pays 10 times the crops'
own pay and a 🎁 crate. A new one comes each Monday; one that wasn't filled is just gone.

**🏅 Goals.** From job 6, a **🏅 Goals** button lists 23 goals (pick 50 sun blooms, 15
perfect days, a giant pumpkin, 20 orders, 500 days...), each with a progress bar and a
coin prize paid the day it's reached. They never block anything.

**Upgrades that change the code, not just the numbers:**

- **🎃 Space pumpkins** (3,000 coins, after 10 🌻 picked). Ripe pumpkins filling a 2×2 or
  3×3 square join overnight into a giant that pays 8 or 27 pumpkins' worth. One pumpkin in
  five goes bad as it ripens: `crop()` says `"rotten"`, `look()` says `"rotten"`, and
  `harvest()` or `dig()` clears it (that tick isn't wasted). So the program has to replant gaps.
- **💧 Water tank** (5 levels). `water()` makes the plant under the rover grow 2 days that
  night. The tank waters 6 to 60 a day; watering nothing, a ripe plant or twice is a wasted tick.
- **🤖 More rovers**: a 2nd (6,000 coins, after 30 🌻 picked), a 3rd (50,000, after 100 🎃)
  and a 4th (250,000, after 30 💎). Helpers start in the other corners (bottom left, top
  right, bottom right). Once there's a second rover, the code box gets two tabs: **🚜 Your
  rover** and **🤖 Helpers**, a box of its own with a terminal look, so it's plainly a
  separate program. Every helper runs that program, a tick each in turn with the student's
  own rover, each with its own battery and the same number of lines of memory. `rover()`
  says which one is running it (1 is theirs, 2 to 4 helpers, and each rover on the field
  wears its number), so `if rover() == 3:` can send one rover to its own part of the field.
  An empty helper box offers **✍️ Start with this**: a short program where each helper farms
  its own row. A mistake in the helper code opens the Helpers tab and marks the line there.
  (A `def helper():` in the rover's own code still works, for farms that used that before.)
  With nothing for them to do, the helpers wait and the day says so. The class screen
  shows only the student's own rover.
- **⭐ Better crops.** Crop levels never run out: each level pays half the crop's pay more
  again. Each needs that crop picked (20, 60, 150, 400, 1,000, 2,500 ever, then 2.5 times
  more each time) as well as coins (4 times more each level after the 7th).
- **🧰 Tools.** 🍀 Lucky soil (a golden plant 1 in 12, down to 1 in 4), 📈 Market stall
  (the wanted crop pays 2× up to 6×), 🧲 Meteor magnet (a meteor up to every night) and
  ⛏ Better drill (a rock pays 3× up to 20× the best crop). From 3,000 up to 6,000,000 coins.
- **More crops.** 🌽 Rocket corn (120 coins: ripe the next day, pays 2), 🍇 Moon grapes
  (2,500, after 30 🍉: 4 days, but 2 days a night with another grape beside it, the opposite
  of sun blooms), 🥥 Nebula coconut (1,500,000, after 50 🍍) and 🌟 Star fruit (8,000,000,
  after 40 🥥).

**The shop** has a row of buttons at the top (🌾 Farm, 🧰 Tools, 🌱 Seeds, ⭐ Better crops,
🏡 Yard) that jump to each part, each with a count of what can be bought there now.

**🎯 Always a next thing.** From job 6, the bar under the field shows the cheapest thing in
the shop the student can't buy yet (coins, or crops still to pick), with a bar for how close
they are. Pressing it opens the shop. Since crop levels never end and 🏅 goals for coins,
days, giants, perfect days, rocks, orders and quotas double each time one is reached, there
is always one. Two more titles come late: 🌟 Star Farmer (15,000,000) and ♾️ Farmer Forever
(60,000,000), and two more yard things: 🏝️ your own island (10,000,000) and 🎆 fireworks
every night (25,000,000).

**Things to save up for, late on.** 🍍 Galaxy pineapple seeds (250,000 coins, after 25 💎
picked: 8 days to grow, pays 150), a 9 by 8 field (150,000), a 400-tick battery (250,000),
60 lines of memory (40,000), a 100-plant tank (120,000), ⭐ crop levels 6 and 7 (up to 4×
pay), yard things from a 🌋 pet volcano (800,000) up to 🌌 your own galaxy (5,000,000), and two
titles past Farm Legend: 🚀 Space Farmer (750,000 coins ever) and 🌌 Galaxy Farmer
(3,000,000). The 🏅 Goals board has goals for these too.

Some things in the shop need crops picked first (the shop shows a bar): the water tank
levels, the extra rovers, pumpkin and pineapple seeds, crop levels, and the top field,
battery and memory. It's what
gets a student growing a crop they'd rather skip.

**It stays fresh without you doing anything:**

- **📈 Wanted today.** One crop pays double each day, the same one for the whole class. It
  changes at midnight, so most lessons start with a reason to change the program.
- **Orders** ask for a crop the student may not be growing.
- **Things that are only in the shop for part of the year**: a turkey in November, a
  snowman and a twinkle tree in December, hearts in February, and so on. They appear and
  go by the date on your laptop. A student who buys one keeps it.
- **✨ Golden plants.** About one plant in twelve grows golden and pays five times over.
  It shows as soon as it's planted, so they can see it coming.

**The farm sends them back to the levels.** Every star a student has earned in the levels
makes their farm earn 1% more (**⭐ Star bonus**, at the top of the farm). 40 stars is
+40% on every day. Worth saying out loud.

**Showing off:** **👀 Visit** lists classmates' farms. A visit shows their field, their
yard and their rover in its garage look. It never shows their code or their coins. Clicking
a thing in a yard makes it say something. A title grows with the coins a farm has ever
earned: Sprout, Farm Hand, Farmer, Rancher, Tycoon, Farm Legend. Eight badges are earned on
the farm and show in the garage with the rest: 🌱 Green Wheels, 🚜 Automator (6 picked in a
day with a loop), ✨ Golden Touch, 💰 Money Bags, 🪨 Rock Breaker (drill a meteor), 💯
Perfect Day, 🎃 Giant Grower and 🤖 Teamwork (a day with two rovers).

**Keeping an eye on it:** under the switch, your page lists every farm: its day, the size
of its field, its best day, which job it's on, how many lines its program is and **which
ideas the program uses** (`for`, `if`, `def`, `while`, loops in loops, variables). A big
field with a program that uses nothing is a student pressing Run a lot: that works, slowly,
and is allowed, like brute force on the planet. 👀 Eyes up and the other messages reach the
farm page too, and minutes on the farm count as minutes played.

**When to use it:** it's a good last 15 minutes, or a place for a student who has finished
everything, or who is stuck and needs a win. It's built to be left on.

### Adding to the farm

Everything in it is a row in a table at the top of `planet_farm.py`. Restart the server
after a change.

- **A crop**: a row in `CROPS` with its icon, name, days to grow, pay and price. Students
  plant it by its key: `plant("corn")`.
- **Something for the yard**: a row in `DECOR` with an icon, a name and what it says when
  clicked. Give it a `cost` to sell it, or `"crate": True` to hide it in crates. `"from"`
  and `"until"` (month-day, like `"12-01"`) keep it in the shop for part of the year.
- **A bigger field, battery or memory**: one more entry at the end of `FIELDS`, `BATTERIES`
  or `MEMORIES`. Fields over 8 by 7 get small on a class laptop.
- **A job**: an entry in `JOBS` with what the card says, code to show (if any) and a check.
- **A goal**: a row in `GOALS` with the count it watches (`"picked:melon"`, `"perfects"`,
  `"drills"`, `"giants"`, `"orders"`, `"quotas"`, `"day"` or `"golden"`), how many, and a prize.
- **Crops before a buy**: `"needs"` on an `UPGRADES` row (by level), or `CROP_NEEDS` for seeds.

`test_farm.py` checks the tables (prices rise, every row is whole), that every job can be
done by typing what its card shows, and the rules above.

## 🎃 Halloween night: a limited-time event

Ten trick-or-treat levels (and four bonus ones) for the students **you** pick. Nobody sees them
until you invite them, so it works as a treat for students who are doing
well, while everyone else carries on with the main route.

**To send a student:** on `/planet/teacher` press **🎃 Invite** on their
card (or **🎃 Invite everyone** in the orange Halloween panel above the
crew). Within 15 seconds their screen shows an invitation with **🎃 Go
trick-or-treating!**; after that, the 🎃 candy counter at the top of their
screen takes them there. Press **🎃 Invited ✓** again to take an invitation
back. **Put it away** (or the 🎃 switch in ⚙ Settings) closes Halloween night
for everyone. Whatever students earned stays theirs; what they didn't earn
leaves the garage with it.

Every Halloween level is open from the start, so a student can play them in
any order and leave a hard one for later. **⏭ Skip for now** shows after 3
misses on a Halloween level.

**The new command:** `knock("north")` knocks on the door of the house next to
the rover, that way. A lit house 🏠 gives candy (2 to 5, a surprise each
time). A haunted house 🏚 says **BOO!** and the run ends. Ghosts 👻 float to
and fro across the road: they drift straight through a rover that waits,
but driving *into* one is a BOO too. `look()` says `"house"`, `"haunted"`,
`"ghost"` and `"candy"`, and `candy()` says how much is in the bag. Scouting
can knock too (🚪 then an arrow, or K then an arrow).

| Zone | Level | What it asks for |
|---|---|---|
| 🎃 Trick-or-Treat Street | H1 Knock Knock | `east(4)` and one `knock("north")`; the 🎃 star is a golden pumpkin off the route |
| | H2 Candy Lane | five houses in a row: a `for` loop; the 🍬 star picks up candy in the nooks under them |
| | H3 Both Sides | knock north *and* south at every stop; the 🧩 star puts the two knocks in a `def` (a 🎁 gift here) |
| | H4 Spooky House | one or two haunted houses, different for each student: `if look("north") == "house":` |
| | H5 Ghost Crossing | three ghosts cross the road, timed differently for each student: `while look("east") == "ghost": wait()` |
| 👻 Haunted Hollow | H6 Pumpkin Patch | a field of 31 candies: sweep it with a loop (a breather, and lots of candy) |
| | H7 Long Street | a street of a different length for everyone: `while look("east") != "rock":` with an `if` inside |
| | H8 Trick or Trick | houses both sides, some haunted: two `if`s, or one `def visit(way):` for the 🧩 star (a 🎁 gift here) |
| | H9 Ghost Parade | ghosts *and* haunted houses: wait, drive, check, knock |
| | H10 Haunted Mansion | every house is a ❓ mystery and 4 are haunted, **new ones every run**: only code that checks every house gets round |
| 🧙 Witch's Woods (bonus) | H11 Candy Count | knock every door, then `report(candy())`: each student's street gives a different total, so a classmate's number fails |
| | H12 Witch's Path | a winding path, different for everyone, with houses along it: a path-follower (`while not at_beacon():` with `if`/`else`) that knocks too |
| | H13 Ghost Walk | ghosts walk *along* the road, coming at the rover or floating away: the same wait-then-drive loop, now it really matters |
| | H14 Witch's Party | mystery houses both sides, 3 haunted, new every run, then `report(candy())`: a function, a loop and a sensor together |

The 🌍 star on H4, H5, H7 and H9 tries the same code on every classmate's
street, so a route timed by hand for one street doesn't get it. Worth asking
the class: "how did your code know that house was haunted?"

**What they win.** Every level has its three stars (counted on their own, so
the event never changes ranks or the class star meter). Candy fills the
**🍬 candy road** (press the candy counter): a witch hat at 10 candy, then
Candy Corn paint, a black cat, a candy trail, pumpkin wheels, Mummy paint,
spooky fog, the Graveyard map, and Vampire paint at 165 (finishing every
level always gets there, whatever streets a student was given). Candy counts the
best run on each level, and a run that ends in a BOO drops its bag, so
grinding doesn't help but careful code does. Halloween badges give more:
Knock Knock (a doorbell horn), Boo'd! for getting spooked (a scream horn:
the funny one everyone gets), Haunt Detector for checking `look()` against
`"house"` (Ghost costume paint), Ghost Dodger (Zombie shuffle dance), Say
Boo for `print("boo")` in a finished mission (a witch's cackle), Mansion
Master (a haunted top hat), Witch's Apprentice for the witch's party (a
bubbling cauldron pet) and, for every Halloween star, **Pumpkin King**:
the legendary Jack-o'-lantern paint. All of it is marked 🎃 in the garage,
which has a Halloween tab while the event is out.

On your page, invited students' cards show their Halloween levels and candy,
and a run on a Halloween level plays on the big screen like any other, with
its houses and ghosts.

## Zone by zone

Each zone has three hints on the **mission control radio** (📻), from a nudge to partial
code. `/planet/teacher` shows how many each student opened.

### 1 · Landing Site: no strange rule (learning to drive)
Normal ground, so Zone 2's surprise has something to compare against. It's
where students meet compass driving, samples and `look()`.
- **1A Touchdown**: collect three samples. `south(2) east() south() east(7) south() north(3) west()`
- **1B Crystal Steps**: eight samples on a diagonal. The brief shows a
  `for` loop that drives east 3 times; students put both steps inside it.
  (In the first lesson nobody used `for` here.) *Find the repeat* →
  ```python
  for i in range(8):
      east()
      south()
  ```
- **1C Rock Run** (per student): a sample waits in front of each rock, at
  distances that differ for everyone. The brief shows the east half of the
  loop. Drive until the next square is rock:
  ```python
  for i in range(4):
      while look("east") != "rock":
          east()
      while look("south") != "rock":
          south()
  ```
  A route counted off the map works too (every student who solved it in the
  first lesson did that), but it misses the 🌍 star, which tries the code on
  all 8 rock runs, and at 8 lines the ✂️ star too.

### 2 · Ice Field: one `east()` slides until something stops it
New: `x()`, `y()` and `report()`.
- **2A First Frost** 📡: how many squares does one `east()` slide? Each
  student's ice is a different length (5, 7, 8 or 9), so a neighbour's
  number is wrong, and the rover says so ("That's the number on someone
  else's planet"). The brief walks it through in numbered steps; `east()`
  then `report(` the slide `)` completes it, and the 🔢 star wants
  `before = x()`, `east()`, `report(x() - before)`.
- **2B Glacier**: the beacon is two squares away, behind a rock. It takes
  **six slides**, using rocks as brakes: `north() east() south() east() south() west()`.
  *Plan backwards from the beacon.*
- **2C Frozen Lake** (per student, 8 lakes of 7–8 slides). One line per
  slide reads like a plan; ask students to say each slide's brake rock.

### 3 · Wind Canyon: every N ticks a gust pushes a *driving* rover one square east
New: `tick()`. A rover that `wait()`s holds on. Rock to the east shelters it.
- **3A Canyon Floor** 📡: how many ticks apart are the gusts? Each
  student's gusts keep their own time (4, 6, 7 or 8), and the brief's
  numbered steps start with `south(16)`, which shows two pushes on every
  planet (at 6, pushes on ticks 6 and 12). The 🔢 answer drives until
  it's pushed off its column, then reports the tick:
  ```python
  while x() == 2:
      south()
  report(tick())
  ```
- **3B The Ledge**: craters along a long ledge, with gusts every 5 ticks
  for everyone. The brief says so, and lists the three steps of the method
  without the code. Wait out each gust:
  ```python
  def guard():
      if tick() % 5 == 4:
          wait()

  def go_south(n):
      for i in range(n):
          guard()
          south()
  ```
  (and `go_east(n)` the same way), then `go_south(6) go_east(5) go_south(6) go_east(4) go_south(5)`.
- **3C Gale Ridge** (per student): gusts every **4, 6, 7 or 9** ticks, on one
  of two ridges. The 3B program (5) fails on everyone's ridge. *Find your
  number, put it in one variable:* `GUST = 7` and `tick() % GUST == GUST - 1`.

### 4 · Crumbling Crust: ground cracks when you leave it; driving onto a crack = falling through
New: `samples_left()`, and `look()` says `"crack"`. The beacon won't open
until every sample is collected.
- **4A Thin Crust**: going into the pit and back out the same way falls.
  The pit is two wide: down one side, up the other.
  `east(4) south(3) east() north(3) east(3)`
- **4B Three Pits**: the same trick three times:
  ```python
  def pit():
      south(3)
      east()
      north(3)

  for i in range(3):
      east(4)
      pit()
  east(2)
  ```
- **4C Sample Field** (per student, 8 fields): a sample somewhere on every
  row. Driving round the edge comes back to the start and falls. Sweeping
  like mowing a lawn never crosses its own tracks:
  ```python
  while samples_left() > 0:
      while look("east") != "rock":
          east()
      south()
      while look("west") != "rock":
          west()
      south()
  ```

### 5 · Solar Valley: driving costs 1 battery a square; waiting is free; each tick in sunlight adds 2
New: `battery()` and `in_sun()`.
- **5A First Light** 📡: how much does one tick of `wait()` in the sun add? (2,
  the same for everyone, since the whole zone runs on it. The brief gives
  numbered steps.)
  The 🔢 answer: `east()`, `before = battery()`, `wait()`, `report(battery() - before)`.
- **5B Shadow Steps**: charge on each sunny corner, just enough for the next
  stretch:
  ```python
  def charge_to(n):
      while battery() < n:
          wait()

  east(12)
  charge_to(5)
  south(5)
  charge_to(16)
  west(16)
  charge_to(5)
  south(5)
  charge_to(20)
  east(20)
  ```
- **5C Moving Shadows** (per student): a band of sunlight travels down the
  valley at a different speed on each planet. One charge stop is never
  enough. The neat answer rides with the light:
  ```python
  while not at_beacon():
      if in_sun() and battery() < 90:
          wait()
      else:
          east()
  ```

### 6 · Portal Fields: pads teleport you to their partner
Some pads only send one way, and some send nowhere. The telemetry gives the
x and y of both pads, and pointing at any square shows its x and y.
`look()` says `"pad"`.
- **6A The Pads**: one of three pads crosses the wall.
  `east(2) south(2) north(2) east(2)`
- **6B Relay**: two portals in a chain. `east(3) south(2) east(2) north(2) east()`
  (the ⚡ star wants a quicker pad: 8 ticks).
- **6C Portal Maze** (per student, 8 wirings, 2–3 trips each). Students
  should write down each pad's destination, then write one function per
  trip.

### 7 · Signal Plains: no strange rule (the ramp to Uncharted)
Calm ground, so the only new thing is steering. New: `beacon_x()` and
`beacon_y()`, the beacon's column and row. Each site takes one of
Uncharted's ideas at a time.
- **7A Homing Signal**: 📡 how many squares east of the lander is the
  beacon? Each student's beacon is a different distance away (9, 11, 14 or
  16), and the brief gives numbered steps. `report(beacon_x() - x())`.
- **7B Open Plain** (per student, 8 plains, the beacon in a different
  direction on each). Nothing is in the way, so comparing is enough:
  ```python
  while x() < beacon_x():
      east()
  while x() > beacon_x():
      west()
  while y() < beacon_y():
      south()
  while y() > beacon_y():
      north()
  ```
- **7C Rocky Plain** (per student, 8 wide fields of rock ridges and
  crater lines). Only drive a way that's `safe()`, and step south or north
  when no good way is: Uncharted's program without the gusts and charging.
  7B's code, or leaving out the crater check or the going round, fails on
  every field.

On 7B and 7C the 🌍 star runs the code on all 8 plains, and the telemetry
says how many it reached ("1 of the 8 plains (7 stopped short)"), so a
counted route gets the mission but not the star.

### 8 · Crater Hops: a new trick, not a new rule
The rover can jump: `jump("east")` leaps two squares in one tick, right over
whatever is in between (a crater, a rock, a sample it doesn't pick up). It
needs ground to land on: it can't land on rock (the telemetry says so), and
landing in a crater is still a fall. The replay shows the rover up in the
air, with a 🦘 on the timeline.
- **8A The Trench**: a crater trench from wall to wall.
  `east(4) jump("east") east(2)`. The ⚡ star wants 4 ticks:
  `for i in range(4): jump("east")`, jumping all the way.
- **8B Stepping Stones**: five walls, craters and rock in turn, three
  squares apart. `for i in range(5): east() jump("east")` then `east()`.
  The 🧩 star wants it as a function.
- **8C Crater Field** (per student, 8 fields of walls and trenches). Let
  `look()` decide:
  ```python
  while not at_beacon():
      if look("east") == "crater" or look("east") == "rock":
          jump("east")
      else:
          east()
  ```
  The trap: `if look("east") != "ground"` also jumps when the next square
  is the **beacon**, and sails right over it.

Uncharted has `jump()` too: jumping over a rock is another way round it.

### Zones 9 to 15: one new thing each, told and drawn
These four zones don't hide anything. Each brings one new thing, and the map
draws it, a line under the goals names it ("🛤 belt: carries you the way its
arrows point"), and the zone's first site opens with a **🆕 card** that says
what it does and gives a line to try. Each zone has **four** sites, in
smaller steps than before:

| Site | Job |
|---|---|
| **A · Try it** | The new thing once, in 1–3 lines. The brief shows the line. |
| **B · Use it** | A few times, with a choice to make. |
| **C · Loop it** | The same step repeats, so a loop or a `def` earns ✂️. |
| **D · Your planet** | Per student (8 versions) and the last zone's program fails here. |

There are no 📡 field measurements in these zones.

#### 9 · Conveyor Works: belts carry the rover the way their arrows point
Belts (`> < ^ v` on the map, drawn as rolling chevrons) carry the rover to the
square after the last arrow, round corners too, all in one tick. `look()`
says `"belt"`.
- **9A First Ride**: `east(2)`, and the belt does the rest, round two corners.
- **9B Two Belts**: one belt carries you to the field, the other into a
  crater. `west() north() east(3) south(2) east(2)`
- **9C Belt Steps**: 1B's loop again (`for i in range(5): east() south()`),
  with belts doing the long part. The 🧩 star wants it as a function.
- **9D Cross Belts** (per student): belts cross the lane and run into
  craters. 8C's program with `"belt"` added to the jump test.

#### 10 · The Quarry: `drill("east")` turns the next rock into ground
Each site has a few drills (the ⛏ gauge, `drills_left()`). Drilling ground
costs a tick but no drill.
- **10A First Drill**: `east(3) drill("east") east(5)`
- **10B Drill or Go Round**: three walls, 2 drills; the middle wall has a gap.
  Drilling it leaves you one short at the last wall.
- **10C Tunnel**: `for i in range(6): drill("east") east(2)`. ⛏ star: 2 drills to spare.
- **10D Your Quarry** (per student): rock walls two thick (too thick to jump)
  and crater trenches (can't be drilled):
  ```python
  while not at_beacon():
      if look("east") == "rock":
          drill("east")
      elif look("east") == "crater":
          jump("east")
      else:
          east()
  ```

#### 11 · Gate Station: keys open gates
Driving over a 🔑 picks it up; driving into a 🚪 with a key opens it (and
uses the key). Without one, the gate stops the rover like rock, and nothing
can jump a gate. New: `has_key()`, `key_x()`, `key_y()`.
- **11A The Gate**: `east(9)` picks up the key on the way.
- **11B Key First**: `north(2) east(2) south(2) east(7)`
- **11C Three Rooms**: one `def room():` (step in, up for the key, back,
  through the gate) called three times.
- **11D Your Key** (per student): Signal Plains' steering twice, as one function:
  ```python
  def go_to(tx, ty):
      while x() < tx:
          east()
      while x() > tx:
          west()
      while y() < ty:
          south()
      while y() > ty:
          north()

  go_to(key_x(), key_y())
  go_to(beacon_x(), beacon_y())
  ```

#### 12 · Flag Relay: flags count only in order
The beacon needs every flag first. Driving over a later flag is harmless
(the telemetry says which one comes first). New: `next_x()` and `next_y()`
(the next flag, or the beacon once every flag is done) and `flags_left()`.
- **12A First Flags**: `east(9) south(2)`
- **12B Zig-Zag**: four flags out of order across the field, by hand.
- **12C Long Relay**: seven flags. `go_to()` from 11D in a loop is 11 lines,
  where steering by hand is 16:
  `while not at_beacon(): go_to(next_x(), next_y())`
- **12D Your Relay** (per student, rock in the way): 7C's program with
  `next_x()` and `next_y()` in place of the beacon's. That's most of
  Uncharted's program.

#### 13 · Boulder Yard: drive into a boulder to push it
A boulder (🪨, `look()` says `"boulder"`) moves one square when the rover
drives into it, unless something is behind it. Pushed into a crater, it fills
it in. A jump can't land on one.
- **13A First Push**: `east(8)` pushes it into the trench and drives on.
- **13B Push South**: a trench two deep, too far to jump. Get above the
  boulder: `east(3) south(3) jump("south")`.
- **13C Boulder Steps**: `for i in range(4): east(2) jump("east")`, then
  `east()`. The 🧩 star wants it as a function.
- **13D Your Boulders** (per student): wide trenches with a boulder, narrow
  ones without. Crater Hops' loop, since driving pushes:
  `if look("east") == "crater": jump("east") else: east()`. Jumping at
  anything that isn't ground jumps the boulder into the trench.

#### 14 · Laser Range: `distance("east")` measures how far the rover can drive
`distance(way)` counts the squares up to rock, a crater, a boulder or a gate.
Every drive's number can come from it: the 🔢 star wants **no typed-in
numbers** in the drives. The replay shows the beam.
- **14A First Laser**: `east(distance("east"))`.
- **14B Crater Edge**: `while not at_beacon(): east(distance("east")) jump("east")`
- **14C Laser Steps**: each sample is one square short of the rock:
  `for i in range(3): east(distance("east") - 1) south(distance("south") - 1)`.
  1C's while loops overshoot every sample.
- **14D Your Range** (per student): 14B's loop on every field.

#### 15 · Cargo Run: three samples at a time, brought home to 📦
The rover starts at home. Samples go in the cargo bay (`cargo()`, 3 at most);
with a full bay the rover drives over a sample and leaves it. Driving onto
home unloads. New: `cargo()`, `home_x()`, `home_y()`, and `sample_x()`,
`sample_y()` (the nearest sample).
- **15A First Load**: `east(7) west(7)`
- **15B Two Trips**: one row out and back, then the other: 6 drives.
- **15C Shuttle**: each trip goes one row further, so the loop's `i` does it:
  `for i in range(4): south(i) east(6) west(6) north(i)`. The 🧩 star wants
  `def trip(n)`.
- **15D Your Cargo** (per student): `go_to()` from 11D, and a decision each trip:
  ```python
  while True:
      if cargo() == 3 or samples_left() == 0:
          go_to(home_x(), home_y())
      else:
          go_to(sample_x(), sample_y())
  ```

#### The mixes: 8D and 9E to 15E
The last site of Zones 8 to 15 mixes that zone's new thing with one or two
from before, on a small planet with **more than one way through**. Any way
completes the mission; the challenge star picks out one of them, so it's a
good moment to ask "who got there a different way?"
- **8D Hop or Pad**: hop the three trenches, or the pad round them
  (`south(3) north() west()`, the ⚡ star).
- **9E Belt and Hop**: ride the belt and hop the trench (⚡), or drive round.
- **10E Through or Round**: drill the wall, or ride the belt round it and keep
  the drill (⛏ star): `south(3) north(2)`.
- **11E Two Ways In**: drill into the box, or fetch the key for the gate and
  keep the drill (⛏). Jumping the wall works too.
- **12E Flag Express**: after flag 2, the belt carries the rover to flag 3 (⚡).
- **13E Bridge or Tunnel**: push the boulder in and jump (⚡), or drill the two
  rocks under the trench.
- **14E Laser Locks**: key, gate, trench. Counting works; the 🔢 star wants
  `distance()`.
- **15E Express Delivery**: the belt along the bottom brings the rover home (⚡).

Students who had already passed one of these sites before it was added aren't
sent back for it: it opens for them, but they carry on where they were.

#### 16 · Grand Tour: everything at once
Nothing new: every site mixes several things from Zones 9 to 15, so the
work is planning and telling squares apart.
- **16A Locked Workshop**: drill into the key room (1 drill), pick up the
  key, then ride the one-way belt down to the gate:
  `east(3) drill("east") east(6) south(2) west(8)`. Riding the belt without
  the key strands the rover by a locked gate. The 💎 is on the other way
  onto the belt (`east(10)`).
- **16B Bridge Builder**: flags 1 to 3, a trench two wide, and two boulders.
  Only the one in the wall's gap can reach the trench (the other jams against
  rock). Push it in, then jump the other half: 9 drives by hand.
- **16C Supply Line**: Cargo Run's shuttle, but every row has a crater in a
  different place, so `distance()` finds it and `jump()` crosses it, both ways.
  The 🔢 star wants no typed-in numbers:
  ```python
  for i in range(4):
      south(i)
      east(distance("east"))
      jump("east")
      east(distance("east"))
      west(distance("west"))
      jump("west")
      west(distance("west"))
      north(i)
  ```
- **16D Your Expedition** (per student): two-thick rock, a crater trench, a
  belt into a crater, a boulder before a wide trench and a gate with its key
  on the way, in a different order on every planet. 9D's, 10D's, 13D's and
  14D's programs all miss; one loop that tells the squares apart reaches it:
  ```python
  while not at_beacon():
      if look("east") == "rock":
          drill("east")
      elif look("east") == "crater" or look("east") == "belt":
          jump("east")
      else:
          east()
  ```

### Uncharted: the finale
Every run lands on **the same 5 planets** (they used to be new random ones
every run, which was too hard). Five different planets still mean a list of
moves can't work: the program has to sense and decide. Students see the
first planet before they run, and all five after the first run. New:
`gust_in()` (ticks until the next gust). Rock
ridges, crater lines, ice, wind and sunlight are all there, the lander
sits in sunshine with too little battery to cross, and craters lie round
the beacon. The program below reaches all five. Scored on planets reached,
then ticks.

The idea is **compare coordinates**: if `x()` is less than `beacon_x()`,
the beacon is to the east. Go that way if it's safe, otherwise try another.
```python
def safe(way):
    return look(way) != "rock" and look(way) != "crater"

def ready():
    if gust_in() == 1:
        wait()
    if in_sun() and battery() < 30:
        while battery() < 80:
            wait()

while not at_beacon():
    ready()
    if x() < beacon_x() and safe("east"):
        east()
    elif y() < beacon_y() and safe("south"):
        south()
    elif x() > beacon_x() and safe("west"):
        west()
    elif y() > beacon_y() and safe("north"):
        north()
    elif safe("south"):
        south()
    else:
        north()
```
Students arrive with 7C's program, which already compares, checks
`safe()` and goes round. On these five planets it reaches **2**, so the
first star comes on the first run. Waiting out the gusts and charging in
the sun win the rest, and `test_planet.py` checks that leaving out any idea
(sun, wind, craters, going round) loses a planet.

**Discussion:** "Your rover ran flat by the lander. Why? What did it need to
check before it set off?"

## Nobody stays stuck: the help, in the order it comes

Every level has a way on, and each step does a little more of the work:

| When | What the student gets |
|---|---|
| Every miss | What happened and where, then one thing to try (👉). **Show me** rings the spot. |
| The same code sent again | "Same code, same trip": the replay, and nothing new is sent. |
| 1 miss (easy mode, before Solar Valley) or 3 misses | **🕹 Try it by hand**, and 📋 Use as code turns the drive into code. |
| 2 misses | The 📻 button glows: **Get a hint**. |
| 3 misses (easy mode) or 8 | **🙋 Ask Ada**: up to two classmates who cleared it today. |
| 5 misses (easy mode) or 10, and 90 seconds | **🙌 Build it together**: the level's answer, a line at a time, typed in. First star only. |
| 6 misses (easy mode) or 20 | **⏭ Skip for now** on the main route (after 3 on Star Voyage and Halloween, where everything is open anyway). |
| 75 seconds without a key or click | The ways forward come up without a miss. |

🙌 Build it together uses each level's reference program, the same one the tests run on
every student's planet, so it always works. The four levels whose planets differ too
much for one program get their own answer worked out (P59, 2C, 3C, 6C). The numbers are
at the top of the help code in `server.py` (`TOGETHER_AFTER`, `EASY_TOGETHER_AFTER`,
`TOGETHER_WAIT`), and the words for each kind of line are in `planet.py` (`line_notes`).
`python3 -m unittest test_stuck` checks that every level's answer wins on every planet,
that every line of every answer has words, and that the build earns one star.

## What's checked automatically

`python3 -m unittest test_planet` proves every claim above. For each site
the reference program clears every planet, the obvious program from before
fails, and on per-student sites one student's route fails on the other
students' planets. It also checks that the opening sites are open ground,
not corridors, and that the maze game's commands explain what to use instead.
