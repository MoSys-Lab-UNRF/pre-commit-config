# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Analytic Hierarchy Process (AHP) implementation for SRBM.

This module provides AHP functionality including:
- Pairwise comparison matrices
- Consistency ratio calculation
- Eigenvalue-based weight derivation
- Saaty's scale for pairwise comparisons
"""

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np
from pydantic import BaseModel, Field, validator

from .base import MCDMProcessor, Criteria, Alternative, MCDMResult, WeightSet

logger = logging.getLogger(__name__)


class SaatyScale:
    """Saaty's scale for pairwise comparisons in AHP."""
    
    # Scale values and their descriptions
    SCALE_VALUES = {
        1: "Equal importance",
        2: "Weak or slight",
        3: "Moderate importance",
        4: "Moderate plus",
        5: "Strong importance", 
        6: "Strong plus",
        7: "Very strong importance",
        8: "Very, very strong",
        9: "Extreme importance",
    }
    
    # Reciprocal values for inverse comparisons
    RECIPROCALS = {1/v: f"1/{k}" for k, v in SCALE_VALUES.items()}
    
    @classmethod
    def get_description(cls, value: float) -> str:
        """Get description for a scale value."""
        if value in cls.SCALE_VALUES:
            return cls.SCALE_VALUES[value]
        elif value in cls.RECIPROCALS:
            return cls.RECIPROCALS[value]
        else:
            return f"Custom value: {value}"


class PairwiseMatrix(BaseModel):
    """Represents a pairwise comparison matrix for AHP."""
    
    criteria_ids: List[str] = Field(description="List of criterion IDs")
    matrix: np.ndarray = Field(description="Pairwise comparison matrix")
    
    @validator('matrix')
    def validate_matrix(cls, v: np.ndarray) -> np.ndarray:
        """Validate the pairwise comparison matrix."""
        if v.shape[0] != v.shape[1]:
            raise ValueError("Matrix must be square")
        
        # Check diagonal elements are 1
        if not np.allclose(np.diag(v), 1.0):
            raise ValueError("Diagonal elements must be 1")
        
        # Check reciprocity (a_ij * a_ji = 1)
        for i in range(v.shape[0]):
            for j in range(i + 1, v.shape[1]):
                if not np.isclose(v[i, j] * v[j, i], 1.0, atol=1e-6):
                    raise ValueError(f"Reciprocity violated: {v[i,j]} * {v[j,i]} != 1")
        
        # Check all values are positive
        if np.any(v <= 0):
            raise ValueError("All matrix elements must be positive")
        
        return v
    
    @classmethod
    def from_dict(cls, criteria_ids: List[str], comparisons: Dict[Tuple[str, str], float]) -> 'PairwiseMatrix':
        """Create pairwise matrix from dictionary of comparisons.
        
        Args:
            criteria_ids: List of criterion IDs
            comparisons: Dictionary mapping (criterion1, criterion2) to comparison value
            
        Returns:
            PairwiseMatrix object
        """
        n = len(criteria_ids)
        matrix = np.ones((n, n))
        
        # Fill in the provided comparisons
        for (c1, c2), value in comparisons.items():
            i = criteria_ids.index(c1)
            j = criteria_ids.index(c2)
            matrix[i, j] = value
            matrix[j, i] = 1.0 / value  # Reciprocal
        
        return cls(criteria_ids=criteria_ids, matrix=matrix)
    
    def get_consistency_ratio(self) -> float:
        """Calculate the consistency ratio of the matrix.
        
        Returns:
            Consistency ratio (should be < 0.1 for acceptable consistency)
        """
        n = self.matrix.shape[0]
        
        # Calculate eigenvalues and eigenvectors
        eigvals, eigvecs = np.linalg.eig(self.matrix)
        idx = np.argmax(eigvals.real)
        lam_max = eigvals.real[idx]
        
        # Calculate consistency index
        ci = (lam_max - n) / (n - 1) if n > 2 else 0.0
        
        # Saaty's RI for n=1..10
        ri_values = {1:0.0,2:0.0,3:0.58,4:0.90,5:1.12,6:1.24,7:1.32,8:1.41,9:1.45,10:1.49}
        ri = ri_values.get(n, 1.49)
        
        # Calculate consistency ratio
        cr = ci / ri if ri > 0 else 0.0
        
        return cr
    
    def is_consistent(self, threshold: float = 0.1) -> bool:
        """Check if the matrix is consistent.
        
        Args:
            threshold: Maximum acceptable consistency ratio
            
        Returns:
            True if matrix is consistent
        """
        return self.get_consistency_ratio() <= threshold
    
    def get_weights(self) -> np.ndarray:
        """Calculate weights using the geometric mean method.
        
        Returns:
            Normalized weight vector
        """
        # Calculate geometric mean of each row
        geometric_means = np.power(np.prod(self.matrix, axis=1), 1.0 / self.matrix.shape[0])
        
        # Normalize weights
        weights = geometric_means / np.sum(geometric_means)
        
        return weights


