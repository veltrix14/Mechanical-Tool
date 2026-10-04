# Accessing and Modifying data
# 1. The traditional way: make the data private and use getters and setters:
# Java-Script style

from datetime import datetime

class User:
    def __init__(self, username, email, password):
        self.username = username
        self._email = email
        self.password = password

    def get_email(self):  # Convention of creating getter in Python
        print(f"Email accessed at {datetime.now()}")
        return self._email

    def set_email(self, new_email):
        if "@" in new_email:
            self._email = new_email

user1 = User("Gaurav14", "gA@gmail.com", "1234")
print(user1.get_email()) # printing email using getter

user1.set_email("gaura@")
print(user1.get_email())