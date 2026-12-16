# Kids video factory

`python3 make.py <channel> ["topic"]` makes one video (README.md has the human docs). make.py runs you headless in
phases: **CREATE** (you) → BUILD (Python: voice, captions, 1080p render, automated review) → **FIX** (you, only if the
review failed) → FINISH (Python: status.json). The prompt says which phase you are in. Do not ask questions; finish
the phase in one session (no background commands, no waiting for later).

**Everything you need is in CLAUDE.md and engine/API.md. Do NOT read, grep or sed engine/kit.py,
engine/blender_render.py, assets/ or other videos' folders. To add something new, follow the templates in
engine/addons/.**

## CREATE phase

All files go in the prompt's `<video_dir>`.
1. **Read engine/API.md once.** Topic = the prompt's. Every script is new: no earlier title, story or wording, even
   when a topic repeats; follow the prompt's creative spin.
2. **Script** → `src/script.json`:
   ```json
   {"title": "...", "channel": "...", "topic": "...", "character": "<host look>",
    "voice": "...", "rate": "-3%", "duration_range": [55, 75],
    "music": {"style": "pluck", "volume": 0.06}, "fade_color": [255,255,255], "caption_accent": [235,80,120],
    "whisper_prompt": "<title + names + unusual words, helps the voice check hear them>",
    "renderer": "blender",
    "scenes": [{"id": 1, "visual": "what is on screen", "narration": "what is said", "hold": 0.0, "stage": {...}}]}
   ```
   Scene ids 1..N in order. Optional per scene: `hold` (extra silent seconds, e.g. quiz thinking time), `voice`/`rate`.
   Channel extras go in too (`source` for rhymes, `facts` for nature). Length: speech ≈ 2.0 words/s at rate -3%
   (slower rates are slower) + ~1.1 s padding per scene; short exclamatory lines cost more. Aim for the middle of
   `duration_range`.
   Blender renderer: `"renderer": "blender"` and a `stage` block in every scene (schema, sets, spots, actions, props,
   camera: API.md). Prefer the channel's home set; if no set fits a scene, pick the closest set and action.
3. Run `python3 -m engine.history check <video_dir>`; rewrite the script until it passes.
4. **New side characters, props or actions** are welcome when the story needs them, to keep videos unique. Check
   API.md first and reuse one if it fits. Otherwise copy the template into engine/addons/2d/ AND engine/addons/3d/
   (both, so the 2D backup has it too), max 2 new add-ons per video. Never edit kit.py, blender_render.py, an
   existing host's look, or .blend files. (A missing host module `engine/characters/<module>.py` is created first,
   modelled on engine/characters/bibi.py: one function, x,y = head centre, 4 px INK outlines, soft pastel fills, big
   friendly eyes, poses only via parameters. Once it exists, only add poses, never change its look.)
5. **2D backup** → `src/scenes.py`, ALWAYS (also in Blender mode: any scene that fails in 3D falls back to it), built
   from `engine.scene_helpers` like the template in API.md: a few lines per scene. Rules:
   - Each scene shows exactly what its narration says, with gentle motion driven by `t` (waving, bobbing, brushing,
     twinkling). Blink with `blink(t)`.
   - Faces and key action above y = 610 (`CAPTION_TOP`): the caption box sits below.
   - Same host, same style, same palette in every scene; the same set as the scene's `stage`.
   - Kids content: friendly expressions, rounded shapes, no sharp/dark/scary imagery, no flashing. Text on screen
     only where the channel allows it (e.g. education items); small children can't read.
6. `tags.txt`: 12-15 tags, one per line (topic, host name, channel, age group, skills).
7. **Preview** → `python3 -m engine.build <video_dir> --preview`, then Read `review/preview.png` (2 frames per scene;
   "2D FALLBACK" marks a scene Blender could not render: fix its `stage`). Fix anything muddled, overlapping, cropped,
   unclear or not matching the narration. At most 2 preview rounds; read preview.png at most twice per phase.
8. **Stop.** No full build, no script.txt, no status.json (make.py does those). Your last line:
   `ISSUES: [...]` = JSON list of checklist problems you could not fix (e.g. a scene with no fitting set), or `[]`.

## FIX phase

The prompt lists the automated review's failures. Read `review/frames.png` (mid-speech frame of each scene, narration
in its title bar) at most twice, fix only those scenes in `src/` (narration, `stage`, drawing, add-on), optionally
preview once, then stop with the `ISSUES: [...]` line. make.py rebuilds. Typical fixes:
- Captions always show the script text; you don't need to reword narration for the caption tool. Only fix narration if the review says the voice may be cut off.
- `scene N rendered in 2D (...)`: its `stage` uses an unknown action/prop/spot (see the error, `.work/blender/s<N>_*/blender.log`).
- `length ... outside`: shorten/lengthen narration (then rerun the history check).

## Checklist (status.json `ok` is true only when nothing fails)

| check | how |
|---|---|
| all scenes match the narration | preview.png (CREATE), frames.png (FIX) |
| character looks consistent | same images: host identical in every scene |
| audio clear and not cut off | automated: speech long enough for the narration (Whisper only as a hint), peak/mean level, ≥0.3 s tail before each cut |
| captions in sync | automated: first caption within 0.25 s of speech onset, no cue crossing a cut |
| no scary content | images + your script: nothing frightening, unsafe or sad |
| length in `duration_range` | automated |
| 1080p | automated: final.mp4 is 1920×1080, 24 fps, H.264/AAC (never lower it) |
| every scene in 3D (Blender mode) | automated: a scene still in 2D after the fix rounds makes `ok` false |
| channel extra checks | from the prompt |

## Blender rules

- **Never modify `assets/blender/*.blend` or `assets/blender/sets/*.blend`**: no saving, no editing, no re-running
  `assets/blender/scripts/` builders. If a set or host needs a change, put it in your `ISSUES` line.
- Don't fight a 2D fallback by editing `.blend` files; fix the scene's `stage` or the add-on.
- Hosts blink and bob on their own and have one face each, so don't rely on expressions.

## Tools

- Videos are made only by make.py, one at a time. Never make or build a video from an interactive chat.
- Commands run from the project folder. Never use cd, export, &&, ;, |, heredocs or shell variables. One plain
  command at a time, e.g. `python3 -m engine.build output/…/video1 --preview`. `python3` is already the right one.
- Use Read/Write/Edit for files (not cat/sed). Don't edit another video's `src/` or a channel host's look.
- Higgsfield can't generate media; visuals are drawn in code so the host stays consistent (backgrounds only, if a
  generation tool ever appears).