class ConsistencyChecker:
    """Utility class for checking and improving AHP consistency."""
    
    @staticmethod
    def identify_inconsistent_comparisons(matrix: PairwiseMatrix, threshold: float = 0.1) -> List[Tuple[int, int, float]]:
        """Identify the most inconsistent comparisons in the matrix.
        
        Args:
            matrix: Pairwise comparison matrix
            threshold: Consistency ratio threshold
            
        Returns:
            List of (row, col, suggested_value) tuples for inconsistent comparisons
        """
        if matrix.is_consistent(threshold):
            return []
        
        n = matrix.matrix.shape[0]
        inconsistencies = []
        
        # Try modifying each non-diagonal element
        for i in range(n):
            for j in range(i + 1, n):
                original_value = matrix.matrix[i, j]
                
                # Try different values around the original
                for factor in [0.5, 0.75, 1.25, 1.5, 2.0]:
                    test_value = original_value * factor
                    if test_value > 9.0:
                        continue
                    
                    # Create test matrix
                    test_matrix = matrix.matrix.copy()
                    test_matrix[i, j] = test_value
                    test_matrix[j, i] = 1.0 / test_value
                    
                    # Check consistency
                    test_pairwise = PairwiseMatrix(
                        criteria_ids=matrix.criteria_ids,
                        matrix=test_matrix
                    )
                    
                    if test_pairwise.is_consistent(threshold):
                        inconsistencies.append((i, j, test_value))
                        break
        
        return inconsistencies
    
    @staticmethod
    def suggest_improvements(matrix: PairwiseMatrix) -> Dict[str, List[str]]:
        """Suggest improvements for inconsistent matrices.
        
        Args:
            matrix: Pairwise comparison matrix
            
        Returns:
            Dictionary with improvement suggestions
        """
        suggestions = {
            "consistency_ratio": matrix.get_consistency_ratio(),
            "is_consistent": matrix.is_consistent(),
            "recommendations": []
        }
        
        if not matrix.is_consistent():
            suggestions["recommendations"].append(
                "Matrix is inconsistent. Consider reviewing pairwise comparisons."
            )
            
            inconsistent_comparisons = ConsistencyChecker.identify_inconsistent_comparisons(matrix)
            if inconsistent_comparisons:
                suggestions["recommendations"].append(
                    f"Found {len(inconsistent_comparisons)} potentially problematic comparisons"
                )
        
        return suggestions


