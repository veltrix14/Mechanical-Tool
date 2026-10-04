class Dog:
    def __init__(self,name,breed,owner): # init function allows to initialize class object like dog1
        self.name = name
        self.breed = breed
        self.owner = owner

    def bark(self):
        print("Whoof whoof")

class Owner:
    def __init__(self, name, address, contact_number):
        self.name = name
        self.address = address
        self.phone_number = contact_number

owner1 = Owner("Danny", "122 Springfield Drive", "888-999")
dog1 = Dog("Bruce", "Scottisch Terrier", owner1)
dog1.bark()
print(dog1.name)
print(dog1.breed)
print(dog1.owner.name)

owner2 = Owner("Gaurav", "Berlin", "8880-999")
dog2 = Dog("Freya", "Greyhound",owner2)
dog2.bark()
print(dog2.name)
print(dog2.breed)
print(dog2.owner.name)