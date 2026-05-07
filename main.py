"""
Main module for the PyBank ATM System.

This module serves as the entry point for the ATM application.
It provides the user interface and coordinates operations between
the Account and Transaction classes.

The program is launched by running: python main.py
"""

import sys
from account import Account
from transaction import Transaction


def display_welcome():
    """
    Display the welcome banner and main menu.

    This function prints the ATM welcome message and the main
    menu options for the user.
    """
    print("\n" + "=" * 40)
    print("    Welcome to PyBank ATM")
    print("=" * 40)
    print("1. Register")
    print("2. Login")
    print("3. Exit")


def display_transaction_menu():
    """
    Display the transaction menu after successful login.

    This function prints the available transaction options
    for authenticated users.
    """
    print("\n--- Main Menu ---")
    print("1. Withdraw")
    print("2. Deposit")
    print("3. Transfer (EFT)")
    print("4. View Statement")
    print("5. Logout")


def get_input(prompt, sensitive=False):
    """
    Get user input with optional sensitive data handling.

    For sensitive inputs like PINs, the input is masked with asterisks.
    Note: This is a simplified implementation. In a production system,
    consider using the getpass module for secure PIN entry.

    Args:
        prompt (str): The prompt to display to the user.
        sensitive (bool): Whether the input should be masked.

    Returns:
        str: The user's input.
    """
    if sensitive:
        # Simple masking for PIN entry
        # In production, use getpass module
        import getpass
        return getpass.getpass(prompt)
    return input(prompt).strip()


def handle_registration(account):
    """
    Handle the user registration process.

    This function guides the user through the registration flow,
    collecting phone number and PIN, validating input, confirming
    the PIN, and displaying the generated account number.

    Args:
        account (Account): The Account instance to use for registration.

    Returns:
        bool: True if registration was successful, False otherwise.
    """
    print("\n--- Account Registration ---")

    # Get phone number
    phone_number = input("Enter your phone number (10 digits): ").strip()

    # Get PIN (sensitive input)
    pin = get_input("Create a PIN (4-5 digits): ", sensitive=True)
    confirm_pin = get_input("Confirm PIN: ", sensitive=True)

    # Verify PIN confirmation
    if pin != confirm_pin:
        print("Error: PINs do not match. Registration cancelled.")
        return False

    # Attempt registration
    success, message, account_number = account.register(phone_number, pin)

    if success:
        print(f"\nRegistration successful.")
        print(f"Your account number is: {account_number}")
        print("Please save this number. You will need it to receive "
              "transfers.")
        return True
    else:
        print(f"Error: {message}")
        return False


def handle_login(account):
    """
    Handle the user login process with 3-strike lockout.

    This function manages the login flow, tracking failed attempts
    and implementing the 3-strike lockout policy. After 3 consecutive
    failed attempts, the session is terminated.

    Args:
        account (Account): The Account instance to use for login.

    Returns:
        bool: True if login was successful, False otherwise.
    """
    print("\n--- Login ---")

    failed_attempts = 0
    max_attempts = 3

    while failed_attempts < max_attempts:
        phone_number = input("Phone number: ").strip()
        pin = get_input("PIN: ", sensitive=True)

        success, message = account.login(phone_number, pin)

        if success:
            print(f"\n{message} Welcome back.")
            return True
        else:
            failed_attempts += 1
            remaining = max_attempts - failed_attempts
            print(f"Error: {message}")

            if remaining > 0:
                print(f"Attempts remaining: {remaining}")
            else:
                print("\nMaximum login attempts reached. "
                      "Session terminated for security.")
                return False

    return False


def handle_withdraw(account, transaction):
    """
    Handle the withdrawal process.

    This function prompts for the withdrawal amount, validates it,
    processes the withdrawal, and updates the account balance.

    Args:
        account (Account): The logged-in Account instance.
        transaction (Transaction): The Transaction instance for recording.

    Returns:
        bool: True if withdrawal was successful, False otherwise.
    """
    print("\n--- Withdraw ---")

    try:
        amount_input = input("Amount to withdraw: R ").strip()
        amount = float(amount_input)

        if amount <= 0:
            print("Error: Amount must be positive.")
            return False

        current_balance = account.get_balance()

        if amount > current_balance:
            print("Error: Insufficient funds for this withdrawal.")
            return False

        success, message, new_balance = transaction.withdraw(
            account.phone_number,
            account.account_number,
            amount,
            current_balance
        )

        if success:
            account.update_balance(new_balance)
            print(f"\n{message}")
            return True
        else:
            print(f"Error: {message}")
            return False

    except ValueError:
        print("Error: Please enter a valid amount.")
        return False


