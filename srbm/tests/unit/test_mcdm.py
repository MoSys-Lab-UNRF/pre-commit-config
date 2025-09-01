# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Unit tests for MCDM library.

This module tests the Multi-Criteria Decision Making functionality including:
- AHP (Analytic Hierarchy Process)
- TOPSIS (Technique for Order Preference by Similarity to Ideal Solution)
- Base classes and utilities
"""

import pytest
import numpy as np
from typing import List, Dict

from libs.mcdm.base import (
    Criteria, Alternative, WeightSet, MCDMResult, CriteriaType
)
from libs.mcdm.ahp import (
    AHPProcessor, PairwiseMatrix, ConsistencyChecker, SaatyScale
)
from libs.mcdm.topsis import (
    TOPSISProcessor, TOPSISResult, NormalizationMethod
)


class TestSaatyScale:
    """Test Saaty's scale functionality."""
    
    def test_scale_values(self):
        """Test that scale values are properly defined."""
        assert SaatyScale.SCALE_VALUES[1] == "Equal importance"
        assert SaatyScale.SCALE_VALUES[5] == "Strong importance"
        assert SaatyScale.SCALE_VALUES[9] == "Extreme importance"
    
    def test_reciprocals(self):
        """Test reciprocal values."""
        assert SaatyScale.RECIPROCALS[1/3] == "1/3"
        assert SaatyScale.RECIPROCALS[1/5] == "1/5"
    
    def test_get_description(self):
        """Test description retrieval."""
        assert SaatyScale.get_description(1) == "Equal importance"
        assert SaatyScale.get_description(1/3) == "1/3"
        assert SaatyScale.get_description(2.5) == "Custom value: 2.5"


class TestPairwiseMatrix:
    """Test pairwise comparison matrix functionality."""
    
    def test_valid_matrix_creation(self):
        """Test creating a valid pairwise matrix."""
        criteria_ids = ["c1", "c2", "c3"]
        matrix = np.array([
            [1.0, 3.0, 5.0],
            [1/3, 1.0, 2.0],
            [1/5, 1/2, 1.0]
        ])
        
        pairwise = PairwiseMatrix(criteria_ids=criteria_ids, matrix=matrix)
        assert pairwise.criteria_ids == criteria_ids
        assert np.array_equal(pairwise.matrix, matrix)
    
    def test_from_dict_creation(self):
        """Test creating matrix from dictionary."""
        criteria_ids = ["c1", "c2", "c3"]
        comparisons = {
            ("c1", "c2"): 3.0,
            ("c1", "c3"): 5.0,
            ("c2", "c3"): 2.0
        }
        
        pairwise = PairwiseMatrix.from_dict(criteria_ids, comparisons)
        
        # Check diagonal elements
        assert pairwise.matrix[0, 0] == 1.0
        assert pairwise.matrix[1, 1] == 1.0
        assert pairwise.matrix[2, 2] == 1.0
        
        # Check provided comparisons
        assert pairwise.matrix[0, 1] == 3.0
        assert pairwise.matrix[0, 2] == 5.0
        assert pairwise.matrix[1, 2] == 2.0
        
        # Check reciprocals
        assert np.isclose(pairwise.matrix[1, 0], 1/3)
        assert np.isclose(pairwise.matrix[2, 0], 1/5)
        assert np.isclose(pairwise.matrix[2, 1], 1/2)
    
    def test_invalid_matrix_validation(self):
        """Test matrix validation errors."""
        criteria_ids = ["c1", "c2", "c3"]
        
        # Non-square matrix
        non_square = np.array([[1.0, 3.0], [1/3, 1.0], [1/5, 1/2]])
        with pytest.raises(ValueError, match="Matrix must be square"):
            PairwiseMatrix(criteria_ids=criteria_ids, matrix=non_square)
        
        # Non-unit diagonal
        non_unit_diag = np.array([
            [2.0, 3.0, 5.0],
            [1/3, 1.0, 2.0],
            [1/5, 1/2, 1.0]
        ])
        with pytest.raises(ValueError, match="Diagonal elements must be 1"):
            PairwiseMatrix(criteria_ids=criteria_ids, matrix=non_unit_diag)
        
        # Non-reciprocal elements
        non_reciprocal = np.array([
            [1.0, 3.0, 5.0],
            [1/3, 1.0, 2.0],
            [1/6, 1/2, 1.0]  # Should be 1/5
        ])
        with pytest.raises(ValueError, match="Reciprocity violated"):
            PairwiseMatrix(criteria_ids=criteria_ids, matrix=non_reciprocal)
        
        # Non-positive elements
        non_positive = np.array([
            [1.0, 3.0, -5.0],
            [1/3, 1.0, 2.0],
            [-1/5, 1/2, 1.0]
        ])
        with pytest.raises(ValueError, match="All matrix elements must be positive"):
            PairwiseMatrix(criteria_ids=criteria_ids, matrix=non_positive)
    
    def test_consistency_ratio(self):
        """Test consistency ratio calculation."""
        # Perfectly consistent matrix
        criteria_ids = ["c1", "c2", "c3"]
        consistent_matrix = np.array([
            [1.0, 2.0, 4.0],
            [1/2, 1.0, 2.0],
            [1/4, 1/2, 1.0]
        ])
        pairwise = PairwiseMatrix(criteria_ids=criteria_ids, matrix=consistent_matrix)
        
        cr = pairwise.get_consistency_ratio()
        assert cr < 0.1  # Should be consistent
    
    def test_weights_calculation(self):
        """Test weight calculation from matrix."""
        criteria_ids = ["c1", "c2", "c3"]
        matrix = np.array([
            [1.0, 3.0, 5.0],
            [1/3, 1.0, 2.0],
            [1/5, 1/2, 1.0]
        ])
        pairwise = PairwiseMatrix(criteria_ids=criteria_ids, matrix=matrix)
        
        weights = pairwise.get_weights()
        
        # Check weights sum to 1
        assert np.isclose(np.sum(weights), 1.0)
        
        # Check all weights are positive
        assert np.all(weights > 0)
        
        # Check expected order (c1 should have highest weight)
        assert weights[0] > weights[1]
        assert weights[0] > weights[2]


