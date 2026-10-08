"""Beam: a drawable object that also stores its supports and loads
so reactions and internal forces can be computed."""
# TODO: Beam(VGroup)
#       - arguments: length (physical units), start, angle, unit (scene units
#         per metre), thickness, color
#       - geometry helpers: point_at(x), top_at(x), bottom_at(x), normal()
#       - builders: add_support(SupportClass, x), add_point_load(x, F, label),
#         add_uniform_load(x1, x2, w, label)  -> each returns the new mobject
#       - statics: reactions(), shear(x), moment(x)  (delegate to analysis.py)
# TODO: a small helper for the unit normal of the beam direction
#       (perpendicular vector, used for top_at / bottom_at and load arrows)