def handle_deposit(account, transaction):
    """
    Handle the deposit process.

    This function prompts for the deposit amount, validates it,
    processes the deposit, and updates the account balance.

    Args:
        account (Account): The logged-in Account instance.
        transaction (Transaction): The Transaction instance for recording.

    Returns:
        bool: True if deposit was successful, False otherwise.
    """
    print("\n--- Deposit ---")

    try:
        amount_input = input("Amount to deposit: R ").strip()
        amount = float(amount_input)

        if amount <= 0:
            print("Error: Amount must be positive.")
            return False

        current_balance = account.get_balance()

        success, message, new_balance = transaction.deposit(
            account.phone_number,
            account.account_number,
            amount,
            current_balance
        )

        if success:
            account.update_balance(new_balance)
            print(f"\n{message}")
            return True
        else:
            print(f"Error: {message}")
            return False

    except ValueError:
        print("Error: Please enter a valid amount.")
        return False


def handle_transfer(account, transaction):
    """
    Handle the EFT transfer process.

    This function prompts for the recipient's account number and
    transfer amount, validates both, checks for sufficient funds,
    processes the transfer, and updates both accounts.

    Args:
        account (Account): The logged-in Account instance.
        transaction (Transaction): The Transaction instance for recording.

    Returns:
        bool: True if transfer was successful, False otherwise.
    """
    print("\n--- EFT Transfer ---")

    recipient_account = input(
        "Enter recipient account number (8 digits): "
    ).strip()

    # Validate account number format first
    if not recipient_account.isdigit() or len(recipient_account) != 8:
        print("Error: Account number must be exactly 8 digits.")
        return False

    # Check for self-transfer
    if recipient_account == account.account_number:
        print("Error: Cannot transfer to your own account.")
        return False

    try:
        amount_input = input("Amount to transfer: R ").strip()
        amount = float(amount_input)

        if amount <= 0:
            print("Error: Amount must be positive.")
            return False

        current_balance = account.get_balance()

        if amount > current_balance:
            print("Error: Insufficient funds for this transfer.")
            return False

        # Attempt transfer (validates recipient and updates balances)
        success, message, new_balance = account.transfer_update(
            recipient_account,
            amount
        )

        if success:
            # Record outgoing EFT for sender
            transaction.record_eft_out(
                account.phone_number,
                account.account_number,
                amount,
                new_balance
            )

            # Get recipient info and record incoming EFT
            recipient_data = account._find_account_by_number(recipient_account)
            if recipient_data:
                recipient_new_balance = float(
                    recipient_data["balance"]
                ) + amount
                transaction.record_eft_in(
                    recipient_data["phone_number"],
                    recipient_account,
                    amount,
                    recipient_new_balance
                )

            print(f"\nTransfer successful. R{amount:.2f} sent to account "
                  f"{recipient_account}.")
            print(f"Your new balance: R{new_balance:.2f}")
            return True
        else:
            print(f"Error: {message}")
            return False

    except ValueError:
        print("Error: Please enter a valid amount.")
        return False


def handle_statement(account, transaction):
    """
    Handle the statement viewing process.

    This function retrieves and displays all transactions for the
    currently logged-in user, formatted for readability.

    Args:
        account (Account): The logged-in Account instance.
        transaction (Transaction): The Transaction instance for queries.

    Returns:
        bool: True always after displaying the statement.
    """
    print("\n--- Statement ---")

    transactions = transaction.get_statement(account.phone_number)
    statement = transaction.format_statement(transactions)
    print(statement)

    return True


def main():
    """
    Main function that runs the ATM system.

    This function initializes the system, displays menus, and handles
    user interaction through the main program loop. It coordinates
    between the Account and Transaction classes to provide full
    ATM functionality.
    """
    # Initialize account and transaction handlers
    account = Account()
    transaction = Transaction()

    # Main program loop
    while True:
        display_welcome()

        try:
            choice = input("\nSelect an option: ").strip()

            if choice == "1":
                # Registration
                handle_registration(account)

            elif choice == "2":
                # Login
                if handle_login(account):
                    # Transaction menu loop
                    while True:
                        display_transaction_menu()

                        try:
                            txn_choice = input(
                                "\nSelect an option: "
                            ).strip()

                            if txn_choice == "1":
                                # Withdraw
                                handle_withdraw(account, transaction)

                            elif txn_choice == "2":
                                # Deposit
                                handle_deposit(account, transaction)

                            elif txn_choice == "3":
                                # Transfer
                                handle_transfer(account, transaction)

                            elif txn_choice == "4":
                                # Statement
                                handle_statement(account, transaction)

                            elif txn_choice == "5":
                                # Logout
                                print("\nLogged out. Stay safe.")
                                # Reset account state
                                account = Account()
                                break

                            else:
                                print("Invalid option. "
                                      "Please try again.")

                        except KeyboardInterrupt:
                            print("\n\nOperation cancelled.")

                # After login session ends, create fresh account instance
                account = Account()

            elif choice == "3":
                # Exit
                print("\nThank you for using PyBank ATM. Goodbye!")
                sys.exit(0)

            else:
                print("Invalid option. Please try again.")

        except KeyboardInterrupt:
            print("\n\nThank you for using PyBank ATM. Goodbye!")
            sys.exit(0)


if __name__ == "__main__":
    main()