class TestConsistencyChecker:
    """Test consistency checking functionality."""
    
    def test_consistent_matrix(self):
        """Test checking a consistent matrix."""
        criteria_ids = ["c1", "c2", "c3"]
        matrix = np.array([
            [1.0, 2.0, 4.0],
            [1/2, 1.0, 2.0],
            [1/4, 1/2, 1.0]
        ])
        pairwise = PairwiseMatrix(criteria_ids=criteria_ids, matrix=matrix)
        
        suggestions = ConsistencyChecker.suggest_improvements(pairwise)
        assert suggestions["is_consistent"] is True
        assert len(suggestions["recommendations"]) == 0
    
    def test_inconsistent_matrix(self):
        """Test checking an inconsistent matrix."""
        criteria_ids = ["c1", "c2", "c3"]
        matrix = np.array([
            [1.0, 9.0, 9.0],
            [1/9, 1.0, 1.0],
            [1/9, 1.0, 1.0]
        ])
        pairwise = PairwiseMatrix(criteria_ids=criteria_ids, matrix=matrix)
        
        suggestions = ConsistencyChecker.suggest_improvements(pairwise)
        assert suggestions["is_consistent"] is False
        assert len(suggestions["recommendations"]) > 0


class TestAHPProcessor:
    """Test AHP processor functionality."""
    
    @pytest.fixture
    def sample_criteria(self):
        """Sample criteria for testing."""
        return [
            Criteria(
                id="technical",
                name="Technical Risk",
                criteria_type=CriteriaType.TECHNICAL,
                is_benefit=False
            ),
            Criteria(
                id="environmental",
                name="Environmental Risk",
                criteria_type=CriteriaType.ENVIRONMENTAL,
                is_benefit=False
            ),
            Criteria(
                id="economic",
                name="Economic Risk",
                criteria_type=CriteriaType.ECONOMIC,
                is_benefit=False
            )
        ]
    
    @pytest.fixture
    def sample_weight_set(self):
        """Sample weight set for testing."""
        return WeightSet(
            name="Test Weights",
            criteria_weights={
                "technical": 0.4,
                "environmental": 0.3,
                "economic": 0.3
            }
        )
    
    @pytest.fixture
    def sample_alternatives(self):
        """Sample alternatives for testing."""
        return [
            Alternative(
                id="alt1",
                name="Alternative 1",
                criteria_values={
                    "technical": 0.3,
                    "environmental": 0.2,
                    "economic": 0.4
                }
            ),
            Alternative(
                id="alt2",
                name="Alternative 2",
                criteria_values={
                    "technical": 0.5,
                    "environmental": 0.3,
                    "economic": 0.2
                }
            ),
            Alternative(
                id="alt3",
                name="Alternative 3",
                criteria_values={
                    "technical": 0.2,
                    "environmental": 0.5,
                    "economic": 0.3
                }
            )
        ]
    
    def test_processor_initialization(self, sample_criteria, sample_weight_set):
        """Test AHP processor initialization."""
        processor = AHPProcessor(sample_criteria, sample_weight_set)
        assert len(processor.criteria) == 3
        assert processor.weight_set == sample_weight_set
    
    def test_processor_with_pairwise_matrix(self, sample_criteria, sample_weight_set):
        """Test AHP processor with pairwise matrix."""
        criteria_ids = ["technical", "environmental", "economic"]
        matrix = np.array([
            [1.0, 2.0, 1.5],
            [1/2, 1.0, 1.0],
            [1/1.5, 1.0, 1.0]
        ])
        pairwise = PairwiseMatrix(criteria_ids=criteria_ids, matrix=matrix)
        
        processor = AHPProcessor(sample_criteria, sample_weight_set, pairwise)
        
        # Check that weights were derived from matrix
        weights = processor.get_weights_vector()
        assert np.isclose(np.sum(weights), 1.0)
    
    def test_process_alternatives(self, sample_criteria, sample_weight_set, sample_alternatives):
        """Test processing alternatives."""
        processor = AHPProcessor(sample_criteria, sample_weight_set)
        results = processor.process(sample_alternatives)
        
        assert len(results) == 3
        
        # Check that results are sorted by score
        scores = [r.score for r in results]
        assert scores == sorted(scores, reverse=True)
        
        # Check that ranks are assigned correctly
        ranks = [r.rank for r in results]
        assert ranks == [1, 2, 3]
        
        # Check that all results have required fields
        for result in results:
            assert result.alternative_id in ["alt1", "alt2", "alt3"]
            assert 0 <= result.score <= 1
            assert result.confidence is not None
            assert result.explanation is not None
    
    def test_invalid_alternatives(self, sample_criteria, sample_weight_set):
        """Test processing alternatives with missing criteria."""
        invalid_alternatives = [
            Alternative(
                id="invalid",
                name="Invalid Alternative",
                criteria_values={"technical": 0.3}  # Missing criteria
            )
        ]
        
        processor = AHPProcessor(sample_criteria, sample_weight_set)
        with pytest.raises(ValueError, match="missing criteria"):
            processor.process(invalid_alternatives)
    
    def test_mismatched_criteria(self, sample_criteria):
        """Test processor with mismatched criteria."""
        weight_set = WeightSet(
            name="Mismatched Weights",
            criteria_weights={
                "technical": 0.5,
                "missing": 0.5  # Criterion not in criteria list
            }
        )
        
        with pytest.raises(ValueError, match="Criteria in weight set not found"):
            AHPProcessor(sample_criteria, weight_set)


