# narration tools

Checks that narration scripts match the length of the rendered scene videos.

- `files.py` -- finds `scripts/scene_NN.txt` and `videos/S<NN>_*.mp4` and pairs them by index
- `check.py` -- `check_scripts(unit_dir)` returns one `ScriptCheck` per script with the
  word count, the video duration and the speaking rate (words per minute)
- `markers.py` -- parses ffmetadata chapter markers

A script "fits" when its rate is within 30 wpm of the target. The default target
is 200 wpm. Pass `duration_fn` to `check_scripts` to replace the ffprobe lookup.

Run the tests with `python3 -m unittest -q`.
