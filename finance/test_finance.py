
from policy_manager import PolicyManager


# Create PolicyManager object
policy = PolicyManager()

print("TEST 1: Valid travel expense")
print(policy.validate_policy("Travel", 5000))

print("\nTEST 2: Expense exceeds policy limit")
print(policy.validate_policy("Travel", 15000))

print("\nTEST 3: Invalid expense category")
print(policy.validate_policy("Shopping", 1000))

print("\nTEST 4: Budget is available")
print(policy.check_budget(10000))

print("\nTEST 5: Insufficient budget")
policy.record_expense(45000)
print(policy.check_budget(10000))

print("\nRemaining Budget:", policy.get_remaining_budget())
