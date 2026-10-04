# Accessing and Modifying data
# 2. Properties

class User:
    def __init__(self, username, email, password):
        self.username = username
        self._email = email
        self.password = password

    @property #getter property
    def email(self):
        print("Email accessed: ")
        return self._email

    @email.setter #property setter. @email is a decorator
    def email(self, new_email):
        if "@" in new_email:
            self._email = new_email
    

user1 = User("Gaurav14", "gA@gmail.com", "1234")
user1.email = "sedasd"
print(user1.email) 
