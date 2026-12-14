import time
from typing import Optional, Dict, Any, List
from models.schemas import FeedbackInput, FeedbackOutput
from agents.base import PipelineStage

class HumanFeedbackStage(PipelineStage):
    """
    Stage 11: Human Feedback Module
    Records explicit user feedback in process memory. It does not verify legal
    advice, persist across restarts, train a model, or change retrieval ranking.
    """

    def __init__(self):
        self.feedback_log: List[Dict[str, Any]] = []

    @property
    def stage_id(self) -> str:
        return "human_feedback"

    @property
    def stage_name(self) -> str:
        return "Human Feedback Module"

    async def process(self, input_data: FeedbackInput) -> FeedbackOutput:
        action = input_data.user_action.lower()
        decision = input_data.decision
        
        log_entry = {
            "timestamp": time.time(),
            "query": input_data.query,
            "action": action,
            "correction": input_data.correction,
            "original_rec": decision.primary_recommendation
        }
        self.feedback_log.append(log_entry)
        
        adjusted_text = None
        if action == "edit" and input_data.correction:
            adjusted_text = f"User correction recorded (not independently verified): {input_data.correction}\n\nOriginal recommendation: {decision.primary_recommendation}"
        elif action == "reject":
            adjusted_text = f"Recommendation flagged for manual senior jurist review. Caveat: {input_data.correction or 'User flagged discrepancy.'}"

        return FeedbackOutput(
            feedback_applied=True,
            adjusted_recommendation=adjusted_text
        )

# Global singleton instance
feedback_manager = HumanFeedbackStage()
