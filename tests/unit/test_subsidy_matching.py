# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Unit tests for SRBM Subsidy Matching Engine.

This module tests the subsidy matching functionality including:
- Eligibility rule evaluation
- Score calculation
- Deadline checking
- Action item generation
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from services.matchmaking.models import (
    RiskScores,
    MatchmakingRequest,
    SubsidyType,
    EligibilityRule,
    ScoreModifier,
    SubsidyScheme,
)
from services.matchmaking.subsidy_engine import SubsidyMatchingEngine


class TestEligibilityRule:
    """Test eligibility rule evaluation."""
    
    def test_simple_rule_evaluation(self):
        """Test simple rule evaluation."""
        rule = EligibilityRule(rule="soil_organic_matter < 2.0")
        
        # Valid context
        context = {"soil_organic_matter": 1.5}
        assert rule.evaluate(context) is True
        
        # Invalid context
        context = {"soil_organic_matter": 2.5}
        assert rule.evaluate(context) is False
    
    def test_complex_rule_evaluation(self):
        """Test complex rule evaluation."""
        rule = EligibilityRule(rule="farm_size_ha >= 2 and slope_deg <= 15")
        
        # Valid context
        context = {"farm_size_ha": 5.0, "slope_deg": 10.0}
        assert rule.evaluate(context) is True
        
        # Invalid context - farm too small
        context = {"farm_size_ha": 1.0, "slope_deg": 10.0}
        assert rule.evaluate(context) is False
        
        # Invalid context - slope too steep
        context = {"farm_size_ha": 5.0, "slope_deg": 20.0}
        assert rule.evaluate(context) is False
    
    def test_rule_with_missing_variable(self):
        """Test rule evaluation with missing variables."""
        rule = EligibilityRule(rule="soil_organic_matter < 2.0")
        
        # Missing variable should return False for safety
        context = {"other_variable": 1.0}
        assert rule.evaluate(context) is False
    
    def test_rule_with_invalid_expression(self):
        """Test rule evaluation with invalid expression."""
        rule = EligibilityRule(rule="invalid_expression")
        
        # Invalid expression should return False for safety
        context = {"soil_organic_matter": 1.5}
        assert rule.evaluate(context) is False


class TestScoreModifier:
    """Test score modifier evaluation."""
    
    def test_additive_modifier(self):
        """Test additive score modifier."""
        modifier = ScoreModifier(when="risk.environmental >= 0.5", add=0.3)
        
        # Condition met
        context = {"risk": {"environmental": 0.7}}
        assert modifier.evaluate(context) == 0.3
        
        # Condition not met
        context = {"risk": {"environmental": 0.3}}
        assert modifier.evaluate(context) == 0.0
    
    def test_multiplicative_modifier(self):
        """Test multiplicative score modifier."""
        modifier = ScoreModifier(when="willingness_to_adopt_practices == True", multiply=1.5)
        
        # Condition met
        context = {"willingness_to_adopt_practices": True}
        assert modifier.evaluate(context) == 1.5
        
        # Condition not met
        context = {"willingness_to_adopt_practices": False}
        assert modifier.evaluate(context) == 0.0
    
    def test_modifier_with_missing_variable(self):
        """Test modifier with missing variables."""
        modifier = ScoreModifier(when="risk.environmental >= 0.5", add=0.3)
        
        # Missing variable should return 0 for safety
        context = {"other_variable": 1.0}
        assert modifier.evaluate(context) == 0.0


