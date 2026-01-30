"""
AES-256-GCM encryption service for STM data.
"""
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.backends import default_backend
import os
import base64
from config import get_settings

settings = get_settings()


class EncryptionService:
    """Handle AES-256-GCM encryption/decryption."""
    
    def __init__(self):
        # Derive 32-byte key from settings
        key_material = settings.STM_ENCRYPTION_KEY.encode('utf-8')
        
        # Ensure 32 bytes (256 bits)
        if len(key_material) < 32:
            # Pad with zeros
            key_material = key_material.ljust(32, b'\0')
        elif len(key_material) > 32:
            # Use first 32 bytes
            key_material = key_material[:32]
        
        self.aesgcm = AESGCM(key_material)
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt plaintext string.
        Returns: base64-encoded ciphertext with nonce
        """
        # Generate random 12-byte nonce
        nonce = os.urandom(12)
        
        # Encrypt
        plaintext_bytes = plaintext.encode('utf-8')
        ciphertext = self.aesgcm.encrypt(nonce, plaintext_bytes, None)
        
        # Combine nonce + ciphertext and base64 encode
        combined = nonce + ciphertext
        encoded = base64.b64encode(combined).decode('ascii')
        
        return encoded
    
    def decrypt(self, encrypted: str) -> str:
        """
        Decrypt base64-encoded ciphertext.
        Returns: plaintext string
        Raises: cryptography.exceptions.InvalidTag if decryption fails
        """
        # Decode base64
        combined = base64.b64decode(encrypted.encode('ascii'))
        
        # Split nonce and ciphertext
        nonce = combined[:12]
        ciphertext = combined[12:]
        
        # Decrypt
        plaintext_bytes = self.aesgcm.decrypt(nonce, ciphertext, None)
        plaintext = plaintext_bytes.decode('utf-8')
        
        return plaintext


# Singleton instance
_encryption_service = None


def get_encryption_service() -> EncryptionService:
    """Get encryption service singleton."""
    global _encryption_service
    if _encryption_service is None:
        _encryption_service = EncryptionService()
    return _encryption_service
