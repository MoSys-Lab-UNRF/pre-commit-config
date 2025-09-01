# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Data models for SRBM Matchmaking Service.

This module defines the data structures for risk scores, subsidies, insurance,
and matchmaking results.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


class RiskDimension(str, Enum):
    """Risk dimensions for scoring."""
    TECHNICAL = "technical"
    ENVIRONMENTAL = "environmental"
    ECONOMIC = "economic"
    SOCIAL = "social"


class RiskScores(BaseModel):
    """Risk scores for a land unit."""
    
    land_unit_id: str = Field(description="Unique identifier for the land unit")
    technical: float = Field(ge=0, le=1, description="Technical risk score")
    environmental: float = Field(ge=0, le=1, description="Environmental risk score")
    economic: float = Field(ge=0, le=1, description="Economic risk score")
    social: float = Field(ge=0, le=1, description="Social risk score")
    composite: float = Field(ge=0, le=1, description="Composite risk score")
    weights: Dict[str, float] = Field(description="Weights used for composite score")
    timestamp: datetime = Field(description="Timestamp of risk assessment")
    
    @validator('composite')
    def validate_composite(cls, v: float, values: Dict[str, Any]) -> float:
        """Validate composite score is within bounds."""
        if 'technical' in values and 'environmental' in values and \
           'economic' in values and 'social' in values:
            # Composite should be weighted average of individual scores
            weights = values.get('weights', {})
            if weights:
                expected = (
                    weights.get('technical', 0.25) * values['technical'] +
                    weights.get('environmental', 0.25) * values['environmental'] +
                    weights.get('economic', 0.25) * values['economic'] +
                    weights.get('social', 0.25) * values['social']
                )
                if not abs(v - expected) < 0.01:
                    raise ValueError("Composite score should match weighted average")
        return v


class SubsidyType(str, Enum):
    """Types of subsidies."""
    CAP_ECO_SCHEME = "cap_eco_scheme"
    NATIONAL_GRANT = "national_grant"
    REGIONAL_SUPPORT = "regional_support"
    CLIMATE_ADAPTATION = "climate_adaptation"
    SOIL_HEALTH = "soil_health"
    WATER_MANAGEMENT = "water_management"


class EligibilityRule(BaseModel):
    """Eligibility rule for subsidies."""
    
    rule: str = Field(description="Rule expression (e.g., 'soil_organic_matter < 2.0')")
    description: Optional[str] = Field(default=None, description="Human-readable description")
    priority: int = Field(default=1, description="Rule priority (higher = more important)")
    
    def evaluate(self, context: Dict[str, Any]) -> bool:
        """Evaluate the rule against a context.
        
        Args:
            context: Dictionary of variables to evaluate against
            
        Returns:
            True if rule is satisfied, False otherwise
        """
        try:
            # Create a safe evaluation environment
            safe_dict = {
                'abs': abs,
                'min': min,
                'max': max,
                'round': round,
                'len': len,
                'sum': sum,
                'True': True,
                'False': False,
                'None': None,
            }
            
            # Add context variables
            safe_dict.update(context)
            
            # Evaluate the rule
            result = eval(self.rule, {"__builtins__": {}}, safe_dict)
            return bool(result)
            
        except Exception as e:
            # Log error and return False for safety
            print(f"Error evaluating rule '{self.rule}': {e}")
            return False


class ScoreModifier(BaseModel):
    """Score modifier for ranking."""
    
    when: str = Field(description="Condition expression")
    add: float = Field(description="Score to add when condition is met")
    multiply: Optional[float] = Field(default=None, description="Multiplier when condition is met")
    description: Optional[str] = Field(default=None, description="Human-readable description")
    
    def evaluate(self, context: Dict[str, Any]) -> float:
        """Evaluate the modifier against a context.
        
        Args:
            context: Dictionary of variables to evaluate against
            
        Returns:
            Score modification to apply
        """
        try:
            # Create a safe evaluation environment
            safe_dict = {
                'abs': abs,
                'min': min,
                'max': max,
                'round': round,
                'len': len,
                'sum': sum,
                'True': True,
                'False': False,
                'None': None,
            }
            
            # Add context variables
            safe_dict.update(context)
            
            # Evaluate the condition
            condition_met = bool(eval(self.when, {"__builtins__": {}}, safe_dict))
            
            if condition_met:
                if self.multiply is not None:
                    return self.multiply
                else:
                    return self.add
            else:
                return 0.0
                
        except Exception as e:
            # Log error and return 0 for safety
            print(f"Error evaluating modifier '{self.when}': {e}")
            return 0.0