class TestSubsidyScheme:
    """Test subsidy scheme functionality."""
    
    @pytest.fixture
    def sample_scheme(self):
        """Sample subsidy scheme for testing."""
        return SubsidyScheme(
            scheme_id="test-scheme",
            name="Test Scheme",
            subsidy_type=SubsidyType.CAP_ECO_SCHEME,
            eligibility=[
                EligibilityRule(rule="soil_organic_matter < 2.0"),
                EligibilityRule(rule="farm_size_ha >= 2")
            ],
            base_score=0.4,
            modifiers=[
                ScoreModifier(when="risk.environmental >= 0.5", add=0.3),
                ScoreModifier(when="willingness_to_adopt_practices == True", add=0.2)
            ],
            deadlines={
                "application_open": "2025-10-01",
                "application_close": "2026-01-15"
            },
            template="Eligible eco-scheme: soil health improvement (deadline {{ deadlines.application_close }}).",
            max_amount=5000.0,
            currency="EUR"
        )
    
    def test_eligibility_check(self, sample_scheme):
        """Test eligibility checking."""
        # Valid context
        context = {
            "soil_organic_matter": 1.5,
            "farm_size_ha": 5.0
        }
        assert sample_scheme.check_eligibility(context) is True
        
        # Invalid context - soil organic matter too high
        context = {
            "soil_organic_matter": 2.5,
            "farm_size_ha": 5.0
        }
        assert sample_scheme.check_eligibility(context) is False
        
        # Invalid context - farm too small
        context = {
            "soil_organic_matter": 1.5,
            "farm_size_ha": 1.0
        }
        assert sample_scheme.check_eligibility(context) is False
    
    def test_score_calculation(self, sample_scheme):
        """Test score calculation."""
        # Base score only
        context = {
            "soil_organic_matter": 1.5,
            "farm_size_ha": 5.0
        }
        score = sample_scheme.calculate_score(context)
        assert score == 0.4
        
        # With environmental risk modifier
        context = {
            "soil_organic_matter": 1.5,
            "farm_size_ha": 5.0,
            "risk": {"environmental": 0.7}
        }
        score = sample_scheme.calculate_score(context)
        assert score == 0.7  # 0.4 + 0.3
        
        # With both modifiers
        context = {
            "soil_organic_matter": 1.5,
            "farm_size_ha": 5.0,
            "risk": {"environmental": 0.7},
            "willingness_to_adopt_practices": True
        }
        score = sample_scheme.calculate_score(context)
        assert score == 0.9  # 0.4 + 0.3 + 0.2
        
        # Score should be capped at 1.0
        context = {
            "soil_organic_matter": 1.5,
            "farm_size_ha": 5.0,
            "risk": {"environmental": 0.7},
            "willingness_to_adopt_practices": True
        }
        # Add more modifiers to exceed 1.0
        sample_scheme.modifiers.append(ScoreModifier(when="True", add=0.2))
        score = sample_scheme.calculate_score(context)
        assert score == 1.0  # Capped at 1.0
    
    def test_explanation_generation(self, sample_scheme):
        """Test explanation generation."""
        context = {
            "soil_organic_matter": 1.5,
            "farm_size_ha": 5.0
        }
        
        explanation = sample_scheme.generate_explanation(context)
        expected = "Eligible eco-scheme: soil health improvement (deadline 2026-01-15)."
        assert explanation == expected


