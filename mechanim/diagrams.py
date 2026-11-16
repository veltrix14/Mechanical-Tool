"""Shear and moment diagrams drawn under a beam."""
# TODO: axes aligned with the beam (x = 0 under the beam's left end)
# TODO: shear_diagram(beam) and moment_diagram(beam) -> static VGroups
# TODO: play_section_cut(scene, beam, quantity) -> animated cut along the beam
#       (move your existing play_section_cut from mechanics.py here)

# TODO: animated deformation (dynamic)

from manim import *
import numpy as np

class BeamDiagram(VGroup):
    """Shear V(x) or moment M(x) of a Beam, plotted on axes right under the beam.

    The x axis lines up with the beam (x = 0 under its left end); the y range
    is taken from the values, and always includes 0.

    Args:
        beam: the Beam to plot (needs supports and loads).
        draw: "shear" or "moment".
    """

    def __init__(self, beam, draw, **kwargs):
        super().__init__(**kwargs)

        self.beam = beam
        self.draw = draw

        if draw == "shear":
            self.method = self.beam.shear
            self.x_label = MathTex("x")
            self.y_label = MathTex("V(x) [N]")
        
        elif draw == "moment":
            self.method = self.beam.moment
            self.x_label = MathTex("x")
            self.y_label = MathTex("M(x) [N.m]")
        
        else:
            raise NotImplementedError("Unexpected parameter passed. Check if it is shear or moment plot that is wanted to be printed")

        self.x_range_axes = [0, self.beam.length, 1] 
        self.x_range_plot = [0, self.beam.length, 0.01] # small steps, so jumps in V(x) look sharp
        self.axes_width = self.beam.length * self.beam.unit
        self.axes_height = 2 # fixed height for now (screen units)

        # sample the values to find the y range
        y_value_list = []
        step = 0.01
        for y in np.arange(0,self.beam.length + step, step):
            y_value_list.append(self.method(y))

        # always include 0, so the x axis (value 0) lies inside the diagram
        y_min = min(0, min(y_value_list))
        y_max = max(0, max(y_value_list))

        # no load: everything is 0, give the axes a range anyway
        if y_min == 0 and y_max == 0:
            y_min = -1
            y_max = 1

        self.y_range_axes = [y_min, y_max, (y_max - y_min)/4]
        
        self.axes = Axes(x_range = self.x_range_axes, y_range = self.y_range_axes, x_length = self.axes_width, y_length = self.axes_height)
        
        # move the axes so x = 0 lies under the beam's left end
        target_x = self.beam.point_at(0)[0]
        current_x = self.axes.c2p(0,0)[0]
        self.axes.shift(RIGHT*(target_x - current_x))

        # and so their top sits a small gap below the beam
        gap = 0.5
        target_top = self.beam.get_bottom()[1] - gap
        current_top = self.axes.get_top()[1]
        self.axes.shift(UP*(target_top - current_top))

        self.x_label.next_to(self.axes.x_axis, UP + RIGHT)
        self.y_label.next_to(self.axes.y_axis, LEFT)
        self.y_label.rotate(PI/2)
        #labels = self.axes.get_axis_labels(x_label = self.x_label, y_label = self.y_label) 

        self.curve = self.axes.plot(self.method, self.x_range_plot)
        
        self.add(VGroup(self.axes,self.curve, self.x_label, self.y_label))
   