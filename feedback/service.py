"""
Learning service - improve system from feedback.
"""
from typing import List
from loguru import logger

from .logger import FeedbackLogger
from .statistics import StatisticsAggregator
from .patterns import PatternExtractor
from ngram import get_ngram_service


class LearningService:
    """Learning service to improve suggestions from feedback."""
    
    def __init__(self):
        self.feedback_logger = FeedbackLogger()
        self.statistics = StatisticsAggregator()
        self.patterns = PatternExtractor()
        self.ngram_service = get_ngram_service()
    
    async def process_user_learning(
        self,
        user_id: str,
        days: int = 30
    ) -> dict:
        """
        Process learning for a user.
        
        Steps:
        1. Update statistics
        2. Extract patterns
        3. Train N-gram model with accepted suggestions
        
        Returns:
            Learning report
        """
        logger.info(f"Processing learning for user {user_id}")
        
        report = {
            "user_id": user_id,
            "stats_updated": False,
            "patterns_extracted": False,
            "ngram_trained": False,
            "training_samples": 0
        }
        
        try:
            # 1. Update statistics
            stats = await self.statistics.update_user_stats(user_id, days)
            if stats:
                report["stats_updated"] = True
                report["acceptance_rate"] = stats.acceptance_rate
            
            # 2. Extract patterns
            patterns = await self.patterns.extract_patterns(user_id, days)
            if patterns:
                report["patterns_extracted"] = True
                report["patterns"] = patterns
            
            # 3. Train N-gram model
            training_texts = await self.patterns.get_training_data(user_id, days)
            
            if training_texts:
                # Train model with accepted suggestions
                combined_text = " ".join(training_texts)
                self.ngram_service.train_from_text(combined_text)
                
                # Save model
                self.ngram_service.save_model()
                
                report["ngram_trained"] = True
                report["training_samples"] = len(training_texts)
                
                logger.info(
                    f"N-gram model trained with {len(training_texts)} samples "
                    f"for user {user_id}"
                )
        
        except Exception as e:
            logger.error(f"Learning error for user {user_id}: {e}")
            report["error"] = str(e)
        
        return report
    
    async def batch_process_all_users(self):
        """
        Batch process learning for all users.
        Run this periodically (e.g., daily).
        """
        logger.info("Starting batch learning process for all users")
        
        # Get all unique users from feedback
        db = self.feedback_logger.db
        pipeline = [
            {"$group": {"_id": "$user_id"}},
            {"$limit": 100}  # Process max 100 users per batch
        ]
        
        cursor = db.feedback_events.aggregate(pipeline)
        user_ids = [str(doc["_id"]) async for doc in cursor]
        
        logger.info(f"Processing learning for {len(user_ids)} users")
        
        reports = []
        for user_id in user_ids:
            report = await self.process_user_learning(user_id, days=30)
            reports.append(report)
        
        # Summary
        successful = sum(1 for r in reports if r.get("ngram_trained"))
        logger.info(
            f"Batch learning complete: {successful}/{len(user_ids)} users processed"
        )
        
        return {
            "total_users": len(user_ids),
            "successful": successful,
            "reports": reports
        }