class SubsidyScheme(BaseModel):
    """Subsidy scheme definition."""
    
    version: str = Field(default="1", description="Scheme version")
    scheme_id: str = Field(description="Unique scheme identifier")
    name: str = Field(description="Human-readable scheme name")
    description: Optional[str] = Field(default=None, description="Detailed description")
    subsidy_type: SubsidyType = Field(description="Type of subsidy")
    
    # Eligibility criteria
    eligibility: List[EligibilityRule] = Field(description="List of eligibility rules")
    
    # Ranking criteria
    ranking: Dict[str, Any] = Field(description="Ranking configuration")
    base_score: float = Field(default=0.0, ge=0, le=1, description="Base score for eligible applicants")
    modifiers: List[ScoreModifier] = Field(default=[], description="Score modifiers")
    
    # Deadlines
    deadlines: Dict[str, str] = Field(description="Application deadlines")
    application_open: Optional[str] = Field(default=None, description="Application opening date")
    application_close: Optional[str] = Field(default=None, description="Application closing date")
    
    # Explanation template
    explanation: Dict[str, str] = Field(description="Explanation templates")
    template: Optional[str] = Field(default=None, description="Explanation template")
    
    # Metadata
    max_amount: Optional[float] = Field(default=None, description="Maximum subsidy amount")
    currency: str = Field(default="EUR", description="Currency for amounts")
    region: Optional[str] = Field(default=None, description="Applicable region")
    
    def check_eligibility(self, context: Dict[str, Any]) -> bool:
        """Check if context meets all eligibility rules.
        
        Args:
            context: Context variables to check against
            
        Returns:
            True if all rules are satisfied
        """
        for rule in self.eligibility:
            if not rule.evaluate(context):
                return False
        return True
    
    def calculate_score(self, context: Dict[str, Any]) -> float:
        """Calculate ranking score for the context.
        
        Args:
            context: Context variables for scoring
            
        Returns:
            Calculated score
        """
        if not self.check_eligibility(context):
            return 0.0
        
        score = self.base_score
        
        # Apply modifiers
        for modifier in self.modifiers:
            score += modifier.evaluate(context)
        
        # Ensure score is within bounds
        return max(0.0, min(1.0, score))
    
    def generate_explanation(self, context: Dict[str, Any]) -> str:
        """Generate explanation for the subsidy recommendation.
        
        Args:
            context: Context variables
            
        Returns:
            Human-readable explanation
        """
        if not self.template:
            return f"Eligible for {self.name}"
        
        # Simple template substitution
        explanation = self.template
        
        # Replace deadline placeholders
        if "{{ deadlines.application_close }}" in explanation:
            close_date = self.deadlines.get("application_close", "TBD")
            explanation = explanation.replace("{{ deadlines.application_close }}", close_date)
        
        return explanation


class MatchmakingResult(BaseModel):
    """Result of matchmaking process."""
    
    id: str = Field(default_factory=lambda: f"match_{uuid4().hex[:8]}")
    land_unit_id: str = Field(description="Land unit identifier")
    scheme_id: str = Field(description="Subsidy scheme identifier")
    scheme_name: str = Field(description="Scheme name")
    score: float = Field(ge=0, le=1, description="Match score")
    eligible: bool = Field(description="Whether land unit is eligible")
    explanation: str = Field(description="Explanation of the match")
    action_items: List[str] = Field(default=[], description="Required actions")
    deadline: Optional[str] = Field(default=None, description="Application deadline")
    estimated_amount: Optional[float] = Field(default=None, description="Estimated subsidy amount")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class MatchmakingRequest(BaseModel):
    """Request for matchmaking."""
    
    land_unit_id: str = Field(description="Land unit identifier")
    risk_scores: RiskScores = Field(description="Risk assessment scores")
    context: Dict[str, Any] = Field(default={}, description="Additional context data")
    scheme_types: Optional[List[SubsidyType]] = Field(default=None, description="Filter by scheme types")
    max_results: int = Field(default=10, ge=1, le=50, description="Maximum number of results")
    
    @validator('context')
    def validate_context(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        """Validate context data."""
        # Ensure no potentially dangerous keys
        dangerous_keys = ['__builtins__', '__import__', 'eval', 'exec']
        for key in dangerous_keys:
            if key in v:
                raise ValueError(f"Dangerous key '{key}' not allowed in context")
        return v
