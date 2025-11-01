from algopy import ARC4Contract, GlobalState, BoxMap, UInt64, Account, Txn, gtxn, Global, itxn
from algopy.arc4 import abimethod


class bank_app(ARC4Contract):
    def __init__(self) -> None:
        # Global storage
        self.total_deposited = GlobalState(UInt64(0))
        self.total_users = GlobalState(UInt64(0))

        # Box storage
        self.user_balances = BoxMap(Account, UInt64)

    @abimethod
    def deposit(self, mbrPay: gtxn.PaymentTransaction) -> UInt64:
        # Payment Check
        assert mbrPay.sender == Txn.sender, "Sender mismatch"
        assert mbrPay.receiver == Global.current_application_address, "Invalid receiver"
        assert mbrPay.amount > 0, "Zero Amount"

        # Check if user has deposited before
        deposit_amt, hasDeposited = self.user_balances.maybe(Txn.sender)
        if not hasDeposited:
            self.total_users.value += 1

        # Update global & Box storage
        if hasDeposited:
            self.user_balances[Txn.sender] += mbrPay.amount
        else:
            self.user_balances[Txn.sender] = mbrPay.amount

        self.total_deposited.value += mbrPay.amount

        return self.user_balances[Txn.sender]

    @abimethod
    def withdraw(self, amount: UInt64) -> UInt64:
        # Check if user has deposited before
        deposit_amt, hasDeposited = self.user_balances.maybe(Txn.sender)
        assert hasDeposited, "No Deposit Found"
        assert deposit_amt >= amount, "Can't withdraw more than deposited"

        # Transfer funds to user using Internal Transaction
        result = itxn.Payment(
            receiver=Txn.sender,
            amount=amount,
            fee=0
        ).submit()

        # Update smart contract accounting
        self.total_deposited.value -= amount
        self.user_balances[Txn.sender] -= amount

        return result.amount
    
    @abimethod
    def getMyBalance(self) -> UInt64:
        amt, hasDeposited = self.user_balances.maybe(Txn.sender)
        assert hasDeposited, "You've not been deposited before"

        return amt