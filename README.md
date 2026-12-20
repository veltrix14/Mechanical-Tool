# mechanim

**Animated engineering mechanics for [Manim](https://www.manim.community/).**

mechanim is a Python extension for Manim Community that turns a statics problem into a
teaching video. You describe a truss in a few lines of Python: its nodes, members,
supports and loads. mechanim then solves it and animates the solution step by step, the
way a lecturer would explain it on the board.

![The method of joints, animated by mechanim](docs/images/method_of_joints.gif)

*The GIF above is the complete video from the quick start below, at three times its speed.*

## What it can do

For plane trusses, mechanim shows:

- **The system**: the real truss with bars, joints, supports and loads, and its
  abstract model with lines and dots.
- **Static determinacy**: the check m + r = 2k.
- **Support reactions**: the moment about the pin first, then ΣFx and ΣFy.
- **Zero-force members**: found with the two zero-force rules.
- **The method of joints**: joint by joint, with the force arrows and the equilibrium
  equations ΣFx = 0 and ΣFy = 0.
- **The method of sections (Ritter)**: the cut, the Ritter point and one moment
  equation for each cut member.
- **The result**: members in red for tension and blue for compression, with a list of
  all member forces.
- **Stability and behaviour**: degrees of freedom, mechanisms, a failing member, and
  a load that changes step by step.

The numbers come from mechanim's own solvers, which are tested against hand-calculated
textbook trusses. The video always shows the correct result.

## Installation

mechanim needs **Python 3.10 or newer** and a **LaTeX installation** (for example MiKTeX
on Windows, MacTeX on macOS or TeX Live on Linux). Manim uses LaTeX to write the
formulas. See the
[Manim installation guide](https://docs.manim.community/en/stable/installation.html) for
details.

mechanim is not on PyPI yet. Until then, install it straight from GitHub:

```bash
pip install git+https://github.com/CodeME-123/Mechanical-Tool.git
```

This also installs Manim itself.

## Quick start

The following scene builds a small truss with four nodes and five members. It puts a pin
support at A, a roller support at B and a load of 10 kN at C:

```python
from manim import *
from mechanim import *


class QuickStart(Scene):
    def construct(self):
        model = TrussModel()

        # nodes: a name and x, y in metres
        model.add_node("A", 0, 0)
        model.add_node("B", 4, 0)
        model.add_node("C", 2, 2)
        model.add_node("D", 2, 0)

        # members: numbered 1, 2, 3, ... in the order they are added
        model.add_member("A", "D")
        model.add_member("D", "B")
        model.add_member("A", "C")
        model.add_member("C", "B")
        model.add_member("C", "D")

        # supports and loads (Fy = -10 points down)
        model.add_support("A", "pin")
        model.add_support("B", "roller")
        model.add_load("C", Fy=-10)

        # draw the truss, then solve and animate everything with one call
        truss = Truss(model, force_unit="kN")
        play_method_of_joints(self, truss)
```

Render it with Manim (`-p` plays the video, `-ql` uses low quality for a quick preview):

```bash
manim -pql quick_start.py QuickStart
```

`play_method_of_joints` plays the whole solution:
- **the system** and the static determinacy check
- **the support reactions**
- **the zero-force members**
- **every joint**
- **the summary**

| The system | One joint | The result |
|---|---|---|
| ![The truss with its supports and load](docs/images/system.png) | ![Joint A with its forces and equations](docs/images/joint_step.png) | ![Members coloured by tension and compression](docs/images/summary.png) |

## Build your own lesson

Every step of the solution is also a function of its own. Call the steps in your own
order and add your own pauses and texts in between. For example, you can explain one
joint and leave the next one to the students:

```python
        truss = Truss(model, force_unit="kN")
        truss.solve("method_of_joints")

        play_system(self, truss)
        play_make_room_for_equations(self, truss)   # truss to the left, room for the equations
        play_determinacy(self, truss)
        self.wait(2)                                # time to explain
        play_reaction(self, truss, show_steps=True)
        play_zero_force_members(self, truss)
        play_joint(self, truss, "A")
        self.play(Write(Text("Your turn: joint B").to_edge(DOWN)))
```

The `play_` functions show no explanatory text of their own. Sentences, questions and
voice-overs stay in your scene, so the same animation works for any course and any
language.

## Method of sections

For the method of sections, name the three cut members and the nodes of the part you
keep:

```python
        play_method_of_sections(self, truss,
                                cut_members=[("B", "C"), ("F", "C"), ("F", "G")],
                                part_nodes=["A", "B", "E", "F"])
```

mechanim cuts the truss and finds the Ritter point of each cut member. It then solves
one moment equation per member. If two cut members are parallel and have no Ritter
point, it uses a sum of forces instead.

![The method of sections with the Ritter point R](docs/images/method_of_sections.png)

## More animations

| Function | What it shows |
|---|---|
| `play_degrees_of_freedom` | Where the degrees of freedom go: nodes, supports, members |
| `play_mechanism` | A truss that is not stable moves the way its load drives it |
| `play_move_node`, `play_move_support` | Move a node or roll a roller; the rest follows |
| `play_member_failure` | One member fails, and the truss shows what happens without it |
| `play_deformation` | The load at a node changes step by step, and the forces follow |
| `play_view` | Switch between the real truss and the abstract model |

You can also change a truss between two steps with `truss.add_node`,
`truss.add_member`, `truss.add_support` and `truss.add_load` (and the matching
`remove_` methods). The changes appear at the next `play_system`.

## Package structure

```
mechanim/
  supports.py      pin, roller and fixed supports (shared by beam and truss)
  loads.py         point and distributed load symbols
  style.py         all colours and sizes in one place
  truss/
    model.py       TrussModel: nodes, members, supports, loads (plain numbers)
    maths/         the solvers (method of joints, method of sections, stability); no Manim
    drawing/       Truss: what is on screen (bars, labels, equations, the section cut)
    animations/    the play_ functions
  beam/
    maths/         reactions, shear force and bending moment; no Manim
    drawing/       Beam and BeamDiagram
tests/             pytest tests against hand-calculated textbook cases
```

The maths never imports Manim, so every solver can be tested on its own. The drawing and
the animations only ask the maths for numbers.

## Status

mechanim is developed as part of a bachelor thesis at TU Berlin on animated teaching
videos for engineering mechanics. The truss part is the most complete. Beams (supports,
loads, reactions, shear force and bending moment) are drawn, but have no animations yet.
A release on PyPI (`pip install mechanim`) is planned.

Contributions are welcome. Please open an issue or a pull request on GitHub.

To run the tests from a clone of the repository:

```bash
pip install -e ".[dev]"
pytest
```

## Licence

mechanim is open source under the [MIT License](LICENSE). You may use, change and share
it freely, also in your own courses and projects, as long as you keep the licence text.
