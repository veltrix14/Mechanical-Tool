from manim import *
from mechanim import *

class BeamWithSupports(Scene):
    def construct(self):
        beam = Beam(length=10, thickness=1)
        beam.add_support(FixedSupport, position=10)
        beam.add_point_load(position=0, load= 10, label = "F")
        #beam.reactions_simply_supported()
        self.play(Create(beam), run_time = 4)
        self.wait()


# class HL(Scene):
    
#     def construct(self):

#         start = 0
#         end = 2
#         h = 0.2
#         horizontal_line = Line((0,0,0),(0,end,0), color dd= WHITE)

#         # now i have to add hatches

#         for hatch in (start, end, h):
#             hatch = Line(start, start+)
#         self.play(Create(horizontal_line))