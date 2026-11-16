# Contributing to mechanim

Thanks for helping. mechanim is used to make statics teaching videos, so the
code should be as easy to read as the videos are to watch. Please follow the
rules below for code, docstrings and comments.

## Setup and tests

```
pip install -e .                 # inside a virtual environment
python -m pytest tests           # all tests must pass before a pull request
```

The tests in `tests/test_truss.py` draw labels with `MathTex`, so they need a
LaTeX installation.

## How the code is organised

- **Maths and drawing are separate.** Files that calculate (`analysis.py`,
  `truss_model.py`, the truss solvers) import no Manim and work in m, N and
  N·m. Files that draw (`supports.py`, `loads.py`, `beam.py`, `truss.py`, …)
  do no statics of their own.
- **New calculations get tests**, ideally checked against a hand calculation
  or a second method (e.g. method of sections vs. method of joints).

## Sign conventions

- x positive to the right, y positive upwards.
- Moments: counter-clockwise positive (trusses), sagging positive (beams).
- Truss member force N: positive = tension, negative = compression.
- Angles in radians, counter-clockwise positive (Manim convention).

## Docstrings

Every module, class and public function has a docstring. A reader should be
able to **call the function without reading its code**, in about 10 seconds.

1. **Line 1:** one sentence (max. 80 characters) saying *what* it does.
2. **Then only what a caller needs and cannot guess:**
   - units and sign conventions (m, N, "+ = tension"),
   - what is returned, including its shape if it is a dict or list,
   - surprising behaviour ("only works once", "returns None if parallel"),
   - one short example, if it helps.
3. **`Args:` / `Returns:` / `Raises:` sections only when the names are not
   enough.** Use this format:

   ```python
   def add_load(self, name, Fx=0, Fy=0):
       """Add a point load at an existing node.

       Args:
           name: node name, e.g. "D".
           Fx, Fy: load components (N), x right and y up positive.

       Raises:
           ValueError: if the node does not exist or already has a load.
       """
   ```

4. **No implementation details and no theory.** How the code works belongs in
   comments; longer explanations (e.g. of the method of sections) belong in
   the documentation, not in docstrings.
5. A docstring is rarely longer than the function itself.

## Comments

- **Say why, not what.** Explain the equation, the reason for a check, or what
  would go wrong without it. Do not narrate the code:

  ```python
  # bad:  add 1 to i
  # good: roller right above the pin: the truss could rotate, and we would divide by 0
  ```

- **Comment the tricky parts.** If you would have to explain it in a review,
  write it down now.
- **Keep comments true.** A comment that contradicts the code is worse than no
  comment: update or delete it when the code changes.
- English, short and readable sentences. Inline comments only where they help.
- TODOs describe the task neutrally: `# TODO: colour-blind friendly palette`.

## Before a pull request

- [ ] All tests pass (`python -m pytest tests`).
- [ ] New functions have a docstring following the rules above.
- [ ] No outdated comments or docstrings are left behind.
