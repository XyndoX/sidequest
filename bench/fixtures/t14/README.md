# unit tools

Small helpers for inspecting a unit directory.

A unit is a directory with:

- `<slug>.py` -- scene file with one or more `S<NN>_<name>` classes
- `OUTLINE.md` and `SCENE_PLAN.md` -- long-form docs
- `scripts/scene_NN.txt` -- one narration script per scene

## Modules

- `slugs.py` -- `derive_slug(title)`. Words are joined with underscores, so
  "Unit 8 - Regression" becomes `unit_8_regression`.
- `scan.py` -- scene class parsing and doc status
- `info.py` -- `inspect_unit(dir)` returns a `UnitInfo` snapshot

Run the tests with `python3 -m unittest -q`.
