# Encapsulation

class BadBankAccount:
    def __init__(self, balance):
        self.balance = balance


account = BadBankAccount(0.0)
account.balance = -1

#print(account.balance)

class BankAccount:
    def __init__(self):
        self._balance = 0.0


    @property #getter
    def balance(self):
        return self._balance

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("Deposite amount must be positive")

        self._balance += amount

    def withdraw(self, amount):
        if amount <= 0:
                    raise ValueError("Withdraw amount must be positive")

        if amount >= self._balance:
            raise ValueError("Insufficient funds")

        self._balance -= amount

account1= BankAccount()


account1.deposit(1.99)
account1.withdraw(1)
print(account1.balance)
