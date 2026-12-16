"""Shear and moment diagrams drawn under a beam."""

# TODO: line the axes up with the beam
# TODO: static shear and moment diagrams
# TODO: an animated cut along the beam (move play_section_cut from mechanics.py here)

# TODO: animated deformation (dynamic)


from manim import *
import numpy as np


class BeamDiagram(VGroup):
    """Shear V(x) or moment M(x) of a Beam, plotted right under the beam.

    The x axis lines up with the beam (x = 0 under its left end); the y
    range is taken from the values, and always includes 0.

    Parameters
    ----------
    beam
        The beam to plot (needs supports and loads).
    quantity
        "shear" or "moment".

    Attributes
    ----------
    axes
        The Axes, shifted under the beam.
    curve
        The plotted graph.

    Raises
    ------
    NotImplementedError
        If quantity is neither "shear" nor "moment".
    """

    def __init__(self, beam, quantity, **kwargs):
        super().__init__(**kwargs)

        self.beam = beam
        self.quantity = quantity

        if quantity == "shear":
            self.value_at = self.beam.shear
            self.x_label = MathTex("x")
            self.y_label = MathTex("V(x) [N]")

        elif quantity == "moment":
            self.value_at = self.beam.moment
            self.x_label = MathTex("x")
            self.y_label = MathTex("M(x) [N.m]")

        else:
            raise NotImplementedError("Unexpected parameter passed. Check if it is shear or moment plot that is wanted to be printed")

        self.x_range_axes = [0, self.beam.length, 1]
        self.x_range_plot = [0, self.beam.length, 0.01] # small steps, so jumps in the shear look sharp
        self.axes_width = self.beam.length * self.beam.scale
        self.axes_height = 2 # fixed height for now

        # sample the values to find how tall the diagram must be
        y_value_list = []
        step = 0.01
        for y in np.arange(0,self.beam.length + step, step):
            y_value_list.append(self.value_at(y))

        # always include 0, so the zero line lies inside the diagram
        y_min = min(0, min(y_value_list))
        y_max = max(0, max(y_value_list))

        # no load: all values are 0, so give the axes a range anyway
        if y_min == 0 and y_max == 0:
            y_min = -1
            y_max = 1

        self.y_range_axes = [y_min, y_max, (y_max - y_min)/4]

        self.axes = Axes(x_range = self.x_range_axes, y_range = self.y_range_axes, x_length = self.axes_width, y_length = self.axes_height)

        # move the axes so they start under the beam's left end
        target_x = self.beam.point_at(0)[0]
        current_x = self.axes.c2p(0,0)[0]
        self.axes.shift(RIGHT*(target_x - current_x))

        # with their top a small gap below the beam
        gap = 0.5
        target_top = self.beam.get_bottom()[1] - gap
        current_top = self.axes.get_top()[1]
        self.axes.shift(UP*(target_top - current_top))

        self.x_label.next_to(self.axes.x_axis, UP + RIGHT)
        self.y_label.next_to(self.axes.y_axis, LEFT)
        self.y_label.rotate(PI/2)

        #labels = self.axes.get_axis_labels(x_label = self.x_label, y_label = self.y_label)
        self.curve = self.axes.plot(self.value_at, self.x_range_plot)

        self.add(VGroup(self.axes,self.curve, self.x_label, self.y_label))
