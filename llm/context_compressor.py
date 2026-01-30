"""
Simple token counter and context compressor.
"""
import re


class ContextCompressor:
    """Compress context to fit token limits."""
    
    @staticmethod
    def count_tokens(text: str) -> int:
        """
        Estimate token count.
        Rough estimate: 1 token ≈ 4 characters for English.
        More accurate would use tiktoken, but we keep it simple.
        """
        # Simple word-based estimate
        words = len(text.split())
        # Average: 1.3 tokens per word
        return int(words * 1.3)
    
    @staticmethod
    def compress(
        text: str,
        max_tokens: int = 2000,
        keep_recent: bool = True
    ) -> str:
        """
        Compress text to fit within token limit.
        
        Args:
            text: Input text
            max_tokens: Maximum tokens allowed
            keep_recent: If True, keep end of text; else keep beginning
        
        Returns:
            Compressed text
        """
        current_tokens = ContextCompressor.count_tokens(text)
        
        if current_tokens <= max_tokens:
            return text
        
        # Calculate target character count
        # If max_tokens = 2000, target ~6500 chars (2000 * 4 / 1.3)
        target_chars = int(max_tokens * 4 / 1.3)
        
        if keep_recent:
            # Keep most recent text
            compressed = text[-target_chars:]
            # Clean up: start from word boundary
            space_idx = compressed.find(' ')
            if space_idx > 0:
                compressed = compressed[space_idx+1:]
        else:
            # Keep beginning
            compressed = text[:target_chars]
            # Clean up: end at word boundary
            space_idx = compressed.rfind(' ')
            if space_idx > 0:
                compressed = compressed[:space_idx]
        
        return compressed
    
    @staticmethod
    def compress_stm_context(stm_data: dict, max_tokens: int = 1000) -> str:
        """
        Compress STM data into context string.
        
        Returns formatted string with most relevant STM info.
        """
        parts = []
        
        # Text window (most important)
        text_window = stm_data.get("text_window", {})
        before = text_window.get("before_cursor", "")
        after = text_window.get("after_cursor", "")
        
        if before or after:
            parts.append(f"Current text: {before}|{after}")
        
        # Current context
        current_context = stm_data.get("current_context", {})
        app_name = current_context.get("app_name", "")
        doc_type = current_context.get("document_type", "")
        
        if app_name:
            parts.append(f"App: {app_name}")
        if doc_type:
            parts.append(f"Document type: {doc_type}")
        
        # Mood
        mood = stm_data.get("mood_estimation", {})
        current_mood = mood.get("current_mood", "")
        if current_mood:
            parts.append(f"User mood: {current_mood}")
        
        # Behavioral signals
        behavioral = stm_data.get("behavioral_signals", {})
        typing_speed = behavioral.get("typing_speed_wpm", 0)
        if typing_speed > 0:
            parts.append(f"Typing speed: {typing_speed} WPM")
        
        # Join and compress
        context = "\n".join(parts)
        return ContextCompressor.compress(context, max_tokens)
