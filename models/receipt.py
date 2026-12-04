
from datetime import datetime


class Receipt:
    def __init__(
        self,
        receipt_id,
        claim_id,
        merchant_name,
        receipt_date,
        amount,
        receipt_number,
        filename=None
    ):
        self._receipt_id = str(receipt_id)
        self._claim_id = str(claim_id)
        self._merchant_name = merchant_name.strip()
        self._receipt_date = receipt_date
        self._amount = float(amount)
        self._receipt_number = str(receipt_number).strip()
        self._filename = filename

        self.validate_receipt()

    def validate_receipt(self):
        if not self._receipt_id:
            raise ValueError("Receipt ID is required.")

        if not self._claim_id:
            raise ValueError("Claim ID is required.")

        if not self._merchant_name:
            raise ValueError("Merchant name is required.")

        if not self._receipt_number:
            raise ValueError("Receipt number is required.")

        if self._amount <= 0:
            raise ValueError("Receipt amount must be positive.")

        try:
            datetime.fromisoformat(self._receipt_date)
        except (ValueError, TypeError):
            raise ValueError("Receipt date must use YYYY-MM-DD format.")

    @property
    def receipt_id(self):
        return self._receipt_id

    @property
    def claim_id(self):
        return self._claim_id

    @property
    def merchant_name(self):
        return self._merchant_name

    @property
    def amount(self):
        return self._amount

    def get_receipt_details(self):
        return self.to_dict()

    def check_receipt_information(self, claim_id, claim_amount):
        if self._claim_id != str(claim_id):
            raise ValueError("Receipt does not belong to this claim.")

        if self._amount != float(claim_amount):
            raise ValueError("Receipt amount does not match claim amount.")

        return True

    def to_dict(self):
        return {
            "receipt_id": self._receipt_id,
            "claim_id": self._claim_id,
            "merchant_name": self._merchant_name,
            "receipt_date": self._receipt_date,
            "amount": self._amount,
            "receipt_number": self._receipt_number,
            "filename": self._filename
        }
