# Static attributes

class User:
    user_count = 0 # static attribute

    def __init__(self, username, email):
        self.username = username # instance atrribute
        self.email = email
        User.user_count += 1

    def display(self):
        print(f"Username : {self.username},Email: {self.email}, Usercount : {self.user_count}")

user1 = User("Gaurav14", "ga@gmail.com")
user2= User("Brad", "b@gmail.com")

print(user1.user_count)
print(user2.user_count)