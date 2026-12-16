from manim import *
from mechanim import *

class BeamTest(Scene):
    def construct(self):
        beam = Beam(length=10, thickness= 0.2)
        #beam.add_support("fixed", position=0)
        beam.add_support("pin", position=0)
        beam.add_support("roller", position=10)
        beam.add_uniform_load(0, 10,  4, label = "q")
        plot = BeamDiagram(beam, "moment")
        self.play(Create(plot), Create(beam))
        self.wait(5)

