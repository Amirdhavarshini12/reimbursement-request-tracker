
# SmartReimburse AI

An AI-powered Employee Reimbursement Request Tracker designed to simplify expense submission, approval, verification, and payment management.

## Project Overview

SmartReimburse AI helps organizations manage employee reimbursement requests through a centralized system.

## Team Modules

1. **Core Architecture and Data Management** – User, Reimbursement and Receipt models, JSON storage, validation and integration.
2. **Employee and Trip Management** – Employee workflows and trip/project details.
3. **Manager and Duplicate Detection** – Approval workflows and duplicate receipt identification.
4. **Finance and Policy Validation** – Payment processing and company expense policy checks.
5. **Analytics and Reporting** – Reports, CSV exports, anomaly detection, notifications and audit reporting.

## Current Project Structure

```text
reimbursement-request-tracker/
│
├── main.py
├── models/
│   ├── user.py
│   ├── reimbursement.py
│   └── receipt.py
├── services/
│   └── validation.py
├── storage/
│   └── json_storage.py
├── data/
│   ├── users.json
│   ├── reimbursements.json
│   └── receipts.json
└── tests/
    └── test_core.py
```

## Current Features

- User registration and role validation
- Reimbursement creation and validation
- Mandatory trip/project context
- Receipt information validation
- JSON-based data storage
- Employee-to-reimbursement relationships
- Receipt-to-reimbursement relationships
- Automated unit tests

## Requirements

- Python 3.10 or above
- No external packages required for the current core module

## How to Run

Clone the repository:

```bash
git clone https://github.com/Amirdhavarshini12/reimbursement-request-tracker.git
```

Move into the project directory:

```bash
cd reimbursement-request-tracker
```

Run the application:

```bash
python main.py
```

## Run Tests

```bash
python -m unittest discover -s tests -v
```

## Future Enhancements

- OCR-based receipt extraction
- Automatic expense categorization
- Duplicate receipt detection
- Company policy validation
- AI-based anomaly detection
- Finance analytics and downloadable reports
- Notifications and audit logs

## Project Status

Core architecture and data management module implemented. Other team modules are under development.
