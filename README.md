# mechanim

Engineering mechanics objects for [Manim](https://www.manim.community/):
supports, beams, loads, trusses and internal-force diagrams.

## Setup

```
pip install -e .          # inside the virtual environment
manim -pql examples/beam_example.py <SceneName>
```

## Layout

```
mechanim/
  __init__.py   public exports (from mechanim import *)
  style.py      default colours and sizes
  supports.py   Support base + PinSupport, RollerSupport, FixedSupport
  loads.py      point and distributed load symbols
  beam.py       Beam: draws itself and holds its supports/loads
  analysis.py   pure statics (reactions, V(x), M(x)); no Manim
  truss.py      Truss with named nodes/members
  diagrams.py   shear/moment diagrams and the section-cut animation
examples/       runnable scenes
tests/          tests for analysis.py
```
