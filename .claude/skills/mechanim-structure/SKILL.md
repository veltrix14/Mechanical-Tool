---
name: mechanim-structure
description: Use before adding, renaming, moving or changing any function, method, constant or file in the mechanim package (truss, beam, animations, maths, drawing, style). Checks that nothing similar exists already, that the name fits the library's naming, and that it goes into the right file and layer, so no redundant code is created.
---

# Keep mechanim well structured

Run this check every time before writing new code in `mechanim/`, and say the
result in two or three sentences to the user before or with the change
(what exists already, what is reused, where the new code goes and why).

## 1. Does it exist already?

Search before writing; a new function is the last option.

- Search by name and by what it does: `Grep` for the obvious names and for
  words of the task (e.g. "free", "lock", "caption", "panel", "label",
  "reaction", "mechanism", "dashed"), in `mechanim/` and `tests/`.
- Read the description at the top of the folder (`mechanim/truss/*/__init__.py`)
  and of the files that sound related.
- Then decide, in this order:
  1. **Reuse** what is there, as it is.
  2. **Extend** it: an optional argument with a default that keeps the old
     behaviour (e.g. `names_off_reactions(..., support_shown=False)`), or make a
     private helper public when a second file needs it.
  3. **New** only if nothing does a similar job.
- **A new helper must be used at least twice.** Count the places that would
  call it before writing it. Only one place → no helper, write the code there.
- **Long is fine, if readable.** Inlining a single-use helper is preferred
  even if the caller gets longer; then every block gets a short comment saying
  what it does and why, so a person can follow the steps. Only clearly separate
  jobs a lecturer may want alone (e.g. a real and an abstract view) become
  separate public steps.
- **No special cases for rare layouts** unless the user asks; a fix that needs
  a second fix means: look for a simpler way.
- Two functions doing nearly the same thing (two ways to place a caption, two
  copies of a block of 15 lines) is a bug: merge them into one.
- **Nothing Manim already does.** mechanim gives ready-made mechanics (trusses,
  supports, loads, solvers, animations of mechanical ideas) so users trust Manim
  for mechanics; it does not wrap Manim itself. No helper that only shows a text
  or a caption: the user writes `Text(...)` / `Write(...)` in the scene. New
  `play_` functions animate the mechanics and show no explanatory sentences.

## 2. Which layer and which file?

The truss is split into layers; a file only uses the layers below it.

| What it does | Where it goes |
|---|---|
| The plan of the truss (nodes, members, supports, loads) | `truss/model.py` |
| Numbers only, no Manim (solvers, stability, forces) | `truss/maths/` (`common`, `joints`, `sections`, `stability`, `forces`) |
| What is on screen (the Truss, label placement, equations as text, the section cut) | `truss/drawing/` (`truss`, `labels`, `equations`, `sections`) |
| Tools that several animations use | `truss/animations/helpers.py` |
| An animation (`play_...`) | `truss/animations/` by topic: `basics`, `joints`, `sections`, `stability`, `behaviour` |
| Colours, sizes, gaps | `style.py`, never a number in the code |
| Shared by beam and truss (supports, loads) | `supports.py`, `loads.py` |

Rules:
- Maths never imports Manim. An animation asks `maths/` for numbers and
  `drawing/` for pictures.
- An animation file imports its tools only from `helpers.py`, never from
  another animation file. A helper that a second animation needs moves into
  `helpers.py` (without the underscore).
- No import inside a function to dodge a circle: fix the structure instead.

## 3. Does the name make sense?

- Animations: `play_<what is shown>(scene, truss, ...)`, e.g. `play_mechanism`,
  `play_degrees_of_freedom`.
- Maths: what it returns, a noun (`member_forces`, `mechanism_modes`) or a
  check (`is_statically_determinate`, `classify`).
- `_name` = used only in its own file. Not imported anywhere else.
- The same word for the same thing everywhere (`pin`, `roller`, `reaction`,
  `member`, `node`); English, like the rest of the code.
- The name must not look like another function with a different job (e.g.
  `member_forces` calculates, `live_member_forces` shows them).

## 4. After the change

- A public function: export it in `mechanim/__init__.py` (in `__all__`) and
  mention it in the description of its folder (`__init__.py`) and its file.
- Remove what became unused (imports, helpers, constants); check for unused
  imports.
- A test for new maths in `tests/` (the file of that module); animations get a
  dry run (`--dry_run`) of a scene that uses them.
- Code style of the user: short Google docstrings (Args/Returns/Raises/Example),
  no type hints, comments say why.
