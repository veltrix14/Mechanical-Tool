"""mechanim: engineering mechanics objects for Manim.

from mechanim import * gives the drawing classes, TrussModel and every play_ function.
"""

from .supports import Support, PinSupport, RollerSupport, FixedSupport
from .loads import PointLoadArrow, UniformLoad
from .beam.drawing.beam import Beam
from .beam.drawing.diagrams import BeamDiagram
from .truss.model import TrussModel
from .truss.drawing.truss import Truss
from .truss.animations.helpers import play_view, play_room_on_right, play_make_room_for_equations, play_full_screen
from .truss.animations.basics import play_system, play_reaction, play_determinacy, play_summary
from .truss.animations.joints import play_method_of_joints, play_zero_force_members, play_joints, play_joint
from .truss.animations.sections import play_method_of_sections, play_cut, play_section_step, play_uncut
from .truss.animations.stability import (play_degrees_of_freedom, play_move_node, play_move_support,
                                         play_mechanism)
from .truss.animations.behaviour import play_member_failure, play_deformation

__all__ = [
    "Support",
    "PinSupport",
    "RollerSupport",
    "FixedSupport",
    "PointLoadArrow",
    "UniformLoad",
    "Beam",
    "BeamDiagram",
    "TrussModel",
    "Truss",
    # the method-of-joints animation: all at once, or step by step
    "play_method_of_joints",
    "play_system",
    "play_view",
    "play_reaction",
    "play_determinacy",
    "play_zero_force_members",
    "play_joints",
    "play_joint",
    "play_room_on_right",
    "play_make_room_for_equations",
    "play_full_screen",
    "play_summary",
    # the method-of-sections animation: all at once, or step by step
    "play_method_of_sections",
    "play_cut",
    "play_section_step",
    "play_uncut",
    # stability: can the truss move, and does statics alone give the forces
    "play_degrees_of_freedom",
    "play_move_node",
    "play_move_support",
    "play_mechanism",
    # behaviour: a failing member, a changing load
    "play_member_failure",
    "play_deformation",
]

__version__ = "0.1.0"
