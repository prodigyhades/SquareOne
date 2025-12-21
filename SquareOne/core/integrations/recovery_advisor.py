"""
Recovery Advisor Service (ML Integration Socket)

This module defines the interface and stub implementation for the AI/ML-driven
Recovery Strategy Advisor. Data Science teams can plug in their inference models here.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any

class RecoveryStrategy(ABC):
    """
    Interface for determining the optimal recovery channel/action for a debt.
    """
    
    @abstractmethod
    def get_recommendation(self, user_features: Dict[str, Any], amount: float) -> str:
        """
        Returns the recommended action (e.g., 'WhatsApp', 'Call', 'Field Visit').
        """
        pass

class RuleBasedStub(RecoveryStrategy):
    """
    A temporary heuristic-based implementation simulating the Data Science model.
    
    IMPORTANT: In Production, this class will be replaced or proxied to call
    the actual Inference Endpoint (e.g., XGBoost/Transformer Model).
    """
    
    def get_recommendation(self, user_features: Dict[str, Any], amount: float) -> str:
        """
        Simulates the 'Next Best Action' prediction.
        
        Logic:
            - High Value (>5000) & Low Reliability (<300) -> Field Visit
            - High Reliability (>800) -> WhatsApp Reminder
            - Default -> Automated Voice Call
        """
        # Feature extraction (Mock)
        reliability = user_features.get('reliability_rating', 500.0)
        
        # Heuristic Rules (The "Stub" Logic)
        if reliability < 300 and amount > 5000:
            return "Field Visit (High Priority)"
        
        if reliability > 800:
            return "WhatsApp Reminder"
            
        return "Automated Voice Call"

# Factory / Singleton accessor
def get_advisor() -> RecoveryStrategy:
    return RuleBasedStub()
