from manim import *

class Beam(VGroup):
    def __init__(self, length=10, height=0.25, **kwargs):
        super().__init__(**kwargs)
        self.length = length
        self.supports = []
        self.loads = []
        self.height = height

        self.body = Rectangle(width=length, height=height, color=WHITE)
        self.add(self.body)

    def point_at(self, x):
        """Convert a position in meters along the beam into a screen point."""
        return self.body.get_left() + RIGHT * x
        
    def top_at(self, x):
        return self.point_at(x) + UP * self.height / 2

    def bottom_at(self, x):
        return self.point_at(x) + DOWN * self.height / 2

    def add_support(self, kind, at):
        triangle = Triangle(color=WHITE).scale(0.3)
        triangle.next_to(self.bottom_at(at), DOWN, buff=0)

        gap = (
        0.1 if kind == "roller"
        else 0.0 if kind == "pin" else (_ for _ in ()).throw(
            ValueError(
                f"'{kind}' is not a valid support type. Please choose either 'pin' or 'roller'."
            )
        )
) 
        ground = Line(LEFT*0.4, RIGHT*0.4).next_to(triangle, DOWN, buff=gap)

        self.add(triangle, ground)
        self.supports.append({"kind": kind, "at": at})
        return self

    def add_point_load(self, F, at, label="F", arrow_length=1.5):
        tip = self.top_at(at)
        arrow = Arrow(tip + UP * arrow_length, tip, buff=0, color=RED)
        text = MathTex(label).next_to(arrow, RIGHT)

        self.add(arrow, text)
        self.loads.append({"type": "point", "F": F, "at": at})
        return self
        def _check_position(self, at):
            if not 0 <= at <= self.length:
                raise ValueError(f"Position {at} m is outside the beam (0 to {self.length} m).")

    def reactions(self):
        pins = [s for s in self.supports if s["kind"] == "pin"]
        rollers = [s for s in self.supports if s["kind"] == "roller"]
        if len(pins) != 1 or len(rollers) != 1:
            raise NotImplementedError("Currently only one pin + one roller is supported.")

        a = pins[0]["at"]
        b = rollers[0]["at"]
        F_total = sum(load["F"] for load in self.loads)

        B = sum(load["F"] * (load["at"] - a) for load in self.loads) / (b - a)
        A = F_total - B
        return {"A": A, "a": a, "B": B, "b": b}

    def M(self, x):
        r = self.reactions()
        m = 0
        for pos, R in [(r["a"], r["A"]), (r["b"], r["B"])]:
            if pos <= x:
                m += R * (x - pos)
        for load in self.loads:
            if load["at"] <= x:
                m -= load["F"] * (x - load["at"])
        return m

    def play_section_cut(self, scene, run_time=4):
        # --- 1. Find the moment range to size the diagram ---
        samples = [self.M(x) for x in np.linspace(0, self.length, 200)]
        M_max = max(samples)
        if M_max <= 0:
            raise ValueError("No positive bending moment. Add loads first.")
        y_min = -M_max * 1.2

        # --- 2. Axes, aligned under the beam ---
        axes = Axes(x_range=[0, self.length, 1],
                    y_range=[y_min, 0, M_max / 2],
                    x_length=self.body.width, y_length=2.5, tips=False)
        axes.next_to(self, DOWN, buff=1.5)
        axes.shift((self.point_at(0)[0] - axes.c2p(0, 0)[0]) * RIGHT)
        label = MathTex("M(x)").next_to(axes, LEFT)

        scene.play(Create(axes), Write(label))

        # --- 3. Tracker and moving objects ---
        x = ValueTracker(0)
        y_top = self.body.get_top()[1] + 0.5
        y_bottom = axes.c2p(0, y_min)[1]

        cut = always_redraw(lambda: DashedLine(
            start=[axes.c2p(x.get_value(), 0)[0], y_top, 0],
            end=[axes.c2p(x.get_value(), 0)[0], y_bottom, 0],
            color=YELLOW))

        curve = always_redraw(lambda: axes.plot(
            lambda t: -self.M(t),
            x_range=[0, min(x.get_value() + 1e-3, self.length), 0.02],
            color=BLUE, use_smoothing=False))

        dot = always_redraw(lambda: Dot(
            axes.c2p(x.get_value(), -self.M(x.get_value())), color=YELLOW))

        value = always_redraw(lambda: VGroup(
            MathTex("M ="),
            DecimalNumber(self.M(x.get_value()), num_decimal_places=1),
            MathTex(r"\,\text{kNm}")
        ).arrange(RIGHT, buff=0.1).scale(0.7).next_to(dot, DOWN))

        # --- 4. Animate ---
        scene.add(cut, curve, dot, value)
        scene.play(x.animate.set_value(self.length), run_time=run_time, rate_func=linear)

        # --- 5. Freeze the result and hand it back ---
        for mob in (cut, curve, dot, value):
            mob.clear_updaters()
        return VGroup(axes, label, cut, curve, dot, value)

class Demo(Scene):
    def construct(self):
        beam = Beam(length=10).shift(UP*2)
        beam.add_support("pin", at=0)
        beam.add_support("roller", at=10)
        beam.add_point_load(F=10, at=6)

        self.play(Create(beam))
        diagram = beam.play_section_cut(self)
        self.wait()