class AHPProcessor(MCDMProcessor):
    """Analytic Hierarchy Process (AHP) processor."""
    
    def __init__(self, criteria: List[Criteria], weight_set: WeightSet, pairwise_matrix: Optional[PairwiseMatrix] = None):
        """Initialize AHP processor.
        
        Args:
            criteria: List of criteria for the analysis
            weight_set: Weight set (can be derived from pairwise matrix)
            pairwise_matrix: Optional pairwise comparison matrix
        """
        super().__init__(criteria, weight_set)
        self.pairwise_matrix = pairwise_matrix
        
        # If pairwise matrix is provided, derive weights from it
        if pairwise_matrix is not None:
            self._derive_weights_from_matrix()
    
    def _derive_weights_from_matrix(self) -> None:
        """Derive weights from the pairwise comparison matrix."""
        if self.pairwise_matrix is None:
            return
        
        # Validate that matrix criteria match our criteria
        matrix_criteria = set(self.pairwise_matrix.criteria_ids)
        processor_criteria = set(self.criteria.keys())
        
        if matrix_criteria != processor_criteria:
            raise ValueError("Pairwise matrix criteria don't match processor criteria")
        
        # Calculate weights from matrix
        weights = self.pairwise_matrix.get_weights()
        
        # Update weight set
        criteria_ids = list(self.criteria.keys())
        new_weights = {criteria_ids[i]: weights[i] for i in range(len(criteria_ids))}
        
        self.weight_set.criteria_weights = new_weights
        
        # Log consistency information
        cr = self.pairwise_matrix.get_consistency_ratio()
        logger.info(f"AHP consistency ratio: {cr:.4f}")
        
        if not self.pairwise_matrix.is_consistent():
            logger.warning(f"AHP matrix is inconsistent (CR={cr:.4f})")
    
    def process(self, alternatives: List[Alternative]) -> List[MCDMResult]:
        """Process alternatives using AHP.
        
        Args:
            alternatives: List of alternatives to evaluate
            
        Returns:
            List of MCDM results with scores and rankings
        """
        self.validate_alternatives(alternatives)
        
        # Get criteria matrix and weights
        criteria_matrix = self.get_criteria_matrix(alternatives)
        weights = self.get_weights_vector()
        
        # Normalize the criteria matrix
        normalized_matrix = self._normalize_matrix(criteria_matrix)
        
        # Calculate weighted scores
        weighted_scores = normalized_matrix @ weights
        
        # Create results
        results = []
        for i, alternative in enumerate(alternatives):
            # Calculate per-criterion scores
            criteria_scores = {}
            criteria_ids = list(self.criteria.keys())
            for j, criterion_id in enumerate(criteria_ids):
                criteria_scores[criterion_id] = normalized_matrix[i, j]
            
            result = MCDMResult(
                alternative_id=alternative.id,
                score=float(weighted_scores[i]),
                rank=0,  # Will be set after sorting
                criteria_scores=criteria_scores,
                confidence=self._calculate_confidence(alternative),
                explanation=self._generate_explanation(alternative, weighted_scores[i]),
            )
            results.append(result)
        
        # Sort by score and assign ranks
        results.sort(key=lambda x: x.score, reverse=True)
        for i, result in enumerate(results):
            result.rank = i + 1
        
        return results
    
    def _normalize_matrix(self, matrix: np.ndarray) -> np.ndarray:
        """Normalize the criteria matrix using sum normalization.
        
        Args:
            matrix: Criteria matrix (alternatives x criteria)
            
        Returns:
            Normalized matrix
        """
        # Sum normalization
        column_sums = np.sum(matrix, axis=0)
        normalized = matrix / column_sums
        
        return normalized
    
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
    
    def _generate_explanation(self, alternative: Alternative, score: float) -> str:
        """Generate explanation for the alternative's score.
        
        Args:
            alternative: Alternative being explained
            score: Calculated score
            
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
        explanation = f"Score {score:.3f} based on "
        top_contributors = sorted_contributions[:3]
        
        for i, (criterion_id, contribution) in enumerate(top_contributors):
            criterion_name = self.criteria[criterion_id].name
            if i > 0:
                explanation += ", "
            explanation += f"{criterion_name} ({contribution:.3f})"
        
        return explanation
