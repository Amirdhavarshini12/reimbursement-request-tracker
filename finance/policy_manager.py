
import json
import os


class PolicyManager:

    def __init__(self):
        self.policy_limits = {
            "Travel": 10000,
            "Food": 2000,
            "Accommodation": 8000,
            "Other": 3000
        }

        self.total_budget = 50000

        self.file_name = os.path.join(
            os.path.dirname(__file__),
            "..",
            "budget_data.json"
        )

        self.used_budget = self.load_budget()

    # Load previously used budget
    def load_budget(self):
        if os.path.exists(self.file_name):
            try:
                with open(self.file_name, "r") as file:
                    data = json.load(file)
                    return data.get("used_budget", 0)
            except (json.JSONDecodeError, OSError):
                return 0

        return 0

    # Save used budget
    def save_budget(self):
        with open(self.file_name, "w") as file:
            json.dump(
                {"used_budget": self.used_budget},
                file,
                indent=4
            )

    # Validate expense policy
    def validate_policy(self, category, amount):

        if category not in self.policy_limits:
            return False, "Invalid expense category."

        if amount <= 0:
            return False, "Amount must be greater than zero."

        if amount > self.policy_limits[category]:
            return False, "Expense exceeds the policy limit."

        return True, "Policy validation successful."

    # Check available budget
    def check_budget(self, amount):

        if amount <= 0:
            return False, "Amount must be greater than zero."

        if self.used_budget + amount > self.total_budget:
            return False, "Insufficient budget available."

        return True, "Budget available."

    # Record expense
    def record_expense(self, amount):

        is_valid, message = self.check_budget(amount)

        if is_valid:
            self.used_budget += amount
            self.save_budget()
            return "Expense recorded successfully."

        return message

    # Display remaining budget
    def get_remaining_budget(self):

        return self.total_budget - self.used_budget
