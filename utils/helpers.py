"""
General helper utilities.
"""
import hashlib
import secrets
import time
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
import json


class TimeHelpers:
    """Time and timestamp utilities."""
    
    @staticmethod
    def current_timestamp() -> float:
        """Get current Unix timestamp."""
        return time.time()
    
    @staticmethod
    def current_datetime() -> datetime:
        """Get current datetime (UTC)."""
        return datetime.utcnow()
    
    @staticmethod
    def datetime_to_timestamp(dt: datetime) -> float:
        """Convert datetime to Unix timestamp."""
        return dt.timestamp()
    
    @staticmethod
    def timestamp_to_datetime(ts: float) -> datetime:
        """Convert Unix timestamp to datetime."""
        return datetime.fromtimestamp(ts)
    
    @staticmethod
    def format_datetime(dt: datetime, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
        """Format datetime as string."""
        return dt.strftime(fmt)
    
    @staticmethod
    def time_ago(timestamp: float) -> str:
        """
        Get human-readable time ago string.
        
        Examples: "5 seconds ago", "2 minutes ago", "1 hour ago"
        """
        now = time.time()
        diff = now - timestamp
        
        if diff < 60:
            return f"{int(diff)} seconds ago"
        elif diff < 3600:
            return f"{int(diff / 60)} minutes ago"
        elif diff < 86400:
            return f"{int(diff / 3600)} hours ago"
        else:
            return f"{int(diff / 86400)} days ago"
    
    @staticmethod
    def add_seconds(dt: datetime, seconds: int) -> datetime:
        """Add seconds to datetime."""
        return dt + timedelta(seconds=seconds)
    
    @staticmethod
    def add_minutes(dt: datetime, minutes: int) -> datetime:
        """Add minutes to datetime."""
        return dt + timedelta(minutes=minutes)
    
    @staticmethod
    def add_hours(dt: datetime, hours: int) -> datetime:
        """Add hours to datetime."""
        return dt + timedelta(hours=hours)
    
    @staticmethod
    def add_days(dt: datetime, days: int) -> datetime:
        """Add days to datetime."""
        return dt + timedelta(days=days)


class StringHelpers:
    """String manipulation utilities."""
    
    @staticmethod
    def truncate(text: str, max_length: int, suffix: str = "...") -> str:
        """
        Truncate text to max length.
        
        Args:
            text: Text to truncate
            max_length: Maximum length
            suffix: Suffix to add if truncated
        
        Returns:
            Truncated text
        """
        if len(text) <= max_length:
            return text
        
        return text[:max_length - len(suffix)] + suffix
    
    @staticmethod
    def generate_random_string(length: int = 32) -> str:
        """Generate random hex string."""
        return secrets.token_hex(length // 2)
    
    @staticmethod
    def hash_string(text: str, algorithm: str = "sha256") -> str:
        """
        Hash string using specified algorithm.
        
        Args:
            text: Text to hash
            algorithm: Hash algorithm ("sha256", "sha512", "md5")
        
        Returns:
            Hex digest of hash
        """
        if algorithm == "sha256":
            return hashlib.sha256(text.encode()).hexdigest()
        elif algorithm == "sha512":
            return hashlib.sha512(text.encode()).hexdigest()
        elif algorithm == "md5":
            return hashlib.md5(text.encode()).hexdigest()
        else:
            raise ValueError(f"Unknown hash algorithm: {algorithm}")
    
    @staticmethod
    def slugify(text: str) -> str:
        """
        Convert text to URL-safe slug.
        
        Example: "Hello World!" -> "hello-world"
        """
        import re
        
        # Lowercase
        slug = text.lower()
        
        # Replace non-alphanumeric with hyphens
        slug = re.sub(r'[^a-z0-9]+', '-', slug)
        
        # Remove leading/trailing hyphens
        slug = slug.strip('-')
        
        return slug


class DictHelpers:
    """Dictionary manipulation utilities."""
    
    @staticmethod
    def deep_get(data: Dict, key_path: str, default: Any = None, separator: str = ".") -> Any:
        """
        Get value from nested dict using dot notation.
        
        Example:
            data = {"user": {"profile": {"name": "John"}}}
            deep_get(data, "user.profile.name") -> "John"
        
        Args:
            data: Dictionary to search
            key_path: Dot-separated key path
            default: Default value if not found
            separator: Key separator (default: ".")
        
        Returns:
            Value at key path or default
        """
        keys = key_path.split(separator)
        value = data
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    @staticmethod
    def deep_set(data: Dict, key_path: str, value: Any, separator: str = ".") -> None:
        """
        Set value in nested dict using dot notation.
        
        Example:
            data = {}
            deep_set(data, "user.profile.name", "John")
            # data = {"user": {"profile": {"name": "John"}}}
        """
        keys = key_path.split(separator)
        current = data
        
        for key in keys[:-1]:
            if key not in current or not isinstance(current[key], dict):
                current[key] = {}
            current = current[key]
        
        current[keys[-1]] = value
    
    @staticmethod
    def merge_dicts(*dicts: Dict) -> Dict:
        """
        Merge multiple dictionaries (later dicts override earlier).
        
        Args:
            *dicts: Dictionaries to merge
        
        Returns:
            Merged dictionary
        """
        result = {}
        for d in dicts:
            result.update(d)
        return result
    
    @staticmethod
    def filter_none(data: Dict) -> Dict:
        """Remove keys with None values from dict."""
        return {k: v for k, v in data.items() if v is not None}
    
    @staticmethod
    def filter_empty(data: Dict) -> Dict:
        """Remove keys with empty/None values from dict."""
        def is_empty(value):
            return value is None or value == "" or value == [] or value == {}
        
        return {k: v for k, v in data.items() if not is_empty(v)}


class JSONHelpers:
    """JSON serialization utilities."""
    
    @staticmethod
    def safe_json_dumps(data: Any, indent: Optional[int] = None, default: str = "{}") -> str:
        """
        Safely serialize data to JSON string.
        
        Falls back to default if serialization fails.
        """
        try:
            return json.dumps(data, indent=indent, ensure_ascii=False)
        except (TypeError, ValueError):
            return default
    
    @staticmethod
    def safe_json_loads(text: str, default: Any = None) -> Any:
        """
        Safely deserialize JSON string.
        
        Falls back to default if deserialization fails.
        """
        try:
            return json.loads(text)
        except (json.JSONDecodeError, TypeError, ValueError):
            return default


class ListHelpers:
    """List manipulation utilities."""
    
    @staticmethod
    def chunk_list(lst: List, chunk_size: int) -> List[List]:
        """
        Split list into chunks of specified size.
        
        Example:
            chunk_list([1,2,3,4,5], 2) -> [[1,2], [3,4], [5]]
        """
        return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]
    
    @staticmethod
    def flatten(nested_list: List[List]) -> List:
        """
        Flatten nested list one level.
        
        Example:
            flatten([[1,2], [3,4]]) -> [1,2,3,4]
        """
        return [item for sublist in nested_list for item in sublist]
    
    @staticmethod
    def unique(lst: List) -> List:
        """Remove duplicates while preserving order."""
        seen = set()
        result = []
        for item in lst:
            if item not in seen:
                seen.add(item)
                result.append(item)
        return result
    
    @staticmethod
    def batch_process(
        items: List,
        batch_size: int,
        process_func: callable
    ) -> List:
        """
        Process list in batches.
        
        Args:
            items: Items to process
            batch_size: Size of each batch
            process_func: Function to apply to each batch
        
        Returns:
            List of results from each batch
        """
        results = []
        for batch in ListHelpers.chunk_list(items, batch_size):
            result = process_func(batch)
            results.append(result)
        return results
