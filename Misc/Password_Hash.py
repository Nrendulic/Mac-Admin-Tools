import hashlib
import os

def hash_password(password):
    # Generate a random salt
    salt = os.urandom(16)
    # Create a hash object
    hash_obj = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)
    # Return the salt and the hashed password
    return salt, hash_obj

password = "yourPassword"
salt, hashed_password = hash_password(password)

# Convert the salt and hashed password to hex for storage/display
salt_hex = salt.hex()
hashed_password_hex = hashed_password.hex()

print(f"Salt: {salt_hex}")
print(f"Hashed Password: {hashed_password_hex}")
