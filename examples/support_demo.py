from manim import *
from mechanim.supports import PinSupport, RollerSupport, FixedSupport

class SupportTest(Scene):
    def construct(self):
        # 1. create the objects
        supports = [
            PinSupport(point=LEFT * 4),
            RollerSupport(point=LEFT * 1),
            FixedSupport(point=RIGHT * 2),
            PinSupport(point=RIGHT * 4.5, angle=PI / 2),
        ]

        # 2. animate them one by one (self.play makes a video)
        for support in supports:
            self.play(Create(support))
            # red dot where get_anchor() says the beam connects
            self.play(FadeIn(Dot(support.get_anchor(), color=RED, radius=0.05)))

        self.wait()
