# Project 100: progress log

Kept up to date after every test round (newest round first under "Recent tests"). Engine details live in
engine/API.md, content rules in docs/style-guide.md, the run phases in CLAUDE.md.

## What is built

- **make.py**: one command per channel. The phases are:
  - CREATE (Claude)
  - **SCRIPT STAGE** (engine/script_gate.py, from script.json alone, before any staging or render): repeats +
    similarity (REWRITE), show rules (REWRITE-SHOW), description vs scenes (REWRITE-DESC), safety (SCRIPTFIX), max 2
    each. A script that still fails is refused: status.json state `script_rejected`, nothing rendered
  - **STAGING** (Blender, nothing rendered), then REWRITE-STAGE (max 2)
  - BUILD, then review, then FIX rounds (max 2)
  - verification gate, then ready/ or needs_review/

  Waits out Claude usage limits. Frame-cache cleanup after each video: a ready video's cache is deleted, needs_review
  caches are kept 3 days, and the total cache is capped at 20 GB.
- **News + football** (2D motion graphics, Premiere with an FFmpeg backup): roundup + Shorts from RSS, fact checks
  against the sources.
- **Kids (kids-cartoon, kids-education)**: STORY_ADVENTURE vertical Shorts (45-60 s, 1080x1920) rendered in Blender
  with a 2D backup per scene.
  - Hosts: Bibi and Hoot. Recurring friends. Grown-ups go along on outings.
  - Audio: -14 LUFS / -1 dBTP.
  - Captions in 2-6 word phrases, placed off the faces.
  - **Topic plan** (content/topic_plan.json, 30 entries per kids channel): make.py takes the next unused entry and
    marks it used. `python3 make.py --plan <channel>` shows the next 10. Cake / birthday at most 1 in 10.
- **Horror**: Blender 3D + teaser Short.
- **Fast fix rounds**:
  - Each scene's Blender cache is keyed only on its own inputs and the add-ons it uses, so a FIX re-renders only the
    scenes that changed.
  - The vision-check answers are cached on the scene's inputs, so unchanged scenes are not asked again.
- **Staging precheck** (Blender, before any frame is rendered). It measures every shot from the camera with rays:
  - characters ≥ 70 % visible
  - things ≥ 50 %
  - the host's face ≥ 85 %
  - the acting paw in frame, uncovered and within reach of its thing
  - the key pose held ≥ 0.5 s

  It fixes what it can, logged in precheck_log.json and status.json `staging_precheck`:
  - moves a friend or thing aside
  - sends a walking friend ahead of the host
  - shortens the host's walk
  - brings a thing forward
  - hides a small set piece in front of the camera
  - widens the shot

  It runs up to 3 rounds. A scene it still cannot fix goes back to Claude (REWRITE-STAGE) before the render.
  It also checks that a counting card's number is at least 7 % of the frame height and fully in frame (fix: a
  bigger card, closer to the host).
