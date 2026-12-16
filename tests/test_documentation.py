from manim import *
import numpy as np

class CircleTest(Scene):
    def construct(self):

        circle = Circle(radius=1,color=GREEN)
        self.play(FadeIn(circle))
        self.play(FadeOut(circle))
        
        square = Square(side_length=1)
        square.move_to(ORIGIN)
        self.play(FadeIn(square))

        self.play(square.animate.shift(RIGHT).set_color(BLUE))
        self.play(Rotate(square, np.pi/4))
        
        self.wait(2)