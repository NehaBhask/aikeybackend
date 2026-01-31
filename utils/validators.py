"""
Input validation utilities.
"""
import re
from typing import Optional
from pydantic import BaseModel, validator, Field


class Validators:
    """Common input validators."""
    
    # Regex patterns
    EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9_-]{3,30}$')
    PASSWORD_MIN_LENGTH = 8
    PASSWORD_MAX_LENGTH = 128
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """
        Validate email format.
        
        Args:
            email: Email address to validate
        
        Returns:
            True if valid email format
        """
        if not email:
            return False
        
        return bool(Validators.EMAIL_PATTERN.match(email))
    
    @staticmethod
    def validate_password(password: str) -> tuple:
        """
        Validate password strength.
        
        Requirements:
        - Minimum 8 characters
        - Maximum 128 characters
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one digit
        
        Args:
            password: Password to validate
        
        Returns:
            (is_valid, error_message)
        """
        if not password:
            return (False, "Password cannot be empty")
        
        if len(password) < Validators.PASSWORD_MIN_LENGTH:
            return (False, f"Password must be at least {Validators.PASSWORD_MIN_LENGTH} characters")
        
        if len(password) > Validators.PASSWORD_MAX_LENGTH:
            return (False, f"Password must be at most {Validators.PASSWORD_MAX_LENGTH} characters")
        
        if not re.search(r'[A-Z]', password):
            return (False, "Password must contain at least one uppercase letter")
        
        if not re.search(r'[a-z]', password):
            return (False, "Password must contain at least one lowercase letter")
        
        if not re.search(r'\d', password):
            return (False, "Password must contain at least one digit")
        
        return (True, "")
    
    @staticmethod
    def validate_username(username: str) -> tuple:
        """
        Validate username format.
        
        Requirements:
        - 3-30 characters
        - Only alphanumeric, underscore, hyphen
        
        Args:
            username: Username to validate
        
        Returns:
            (is_valid, error_message)
        """
        if not username:
            return (False, "Username cannot be empty")
        
        if not Validators.USERNAME_PATTERN.match(username):
            return (False, "Username must be 3-30 characters (letters, numbers, _, -)")
        
        return (True, "")
    
    @staticmethod
    def validate_text_length(
        text: str,
        min_length: int = 0,
        max_length: int = 10000,
        field_name: str = "Text"
    ) -> tuple:
        """
        Validate text length.
        
        Args:
            text: Text to validate
            min_length: Minimum length
            max_length: Maximum length
            field_name: Name of field (for error message)
        
        Returns:
            (is_valid, error_message)
        """
        if text is None:
            return (False, f"{field_name} cannot be None")
        
        length = len(text)
        
        if length < min_length:
            return (False, f"{field_name} must be at least {min_length} characters")
        
        if length > max_length:
            return (False, f"{field_name} must be at most {max_length} characters")
        
        return (True, "")
    
    @staticmethod
    def sanitize_text(text: str) -> str:
        """
        Sanitize text input.
        
        Removes:
        - Leading/trailing whitespace
        - Control characters
        - Excessive newlines
        
        Args:
            text: Text to sanitize
        
        Returns:
            Sanitized text
        """
        if not text:
            return ""
        
        # Strip whitespace
        sanitized = text.strip()
        
        # Remove control characters (except newlines/tabs)
        sanitized = re.sub(r'[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F]', '', sanitized)
        
        # Collapse multiple newlines to max 2
        sanitized = re.sub(r'\n{3,}', '\n\n', sanitized)
        
        # Collapse multiple spaces to single space
        sanitized = re.sub(r' {2,}', ' ', sanitized)
        
        return sanitized
    
    @staticmethod
    def validate_url(url: str) -> bool:
        """
        Validate URL format.
        
        Args:
            url: URL to validate
        
        Returns:
            True if valid URL format
        """
        if not url:
            return False
        
        # Basic URL pattern
        url_pattern = re.compile(
            r'^https?://'  # http:// or https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain
            r'localhost|'  # localhost
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP
            r'(?::\d+)?'  # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE)
        
        return bool(url_pattern.match(url))
    
    @staticmethod
    def validate_app_name(app_name: str) -> tuple:
        """
        Validate application name.
        
        Requirements:
        - 1-100 characters
        - No control characters
        
        Args:
            app_name: Application name
        
        Returns:
            (is_valid, error_message)
        """
        if not app_name:
            return (False, "App name cannot be empty")
        
        # Check length
        if len(app_name) > 100:
            return (False, "App name too long (max 100 characters)")
        
        # Check for control characters
        if re.search(r'[\x00-\x1F\x7F]', app_name):
            return (False, "App name contains invalid characters")
        
        return (True, "")
    
    @staticmethod
    def validate_confidence_score(score: float) -> tuple:
        """
        Validate confidence score.
        
        Requirements:
        - Between 0.0 and 1.0
        
        Args:
            score: Confidence score
        
        Returns:
            (is_valid, error_message)
        """
        if not isinstance(score, (int, float)):
            return (False, "Confidence score must be a number")
        
        if score < 0.0 or score > 1.0:
            return (False, "Confidence score must be between 0.0 and 1.0")
        
        return (True, "")
    
    @staticmethod
    def validate_positive_integer(value: int, field_name: str = "Value") -> tuple:
        """
        Validate positive integer.
        
        Args:
            value: Integer to validate
            field_name: Name of field
        
        Returns:
            (is_valid, error_message)
        """
        if not isinstance(value, int):
            return (False, f"{field_name} must be an integer")
        
        if value <= 0:
            return (False, f"{field_name} must be positive")
        
        return (True, "")
