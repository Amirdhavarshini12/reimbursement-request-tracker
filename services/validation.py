
import re


class ValidationService:

    VALID_ROLES = ("employee", "manager", "finance", "admin")
    VALID_STATUSES = ("Pending", "Approved", "Rejected")
    VALID_PAYMENT_STATUSES = ("Not Applicable", "Pending", "Paid")

    @staticmethod
    def validate_required(value, field_name):
        if value is None or not str(value).strip():
            raise ValueError(f"{field_name} is required.")
        return True

    @staticmethod
    def validate_email(email):
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("Invalid email address.")
        return True

    @staticmethod
    def validate_amount(amount):
        try:
            amount = float(amount)
        except (ValueError, TypeError):
            raise ValueError("Amount must be numeric.")

        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")

        return True

    @classmethod
    def validate_role(cls, role):
        if role not in cls.VALID_ROLES:
            raise ValueError("Invalid user role.")
        return True

    @classmethod
    def validate_status(cls, status):
        if status not in cls.VALID_STATUSES:
            raise ValueError("Invalid reimbursement status.")
        return True

    @classmethod
    def validate_payment_status(cls, status):
        if status not in cls.VALID_PAYMENT_STATUSES:
            raise ValueError("Invalid payment status.")
        return True

    @staticmethod
    def validate_project_context(project_id):
        if not project_id or not str(project_id).strip():
            raise ValueError("Trip or project context is required.")
        return True

    @staticmethod
    def validate_receipt_amount(receipt_amount, claim_amount):
        if float(receipt_amount) != float(claim_amount):
            raise ValueError("Receipt amount does not match claim amount.")
        return True

    @staticmethod
    def validate_employee_exists(employee_id, users):
        if not any(
            str(user.get("user_id")) == str(employee_id)
            for user in users
        ):
            raise ValueError("Employee does not exist.")
        return True

    @staticmethod
    def validate_claim_exists(claim_id, reimbursements):
        if not any(
            str(claim.get("claim_id")) == str(claim_id)
            for claim in reimbursements
        ):
            raise ValueError("Reimbursement claim does not exist.")
        return True

    @staticmethod
    def validate_receipt_claim(receipt, claim):
        if str(receipt.get("claim_id")) != str(claim.get("claim_id")):
            raise ValueError("Receipt does not belong to this claim.")

        if float(receipt.get("amount")) != float(claim.get("amount")):
            raise ValueError("Receipt amount does not match claim amount.")

        return True
