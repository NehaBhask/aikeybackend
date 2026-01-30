"""
Prompt builder for LLM requests.
"""
from typing import Optional, Dict, Any
from .context_compressor import ContextCompressor


class PromptBuilder:
    """Build prompts for suggestion generation."""
    
    @staticmethod
    def build_suggestion_prompt(
        text_before: str,
        text_after: str = "",
        stm_context: Optional[str] = None,
        max_suggestions: int = 3
    ) -> str:
        """
        Build prompt for text suggestions.
        
        Structure:
        1. Instruction (what to do)
        2. Context (STM + current state)
        3. Task (specific request)
        """
        # Compress text context
        text_before_compressed = ContextCompressor.compress(
            text_before,
            max_tokens=1500,
            keep_recent=True
        )
        
        text_after_compressed = ContextCompressor.compress(
            text_after,
            max_tokens=200,
            keep_recent=False
        )
        
        # Build prompt parts
        instruction = (
            "You are an AI writing assistant. Your job is to suggest the next few words "
            "the user might want to type based on their current context."
        )
        
        context_parts = []
        
        if stm_context:
            context_parts.append(f"Context:\n{stm_context}")
        
        context_parts.append(f"Text before cursor:\n{text_before_compressed}")
        
        if text_after_compressed:
            context_parts.append(f"Text after cursor:\n{text_after_compressed}")
        
        context = "\n\n".join(context_parts)
        
        task = (
            f"\nProvide {max_suggestions} natural continuations of the text before the cursor. "
            "Each suggestion should be 2-8 words. "
            "Return ONLY the suggestions, one per line, without numbers or bullets."
        )
        
        # Combine
        prompt = f"{instruction}\n\n{context}\n{task}"
        
        return prompt
    
    @staticmethod
    def build_completion_prompt(
        text: str,
        instruction: Optional[str] = None
    ) -> str:
        """
        Build prompt for general text completion.
        """
        if instruction:
            return f"{instruction}\n\n{text}"
        else:
            return f"Continue this text naturally:\n\n{text}"
    
    @staticmethod
    def build_context_aware_prompt(
        query: str,
        stm_data: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Build context-aware prompt using full STM data.
        """
        if not stm_data:
            return query
        
        # Extract context
        stm_context = ContextCompressor.compress_stm_context(stm_data, max_tokens=1000)
        
        prompt = f"Context:\n{stm_context}\n\nUser query: {query}"
        
        return prompt