class TestTOPSISProcessor:
    """Test TOPSIS processor functionality."""
    
    @pytest.fixture
    def sample_criteria(self):
        """Sample criteria for testing."""
        return [
            Criteria(
                id="cost",
                name="Cost",
                criteria_type=CriteriaType.ECONOMIC,
                is_benefit=False  # Cost criterion
            ),
            Criteria(
                id="quality",
                name="Quality",
                criteria_type=CriteriaType.TECHNICAL,
                is_benefit=True  # Benefit criterion
            ),
            Criteria(
                id="time",
                name="Time",
                criteria_type=CriteriaType.TECHNICAL,
                is_benefit=False  # Cost criterion
            )
        ]
    
    @pytest.fixture
    def sample_weight_set(self):
        """Sample weight set for testing."""
        return WeightSet(
            name="Test Weights",
            criteria_weights={
                "cost": 0.4,
                "quality": 0.4,
                "time": 0.2
            }
        )
    
    @pytest.fixture
    def sample_alternatives(self):
        """Sample alternatives for testing."""
        return [
            Alternative(
                id="alt1",
                name="Alternative 1",
                criteria_values={
                    "cost": 100,
                    "quality": 8,
                    "time": 5
                }
            ),
            Alternative(
                id="alt2",
                name="Alternative 2",
                criteria_values={
                    "cost": 150,
                    "quality": 9,
                    "time": 3
                }
            ),
            Alternative(
                id="alt3",
                name="Alternative 3",
                criteria_values={
                    "cost": 80,
                    "quality": 7,
                    "time": 7
                }
            )
        ]
    
    def test_processor_initialization(self, sample_criteria, sample_weight_set):
        """Test TOPSIS processor initialization."""
        processor = TOPSISProcessor(sample_criteria, sample_weight_set)
        assert len(processor.criteria) == 3
        assert processor.weight_set == sample_weight_set
        assert processor.normalization_method == NormalizationMethod.VECTOR
    
    def test_different_normalization_methods(self, sample_criteria, sample_weight_set):
        """Test different normalization methods."""
        for method in NormalizationMethod:
            processor = TOPSISProcessor(sample_criteria, sample_weight_set, method)
            assert processor.normalization_method == method
    
    def test_process_alternatives(self, sample_criteria, sample_weight_set, sample_alternatives):
        """Test processing alternatives."""
        processor = TOPSISProcessor(sample_criteria, sample_weight_set)
        results = processor.process(sample_alternatives)
        
        assert len(results) == 3
        
        # Check that results are sorted by score
        scores = [r.score for r in results]
        assert scores == sorted(scores, reverse=True)
        
        # Check that ranks are assigned correctly
        ranks = [r.rank for r in results]
        assert ranks == [1, 2, 3]
        
        # Check that all results have required fields
        for result in results:
            assert result.alternative_id in ["alt1", "alt2", "alt3"]
            assert 0 <= result.score <= 1
            assert result.distance_to_ideal >= 0
            assert result.distance_to_anti_ideal >= 0
            assert result.confidence is not None
            assert result.explanation is not None
    
    def test_normalization_methods(self, sample_criteria, sample_weight_set, sample_alternatives):
        """Test different normalization methods produce different results."""
        results_vector = TOPSISProcessor(
            sample_criteria, sample_weight_set, NormalizationMethod.VECTOR
        ).process(sample_alternatives)
        
        results_linear = TOPSISProcessor(
            sample_criteria, sample_weight_set, NormalizationMethod.LINEAR
        ).process(sample_alternatives)
        
        results_minmax = TOPSISProcessor(
            sample_criteria, sample_weight_set, NormalizationMethod.MINMAX
        ).process(sample_alternatives)
        
        # Scores should be different for different normalization methods
        scores_vector = [r.score for r in results_vector]
        scores_linear = [r.score for r in results_linear]
        scores_minmax = [r.score for r in results_minmax]
        
        # At least one method should produce different scores
        assert not (np.allclose(scores_vector, scores_linear) and 
                   np.allclose(scores_linear, scores_minmax))
    
    def test_sensitivity_analysis(self, sample_criteria, sample_weight_set, sample_alternatives):
        """Test sensitivity analysis."""
        processor = TOPSISProcessor(sample_criteria, sample_weight_set)
        variations = [0.8, 1.0, 1.2]
        
        sensitivity_results = processor.sensitivity_analysis(sample_alternatives, variations)
        
        assert len(sensitivity_results) == 3
        assert "variation_0.8" in sensitivity_results
        assert "variation_1.0" in sensitivity_results
        assert "variation_1.2" in sensitivity_results
        
        # Each variation should produce results
        for variation_name, results in sensitivity_results.items():
            assert len(results) == 3
            for result in results:
                assert 0 <= result.score <= 1


