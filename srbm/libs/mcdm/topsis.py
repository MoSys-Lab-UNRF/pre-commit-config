# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Technique for Order Preference by Similarity to Ideal Solution (TOPSIS) implementation for SRBM.

This module provides TOPSIS functionality including:
- Multiple normalization methods
- Ideal and anti-ideal solution calculation
- Distance-based ranking
- Sensitivity analysis support
"""

import logging
from enum import Enum
from typing import Dict, List, Optional, Tuple

import numpy as np
from pydantic import BaseModel, Field

from .base import MCDMProcessor, Criteria, Alternative, MCDMResult, WeightSet

logger = logging.getLogger(__name__)


class NormalizationMethod(str, Enum):
    """Normalization methods for TOPSIS."""
    VECTOR = "vector"  # Vector normalization
    LINEAR = "linear"  # Linear normalization
    MINMAX = "minmax"  # Min-max normalization


class TOPSISResult(BaseModel):
    """Extended result for TOPSIS analysis."""
    
    alternative_id: str = Field(description="Alternative identifier")
    score: float = Field(description="TOPSIS score (closer to 1 is better)")
    rank: int = Field(description="Ranking position (1-based)")
    distance_to_ideal: float = Field(description="Distance to ideal solution")
    distance_to_anti_ideal: float = Field(description="Distance to anti-ideal solution")
    criteria_scores: Dict[str, float] = Field(description="Normalized scores per criterion")
    confidence: Optional[float] = Field(default=None, description="Confidence level")
    explanation: Optional[str] = Field(default=None, description="Explanation of the result")
    metadata: Optional[Dict[str, any]] = Field(default=None, description="Additional metadata")


class TOPSISProcessor(MCDMProcessor):
    """TOPSIS (Technique for Order Preference by Similarity to Ideal Solution) processor."""
    
    def __init__(
        self, 
        criteria: List[Criteria], 
        weight_set: WeightSet,
        normalization_method: NormalizationMethod = NormalizationMethod.VECTOR
    ):
        """Initialize TOPSIS processor.
        
        Args:
            criteria: List of criteria for the analysis
            weight_set: Weight set defining the importance of each criterion
            normalization_method: Method for normalizing criteria values
        """
        super().__init__(criteria, weight_set)
        self.normalization_method = normalization_method
    
    def process(self, alternatives: List[Alternative]) -> List[TOPSISResult]:
        """Process alternatives using TOPSIS.
        
        Args:
            alternatives: List of alternatives to evaluate
            
        Returns:
            List of TOPSIS results with scores and rankings
        """
        self.validate_alternatives(alternatives)
        
        # Get criteria matrix and weights
        criteria_matrix = self.get_criteria_matrix(alternatives)
        weights = self.get_weights_vector()
        
        # Step 1: Normalize the decision matrix
        normalized_matrix = self._normalize_matrix(criteria_matrix)
        
        # Step 2: Calculate weighted normalized decision matrix
        weighted_matrix = normalized_matrix * weights
        
        # Step 3: Determine ideal and anti-ideal solutions
        ideal_solution, anti_ideal_solution = self._calculate_ideal_solutions(weighted_matrix)
        
        # Step 4: Calculate distances to ideal and anti-ideal solutions
        distances_to_ideal = self._calculate_distances(weighted_matrix, ideal_solution)
        distances_to_anti_ideal = self._calculate_distances(weighted_matrix, anti_ideal_solution)
        
        # Step 5: Calculate relative closeness to ideal solution
        closeness_coefficients = self._calculate_closeness_coefficients(
            distances_to_ideal, distances_to_anti_ideal
        )
        
        # Create results
        results = []
        criteria_ids = list(self.criteria.keys())
        
        for i, alternative in enumerate(alternatives):
            # Calculate per-criterion normalized scores
            criteria_scores = {}
            for j, criterion_id in enumerate(criteria_ids):
                criteria_scores[criterion_id] = float(normalized_matrix[i, j])
            
            result = TOPSISResult(
                alternative_id=alternative.id,
                score=float(closeness_coefficients[i]),
                rank=0,  # Will be set after sorting
                distance_to_ideal=float(distances_to_ideal[i]),
                distance_to_anti_ideal=float(distances_to_anti_ideal[i]),
                criteria_scores=criteria_scores,
                confidence=self._calculate_confidence(alternative),
                explanation=self._generate_explanation(
                    alternative, 
                    closeness_coefficients[i],
                    distances_to_ideal[i],
                    distances_to_anti_ideal[i]
                ),
            )
            results.append(result)
        
        # Sort by score (descending) and assign ranks
        results.sort(key=lambda x: x.score, reverse=True)
        for i, result in enumerate(results):
            result.rank = i + 1
        
        return results
    
    def _normalize_matrix(self, matrix: np.ndarray) -> np.ndarray:
        """Normalize the decision matrix using the specified method.
        
        Args:
            matrix: Decision matrix (alternatives x criteria)
            
        Returns:
            Normalized matrix
        """
        if self.normalization_method == NormalizationMethod.VECTOR:
            return self._vector_normalization(matrix)
        elif self.normalization_method == NormalizationMethod.LINEAR:
            return self._linear_normalization(matrix)
        elif self.normalization_method == NormalizationMethod.MINMAX:
            return self._minmax_normalization(matrix)
        else:
            raise ValueError(f"Unknown normalization method: {self.normalization_method}")
    
    def _vector_normalization(self, matrix: np.ndarray) -> np.ndarray:
        """Apply vector normalization (Euclidean norm).
        
        Args:
            matrix: Decision matrix
            
        Returns:
            Vector-normalized matrix
        """
        # Calculate the square root of the sum of squares for each column
        column_norms = np.sqrt(np.sum(matrix ** 2, axis=0))
        
        # Avoid division by zero
        column_norms = np.where(column_norms == 0, 1, column_norms)
        
        # Normalize
        normalized = matrix / column_norms
        
        return normalized
    
    def _linear_normalization(self, matrix: np.ndarray) -> np.ndarray:
        """Apply linear normalization.
        
        Args:
            matrix: Decision matrix
            
        Returns:
            Linear-normalized matrix
        """
        # Find max and min values for each column
        max_values = np.max(matrix, axis=0)
        min_values = np.min(matrix, axis=0)
        
        # Avoid division by zero
        ranges = max_values - min_values
        ranges = np.where(ranges == 0, 1, ranges)
        
        # Normalize
        normalized = (matrix - min_values) / ranges
        
        return normalized
    
    def _minmax_normalization(self, matrix: np.ndarray) -> np.ndarray:
        """Apply min-max normalization.
        
        Args:
            matrix: Decision matrix
            
        Returns:
            Min-max normalized matrix
        """
        # Find max and min values for each column
        max_values = np.max(matrix, axis=0)
        min_values = np.min(matrix, axis=0)
        
        # Avoid division by zero
        ranges = max_values - min_values
        ranges = np.where(ranges == 0, 1, ranges)
        
        # Normalize to [0, 1] range
        normalized = (matrix - min_values) / ranges
        
        return normalized
    
    def _calculate_ideal_solutions(self, weighted_matrix: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Calculate ideal and anti-ideal solutions.
        
        Args:
            weighted_matrix: Weighted normalized decision matrix
            
        Returns:
            Tuple of (ideal_solution, anti_ideal_solution)
        """
        criteria_ids = list(self.criteria.keys())
        ideal_solution = np.zeros(len(criteria_ids))
        anti_ideal_solution = np.zeros(len(criteria_ids))
        
        for j, criterion_id in enumerate(criteria_ids):
            criterion = self.criteria[criterion_id]
            
            if criterion.is_benefit:
                # For benefit criteria, ideal is max, anti-ideal is min
                ideal_solution[j] = np.max(weighted_matrix[:, j])
                anti_ideal_solution[j] = np.min(weighted_matrix[:, j])
            else:
                # For cost criteria, ideal is min, anti-ideal is max
                ideal_solution[j] = np.min(weighted_matrix[:, j])
                anti_ideal_solution[j] = np.max(weighted_matrix[:, j])
        
        return ideal_solution, anti_ideal_solution
    
    def _calculate_distances(self, matrix: np.ndarray, reference_point: np.ndarray) -> np.ndarray:
        """Calculate Euclidean distances to a reference point.
        
        Args:
            matrix: Decision matrix
            reference_point: Reference point (ideal or anti-ideal solution)
            
        Returns:
            Array of distances
        """
        # Calculate Euclidean distance for each alternative
        distances = np.sqrt(np.sum((matrix - reference_point) ** 2, axis=1))
        
        return distances
    
    def _calculate_closeness_coefficients(
        self, 
        distances_to_ideal: np.ndarray, 
        distances_to_anti_ideal: np.ndarray
    ) -> np.ndarray:
        """Calculate relative closeness coefficients.
        
        Args:
            distances_to_ideal: Distances to ideal solution
            distances_to_anti_ideal: Distances to anti-ideal solution
            
        Returns:
            Closeness coefficients (closer to 1 is better)
        """
        # Avoid division by zero
        total_distances = distances_to_ideal + distances_to_anti_ideal
        total_distances = np.where(total_distances == 0, 1, total_distances)
        
        # Calculate closeness coefficient
        closeness = distances_to_anti_ideal / total_distances
        
        return closeness
    
    def _calculate_confidence(self, alternative: Alternative) -> float:
        """Calculate confidence level for an alternative.
        
        Args:
            alternative: Alternative to calculate confidence for
            
        Returns:
            Confidence level between 0 and 1
        """
        # Simple confidence based on data completeness
        criteria_ids = list(self.criteria.keys())
        available_criteria = set(alternative.criteria_values.keys())
        
        completeness = len(available_criteria) / len(criteria_ids)
        
        # Additional confidence factors could be added here
        # (e.g., data quality, uncertainty measures)
        
        return completeness
    
    def _generate_explanation(
        self, 
        alternative: Alternative, 
        score: float, 
        distance_to_ideal: float, 
        distance_to_anti_ideal: float
    ) -> str:
        """Generate explanation for the alternative's score.
        
        Args:
            alternative: Alternative being explained
            score: TOPSIS score
            distance_to_ideal: Distance to ideal solution
            distance_to_anti_ideal: Distance to anti-ideal solution
            
        Returns:
            Human-readable explanation
        """
        # Find top contributing criteria
        criteria_scores = {}
        criteria_ids = list(self.criteria.keys())
        weights = self.get_weights_vector()
        
        for i, criterion_id in enumerate(criteria_ids):
            value = alternative.criteria_values[criterion_id]
            weight = weights[i]
            criteria_scores[criterion_id] = value * weight
        
        # Sort by contribution
        sorted_contributions = sorted(
            criteria_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        # Generate explanation
        explanation = f"TOPSIS score {score:.3f} "
        explanation += f"(distance to ideal: {distance_to_ideal:.3f}, "
        explanation += f"distance to anti-ideal: {distance_to_anti_ideal:.3f}). "
        explanation += "Top contributing criteria: "
        
        top_contributors = sorted_contributions[:3]
        for i, (criterion_id, contribution) in enumerate(top_contributors):
            criterion_name = self.criteria[criterion_id].name
            if i > 0:
                explanation += ", "
            explanation += f"{criterion_name} ({contribution:.3f})"
        
        return explanation
    
    def sensitivity_analysis(
        self, 
        alternatives: List[Alternative], 
        weight_variations: List[float]
    ) -> Dict[str, List[TOPSISResult]]:
        """Perform sensitivity analysis by varying weights.
        
        Args:
            alternatives: List of alternatives to evaluate
            weight_variations: List of weight variation factors
            
        Returns:
            Dictionary mapping variation factors to results
        """
        results = {}
        
        for variation in weight_variations:
            # Create modified weight set
            modified_weights = {}
            original_weights = self.weight_set.criteria_weights
            
            for criterion_id, weight in original_weights.items():
                modified_weight = weight * variation
                # Ensure weights remain positive and sum to 1
                modified_weights[criterion_id] = max(0.0, modified_weight)
            
            # Normalize weights
            total_weight = sum(modified_weights.values())
            if total_weight > 0:
                modified_weights = {k: v / total_weight for k, v in modified_weights.items()}
            
            # Create temporary weight set
            temp_weight_set = WeightSet(
                name=f"Temporary weights (variation: {variation})",
                criteria_weights=modified_weights
            )
            
            # Create temporary processor and run analysis
            temp_processor = TOPSISProcessor(
                criteria=list(self.criteria.values()),
                weight_set=temp_weight_set,
                normalization_method=self.normalization_method
            )
            
            variation_results = temp_processor.process(alternatives)
            results[f"variation_{variation}"] = variation_results
        
        return results