- **Kid actions** (each confirmed with a test render, Bibi and Hoot):
  - knock: turns to a `kid_door` (new prop, 3D + 2D) and taps it 3 times; the door shakes; a soft knock sound is
    added automatically. The door can also swing open (`open_at`).
  - giggle / laugh: body bounce, happy face, giggle sound added automatically.
  - smile: a runtime grin mouth (added under the nose / beak, the .blend files are untouched) grows from a closed
    mouth to a big open grin and the cheeks round up. Grown-ups have a `smile` move too.
  - wave (now clearly raised in a vertical frame), nod, clap (now smiling).
  - hug: steps into the friend beside the host; a grown-up hugs back (her arm round the child's shoulders).
  - give / bring: the thing in the paw (story_item `place: hand`) follows the paw frame by frame, then visibly moves
    over to the friend beside the host; bring walks it over first. The hand-over spot is set by the engine.
- **Counting built by code** (engine/counting.py): a scene writes `"count": {"n": 7, "thing": "duck"}` and the
  engine places the card: the big number (a proper "1" in 10-20) and exactly n things in even rows (≤ 5 wide), on a
  white card beside the host on the side with room. Things: apple, ball, balloon, block, cookie, duck, fish, flower,
  heart, star.

## Checks (where they run)

| check | module | when | on failure |
|---|---|---|---|
| story ledger (no repeated story) | engine/history.py | script stage | REWRITE |
| **similarity 0-100** vs the last 10 videos (topic 30, ending 20, mystery 15, locations 15, characters 10, hook 5, host 5; over 54 fails), cake limit, plan followed; in status.json `similarity` | engine/similarity.py, topic_plan.py | script stage | REWRITE |
| **description vs scenes**: title, hook, caption, description (Haiku) and each scene's "visual" line (code) | engine/story_verify.py, story_rules.py `visual_check` | script stage | REWRITE-DESC / REWRITE-SHOW |
| show, don't tell; visible action; narrator; metadata | engine/story_rules.py | before any render | REWRITE-SHOW |
| **engine capabilities**: actions, props, IN_PAW things never on the floor, friends' moves, things that open | engine/capabilities.py (list auto-written into API.md) | before any render | REWRITE-SHOW |
| **natural narration**: a name ≤ once per 3 lines, ≤ 2 lines in a row with the same opener | engine/narration_check.py | before any render | REWRITE-SHOW |
| **letters and sounds**: example words start with the letter + sound (hard C ≠ circle/city), the same spoken sound, the letter on screen | engine/narration_check.py | before any render | REWRITE-SHOW |
| **counting**: spoken numbers = the card = what is on stage; "N things" matches; counting aloud ends on n; no hand-placed count cards | engine/counting.py | before any render | REWRITE-SHOW |
| **words the stage must show**: every action, feeling and event a line names (knock, giggle, smile, wave, hug, give/bring, wag, fly, sad, swim...) has the host action / friend move that shows it; logic slips ("brought" when it already stands there, "arrives" when it was there) | engine/capabilities.py `event_check` | before any render | REWRITE-SHOW |
| child safety / continuity (Haiku) | engine/story_verify.py | script stage | SCRIPTFIX |
| staging precheck (visibility, reach, 0.5 s hold) | engine/blender_render.py | STAGING pass + every render | auto-fix, then REWRITE-STAGE |
| framing, captions, pauses, shots ≤ 5 s, loudness, length | engine/review.py, style_check.py | after the build | FIX |
| per-scene vision check (is every named thing/action visible?) | engine/style_check.py | after the build | FIX |
| verification gate | engine/story_verify.py | finish | ready/ or needs_review/ |

## Recent tests

### 2026-12-19 round 5: similarity + description checks before any render, the topic plan
Tested without a render: the two known repeats (education 12-19/video3, cartoon 12-19/video2) score 69 and 58 and are
refused; the approved video7 passes both the score (46) and the judge. A script that keeps failing (simulated Claude)
got 2 REWRITEs, then was refused with no staging or build, and its plan entry was freed.

| video (both needs_review) | plan entry | length | loudness | time (renders) | Claude calls | cost | similarity | script stage caught | staging, first pass |
|---|---|---|---|---|---|---|---|---|---|
| kids-education/video4 "Red Door Surprise! Hoot Finds Red Things" | ke-01 the colour red | 52.6 s | -14.5 / -1.7 | 28.1 min (13.9) | 46 | $2.31 | 28 (judge 4/10) | nothing | 11 of 14 scenes sent back |
| kids-cartoon/video4 "Bibi and the Tiny Garden Door" | kc-01 the key that fits one little door | 48.8 s | -14.2 / -1.4 | 35.9 min (14.7) | 69 | $3.59 | 34 (judge 5/10) | 5 refusals: lesson not shown, 6/10 repeat of "Star Key Surprise", 12 show faults, book continuity, description (key never tried on the jar) | 8 of 14 sent back, 2 auto-fixed |

- Neither failed the gate for similarity or for its description.
- Education failed on: the "red" sock drawn pink (scenes 1, 2; scene 4 "not visible"), run (3) and hop (7) not readable.
- Cartoon failed on: scenes 4 and 8 in 2D (Mama hides Bibi in a hand-in-hand walk); open_lid (2), hold_up (6), tiptoe (9),
  hug (13) not readable; a caption over the face (2).
- Fixed after the runs, checked by a test still, **not by a new video**: the reds of odd_sock, kid_door and thirsty_flower
  are now clearly red (3D; the 2D colours were changed to match, not rendered).
- Fixed before the runs: the picnic blanket was 1.5 m wide and made the host 27 % of the frame; now 0.74 m. A full shot
  stages; a medium shot still fails at 36 %, so CLAUDE.md asks for full or close.
- Cache: neither video reached ready/, so both caches are kept 3 days; the 20 GB cap routine freed 7.1 GB of older caches.

### 2026-12-19 round 4: the owner's review of video7 (story logic, size, edges, captions, read, walk, hug)
**Owner:** kids-education video7 "Magic Words!" approved (output/2026-12-18/exec_2251/ready/kids-education/video7_main,
not modified). The owner's 9 notes are now in the pipeline:
  1. **Story payoff** (`story_rules.payoff_check`): a key must later open something on stage ("the key opens the
     box"); a note / map / clue is read or its message said; a gift is opened or given. Flags video7's key.
  2. **Hook answered** (`story_rules.hook_answer_check`): the last 3 scenes come back to what the hook asks about,
     show it, and answer it (who -> a name, where -> a place, how many -> a number). Flags video7's note.
  3. **Size** (`blender_render._size_pass` + precheck): a medium shot zooms until the host is 45-60 % of the frame
     height (as far as the group fits); a wide / full shot keeps every named character >= 20 %. The precheck brings
     friends / things nearer (down to 0.33 m) and fails a medium under 40 % (36 % with a friend beside: the 9:16 width
     limit), a wide under 18 %. In the final render a size shortfall is a warning, never a 2D fallback. A friend that
     walks in (`*_in`) is framed from its arrival (the add-on docstring's "arrives by N s"), so the camera no longer
     widens for its path. Re-staging video7: medium hosts 30-39 % -> 38-48 %, Biscuit at 37 s 10 % -> 21 %.
  4. **Edges**: the host keeps 6 % from the side edges in every shot, close-ups too (solver + precheck, fix: wider).
  5. **No transition before 3.2 s** (`build.NO_DIP_BEFORE`): straight cuts under the hook title.
  6. **Captions**: no break after a small word (`build.WEAK_END`: the, a, is, named...); one size (0.8) all video:
     a phrase too long is split, not shrunk. The review checks both (video7 had "named |", "the |" and 4 sizes).
  7. **Promises** (`story_rules.promise_check` + the Haiku script check): caption / description name only what is
     shown; "a box of X" needs contents X. "toys" now shows 4 toys (story_item + toybox).
  8. **Read**: both paws hold the note (hanging from the paws, 1.2x) / book in front of the chest, facing the camera,
     head tipped down; the face stays clear (precheck). Test-rendered with Bibi (heart note) and Hoot (note, book).
  9. **Walk**: a walk without "to" crosses up to 1.2 m over the whole scene; with "to" the host turns toward it;
     close / medium / full shots follow 60 % of the travel, a wide shot lets the host cross; any walking shot > 3 s
     is cut in two (`build.split_walk_shots`, also counted by the review). Test-rendered with Bibi and Hoot.
- Also fixed after the test runs: **hug with a small friend** (frog, duck, puppy) is now a bend-down hug, arms round
  it (test-rendered Bibi + frog, Hoot + puppy; cartoon video3's two hugs passed the vision check); **ledger REWRITE
  keeps the requested topic** (the first counting run turned into a star lesson); FIX notes like "not re-rendered
  yet" no longer fail the gate; the review's framing check skips a friend's walk-in.

**Test videos (all needs_review; folders under output/2026-12-19/):**

| video | length | loudness | time | Claude calls | cost | staging (fixed / failed) | why needs_review |
|---|---|---|---|---|---|---|---|
| kids-education/video1 "Who Gets the Star Toybox?" | 46.9 s | -14.2 / -1.8 | 26.9 min | 39 | $3.25 | 8 / 0 | topic drifted (counting -> stars, fixed since); variety repeats video7 |
| kids-education/video2 "Fast or Slow?" | 52.3 s | -14.3 / -1.7 | 25.9 min | 41 | $2.84 | 6 / 1 | scene 12 in 2D by the size rule (now a warning) |
| kids-education/video3 "Five Apples! Count 1 to 5" | 53.1 s | -14.2 / -1.7 | 20.3 min | 27 | $2.49 | 0 / 0 | ledger 7/10 vs "Ten Ducks" (same Hoot, count-to-N, cake ending); caption claims more than shown |
| kids-cartoon/video1 "Green Friend Note" | 50.0 s | -14.2 / -1.5 | 24.1 min | 33 | $2.61 | 0 / 0 | hug with the frog not visible (fixed since) |
| kids-cartoon/video2 "Bibi and Nim's Star Note" | 50.4 s | -14.2 / -1.8 | 237.6 min (207.7 usage-limit wait) | 36 | $3.82 | 2 / 0 | passed every automated check; ledger 7/10 vs video1 (same topic given twice); scene 3 visual names an unstaged note |
| kids-cartoon/video3 "Bibi's Heart Book Surprise" | 49.9 s | -14.4 / -1.4 | 18.8 min | 31 | $1.37 | 2 / 0 | read OK (scenes 3-4), walk OK (5, 8), hug OK (11, 13); failed: scene 7 pat_dry with no towel, scene 14 read (book small in a two-shot), scene 9 duck walk-in counted as cut (review fixed since), a 3.3 s full shot |

Cache: no video reached ready/, so no cleanup ran (needs_review caches are kept 3 days).

### 2026-12-18 round 3: counting by code, kid actions, the "words the stage must show" check
**kids-education video7 "Magic Words! Hoot and Biscuit Say Please" → ready/, approved by owner** (the first kids
video to pass every check and the owner's frame-by-frame review)
  - output/2026-12-18/exec_2251/ready/kids-education/video7_main
  - 48.9 s, -14.3 LUFS / -1.7 dBTP, 19.3 min, $1.79, 27 Claude calls (CREATE 1, checks 4, REWRITE 1, vision 19,
    FIX 2)
  - A manners story (not a counting lesson). It used the new give: the key moves from Hoot's paw to Biscuit.
  - Scene vision: every named thing and every action visible in all 14 scenes.
  - Staging: 14/14 staged, none failed. Frame cache deleted after ready (3.29 GB freed).

**kids-cartoon video4 "Bibi's Secret Thank-You Cake" → needs_review**
  - output/2026-12-18/exec_2310/needs_review/kids-cartoon/video4_main
  - 47.7 s, -14.3 LUFS / -1.5 dBTP, 22.6 min, $1.79, 37 Claude calls (CREATE 1, checks 4, REWRITE 1,
    REWRITE-STAGE 1, vision 28, FIX 2)
  - Staging: scene 2 failed once (the note 4 % visible behind Bibi), REWRITE-STAGE fixed it; the precheck fixed
    scenes 10 and 11 (Mama covering the note / Bibi).
  - Why needs_review:
    - Scene 11 "Bibi hugs her tight": the hug read as standing together. **Fixed after the run**: a grown-up now
      hugs back (arm round the child's shoulders) and a hug may overlap more in the precheck; test-rendered with
      Mama and Grandpa Owl.
    - Scene 2: "read" not visible; the note held low, its heart small (old problem: a held note is not lifted to
      the face).
    - Scene 3: "walk" not visible in a full shot (old problem: walking in place), and that full shot ran 4.4 s.
  - Bug found: status.json counted every scene as "fixed by the precheck" when the real build reused a passing
    staging (13/13 shown, really 2). Fixed: only a scene with a failed round counts as fixed.

**Checks on the earlier scripts** (all 2026-12-18 kids scripts): the new checks flag exactly the known problems:
video6's hand-placed count cards and "six, seven" with one duck (17 issues), the cake "brought" when it already
stood there, video3's knock / giggle / waves with no way to show them, "Mama smiles" without a move. No false
alarms on the other scripts after two fixes (counting things already on stage, e.g. 3 toys; a round cake is not one
of "three circles").

### 2026-12-18 round 2: the first runs with the capability, narration, letter-sound and STAGING checks
**kids-cartoon video3 "Bibi and Button's Soft Knock Hello" → needs_review**
- 51.1 s, -14.4 LUFS / -1.5 dBTP, 19.9 min, $1.40.
- 30 Claude calls: CREATE 1, checks 4, SCRIPTFIX 1, REWRITE-STAGE 1, vision 21, FIX 2.
- Folder: output/2026-12-18/exec_2030/needs_review/kids-cartoon.
- The script passed the capability/narration checks first time.
- Staging pass: scene 9 could not be staged (the note 4 % visible, behind Bibi). It went back to Claude
  (REWRITE-STAGE), and the second staging pass had 14/14 OK. **The automatic rewrite path works.**
- Final build: 13 scenes in 3D, 10 fixed before the render, 3 passed first time.
- Failed:
  - Scene 8 rendered in 2D ("blender failed: exit 0"). Three causes, all fixed since:
    - A FIX round changed scene 8 after the staging pass, and changed scenes were not staged again.
      Now make.py stages again after every FIX.
    - The reach fix stopped at 0.28 m sideways, with the note still 0.23 m from the paw. Now it puts the thing where
      the paw is (and a low pick_up from a table goes to the floor). Re-staged: fixed in 2 rounds.
    - An empty fix was retried, and the failure was reported as "exit 0". Now it fails with the real problem.
  - Scene 2: the tiptoe was not readable (Bibi is already at the jar), and the wide shot ran 3.2 s.
  - Scenes 12 and 13: "knock, knock" and "giggles" are said, but there is no knock action or door.

**kids-education video6 "Ten Ducks! Count 1 to 10 with Professor Hoot" → needs_review**
- 55.1 s, -14.4 LUFS / -1.7 dBTP, 25.7 min, $1.43.
- 41 Claude calls: CREATE 1, checks 4, SCRIPTFIX 1, vision 33, FIX 2.
- Folder: output/2026-12-18/exec_2004/needs_review/kids-education.
- The script passed the new checks first time. Staging: 14/14 OK, with 3 scenes fixed by the precheck. No 2D
  fallbacks.
- Vision: every named thing and action readable in 13 of 14 scenes.
- Failed:
  - **Counting consistency** (no check covers it yet): ducks are counted while the count card shows apples
    (scenes 2 and 8), and "six, seven" is said with one duck shown.
  - Scene 14: the "10" is small and far away.
  - Scene 12: "a duck brought a cake", but the cake is already there.
  - Dot is in `shows` but never named.
- A false alarm in the vision check: a second duckling was called "unscripted" although the script has two ducks.

### 2026-12-18 kids-cartoon video2 "Bibi and Buzzy's Flower Hunt" → needs_review
- Run on the code from before the capability, narration and STAGING checks.
- 58.4 s, -14.2 LUFS / -1.5 dBTP, 88.2 min in all, $2.86.
- 39 Claude calls: CREATE 1, checks 5, REWRITE 2, SCRIPTFIX 1, vision 28, FIX 2.
- Folder: output/2026-12-18/exec_1515/needs_review/kids-cartoon.
- Precheck:
  - Final build: 14 checked, 12 passed first time, 2 fixed before the render (scenes 5 and 8: Buzzy hidden behind
    Mama / Bibi; moved aside, and the walk was shortened).
  - First build: scenes 3 and 6 went to 2D, "host 0 % visible (covered by scenery)". The close quick_zoom in the park
    and pond flew into a set piece, and the precheck had no fix for scenery.
  - Fixed since: the shot is widened (or a small set piece hidden). Re-staged with the old stages, both scenes are now
    fixed in one round.
- Failed:
  - Vision check: the follow-walk is not readable in scenes 5 and 8; the point is not readable in scene 6.
  - Independent check: the narration says "Mama smiles" (scenes 3, 13, 14), but the grown-up has no smile move.
    Still open.
- Narration: "Mama" was said in 10 of 14 lines. The new check would have sent the script back.

### 2026-12-18 kids-education video5 "Hoot's Mystery Box: The Five Senses" → needs_review
- 57.8 s, -14.5 LUFS / -1.7 dBTP, 22.8 min, $1.37, 42 Claude calls.
- Precheck: 14 checked, 12 passed first time, 1 fixed before the render (scene 7: the box hid 17 % of Hoot),
  1 failed (scene 2).
- Failed:
  - Scene 2 rendered in 2D. Cause: a precheck bug. The note Hoot holds up counted as covering him. Fixed: held things
    count as part of the host.
  - The mystery took 3.2 s to say.
  - Scene 1: the point was not readable.
  - Scene 7: no nose icon.
  - "Grandpa Owl" was said in all 14 lines. The natural-narration check now catches that.

### 2026-12-18 kids-education video4 "Where Did the Cookies Go? Hoot and the Letter C" → needs_review
- 58.8 s, -14.4 LUFS, $1.80.
- Failed:
  - The letter card was cut by the frame in 6 scenes.
  - About 25 vision failures.
  - Carrots "on the floor": the engine can only put a carrot in the paw. The capability check now sends this back
    before the render.
  - "Grandpa" in every line.

### 2026-12-18 kids-education video3 → needs_review
- Failed:
  - A 1.2 s pause (fixed: scene-1 timing).
  - Scene 2: the reach was not visible (fixed: arm aim + the precheck's reach check).
  - Scene 4: Biscuit was hidden behind Hoot (fixed: the visibility precheck, and a following friend walks ahead and
    to the side).

## Open problems

- **A scene that still fails staging after 2 rewrites is rendered anyway** (2D fallback), and the gate then always
  refuses the video. Cartoon video4 rendered 3 times with scenes 4 and 8 known to fail.
- **Hand-in-hand walks in 9:16** (grownup `hold_paw`): Mama covers 12-18 % of Bibi (limit 12 %), or the host gets too small
  once she is moved away.
- First scripts ignore the size rule: 11 and 8 of 14 scenes went back for "host only N % of the frame height".
- run, hop, tiptoe and a hug with a small friend beside a door still fail the vision check.
- The name rules push Claude to "Mama, Mom, Mum, Mommy" in one script, which reads oddly.
- A plan entry stays `used` when its video lands in needs_review.
- A read in a two-shot (host + friend, medium) makes the book small: read scenes should be solo close / medium.
- Walking in place (no `to`) and reading a low-held note still fail the vision check (cartoon video4 scenes 2, 3).
  A walk needs real travel or a side-on / pan shot; "read" should lift the note to the face.
- The letter/sound check reads common phrasings ("X starts with C", "C is for X", "kuh, X!"). An example word said
  some other way is only caught by the Haiku check.
- Friend `move` lists are read from each add-on's code and docstring. A new add-on must document its moves.
- The "words the stage must show" list is a fixed word list (engine/capabilities.py WORDS): a new verb is not
  checked until it is added there.
- No counting lesson has run end to end yet (the education test picked a manners topic); the counting card is
  verified by test renders and the script check only.

## Next

1. Stop before the render when a scene still fails staging after its rewrites, like the script stage does.
2. Fix the hand-in-hand walk for 9:16 (the grown-up half a step behind and to the side), test-rendered for both hosts.
3. Make run / hop / tiptoe read: real travel of at least ~0.6 m and a side-on shot.
4. Then remake ke-01 and kc-01, and run a counting lesson from the plan.
