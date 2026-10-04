# Inheritance

# Inheritance is a fundamental concept in OOP that involves creating new classes (subclasses or derived classes) based on existing classes (superclasses or base classes).

class Vehicle: # base class

    def __init__(self, brand, model, year):
        self.brand = brand
        self.model = model
        self.year = year


    def start(self):
        print("Vehicle is starting")

    def stop(self):
        print("Vehicle is stopping")


class Car(Vehicle):
    def __init__(self, brand, model, year, numer_of_doors, number_of_wheels):
        
        super().__init__(brand, model, year) # super refers to super class and basically we are calling the __init__ method of the base class
        self.numer_of_doors = numer_of_doors
        self.number_of_wheels = number_of_wheels


class Bike(Vehicle):

    def __init__(self, brand, model, year, number_of_wheels):
        super().__init__(brand, model, year)
        self.number_of_wheels = number_of_wheels

car = Car("Ford", "Focus", 2008, 5, 4)
Bike = Bike("Honda", "Scoopy", 20018, 2)

print(car.numer_of_doors)
