
from datetime import datetime


class Reimbursement:
    VALID_STATUSES = ("Pending", "Approved", "Rejected")
    VALID_PAYMENT_STATUSES = (
        "Not Applicable",
        "Pending",
        "Paid"
    )

    def __init__(
        self,
        claim_id,
        employee_id,
        project_id,
        category,
        amount,
        description,
        submission_date=None,
        status="Pending",
        payment_status="Not Applicable"
    ):
        self._claim_id = str(claim_id)
        self._employee_id = str(employee_id)
        self._project_id = str(project_id)
        self._category = category.strip()
        self._amount = float(amount)
        self._description = description.strip()
        self._submission_date = (
            submission_date or datetime.now().isoformat()
        )
        self._status = status
        self._payment_status = payment_status

        self.validate_claim()

    def validate_claim(self):
        if not self._claim_id:
            raise ValueError("Claim ID is required.")

        if not self._employee_id:
            raise ValueError("Employee ID is required.")

        if not self._project_id:
            raise ValueError("Project or trip ID is required.")

        if not self._category:
            raise ValueError("Expense category is required.")

        if self._amount <= 0:
            raise ValueError("Amount must be greater than zero.")

        if not self._description:
            raise ValueError("Description is required.")

        if self._status not in self.VALID_STATUSES:
            raise ValueError("Invalid reimbursement status.")

        if self._payment_status not in self.VALID_PAYMENT_STATUSES:
            raise ValueError("Invalid payment status.")

        if self._status == "Rejected" and self._payment_status != "Not Applicable":
            raise ValueError("Rejected claims cannot have a payment.")

        if self._status == "Pending" and self._payment_status != "Not Applicable":
            raise ValueError("Pending claims cannot have a payment.")

        if self._status == "Approved" and self._payment_status == "Not Applicable":
            raise ValueError("Approved claims must have a payment status.")

    @property
    def claim_id(self):
        return self._claim_id

    @property
    def employee_id(self):
        return self._employee_id

    @property
    def project_id(self):
        return self._project_id

    @property
    def amount(self):
        return self._amount

    @property
    def status(self):
        return self._status

    @property
    def payment_status(self):
        return self._payment_status

    def get_claim_details(self):
        return self.to_dict()

    def update_claim(self, category=None, amount=None,
                     description=None, project_id=None):

        old_values = (
            self._category,
            self._amount,
            self._description,
            self._project_id
        )

        try:
            if category is not None:
                self._category = category.strip()

            if amount is not None:
                self._amount = float(amount)

            if description is not None:
                self._description = description.strip()

            if project_id is not None:
                self._project_id = str(project_id)

            self.validate_claim()

        except (ValueError, AttributeError):
            (
                self._category,
                self._amount,
                self._description,
                self._project_id
            ) = old_values
            raise

    def change_status(self, new_status):
        if new_status not in self.VALID_STATUSES:
            raise ValueError("Invalid reimbursement status.")

        old_status = self._status
        old_payment = self._payment_status

        if old_status != "Pending":
            raise ValueError("Only pending claims can be reviewed.")

        self._status = new_status
        self._payment_status = (
            "Pending" if new_status == "Approved"
            else "Not Applicable"
        )

        self.validate_claim()

    def record_payment(self):
        if self._status != "Approved":
            raise ValueError("Only approved claims can be paid.")

        if self._payment_status == "Paid":
            raise ValueError("Payment has already been recorded.")

        self._payment_status = "Paid"

    def to_dict(self):
        return {
            "claim_id": self._claim_id,
            "employee_id": self._employee_id,
            "project_id": self._project_id,
            "category": self._category,
            "amount": self._amount,
            "description": self._description,
            "submission_date": self._submission_date,
            "status": self._status,
            "payment_status": self._payment_status
        }