class TestBaseClasses:
    """Test base MCDM classes."""
    
    def test_criteria_validation(self):
        """Test criteria validation."""
        # Valid criteria
        criteria = Criteria(
            id="test",
            name="Test Criterion",
            criteria_type=CriteriaType.TECHNICAL,
            weight=0.5
        )
        assert criteria.weight == 0.5
        
        # Invalid weight
        with pytest.raises(ValueError, match="Weight must be between 0.0 and 1.0"):
            Criteria(
                id="test",
                name="Test Criterion",
                criteria_type=CriteriaType.TECHNICAL,
                weight=1.5
            )
    
    def test_alternative_validation(self):
        """Test alternative validation."""
        # Valid alternative
        alternative = Alternative(
            id="test",
            name="Test Alternative",
            criteria_values={"c1": 1.0, "c2": 2.0}
        )
        assert len(alternative.criteria_values) == 2
        
        # Invalid values
        with pytest.raises(ValueError, match="Invalid value"):
            Alternative(
                id="test",
                name="Test Alternative",
                criteria_values={"c1": float('inf'), "c2": 2.0}
            )
    
    def test_weight_set_validation(self):
        """Test weight set validation."""
        # Valid weight set
        weight_set = WeightSet(
            name="Test Weights",
            criteria_weights={"c1": 0.6, "c2": 0.4}
        )
        assert weight_set.criteria_weights["c1"] == 0.6
        
        # Weights don't sum to 1
        with pytest.raises(ValueError, match="Weights must sum to 1.0"):
            WeightSet(
                name="Test Weights",
                criteria_weights={"c1": 0.6, "c2": 0.6}
            )
        
        # Individual weight > 1
        with pytest.raises(ValueError, match="Weight for c1 must be between 0.0 and 1.0"):
            WeightSet(
                name="Test Weights",
                criteria_weights={"c1": 1.5, "c2": -0.5}
            )
