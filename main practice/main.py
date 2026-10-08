from manim import * 
from mechanim.supports import PinSupport, RollerSupport, FixedSupport

class SupportTest(Scene):
    def construct(self):
        beam = Rectangle(height=0.3, width=5)
        
        support_1 = PinSupport(point=beam.get_corner(DL))     # pin on the bottom-left corner
        
        support_2 = RollerSupport(point=beam.get_corner(DR))
        
        self.play(Create(VGroup(support_1,support_2,beam)))
        self.wait()

class TestCircle(Scene):
    circle_1 = Circle(radius=0.08)
    triangle = Triangle().scale(0.6)

