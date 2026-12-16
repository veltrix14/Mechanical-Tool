from manim import *
from mechanim import *
import math

class TrussExcercise(Scene):
    def construct(self):

        model = TrussModel()

        # Adding nodes

        l = 1
        F = 10 # kN

        model.add_node(name = "A", x = 0, y = 0)
        model.add_node(name = "B", x = l, y = 0)
        model.add_node(name = "C", x = l, y = l)
        model.add_node(name = "D", x = l + l/2, y = l + l*(math.sqrt(3)/2))
        model.add_node(name = "E", x = l / 2, y = l + l*(math.sqrt(3)/2))
        model.add_node(name = "F", x = -l /2, y =l + l*(math.sqrt(3)/2))
        model.add_node(name = "G", x = 0, y = l)

        # Adding Members

        model.add_member(start= "B", end="C") # member 1
        model.add_member(start= "A", end="B") # member 2
        model.add_member(start= "A", end="C") # member 3
        model.add_member(start= "A", end="G") # member 4
        model.add_member(start= "G", end="C") # member 5
        model.add_member(start= "C", end="D") # member 6
        model.add_member(start= "D", end="E") # member 7
        model.add_member(start= "E", end="C") # member 8
        model.add_member(start= "G", end="E") # member 9
        model.add_member(start= "F", end="E") # member 10
        model.add_member(start= "F", end="G") # member 11

        # Adding external load

        model.add_load(name = "B", Fy = F)
        model.add_load(name = "F", Fy = -F)
       
        # Adding support

        model.add_support(name = "A", kind = "pin") # Festlager
        model.add_support(name = "D", kind = "roller", angle=0) # Loslager

        truss = Truss(model = model)
        play_method_of_joints(self, truss)
        play_member_failure(self,truss, ("E", "C"))
        # play_system(self, truss)
        # truss.show_view("abstract")


        # Da muss ich wirklich mit Rendering-time arbeiten. Es dauert aktuell zu langen ein Animation zu erstellen. 
        # play_failure testen und gucken wie die Kinematik des gesamten Systems aussieht