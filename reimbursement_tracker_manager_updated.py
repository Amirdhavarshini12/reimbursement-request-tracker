import json
import os
from datetime import datetime

FILE_NAME = "reimbursement_data.json"


# -------------------- DATA STORAGE --------------------

def load_requests():
    """Load reimbursement requests from the JSON file."""
    if os.path.exists(FILE_NAME):
        try:
            with open(FILE_NAME, "r", encoding="utf-8") as file:
                data = json.load(file)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []
    return []


requests = load_requests()


def save_requests():
    """Save all reimbursement requests to the JSON file."""
    with open(FILE_NAME, "w", encoding="utf-8") as file:
        json.dump(requests, file, indent=4)


def generate_id():
    if not requests:
        return 1
    return max(r.get("id", 0) for r in requests) + 1


def current_time():
    return datetime.now().strftime("%d-%m-%Y %I:%M %p")


def find_request(request_id):
    for request in requests:
        if request.get("id") == request_id:
            return request
    return None


# -------------------- EMPLOYEE FUNCTIONALITY --------------------

def find_duplicate_receipt(receipt_name):
    """Return an existing request if the same receipt filename was used."""
    cleaned_name = receipt_name.strip().casefold()

    if not cleaned_name or cleaned_name.casefold() == "no receipt provided":
        return None

    for request in requests:
        old_receipt = request.get("receipt", "").strip().casefold()
        if old_receipt == cleaned_name:
            return request

    return None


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
    receipt = input("Enter receipt filename: ").strip()

    if not receipt:
        receipt = "No receipt provided"

    # Check whether this receipt filename has already been submitted.
    duplicate = find_duplicate_receipt(receipt)
    if duplicate:
        print(
            "\nDuplicate receipt detected! "
            f"It was already used in Request ID {duplicate['id']}."
        )
        print("This request was not submitted.")
        return

    request = {
        "id": generate_id(),
        "member": name,
        "category": category,
        "amount": amount,
        "description": description,
        "receipt": receipt,
        "date": datetime.now().strftime("%d-%m-%Y"),
        "status": "Pending",
        "payment": "Not Applicable",
        "rejection_reason": "",
        "approval_history": []
    }

    requests.append(request)
    save_requests()

    print("\nExpense request submitted successfully!")
    print("Request ID:", request["id"])


# -------------------- MANAGER AND APPROVAL MANAGEMENT --------------------

