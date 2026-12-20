# mechanim

**An object-oriented extension of [Manim](https://www.manim.community/) for animations in
engineering mechanics.**

mechanim gives lecturers ready-made mechanical objects: supports, loads, beams and
trusses. These objects know how to draw themselves, how to calculate their forces and
how to animate a solution. A lecturer describes a mechanical system in a few lines of
Python, and mechanim turns it into a teaching video.

## Why mechanim?

Visualisations help students understand abstract concepts. They are especially helpful
in mechanics, where the flow of forces through a truss or the reactions at a support are
hard to grasp from static figures alone. Animation tools for this already exist. One of
them is **Manim** (Mathematical Animation), an open-source Python library in which every
animation is written as code. Its animations are precise and reproducible, and it is
flexible enough for mathematics, physics and engineering.

![Manim's basic building blocks](docs/images/manim_mobjects.png)

Manim, however, only knows general building blocks: circles, squares, triangles, lines,
arrows, dots and text. It has **no mechanical objects**. Even a simple pin support has to
be put together by hand from a triangle, a circle, a line and five short hatch lines:

![A pin support built from Manim's basic shapes](docs/images/pin_support_from_mobjects.png)

In plain Manim, that takes eleven lines of code:

```python
triangle = Triangle().scale(0.4)
triangle.move_to(ORIGIN, aligned_edge=UP)
pin = Circle(radius=0.08)
line = Line(LEFT * 0.5, RIGHT * 0.5)
hatches = VGroup()
for x in np.arange(-0.38, 0.5, 0.2):
    hatches.add(Line([x, 0, 0], [x - 0.12, -0.12, 0]))
ground = VGroup(line, hatches)
ground.next_to(triangle, DOWN, buff=0)
support = VGroup(triangle, pin, ground)
support.shift(LEFT * 4)
```

With mechanim, it is one line:

```python
support = PinSupport(point=LEFT * 4)
```

The same object can be placed at any point and turned to any angle:

![Pin, roller and fixed supports at different angles](docs/images/supports.png)

The effort grows quickly with the topic. A complete animation of the method of joints
needs about 1,950 lines in plain Manim: the model, the solver, the drawing and every
animation step written by hand. With mechanim, it takes about 15 lines: describe the
truss, then make one call. This effort is one reason why lecturers rarely create their
own animations, even though they could help their students.

## Objective

mechanim aims to lower that barrier. Its goals are:

1. **A Manim extension for mechanics** with reusable classes for supports, loads, beams
   and trusses.
2. **Animations in a few lines of code**, so that a lecturer with basic Python knowledge
   and no prior experience with Manim can create them.
3. **An open-source pip package** with documentation and examples, which other developers
   can extend.

## Feasibility: trusses first

To test whether this approach works, mechanim was first developed and tested for one
topic: **plane truss systems**, as taught in the engineering mechanics course
*Mechanik E* at TU Berlin. For trusses, mechanim covers a complete exercise from the
exercise sheet:
- static determinacy
- support reactions
- zero-force members
- member forces with the method of joints and the method of sections

The animations are evaluated in a teaching context, with the lecturer and with students.

## Long-term vision

Trusses are only the first application. The structure of mechanim (a model, the maths
without Manim, the drawing and the animations, each in its own layer) is designed so that
further mechanical concepts can be added the same way. Examples are:
- beams with shear force and bending moment
- spring systems
- cables and ropes
- in the long term, dynamic systems as well as static ones

As an open-source package, mechanim is meant to be a foundation that students, lecturers
and other developers build on. The long-term goal is a toolkit of mechanical objects and
animations that helps explain mechanics to students.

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

## A tour of mechanim

The tour starts with the simplest thing mechanim can do, drawing a truss. Each step then
adds one idea. All the animations below are made with mechanim alone: a few lines of
Python per video, without a single hand-made Manim shape.

### 1. Draw a truss

A truss is described as a `TrussModel`: its nodes, members, supports and loads. This one
has four nodes and five members, a pin support at A, a roller support at B and a load of
10 kN at C. `Truss` draws the model, and `play_system` lets it appear on screen:

```python
from manim import *
from mechanim import *


class DrawTruss(Scene):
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

        truss = Truss(model, force_unit="kN")
        play_system(self, truss)
```

Render it with Manim (`-p` plays the video, `-ql` uses low quality for a quick preview):

```bash
manim -pql draw_truss.py DrawTruss
```

![The truss appears: bars, joints, supports and the load](docs/images/draw.gif)

### 2. Solve it

Drawing is only half of it. mechanim also has its own solvers for the method of joints
and the method of sections, tested against hand-calculated textbook trusses. One line
solves the truss. Then the support reactions and all member forces can be shown, with
tension in red and compression in blue:

```python
        truss = Truss(model, force_unit="kN")
        truss.solve("method_of_joints")

        play_system(self, truss)
        play_reaction(self, truss)       # free-body diagram and support reactions
        play_room_on_right(self, truss)  # truss to the left, room for the table
        play_summary(self, truss)        # all member forces, coloured
```

![Support reactions and member forces, tension red and compression blue](docs/images/solve.gif)

### 3. Explain the solution step by step

For teaching, the result alone is not enough: students need to see how it is found.
`play_method_of_joints` solves the truss and explains the whole solution, the way a
lecturer would on the board:
- the static determinacy check m + r = 2k
- the support reactions, calculated on screen
- the zero-force members
- every joint, with its force arrows and the equations ΣFx = 0 and ΣFy = 0
- the summary

```python
        truss = Truss(model, force_unit="kN")
        play_method_of_joints(self, truss)
```

![Joint A with its force arrows and equilibrium equations](docs/images/joint_step.png)

<details>
<summary>Watch the whole video (about 90 seconds)</summary>

![The method of joints, animated by mechanim](docs/images/method_of_joints.gif)

</details>

### 4. Build your own lesson

Every step of that solution is also a function of its own. Call the steps in your own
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

### 5. The method of sections

For the method of sections, name the three cut members and the nodes of the part you
keep. This example uses a larger bridge truss with the nodes A to G:

```python
        play_method_of_sections(self, truss,
                                cut_members=[("B", "C"), ("F", "C"), ("F", "G")],
                                part_nodes=["A", "B", "E", "F"])
```

mechanim cuts the truss and finds the Ritter point of each cut member. It then solves
one moment equation per member. If two cut members are parallel and have no Ritter
point, it uses a sum of forces instead.

![The method of sections with the Ritter point R](docs/images/method_of_sections.png)

### 6. What if a member fails?

Because the truss is an object that knows its own mechanics, mechanim can go beyond the
exercise sheet. `play_member_failure` removes one member from the truss of step 1. Without
the diagonal AC, the truss can no longer carry its load: it collapses, then the member
comes back:

```python
        play_system(self, truss)
        play_member_failure(self, truss, ("A", "C"))
```

![Member AC fails and the truss collapses](docs/images/member_failure.gif)

### 7. When a truss can move: mechanisms

A square without a diagonal has too few members: m + r = 4 + 3 = 7 < 2k = 8.
`play_mechanism` counts this and shows how the load moves the truss. Every member keeps
its length:

```python
        model = TrussModel()
        model.add_node("A", 0, 0)
        model.add_node("B", 2, 0)
        model.add_node("C", 2, 2)
        model.add_node("D", 0, 2)
        model.add_member("A", "B")
        model.add_member("B", "C")
        model.add_member("C", "D")
        model.add_member("D", "A")
        model.add_support("A", "pin")
        model.add_support("B", "roller")
        model.add_load("D", Fx=5)

        truss = Truss(model, force_unit="kN")
        play_system(self, truss)
        play_mechanism(self, truss)
```

![A square without a diagonal moves sideways under its load](docs/images/mechanism.gif)

### 8. Grow a truss

A truss on screen can also be changed. `truss.add_node`, `truss.add_member`,
`truss.add_support` and `truss.add_load` (and the matching `remove_` methods) change the
model and the drawing together. The changes appear at the next `play_system`. This shows
how a simple truss is built: start with a triangle, then add one node and two members at
a time. The truss stays statically determinate:

```python
        # start: a triangle A, B, C with a pin at A and a roller at B
        play_system(self, truss)
        self.play(*truss.make_room_for_motion([(4, 4.5)]))   # room for what comes

        truss.add_node("D", 3, 1.5)
        truss.add_member("B", "D")
        truss.add_member("C", "D")
        play_system(self, truss)

        # ... E, F and G the same way

        play_make_room_for_equations(self, truss)
        play_determinacy(self, truss)                        # 11 + 3 = 2 · 7
```

![A truss grows from a triangle, one node and two members at a time](docs/images/growing_truss.gif)

### More animations

| Function | What it shows |
|---|---|
| `play_degrees_of_freedom` | Where the degrees of freedom go: nodes, supports, members |
| `play_move_node`, `play_move_support` | Move a node or roll a roller; the rest follows |
| `play_deformation` | The load at a node changes step by step, and the forces follow |
| `play_view` | Switch between the real truss and the abstract model |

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
