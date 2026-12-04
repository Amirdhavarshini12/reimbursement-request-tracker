
import json
import os
import uuid
from datetime import datetime


class FinanceOfficer:

    def __init__(self):
        self.file_name = os.path.join(
            os.path.dirname(__file__),
            "..",
            "payment_data.json"
        )

        self.payment_history = self.load_payments()

    # Load previous payment records
    def load_payments(self):
        if os.path.exists(self.file_name):
            try:
                with open(self.file_name, "r") as file:
                    return json.load(file)
            except (json.JSONDecodeError, OSError):
                return []

        return []

    # Save payment records
    def save_payments(self):
        with open(self.file_name, "w") as file:
            json.dump(self.payment_history, file, indent=4)

    # Generate a unique transaction ID
    def generate_transaction_id(self):
        return "TXN-" + uuid.uuid4().hex[:10].upper()

    # Check whether a claim is already paid
    def check_duplicate_payment(self, claim_id):
        for payment in self.payment_history:
            if payment["claim_id"] == claim_id:
                return True

        return False

    # Process payment
    def process_payment(self, claim):

        if claim["status"] != "Approved":
            return "Payment rejected: Claim is not approved."

        if claim["payment"] == "Paid":
            return "Payment rejected: Claim is already paid."

        claim_id = claim["id"]

        if self.check_duplicate_payment(claim_id):
            return "Payment rejected: Duplicate payment detected."

        transaction_id = self.generate_transaction_id()

        payment_record = {
            "claim_id": claim_id,
            "transaction_id": transaction_id,
            "member": claim["member"],
            "amount": claim["amount"],
            "date": datetime.now().strftime("%d-%m-%Y"),
            "status": "Paid"
        }

        self.payment_history.append(payment_record)

        self.save_payments()

        claim["payment"] = "Paid"
        claim["transaction_id"] = transaction_id

        return f"Payment successful! Transaction ID: {transaction_id}"

    # Display payment history
    def get_payment_history(self):
        return self.payment_history