class Manager:
    """Handles viewing, approving, rejecting and tracking requests."""

    def __init__(self, name):
        self.name = name

    def view_requests(self):
        print("\n--- ALL REIMBURSEMENT REQUESTS ---")

        if not requests:
            print("No requests found.")
            return

        for request in requests:
            print("\nRequest ID:", request.get("id"))
            print("Member:", request.get("member"))
            print("Category:", request.get("category"))
            print("Amount: Rs.", request.get("amount"))
            print("Description:", request.get("description"))
            print("Receipt:", request.get("receipt"))
            print("Date:", request.get("date"))
            print("Approval Status:", request.get("status", "Pending"))
            print("Payment Status:", request.get("payment", "Not Applicable"))

            if request.get("status") == "Rejected":
                print("Rejection Reason:", request.get("rejection_reason", ""))

            print("-" * 40)

    def review_request(self):
        print("\n--- APPROVE / REJECT REQUEST ---")

        try:
            request_id = int(input("Enter request ID: "))
        except ValueError:
            print("Please enter a valid request ID.")
            return

        request = find_request(request_id)

        if request is None:
            print("Request ID not found.")
            return

        if request.get("status", "Pending") != "Pending":
            print("This request has already been reviewed.")
            return

        print("\nMember:", request.get("member"))
        print("Amount: Rs.", request.get("amount"))
        print("Category:", request.get("category"))
        print("Receipt:", request.get("receipt"))

        print("\n1. Approve")
        print("2. Reject")
        choice = input("Enter your choice: ").strip()

        if choice == "1":
            request["status"] = "Approved"
            request["payment"] = "Pending"
            request["rejection_reason"] = ""
            action = "Approved"
            reason = ""
            print("Request approved successfully!")

        elif choice == "2":
            reason = input("Enter reason for rejection: ").strip()
            if not reason:
                print("A rejection reason is required.")
                return

            request["status"] = "Rejected"
            request["payment"] = "Not Applicable"
            request["rejection_reason"] = reason
            action = "Rejected"
            print("Request rejected successfully.")

        else:
            print("Invalid choice.")
            return

        # Keep a record of every manager decision.
        request.setdefault("approval_history", []).append({
            "manager": self.name,
            "action": action,
            "reason": reason,
            "date_time": current_time()
        })

        save_requests()

    def view_approval_history(self):
        print("\n--- APPROVAL HISTORY ---")
        found_history = False

        for request in requests:
            # Add history field for older saved requests created by the
            # original version of the project.
            history = request.get("approval_history", [])

            for entry in history:
                found_history = True
                print("\nRequest ID:", request.get("id"))
                print("Employee:", request.get("member"))
                print("Manager:", entry.get("manager"))
                print("Action:", entry.get("action"))
                print("Reason:", entry.get("reason") or "Not applicable")
                print("Date and time:", entry.get("date_time"))
                print("-" * 40)

        if not found_history:
            print("No approval history available yet.")

    def check_duplicate_receipt(self):
        print("\n--- DUPLICATE RECEIPT CHECK ---")
        receipt_name = input("Enter receipt filename to check: ").strip()

        if not receipt_name:
            print("Receipt filename cannot be empty.")
            return

        duplicate = find_duplicate_receipt(receipt_name)

        if duplicate:
            print("Duplicate receipt found!")
            print("Already used in Request ID:", duplicate.get("id"))
            print("Submitted by:", duplicate.get("member"))
            print("Receipt:", duplicate.get("receipt"))
        else:
            print("No matching receipt filename found.")


# -------------------- PAYMENT FUNCTIONALITY --------------------

def record_payment():
    print("\n--- RECORD PAYMENT ---")

    try:
        request_id = int(input("Enter request ID: "))
    except ValueError:
        print("Invalid request ID.")
        return

    request = find_request(request_id)

    if request is None:
        print("Request ID not found.")
        return

    if request.get("status") != "Approved":
        print("Only approved requests can be paid.")
        return

    if request.get("payment") == "Paid":
        print("Payment has already been recorded.")
        return

    print("Member:", request.get("member"))
    print("Amount: Rs.", request.get("amount"))
    print("Payment Status:", request.get("payment"))

    choice = input("Confirm payment? (yes/no): ").strip().lower()

    if choice == "yes":
        request["payment"] = "Paid"
        save_requests()
        print("Payment recorded successfully!")
    else:
        print("Payment not recorded.")


# -------------------- MAIN MENU --------------------

def main():
    manager_name = input("Enter manager name: ").strip()
    if not manager_name:
        manager_name = "Manager"

    manager = Manager(manager_name)

    while True:
        print("\n================================")
        print("   REIMBURSEMENT REQUEST TRACKER")
        print("================================")
        print("1. Submit Expense Request (Employee)")
        print("2. View All Requests (Manager)")
        print("3. Approve / Reject Request (Manager)")
        print("4. Record Payment")
        print("5. View Approval History (Manager)")
        print("6. Check Duplicate Receipt (Manager)")
        print("7. Exit")

        choice = input("\nEnter your choice: ").strip()

        if choice == "1":
            submit_expense()
        elif choice == "2":
            manager.view_requests()
        elif choice == "3":
            manager.review_request()
        elif choice == "4":
            record_payment()
        elif choice == "5":
            manager.view_approval_history()
        elif choice == "6":
            manager.check_duplicate_receipt()
        elif choice == "7":
            print("Thank you for using Reimbursement Tracker!")
            break
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()
