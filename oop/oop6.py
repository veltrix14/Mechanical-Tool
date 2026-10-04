# Static method cs Instance Method Example

class BankAccount:
    MIN_BALANCE = 100 # static class attribute

    def __init__(self, owner, balance = 0):
        self.owner = owner
        self._balance = balance


    def deposit(self, amount): #instance method
        if self._is_valid_amount(amount):
            self._balance += amount
            self.__log_transaction("deposit", amount)

        else:
            print("Deposit amount must be positive")

    def _is_valid_amount(self, amount):
        return amount>0

    def __log_transaction(self, transaction_type, amount):
        print(f"Logging {transaction_type} of {amount}. New balance is: ${self._balance}")

    @staticmethod # so it doesn't have access to the attributes of the class defined inside __init__
    def is_valid_interest_rate(rate):
        if rate>= 0 and rate<=5:
            return True
        else:
            return False


account1 = BankAccount("Alice", 500)
account1.deposit(200)

print(BankAccount.is_valid_interest_rate(3))
print(BankAccount.is_valid_interest_rate(10))