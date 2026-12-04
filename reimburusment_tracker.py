import json
import os
from datetime import datetime
from finance.finance_officer import FinanceOfficer
from finance.policy_manager import PolicyManager

FILE_NAME = "reimbursement_data.json"


# Load saved requests
def load_requests():
    if os.path.exists(FILE_NAME):
        try:
            with open(FILE_NAME, "r") as file:
                return json.load(file)
        except (json.JSONDecodeError, OSError):
            return []
    return []


# Save requests
def save_requests():
    with open(FILE_NAME, "w") as file:
        json.dump(requests, file, indent=4)


requests = load_requests()

finance_officer = FinanceOfficer()
policy_manager = PolicyManager()

# Generate request ID
def generate_id():
    if not requests:
        return 1
    return max(r["id"] for r in requests) + 1


# Submit expense request
def submit_expense():
    print("\n--- SUBMIT EXPENSE REQUEST ---")

    name = input("Enter member name: ").strip()
    if not name:
        print("Member name cannot be empty.")
        return

    category = input("Enter expense category: ").strip()
    if not category:
        print("Category cannot be empty.")
        return

    try:
        amount = float(input("Enter expense amount (Rs.): "))
        if amount <= 0:
            print("Amount must be greater than zero.")
            return
    except ValueError:
        print("Please enter a valid amount.")
        return

    description = input("Enter expense description: ").strip()
    receipt = input("Enter sample receipt filename: ").strip()

    if not receipt:
        receipt = "No receipt provided"

    request = {
        "id": generate_id(),
        "member": name,
        "category": category,
        "amount": amount,
        "description": description,
        "receipt": receipt,
        "date": datetime.now().strftime("%d-%m-%Y"),
        "status": "Pending",
        "payment": "Not Applicable"
    }

    requests.append(request)
    save_requests()

    print("\nExpense request submitted successfully!")
    print("Request ID:", request["id"])


# View all requests
def view_requests():
    print("\n--- ALL REIMBURSEMENT REQUESTS ---")

    if not requests:
        print("No requests found.")
        return

    for r in requests:
        print("\nRequest ID:", r["id"])
        print("Member:", r["member"])
        print("Category:", r["category"])
        print("Amount: Rs.", r["amount"])
        print("Description:", r["description"])
        print("Receipt:", r["receipt"])
        print("Date:", r["date"])
        print("Approval Status:", r["status"])
        print("Payment Status:", r["payment"])
        print("-" * 35)


# Approve or reject request
def review_request():
    print("\n--- REVIEW REQUEST ---")

    try:
        request_id = int(input("Enter request ID: "))
    except ValueError:
        print("Invalid request ID.")
        return

    for r in requests:
        if r["id"] == request_id:

            if r["status"] != "Pending":
                print("This request has already been reviewed.")
                return

            print("\nMember:", r["member"])
            print("Amount: Rs.", r["amount"])
            print("Category:", r["category"])
            print("Receipt:", r["receipt"])

            print("\n1. Approve")
            print("2. Reject")

            choice = input("Enter your choice: ")

            if choice == "1":
                r["status"] = "Approved"
                r["payment"] = "Pending"
                print("Request approved successfully!")

            elif choice == "2":
                r["status"] = "Rejected"
                r["payment"] = "Not Applicable"
                print("Request rejected.")

            else:
                print("Invalid choice.")
                return

            save_requests()
            return

    print("Request ID not found.")



def record_payment():
    print("\n--- RECORD PAYMENT ---")

    try:
        request_id = int(input("Enter request ID: "))
    except ValueError:
        print("Invalid request ID.")
        return

    for r in requests:
        if r["id"] == request_id:

            # Check whether request is approved
            if r["status"] != "Approved":
                print("Only approved requests can be paid.")
                return

            # Check whether already paid
            if r["payment"] == "Paid":
                print("Payment has already been recorded.")
                return

            # Validate company policy
            is_valid, message = policy_manager.validate_policy(
                r["category"], r["amount"]
            )

            if not is_valid:
                print("Policy rejected:", message)
                return

            # Check available budget
            is_available, message = policy_manager.check_budget(
                r["amount"]
            )

            if not is_available:
                print("Budget rejected:", message)
                return

            print("Member:", r["member"])
            print("Amount: Rs.", r["amount"])

            choice = input("Confirm payment? (yes/no): ").lower()

            if choice == "yes":

                # Process payment
                result = finance_officer.process_payment(r)

                if result.startswith("Payment successful"):

                    # Deduct budget after successful payment
                    budget_result = policy_manager.record_expense(
                        r["amount"]
                    )

                    if budget_result == "Expense recorded successfully.":
                        save_requests()
                        print(result)
                        print("Payment recorded successfully!")
                    else:
                        print("Budget update failed:", budget_result)

                else:
                    print(result)

            else:
                print("Payment not recorded.")

            return

    print("Request ID not found.")


# Main menu
def main():
    while True:
        print("\n================================")
        print("   REIMBURSEMENT REQUEST TRACKER")
        print("================================")
        print("1. Submit Expense Request")
        print("2. View All Requests")
        print("3. Approve / Reject Request")
        print("4. Record Payment")
        print("5. Exit")

        choice = input("\nEnter your choice: ")

        if choice == "1":
            submit_expense()

        elif choice == "2":
            view_requests()

        elif choice == "3":
            review_request()

        elif choice == "4":
            record_payment()

        elif choice == "5":
            print("Thank you for using Reimbursement Tracker!")
            break

        else:
            print("Invalid choice. Please try again.")


# Run the application
if __name__ == "__main__":
    main()