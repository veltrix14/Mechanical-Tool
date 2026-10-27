"""Truss: named nodes joined by members, with supports and loads."""
# TODO: Truss(VGroup)
#       - arguments: nodes {name: (x, y)}, members [(a, b), ...],
#         supports {name: SupportClass}, origin, unit
#       - lookups: node(name), joint(name), member(a, b)
#       - add_load(node_name, direction, label)
#       - later: member_forces() via the method of joints

class Truss:
