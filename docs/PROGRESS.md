# Project 100: progress log

Kept up to date after every test round (newest round first under "Recent tests"). Engine details live in
engine/API.md, content rules in docs/style-guide.md, the run phases in CLAUDE.md.

## What is built

- **make.py**: one command per channel. The phases are:
  - CREATE (Claude)
  - ledger check, then REWRITE (max 2)
  - SHOW CHECK, then REWRITE-SHOW (max 2)
  - independent script check, then SCRIPTFIX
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

## Checks (where they run)

| check | module | when | on failure |
|---|---|---|---|
| story ledger (no repeated story) | engine/history.py | after CREATE | REWRITE |
| show, don't tell; visible action; narrator; metadata | engine/story_rules.py | before any render | REWRITE-SHOW |
| **engine capabilities**: actions, props, IN_PAW things never on the floor, friends' moves, things that open | engine/capabilities.py (list auto-written into API.md) | before any render | REWRITE-SHOW |
| **natural narration**: a name ≤ once per 3 lines, ≤ 2 lines in a row with the same opener | engine/narration_check.py | before any render | REWRITE-SHOW |
| **letters and sounds**: example words start with the letter + sound (hard C ≠ circle/city), the same spoken sound, the letter on screen | engine/narration_check.py | before any render | REWRITE-SHOW |
| child safety / continuity (Haiku) | engine/story_verify.py | before the build | SCRIPTFIX |
| staging precheck (visibility, reach, 0.5 s hold) | engine/blender_render.py | STAGING pass + every render | auto-fix, then REWRITE-STAGE |
| framing, captions, pauses, shots ≤ 5 s, loudness, length | engine/review.py, style_check.py | after the build | FIX |
| per-scene vision check (is every named thing/action visible?) | engine/style_check.py | after the build | FIX |
| verification gate | engine/story_verify.py | finish | ready/ or needs_review/ |

## Recent tests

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

- No kids video has reached ready/ without a human look yet. The vision check still flags small or far things.
- "Follow" walks (the host and the grown-up walking after a friend) do not read as walking in the vision check. They
  need a longer walk, a side-on shot or a pan.
- The narration says "Mama smiles", but the grownup prop has no smile/happy move, so the independent check flags it.
  Either add a smile move to the grownup add-on or add "smiles" to the words the narration check rejects.
- The letter/sound check reads common phrasings ("X starts with C", "C is for X", "kuh, X!"). An example word said
  some other way is only caught by the Haiku check.
- Friend `move` lists are read from each add-on's code and docstring. A new add-on must document its moves.

## Next

1. Run one kids-education test (a letter lesson) and one kids-cartoon test with the capability, narration, lesson
   and STAGING checks, and record them here.
2. If the vision check still fails on small things, make the staging precheck also check each thing's size on
   screen (a minimum share of the frame), not only how much of it is visible.
