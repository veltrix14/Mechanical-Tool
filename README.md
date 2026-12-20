# mechanim

**Animations for engineering mechanics, in a few lines of Python.**

Many concepts in mechanics are hard to grasp from a static figure on the board: how the
forces flow through a truss, how a support reacts to a load, or how a structure moves
when a member fails. Animations can show these processes step by step and make them much
easier to understand. Creating such animations, however, usually takes a lot of time and
programming. As a result, few lecturers make their own.

One tool for this is [Manim](https://www.manim.community/) ("Mathematical Animation"), a
Python library for precise, code-based animations. Manim is very flexible, but it is a
general tool: it has no idea what a support, a load or a truss is. **mechanim** closes
this gap. It is an extension of Manim that provides ready-made mechanical objects. With
them, lecturers, educators and science communicators can turn static and dynamic concepts
of mechanics into animated videos in a few lines of code, without knowing how Manim works
underneath. The videos help students, and anyone else learning mechanics, understand the
concepts more easily.

![A truss from an exercise sheet: the real truss, its abstract model, and a failing member, animated with mechanim](docs/images/truss_member_failure.gif)

mechanim gives you:
- **ready-made mechanical objects**: supports, loads, beams and trusses that draw themselves
- **complete teaching animations** in one call, for example the method of joints
- **single steps** to build your own lesson, with your own pauses, texts and voice-over
- **an open-source package** that the teaching and scientific community can use, extend
  and share

**Contents:** [The problem](#the-problem) · [The idea](#the-idea) ·
[Installation](#installation) · [A tour of mechanim](#a-tour-of-mechanim) ·
[Status](#status) · [Contributing](#contributing) · [Licence](#licence)

## The problem

What does it mean that Manim knows nothing about mechanics? Manim only offers basic
shapes such as triangles, circles, lines, arrows and text. So even a simple pin support
has to be put together by hand from a triangle, a circle, a line and five short hatch
lines:

![A pin support built from Manim's basic shapes](docs/images/pin_support_from_mobjects.png)

Every one of these shapes has to be sized and positioned correctly, and the whole group
moved to the right place. In plain Manim, working with this one simple component already
takes more than ten lines of code.

Now imagine building a whole truss system. Every member, joint, support, load and force
arrow has to be created and placed in the same way. A complete animation of the method of joints quickly
grows to more than a thousand lines of code. This makes creating animations very
time-consuming, and much of the work is tedious, repetitive work.

## The idea

What if the mechanical objects already existed? This is the idea behind mechanim: it
provides the building blocks that Manim is missing. The pin support from the picture
above, with all its shapes sized and placed correctly, becomes a single line:

```python
support = PinSupport(point=LEFT * 4)
```

The same idea scales up. mechanim knows supports, loads, beams and trusses, and each of
them knows how to draw itself. A lecturer no longer places triangles and lines, but
describes the mechanical system itself: the nodes, the members, the supports and the
loads. mechanim takes care of the rest, all the way to a complete step-by-step animation.
The method-of-joints animation that took more than a thousand lines in plain Manim now
takes fewer than 20. The time saved goes back to where it belongs: explaining mechanics
to students.

To test whether this idea works in practice, mechanim was first developed for one topic:
**plane trusses**, as taught in engineering mechanics courses. Trusses, however, are only
the beginning. The same building blocks can be used for further concepts: beams, springs
and cables, later dynamic systems, and realistically rendered 3D visualisations that
connect the abstract model to the real structure. As an open-source package, mechanim is
meant to grow with the help of other developers who want to make a difference in
education.

## Installation

Before the first animation, two things need to be on your computer: **Python 3.10 or
newer**, and a **LaTeX installation** (for example MiKTeX on Windows, MacTeX on macOS or
TeX Live on Linux), which Manim uses to write formulas. The
[Manim installation guide](https://docs.manim.community/en/stable/installation.html)
explains both in detail.

mechanim itself is not on PyPI yet, so for now it is installed straight from GitHub. The
same command also installs Manim:

```bash
pip install git+https://github.com/CodeME-123/Mechanical-Tool.git
```

## A tour of mechanim

The best way to see what mechanim can do is to follow one small truss from its first
appearance on screen to its complete solution, and then a little beyond. Each step adds
one idea to the previous one. Every animation below was made with mechanim alone: a few
lines of Python per video, without a single hand-made Manim shape.

### 1. Draw a truss

It all starts with a description of the system. A `TrussModel` holds the nodes, members,
supports and loads, in the same terms you would use on paper. The truss in this example has
four nodes and five members, a pin support at A, a roller support at B and a load of
10 kN at C. `Truss` turns this description into a drawing, and `play_system` brings it on
screen:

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

One command renders the scene into a video (`-p` plays it right away, `-ql` uses low
quality for a quick preview):

```bash
manim -pql draw_truss.py DrawTruss
```

![The truss appears: bars, joints, supports and the load](docs/images/draw.gif)

### 2. Solve it

A drawn truss is a good start, but students want to know what happens inside it.
Animation is mechanim's main task, but for trusses it also brings two solvers: the
method of joints and the method of sections. Both solve the truss the way students learn
it by hand, and both remember their steps, so that mechanim can later animate the way to
the solution, not only the result.

A single line solves the truss. The results then go straight onto the screen: first the
support reactions, then every member force, with tension in red and compression in blue.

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

In a lecture, though, the result is only the end of the story. What students really need
to see is the way to it. `play_method_of_joints` takes the same truss and walks through
the whole solution, just as a lecturer would on the board:
- the static determinacy check m + r = 2k
- the support reactions, calculated on screen
- the zero-force members
- every joint, with its force arrows and the equations ΣFx = 0 and ΣFy = 0
- the summary

All of this comes from one call:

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

Every lecturer teaches differently, so a fixed video is not always what you want. That is
why each step of the solution is also a function of its own. You can call the steps in
your own order, pause where you want to explain, and add your own text in between. Here,
for example, the video explains joint A and then hands joint B over to the students:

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

The `play_` functions deliberately show no explanatory text of their own. The words stay
with you, in your scene, as text or as a voice-over. This way, the same animation fits
any course and any language.

### 5. The method of sections

For a large truss, going through every joint takes long, especially when only a few
member forces are of interest. This is where the method of sections comes in. On a
larger bridge truss with the nodes A to G, you name the three members to cut and the
nodes of the part you keep:

```python
        play_method_of_sections(self, truss,
                                cut_members=[("B", "C"), ("F", "C"), ("F", "G")],
                                part_nodes=["A", "B", "E", "F"])
```

mechanim then makes the cut and finds the Ritter point of each cut member, where the
other two forces drop out. One moment equation per member gives its force. If two cut
members are parallel and no Ritter point exists, a sum of forces takes its place.

![The method of sections with the Ritter point R](docs/images/method_of_sections.png)

### 6. When a member fails

So far, the tour has followed the exercise sheet. Because a truss in mechanim knows its
own mechanics, it can also show things that are hard to draw on a board. Take the truss
from step 1 and let its diagonal AC fail: without it, the truss can no longer carry its
load and collapses. `play_member_failure` shows exactly this, and then puts the member
back:

```python
        play_system(self, truss)
        play_member_failure(self, truss, ("A", "C"))
```

![Member AC fails and the truss collapses](docs/images/member_failure.gif)

### 7. When a truss can move: mechanisms

The collapse in step 6 leads to a basic question of statics: when is a truss stable at
all? A square frame without a diagonal is the simplest example. It has too few members,
m + r = 4 + 3 = 7 < 2k = 8, so it is a mechanism. `play_mechanism` shows the count and
then lets the load push the frame sideways, while every member keeps its length:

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

The square needed one more member to become stable. Turning this idea around shows how
a stable truss is built in the first place: start with a triangle, then add one node and
two members at a time. With every step, the truss stays statically determinate. In
mechanim, a truss can grow like this right on screen. `truss.add_node`,
`truss.add_member`, `truss.add_support` and `truss.add_load` (and the matching `remove_`
methods) change the model and the drawing together, and the new parts appear at the next
`play_system`:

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

The tour ends here, but mechanim has a few more animations for trusses:

| Function | What it shows |
|---|---|
| `play_degrees_of_freedom` | Where the degrees of freedom go: nodes, supports, members |
| `play_move_node`, `play_move_support` | Move a node or roll a roller; the rest follows |
| `play_deformation` | The load at a node changes step by step, and the forces follow |
| `play_view` | Switch between the real truss and the abstract model |

## Status

mechanim is being developed as part of Research at TU Berlin on animated
teaching videos for engineering mechanics. The trusses you have seen in the examples are the
most complete part so far. Beams come next: supports, loads, reactions, shear force and
bending moment can already be drawn, but they have no animations yet. A release on PyPI,
so that `pip install mechanim` is all it takes, is planned.

## Contributing

From here on, mechanim grows with every new mechanical concept that is added, and
contributions are very welcome. Help is especially needed with:
- **step-by-step solvers** for further mechanical systems. Like the truss solvers, they
  should record the steps they take, so that mechanim can animate the way to the
  solution, and anyone can follow it.
- **new mechanical objects and animations**, for example the beam animations, springs or
  cables.
- **examples and documentation** for lecturers who are new to Python or Manim.

Bugs and ideas are welcome as an issue, code as a pull request. To run the tests from a
clone of the repository:

```bash
pip install -e ".[dev]"
pytest
```

## Licence

mechanim is open source under the [MIT License](LICENSE). You may use, change and share
it freely, also in your own courses and projects, as long as you keep the licence text.
