"""Make the OWNER_PASSWORD_HASH line for .env. The password is not shown or saved."""
from getpass import getpass

from argon2 import PasswordHasher

password = getpass("Choose the demo owner password (typing stays hidden): ")
if len(password) < 8:
    raise SystemExit("Use at least 8 characters.")
if password != getpass("Type it again: "):
    raise SystemExit("The passwords did not match.")
print("\nPaste this line into .env, including the quotes:\n")
print(f"OWNER_PASSWORD_HASH='{PasswordHasher().hash(password)}'")
