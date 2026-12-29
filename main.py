from models.user import User
from models.reimbursement import Reimbursement
from models.receipt import Receipt
from storage.json_storage import JSONStorage
from services.validation import ValidationService
from staff import main as staff_portal
from employee import (
    main as employee_portal,
    banner, section, menu_line, ask, success, error, info, show_claims,
)


users_db = JSONStorage("data/users.json")
claims_db = JSONStorage("data/reimbursements.json")
receipts_db = JSONStorage("data/receipts.json")


def register_user():
    try:
        user = User(
            input("User ID: "),
            input("Name: "),
            input("Email: "),
            input("Password: "),
            input("Role (employee/manager/finance/admin): ") or "employee"
        )

        users_db.add_record(user.to_dict(), "user_id")
        print("User registered successfully!")

    except (ValueError, TypeError) as error:
        print("Error:", error)


def create_reimbursement():
    try:
        employee_id = input("Employee ID: ")
        users = users_db.load_data()

        ValidationService.validate_employee_exists(employee_id, users)

        claim = Reimbursement(
            input("Claim ID: "),
            employee_id,
            input("Trip/Project ID: "),
            input("Category: "),
            input("Amount: "),
            input("Description: ")
        )

        claims_db.add_record(claim.to_dict(), "claim_id")
        print("Reimbursement submitted successfully!")

    except (ValueError, TypeError) as error:
        print("Error:", error)


def add_receipt():
    try:
        claim_id = input("Claim ID: ")
        claims = claims_db.load_data()

        ValidationService.validate_claim_exists(claim_id, claims)

        claim = claims_db.get_record_by_id(claim_id, "claim_id")

        receipt = Receipt(
            input("Receipt ID: "),
            claim_id,
            input("Merchant name: "),
            input("Receipt date (YYYY-MM-DD): "),
            input("Receipt amount: "),
            input("Receipt number: "),
            input("Filename: ")
        )

        ValidationService.validate_receipt_claim(
            receipt.to_dict(), claim
        )

        receipts_db.add_record(receipt.to_dict(), "receipt_id")
        print("Receipt added successfully!")

    except (ValueError, TypeError) as error:
        print("Error:", error)


def view_reimbursements():
    claims = claims_db.load_data()

    if not claims:
        info("No reimbursement records found.")
        return

    show_claims([Reimbursement(**claim) for claim in claims])


def main():
    banner("SMARTREIMBURSE AI", "Employee Reimbursement Management")

    while True:
        section("Main menu")
        menu_line(1, "👤", "Register User")
        menu_line(2, "📝", "Submit Reimbursement")
        menu_line(3, "🧾", "Add Receipt")
        menu_line(4, "📋", "View Reimbursements")
        menu_line(5, "🧳", "Employee Portal")
        menu_line(6, "⚖️ ", "Manager / Finance Portal (approve, reject, pay)")
        menu_line(7, "🚪", "Exit")

        choice = ask("Enter your choice: ").strip()

        if choice == "1":
            register_user()
        elif choice == "2":
            create_reimbursement()
        elif choice == "3":
            add_receipt()
        elif choice == "4":
            view_reimbursements()
        elif choice == "5":
            employee_portal()
        elif choice == "6":
            staff_portal()
        elif choice == "7":
            success("Thank you for using SmartReimburse AI!")
            break
        else:
            error("Invalid choice. Try again.")


if __name__ == "__main__":
    main()