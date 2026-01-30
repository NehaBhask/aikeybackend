"""
Parallel executor for N-gram + LLM.
"""
import asyncio
from typing import List, Dict, Any, Optional
import time
from loguru import logger


class ParallelExecutor:
    """Execute N-gram and LLM suggestions in parallel."""
    
    @staticmethod
    async def execute_parallel(
        ngram_func,
        llm_func,
        timeout_seconds: float = 2.0,
        wait_for_both: bool = False
    ) -> Dict[str, Any]:
        """
        Execute N-gram and LLM in parallel.
        
        Args:
            ngram_func: Async function returning (suggestions, latency)
            llm_func: Async function returning suggestions
            timeout_seconds: Max wait time
            wait_for_both: If True, wait for both; else return first
        
        Returns:
            {
                "ngram": {...},
                "llm": {...},
                "total_latency_ms": int,
                "first_responder": str
            }
        """
        start_time = time.time()
        
        # Create tasks
        ngram_task = asyncio.create_task(ngram_func())
        llm_task = asyncio.create_task(llm_func())
        
        results = {
            "ngram": None,
            "llm": None,
            "total_latency_ms": 0,
            "first_responder": None
        }
        
        if wait_for_both:
            # Wait for both to complete (or timeout)
            try:
                ngram_result, llm_result = await asyncio.wait_for(
                    asyncio.gather(ngram_task, llm_task, return_exceptions=True),
                    timeout=timeout_seconds
                )
                
                # Handle results
                if not isinstance(ngram_result, Exception):
                    results["ngram"] = ngram_result
                else:
                    logger.error(f"N-gram error: {ngram_result}")
                
                if not isinstance(llm_result, Exception):
                    results["llm"] = llm_result
                else:
                    logger.error(f"LLM error: {llm_result}")
                
                # Determine first responder (based on latency)
                if results["ngram"] and results["llm"]:
                    ngram_latency = results["ngram"].get("latency_ms", float('inf'))
                    llm_latency = results["llm"].get("latency_ms", float('inf'))
                    results["first_responder"] = "ngram" if ngram_latency < llm_latency else "llm"
                elif results["ngram"]:
                    results["first_responder"] = "ngram"
                elif results["llm"]:
                    results["first_responder"] = "llm"
            
            except asyncio.TimeoutError:
                logger.warning(f"Parallel execution timeout ({timeout_seconds}s)")
                # Cancel pending tasks
                ngram_task.cancel()
                llm_task.cancel()
        
        else:
            # Return as soon as first completes
            pending = {ngram_task, llm_task}
            
            try:
                while pending and (time.time() - start_time) < timeout_seconds:
                    done, pending = await asyncio.wait(
                        pending,
                        timeout=0.1,
                        return_when=asyncio.FIRST_COMPLETED
                    )
                    
                    for task in done:
                        try:
                            result = task.result()
                            
                            # Determine which task completed
                            if task == ngram_task:
                                results["ngram"] = result
                                if not results["first_responder"]:
                                    results["first_responder"] = "ngram"
                            else:
                                results["llm"] = result
                                if not results["first_responder"]:
                                    results["first_responder"] = "llm"
                        
                        except Exception as e:
                            logger.error(f"Task error: {e}")
                    
                    # If we have at least one result, we can return
                    if results["ngram"] or results["llm"]:
                        break
                
                # Cancel remaining tasks
                for task in pending:
                    task.cancel()
            
            except Exception as e:
                logger.error(f"Parallel execution error: {e}")
        
        # Calculate total latency
        results["total_latency_ms"] = int((time.time() - start_time) * 1000)
        
        return results
    
    @staticmethod
    def merge_suggestions(
        ngram_suggestions: List[Dict[str, Any]],
        llm_suggestions: List[Dict[str, Any]],
        max_total: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Merge N-gram and LLM suggestions.
        
        Priority: N-gram first (faster, local), then LLM
        De-duplicate by text.
        
        Returns:
            Merged list of suggestions
        """
        merged = []
        seen_texts = set()
        
        # Add N-gram suggestions first
        for sug in ngram_suggestions:
            text = sug.get("text", "").lower().strip()
            if text and text not in seen_texts:
                merged.append({
                    **sug,
                    "source": "ngram"
                })
                seen_texts.add(text)
        
        # Add LLM suggestions
        for sug in llm_suggestions:
            text = sug.get("text", "").lower().strip()
            if text and text not in seen_texts:
                merged.append({
                    **sug,
                    "source": "llm"
                })
                seen_texts.add(text)
        
        # Limit to max
        return merged[:max_total]
