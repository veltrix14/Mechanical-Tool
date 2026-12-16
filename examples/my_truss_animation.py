from manim import *
from mechanim import *

class MyFirstTruss(Scene):
    def construct(self):
        
        model = TrussModel()
        model.add_node(name = "A", x = 0, y = 0)
        model.add_node(name="B", x = 1, y = 0)
        model.add_node(name="C", x = 1/2, y = 1/2)

        model.add_member(start = "A", end = "B")
        model.add_member(start = "B", end = "C")
        model.add_member(start = "A", end = "C")

        model.add_support(name = "A", kind="pin")
        model.add_support(name = "B", kind="roller")

        

        truss = Truss(model)
       
        play_system(self, truss)
       
        self.play(Indicate(truss.members()[1], color = BLUE))
        self.play(Indicate(truss.nodes()[1], color = RED))
       
        play_determinacy(self,truss)
       
        truss.remove_member(start="A",end="B")
        truss.add_load(name = "C", Fy = 10)
       
        play_system(self, truss)
        play_move_node(self, truss, "C", dy=1/9)
       
        truss.remove_load("C")
        truss.add_load(name = "B",Fx = 10)
        
        play_move_support(self, truss, "B", distance=1/9)
        truss.remove_load("B")

        truss.add_member(start="A", end ="B")
        play_system(self,truss)

        truss.add_load(name="B", Fx = -10)
        truss.solve("method_of_joints")
        play_reaction(self, truss, show_steps=False)
        play_member_failure(self, truss, ("A", "B"))
        play_deformation(self, truss, "C", to=[(0, -10), (0, -20)])
        # play_joints(self, truss)
        # play_summary(self, truss)


        