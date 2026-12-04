
from finance_officer import FinanceOfficer

# Create FinanceOfficer object
officer = FinanceOfficer()

# Sample approved claim
claim = {
    "id": 101,
    "member": "Anustha",
    "amount": 5000,
    "status": "Approved",
    "payment": "Unpaid"
}

# TEST 1: Process an approved payment
print("TEST 1: Approved payment")
result = officer.process_payment(claim)
print(result)

# TEST 2: Check transaction ID
print("\nTEST 2: Transaction ID")
print(claim.get("transaction_id"))

# TEST 3: Try paying the same claim again
print("\nTEST 3: Duplicate payment")
print(officer.process_payment(claim))

# TEST 4: Try paying an unapproved claim
print("\nTEST 4: Unapproved payment")
claim2 = {
    "id": 102,
    "member": "Student 2",
    "amount": 3000,
    "status": "Pending",
    "payment": "Unpaid"
}
print(officer.process_payment(claim2))

# TEST 5: Display payment history
print("\nTEST 5: Payment history")
print(officer.get_payment_history())
