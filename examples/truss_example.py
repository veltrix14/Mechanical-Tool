"""Example scenes for trusses.   Run: manim -pql examples/truss_example.py <SceneName>"""
# TODO: SimpleTruss(Scene) - build a small truss, add a load, highlight a member

from mechanim.truss_model import TrussModel

m = TrussModel()
m.add_node("A", 0, 0)
m.add_support("A", "pin")
m.add_load("C", 0, -10)
print(m.loads)