class TestSubsidyMatchingEngine:
    """Test subsidy matching engine."""
    
    @pytest.fixture
    def engine(self):
        """Create subsidy matching engine."""
        return SubsidyMatchingEngine()
    
    @pytest.fixture
    def sample_request(self):
        """Sample matchmaking request."""
        risk_scores = RiskScores(
            land_unit_id="test-farm-001",
            technical=0.3,
            environmental=0.6,
            economic=0.4,
            social=0.2,
            composite=0.375,
            weights={
                "technical": 0.25,
                "environmental": 0.25,
                "economic": 0.25,
                "social": 0.25
            },
            timestamp=datetime.utcnow()
        )
        
        return MatchmakingRequest(
            land_unit_id="test-farm-001",
            risk_scores=risk_scores,
            context={
                "soil_organic_matter": 1.5,
                "farm_size_ha": 10.0,
                "slope_deg": 8.0,
                "willingness_to_adopt_practices": True
            },
            max_results=5
        )
    
    def test_engine_initialization(self, engine):
        """Test engine initialization."""
        assert len(engine.schemes) > 0
        assert "cap-eco-scheme-soil-health-2025" in engine.schemes
    
    def test_match_subsidies(self, engine, sample_request):
        """Test subsidy matching."""
        results = engine.match_subsidies(sample_request)
        
        assert len(results) > 0
        
        # Check that results are sorted by score
        scores = [r.score for r in results]
        assert scores == sorted(scores, reverse=True)
        
        # Check result structure
        for result in results:
            assert result.land_unit_id == "test-farm-001"
            assert result.eligible is True
            assert 0 <= result.score <= 1
            assert len(result.action_items) > 0
            assert result.explanation is not None
    
    def test_context_building(self, engine, sample_request):
        """Test context building."""
        context = engine._build_context(sample_request)
        
        assert context["land_unit_id"] == "test-farm-001"
        assert "risk" in context
        assert context["risk"]["technical"] == 0.3
        assert context["risk"]["environmental"] == 0.6
        assert context["soil_organic_matter"] == 1.5
        assert context["farm_size_ha"] == 10.0
    
    def test_deadline_checking(self, engine):
        """Test deadline checking."""
        scheme = engine.get_scheme("cap-eco-scheme-soil-health-2025")
        assert scheme is not None
        
        deadline_info = engine._check_deadline(scheme)
        
        assert "is_open" in deadline_info
        assert "is_urgent" in deadline_info
        assert "deadline" in deadline_info
        assert "days_remaining" in deadline_info
    
    def test_amount_estimation(self, engine):
        """Test amount estimation."""
        scheme = engine.get_scheme("cap-eco-scheme-soil-health-2025")
        assert scheme is not None
        
        context = {
            "risk": {"composite": 0.5},
            "farm_size_ha": 10.0
        }
        
        amount = engine._estimate_amount(scheme, context)
        assert amount is not None
        assert amount > 0
        assert amount <= scheme.max_amount
    
    def test_scheme_filtering(self, engine):
        """Test scheme filtering by type."""
        # Filter by CAP eco-schemes
        schemes = engine.list_schemes([SubsidyType.CAP_ECO_SCHEME])
        assert len(schemes) > 0
        for scheme in schemes:
            assert scheme.subsidy_type == SubsidyType.CAP_ECO_SCHEME
        
        # Filter by national grants
        schemes = engine.list_schemes([SubsidyType.NATIONAL_GRANT])
        assert len(schemes) > 0
        for scheme in schemes:
            assert scheme.subsidy_type == SubsidyType.NATIONAL_GRANT
    
    def test_invalid_request(self, engine):
        """Test handling of invalid requests."""
        # Request with invalid risk scores
        risk_scores = RiskScores(
            land_unit_id="test-farm-001",
            technical=1.5,  # Invalid: > 1
            environmental=0.6,
            economic=0.4,
            social=0.2,
            composite=0.375,
            weights={
                "technical": 0.25,
                "environmental": 0.25,
                "economic": 0.25,
                "social": 0.25
            },
            timestamp=datetime.utcnow()
        )
        
        request = MatchmakingRequest(
            land_unit_id="test-farm-001",
            risk_scores=risk_scores,
            context={},
            max_results=5
        )
        
        # Should still work but with warnings
        results = engine.match_subsidies(request)
        assert isinstance(results, list)


class TestIntegration:
    """Integration tests for the complete matching flow."""
    
    def test_complete_matching_flow(self):
        """Test complete matching flow with real data."""
        engine = SubsidyMatchingEngine()
        
        # Create realistic request
        risk_scores = RiskScores(
            land_unit_id="olive-farm-001",
            technical=0.4,
            environmental=0.7,  # High environmental risk
            economic=0.3,
            social=0.2,
            composite=0.4,
            weights={
                "technical": 0.25,
                "environmental": 0.25,
                "economic": 0.25,
                "social": 0.25
            },
            timestamp=datetime.utcnow()
        )
        
        request = MatchmakingRequest(
            land_unit_id="olive-farm-001",
            risk_scores=risk_scores,
            context={
                "soil_organic_matter": 1.8,  # Eligible for soil health scheme
                "farm_size_ha": 15.0,  # Large enough
                "slope_deg": 12.0,  # Within limits
                "willingness_to_adopt_practices": True,
                "drought_index": 0.75,  # High drought risk
                "has_irrigation_system": False
            },
            max_results=10
        )
        
        # Run matching
        results = engine.match_subsidies(request)
        
        # Verify results
        assert len(results) > 0
        
        # Should find soil health scheme
        soil_health_found = any(
            "soil health" in r.scheme_name.lower() 
            for r in results
        )
        assert soil_health_found
        
        # Check action items
        for result in results:
            assert len(result.action_items) > 0
            assert any("deadline" in action.lower() for action in result.action_items)
