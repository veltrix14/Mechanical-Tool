###I am currently here rn

# class Mechanics(Scene):
#     def construct(self):
#         beam = Rectangle(color = WHITE, height=1, width= 10)

#         support1 = Triangle().scale(0.6)
#         support1.next_to(beam, DOWN,  buff = 0)
#         support1.align_to(beam, LEFT)

#         support2 = Circle(radius=0.6, color= WHITE)
#         support2.next_to(beam, DOWN, buff=0)
#         support2.align_to(beam, RIGHT)

#         self.play(Create(VGroup(beam,support1,support2)))
#         self.wait()

from manim import *

# Simple beamstructure with moment diagram and 

F = 10   # kN
L = 10   # m

def M(x):
    return F/2 * x if x <= L/2 else F/2 * (L - x)

class Mechanics(Scene):
    def construct(self):
        # --- Beam & supports ---
        beam = Rectangle(width=10, height=0.25, color=WHITE).shift(UP*2)

        support1 = Triangle(color=WHITE).scale(0.3)
        support1.next_to(beam.get_corner(DL), DOWN, buff=0)
        ground1 = Line(LEFT*0.4, RIGHT*0.4).next_to(support1, DOWN, buff=0)

        support2 = Triangle(color=WHITE).scale(0.3)
        support2.next_to(beam.get_corner(DR), DOWN, buff=0)
        ground2 = Line(LEFT*0.4, RIGHT*0.4).next_to(support2, DOWN, buff=0.1)  # gap = movable

        # --- Load ---
        load = Arrow(beam.get_top() + UP*1.5, beam.get_top(), buff=0, color=RED)
        load_label = MathTex("F").next_to(load, RIGHT)

        # --- Moment diagram (aligned with the beam) ---
        axes = Axes(x_range=[0, L, 1], y_range=[-30, 0, 10],
                    x_length=10, y_length=2.5, tips=False)
        axes.next_to(beam, DOWN, buff=1.5)
        axes.shift((beam.get_left()[0] - axes.c2p(0, 0)[0]) * RIGHT)

        moment = axes.plot(lambda x: -M(x), x_range=[0, L, 0.5],
                           color=BLUE, use_smoothing=False)
        area = axes.get_area(moment, x_range=[0, L], color=BLUE, opacity=0.3)
        m_label = MathTex(r"M_{max} = \frac{F\,l}{4}").next_to(axes.c2p(L/2, -25), DOWN)

        # Add coordinate numbers
        x_labels = axes.get_x_axis().add_numbers()
        y_labels = axes.get_y_axis().add_numbers()

        # --- Animation ---
        self.play(Create(VGroup(beam, support1, ground1, support2, ground2)))
        self.play(GrowArrow(load), Write(load_label))
        self.play(Create(axes))
        self.play(Create(moment), run_time=3)
        self.play(FadeIn(area), Write(m_label))
        self.wait()



# Beam diragramm with cross-section cut at x position

# F = 10   # kN
# L = 10   # m

# def M(x):
#     return F/2 * x if x <= L/2 else F/2 * (L - x)

# class SectionCut(Scene):
#     def construct(self):
#         # --- 1. Static setup ---
#         beam = Rectangle(width=10, height=0.25, color=WHITE).shift(UP*2)

#         support1 = Triangle(color=WHITE).scale(0.3)
#         support1.next_to(beam.get_corner(DL), DOWN, buff=0)
#         ground1 = Line(LEFT*0.4, RIGHT*0.4).next_to(support1, DOWN, buff=0)

#         support2 = Triangle(color=WHITE).scale(0.3)
#         support2.next_to(beam.get_corner(DR), DOWN, buff=0)
#         ground2 = Line(LEFT*0.4, RIGHT*0.4).next_to(support2, DOWN, buff=0.1)

#         load = Arrow(beam.get_top() + UP*1.5, beam.get_top(), buff=0, color=RED)
#         load_label = MathTex("F").next_to(load, RIGHT)

#         axes = Axes(x_range=[0, L, 1], y_range=[-30, 0, 10],
#                     x_length=10, y_length=2.5, tips=False)
#         axes.next_to(beam, DOWN, buff=1.5)
#         axes.shift((beam.get_left()[0] - axes.c2p(0, 0)[0]) * RIGHT)
#         axes_label = MathTex("M(x)").next_to(axes, LEFT)

