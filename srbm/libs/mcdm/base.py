# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Base classes for Multi-Criteria Decision Making (MCDM) in SRBM.

This module defines the foundational classes and interfaces for MCDM operations,
including criteria definitions, alternatives, weight sets, and the base processor.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from uuid import UUID, uuid4

import numpy as np
from pydantic import BaseModel, Field, validator


class CriteriaType(str, Enum):
    """Types of criteria for MCDM analysis."""
    TECHNICAL = "technical"
    ENVIRONMENTAL = "environmental"
    ECONOMIC = "economic"
    SOCIAL = "social"


class Criteria(BaseModel):
    """Represents a criterion in MCDM analysis."""
    
    id: str = Field(description="Unique identifier for the criterion")
    name: str = Field(description="Human-readable name")
    description: Optional[str] = Field(default=None, description="Detailed description")
    criteria_type: CriteriaType = Field(description="Type of criterion")
    unit: Optional[str] = Field(default=None, description="Unit of measurement")
    is_benefit: bool = Field(default=True, description="True if higher values are better")
    min_value: Optional[float] = Field(default=None, description="Minimum expected value")
    max_value: Optional[float] = Field(default=None, description="Maximum expected value")
    weight: float = Field(default=1.0, ge=0.0, le=1.0, description="Normalized weight")
    
    @validator('weight')
    def validate_weight(cls, v: float) -> float:
        """Validate that weight is between 0 and 1."""
        if not 0.0 <= v <= 1.0:
            raise ValueError("Weight must be between 0.0 and 1.0")
        return v


class Alternative(BaseModel):
    """Represents an alternative in MCDM analysis."""
    
    id: str = Field(description="Unique identifier for the alternative")
    name: str = Field(description="Human-readable name")
    description: Optional[str] = Field(default=None, description="Detailed description")
    criteria_values: Dict[str, float] = Field(description="Values for each criterion")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Additional metadata")
    
    @validator('criteria_values')
    def validate_criteria_values(cls, v: Dict[str, float]) -> Dict[str, float]:
        """Validate that all criterion values are finite numbers."""
        for criterion_id, value in v.items():
            if not np.isfinite(value):
                raise ValueError(f"Invalid value for criterion {criterion_id}: {value}")
        return v


class WeightSet(BaseModel):
    """Represents a set of weights for MCDM analysis."""
    
    id: str = Field(default_factory=lambda: f"weights_{uuid4().hex[:8]}")
    name: str = Field(description="Human-readable name for the weight set")
    description: Optional[str] = Field(default=None, description="Detailed description")
    criteria_weights: Dict[str, float] = Field(description="Weights for each criterion")
    version: str = Field(default="1.0.0", description="Version of the weight set")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = Field(default=None, description="Creator identifier")
    pilot_id: Optional[str] = Field(default=None, description="Associated pilot ID")
    
    @validator('criteria_weights')
    def validate_weights_sum(cls, v: Dict[str, float]) -> Dict[str, float]:
        """Validate that weights sum to 1.0."""
        total_weight = sum(v.values())
        if not np.isclose(total_weight, 1.0, atol=1e-6):
            raise ValueError(f"Weights must sum to 1.0, got {total_weight}")
        return v
    
    @validator('criteria_weights')
    def validate_individual_weights(cls, v: Dict[str, float]) -> Dict[str, float]:
        """Validate that individual weights are between 0 and 1."""
        for criterion_id, weight in v.items():
            if not 0.0 <= weight <= 1.0:
                raise ValueError(f"Weight for {criterion_id} must be between 0.0 and 1.0")
        return v


class MCDMResult(BaseModel):
    """Result of MCDM analysis."""
    
    alternative_id: str = Field(description="Alternative identifier")
    score: float = Field(description="Final composite score")
    rank: int = Field(description="Ranking position (1-based)")
    criteria_scores: Dict[str, float] = Field(description="Scores per criterion")
    confidence: Optional[float] = Field(default=None, description="Confidence level")
    explanation: Optional[str] = Field(default=None, description="Explanation of the result")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Additional metadata")


class MCDMProcessor(ABC):
    """Abstract base class for MCDM processors."""
    
    def __init__(self, criteria: List[Criteria], weight_set: WeightSet):
        """Initialize the MCDM processor.
        
        Args:
            criteria: List of criteria for the analysis
            weight_set: Weight set defining the importance of each criterion
        """
        self.criteria = {c.id: c for c in criteria}
        self.weight_set = weight_set
        self._validate_inputs()
    
    def _validate_inputs(self) -> None:
        """Validate that inputs are consistent."""
        # Check that all criteria in weight set exist
        weight_criteria = set(self.weight_set.criteria_weights.keys())
        available_criteria = set(self.criteria.keys())
        
        missing_criteria = weight_criteria - available_criteria
        if missing_criteria:
            raise ValueError(f"Criteria in weight set not found: {missing_criteria}")
        
        extra_criteria = available_criteria - weight_criteria
        if extra_criteria:
            raise ValueError(f"Criteria not in weight set: {extra_criteria}")
    
    @abstractmethod
    def process(self, alternatives: List[Alternative]) -> List[MCDMResult]:
        """Process alternatives and return ranked results.
        
        Args:
            alternatives: List of alternatives to evaluate
            
        Returns:
            List of MCDM results with scores and rankings
        """
        pass
    
    def validate_alternatives(self, alternatives: List[Alternative]) -> None:
        """Validate that alternatives have values for all required criteria."""
        required_criteria = set(self.criteria.keys())
        
        for alternative in alternatives:
            available_criteria = set(alternative.criteria_values.keys())
            missing_criteria = required_criteria - available_criteria
            
            if missing_criteria:
                raise ValueError(
                    f"Alternative {alternative.id} missing criteria: {missing_criteria}"
                )
    
    def get_criteria_matrix(self, alternatives: List[Alternative]) -> np.ndarray:
        """Extract criteria values as a numpy matrix.
        
        Args:
            alternatives: List of alternatives
            
        Returns:
            Matrix where rows are alternatives and columns are criteria
        """
        criteria_ids = list(self.criteria.keys())
        matrix = np.zeros((len(alternatives), len(criteria_ids)))
        
        for i, alternative in enumerate(alternatives):
            for j, criterion_id in enumerate(criteria_ids):
                matrix[i, j] = alternative.criteria_values[criterion_id]
        
        return matrix
    
    def get_weights_vector(self) -> np.ndarray:
        """Get weights as a numpy vector.
        
        Returns:
            Vector of weights in the same order as criteria
        """
        criteria_ids = list(self.criteria.keys())
        weights = [self.weight_set.criteria_weights[cid] for cid in criteria_ids]
        return np.array(weights)
