"""
Generate secrets for .env file.
Run: python scripts/generate_secrets.py
"""
import secrets


def generate_secret(length: int = 32) -> str:
    """Generate a random secret key."""
    return secrets.token_hex(length)


if __name__ == "__main__":
    print("# Generated secrets for .env file")
    print(f"SECRET_KEY={generate_secret(32)}")
    print(f"STM_ENCRYPTION_KEY={generate_secret(32)}")