#         self.play(Create(VGroup(beam, support1, ground1, support2, ground2)))
#         self.play(GrowArrow(load), Write(load_label))
#         self.play(Create(axes), Write(axes_label))

#         # --- 2. Tracker: position of the cut in metres ---
#         x = ValueTracker(0)

#         # --- 3. Cut line: from above the beam to the bottom of the diagram ---
#         y_top = beam.get_top()[1] + 0.5
#         y_bottom = axes.c2p(0, -30)[1]

#         cut = always_redraw(lambda: DashedLine(
#             start=[axes.c2p(x.get_value(), 0)[0], y_top, 0],
#             end=[axes.c2p(x.get_value(), 0)[0], y_bottom, 0],
#             color=YELLOW))

#         # --- 4. Growing moment curve ---
#         curve = always_redraw(lambda: axes.plot(
#             lambda t: -M(t),
#             x_range=[0, min(x.get_value() + 1e-3, L), 0.05],
#             color=BLUE, use_smoothing=False))

#         # --- 5. Dot on the curve + live value ---
#         dot = always_redraw(lambda: Dot(
#             axes.c2p(x.get_value(), -M(x.get_value())), color=YELLOW))

#         value = always_redraw(lambda: VGroup(
#             MathTex("M ="),
#             DecimalNumber(M(x.get_value()), num_decimal_places=1),
#             MathTex(r"\,\text{kNm}")
#         ).arrange(RIGHT, buff=0.1).scale(0.7).next_to(dot, DOWN))

#         # --- 6. Animate ---
#         self.add(cut, curve, dot, value)
#         self.play(x.animate.set_value(L), run_time=4, rate_func=linear)
#         self.wait()

        # Learning to make it myself

F = 10 # kN
L = 10 # m

def M(x):
    if x <= L/2:
        return F/2*x
    else:
        return F/2 * (L - x)

class SectionCut(Scene):
        def construct(self):
            beam = Rectangle(width = 10, height = 0.25, color = WHITE).shift(UP*2)

            support1 = Triangle(color=WHITE).scale(0.3)
            support1.next_to(beam.get_corner(DL),DOWN , buff=0)
            ground1 = Line(LEFT*0.4, RIGHT*0.4).next_to(support1, DOWN, buff=0)

            support2 = Triangle(color=WHITE).scale(0.3)
            support2.next_to(beam.get_corner(DR), DOWN, buff=0)
            ground2 = Line(LEFT*0.4, RIGHT*0.4).next_to(support2, DOWN, buff=0.1)

            self.play(Create(VGroup(beam, support1, ground1, support2, ground2)))

            load = Arrow(beam.get_top() + UP*1.5, beam.get_top(), buff=0, color=RED)
            load_label = MathTex("F").next_to(load, RIGHT)
            self.play(GrowArrow(load), Write(load_label))

            # The diagram axes

            axes = Axes(x_range=[0, L, 1], y_range=[-30, 0, 10], x_length=10, y_length=2.5, tips=False)
            axes.next_to(beam, DOWN, buff=1.5)
            axes.shift((beam.get_left()[0] - axes.c2p(0, 0)[0]) * RIGHT) # helps align the coordinate with the beam
            axes_label = MathTex("M(x)").next_to(axes, LEFT)
            self.play(Create(axes), Write(axes_label))

            # Static cut
            y_top = beam.get_top()[1] + 0.5
            y_bottom = axes.c2p(0, -30)[1]
            x = ValueTracker(0)

            cut = always_redraw(lambda: DashedLine(
                start=[axes.c2p(x.get_value(), 0)[0], y_top, 0],
                end=[axes.c2p(x.get_value(), 0)[0], y_bottom, 0],
                color=YELLOW))

            curve = always_redraw(lambda: axes.plot(
            lambda t: -M(t),
            x_range=[0, min(x.get_value() + 1e-3, L), 0.05],
            color=BLUE, use_smoothing=False))

            dot = always_redraw(lambda: Dot(
            axes.c2p(x.get_value(), -M(x.get_value())), color=YELLOW))

            value = always_redraw(lambda: VGroup(
                MathTex("M ="),
                DecimalNumber(M(x.get_value()), num_decimal_places=1),
                MathTex(r"\,\text{kNm}")
            ).arrange(RIGHT, buff=0.1).scale(0.7).next_to(dot, DOWN))

            self.add(cut, curve, dot, value)
            self.play(x.animate.set_value(L), run_time=4, rate_func=linear)
            self.wait(2)

        