# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Unit tests for SRBM Advisory Matching Engine.
"""

import pytest
from datetime import datetime
from unittest.mock import patch, MagicMock

from services.matchmaking.models import (
    RiskScores,
    MatchmakingRequest,
)
from services.matchmaking.advisory_engine import (
    AdvisoryRecommendation,
    AdvisoryMatchingEngine,
)


class TestAdvisoryRecommendation:
    """Test advisory recommendation functionality."""
    
    @pytest.fixture
    def sample_recommendation(self):
        """Create a sample advisory recommendation."""
        recommendation_data = {
            "recommendation_id": "test-soil-health",
            "title": "Test Soil Health Program",
            "description": "Test soil health improvement program",
            "category": "soil",
            "priority": "high",
            "urgency": "normal",
            "estimated_impact": "high",
            "estimated_cost": 500.0,
            "estimated_duration": "3-6 months",
            "requirements": ["Soil testing", "Farm visit"],
            "benefits": ["Improved yields", "Better soil"],
            "risks": ["Initial cost", "Time commitment"],
            "template": "Soil health program for {{ category }} with {{ priority }} priority.",
            "action_items": [
                "📋 Complete soil assessment",
                "🌱 Develop improvement plan"
            ],
            "resources": ["Testing kit", "Extension service"],
            "eligibility_conditions": [
                "farm_data.get('size_ha', 0) >= 2.0",
                "risk_scores.get('environmental', 0) >= 0.3"
            ]
        }
        return AdvisoryRecommendation(recommendation_data)
    
    def test_eligibility_check(self, sample_recommendation):
        """Test eligibility checking."""
        context = {
            "farm_data": {"size_ha": 5.0},
            "risk_scores": {"environmental": 0.6},
            "weather_data": {},
            "market_data": {}
        }
        
        result = sample_recommendation.check_eligibility(context)
        assert result is True
        
        # Test failed eligibility
        context["farm_data"]["size_ha"] = 1.0
        result = sample_recommendation.check_eligibility(context)
        assert result is False
    
    def test_relevance_score_calculation(self, sample_recommendation):
        """Test relevance score calculation."""
        context = {
            "farm_data": {"size_ha": 5.0},
            "risk_scores": {
                "technical": 0.3,
                "environmental": 0.6,
                "economic": 0.4,
                "social": 0.2
            },
            "weather_data": {},
            "market_data": {}
        }
        
        score = sample_recommendation.calculate_relevance_score(context)
        assert 0.0 <= score <= 1.0
        assert score > 0.0  # Should be eligible and have positive score
    
    def test_explanation_generation(self, sample_recommendation):
        """Test explanation generation."""
        context = {
            "farm_data": {},
            "risk_scores": {"environmental": 0.6},
            "weather_data": {},
            "market_data": {}
        }
        
        explanation = sample_recommendation.generate_explanation(context)
        assert "Soil health program for soil with high priority" in explanation
    
    def test_action_items_generation(self, sample_recommendation):
        """Test action items generation."""
        context = {
            "farm_data": {},
            "risk_scores": {"environmental": 0.6},
            "weather_data": {},
            "market_data": {}
        }
        
        action_items = sample_recommendation.generate_action_items(context)
        assert len(action_items) > 0
        assert any("Complete soil assessment" in item for item in action_items)
        assert any("Schedule soil testing" in item for item in action_items)
    
    def test_condition_evaluation_safety(self, sample_recommendation):
        """Test safe condition evaluation."""
        context = {
            "farm_data": {},
            "risk_scores": {},
            "weather_data": {},
            "market_data": {}
        }
        
        # Test with missing variables
        result = sample_recommendation._evaluate_condition(
            "farm_data.get('unknown_field', 0) > 10", context
        )
        assert result is False
        
        # Test with invalid expression
        result = sample_recommendation._evaluate_condition(
            "invalid syntax here", context
        )
        assert result is False


class TestAdvisoryMatchingEngine:
    """Test advisory matching engine."""
    
    @pytest.fixture
    def engine(self):
        """Create advisory matching engine."""
        return AdvisoryMatchingEngine()
    
    @pytest.fixture
    def sample_request(self):
        """Create sample matchmaking request."""
        return MatchmakingRequest(
            land_unit_id="farm-001",
            risk_scores=RiskScores(
                land_unit_id="farm-001",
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
                timestamp=datetime.now()
            ),
            context={
                "size_ha": 12.5,
                "estimated_value": 75000.0,
                "crop_type": "wheat",
                "soil_organic_matter": 1.8,
                "livestock_count": 15,
                "annual_revenue": 45000.0,
                "irrigation_available": True,
                "climate_adaptation_plan": True,
                "weather": {
                    "drought_index": 0.7,
                    "extreme_events_frequency": 3
                }
            },
            max_results=5
        )
    
    def test_engine_initialization(self, engine):
        """Test engine initialization."""
        assert len(engine.recommendations) > 0
        assert "soil-health-improvement" in engine.recommendations
        assert "crop-optimization" in engine.recommendations
        assert "livestock-health-management" in engine.recommendations
        assert "climate-adaptation" in engine.recommendations
        assert "business-development" in engine.recommendations
    
    def test_match_advisory(self, engine, sample_request):
        """Test advisory matching."""
        results = engine.match_advisory(sample_request)
        
        assert len(results) > 0
        assert all(isinstance(result, MatchmakingResult) for result in results)
        
        # Check results are sorted by score (descending)
        scores = [result.score for result in results]
        assert scores == sorted(scores, reverse=True)
        
        # Check result structure
        for result in results:
            assert result.land_unit_id == "farm-001"
            assert result.eligible is True
            assert result.score > 0.0
            assert result.explanation is not None
            assert len(result.action_items) > 0
            assert result.estimated_amount > 0
    
    def test_context_building(self, engine, sample_request):
        """Test context building."""
        context = engine._build_context(sample_request)
        
        assert "risk_scores" in context
        assert "farm_data" in context
        assert "weather_data" in context
        assert "market_data" in context
        assert "timestamp" in context
        
        assert context["risk_scores"]["technical"] == 0.3
        assert context["risk_scores"]["environmental"] == 0.6
        assert context["farm_data"]["size_ha"] == 12.5
    
    def test_recommendation_filtering(self, engine):
        """Test recommendation filtering by category."""
        soil_recommendations = engine.list_recommendations(["soil"])
        assert all(rec.category == "soil" for rec in soil_recommendations)
        
        crop_recommendations = engine.list_recommendations(["crop"])
        assert all(rec.category == "crop" for rec in crop_recommendations)
        
        all_recommendations = engine.list_recommendations()
        assert len(all_recommendations) == len(engine.recommendations)
    
    def test_invalid_request(self, engine):
        """Test handling of invalid requests."""
        # Create request with invalid risk scores
        invalid_request = MatchmakingRequest(
            land_unit_id="farm-002",
            risk_scores=RiskScores(
                land_unit_id="farm-002",
                technical=1.5,  # Invalid: > 1.0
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
                timestamp=datetime.now()
            ),
            context={},
            max_results=5
        )
        
        # Should handle gracefully and return empty results
        results = engine.match_advisory(invalid_request)
        assert len(results) == 0


class TestIntegration:
    """Integration tests for advisory matching."""
    
    def test_complete_advisory_matching_flow(self):
        """Test complete advisory matching flow."""
        engine = AdvisoryMatchingEngine()
        
        # Create realistic request
        request = MatchmakingRequest(
            land_unit_id="farm-integration-test",
            risk_scores=RiskScores(
                land_unit_id="farm-integration-test",
                technical=0.2,
                environmental=0.7,
                economic=0.5,
                social=0.3,
                composite=0.425,
                weights={
                    "technical": 0.25,
                    "environmental": 0.25,
                    "economic": 0.25,
                    "social": 0.25
                },
                timestamp=datetime.now()
            ),
            context={
                "size_ha": 15.0,
                "estimated_value": 100000.0,
                "crop_type": "olive",
                "soil_organic_matter": 1.5,
                "livestock_count": 25,
                "annual_revenue": 60000.0,
                "irrigation_available": True,
                "climate_adaptation_plan": True,
                "renewable_energy": True,
                "weather": {
                    "drought_index": 0.8,
                    "extreme_events_frequency": 4,
                    "temperature_trend": 0.03
                }
            },
            max_results=10
        )
        
        # Perform matching
        results = engine.match_advisory(request)
        
        # Verify results
        assert len(results) > 0
        
        # Check that different categories are matched
        categories = [result.scheme_id.split('-')[0] for result in results]
        assert "soil" in categories or "crop" in categories or "climate" in categories
        
        # Verify cost estimates are reasonable
        for result in results:
            assert result.estimated_amount > 0
            assert result.estimated_amount <= 2000  # Reasonable upper bound
    
    def test_category_specific_matching(self):
        """Test category-specific matching functionality."""
        engine = AdvisoryMatchingEngine()
        
        # Test with different farm characteristics
        test_cases = [
            {
                "name": "Soil-focused farm",
                "context": {
                    "size_ha": 10.0,
                    "soil_organic_matter": 1.2,
                    "crop_type": "wheat"
                },
                "risk_scores": (0.3, 0.7, 0.4, 0.2),  # High environmental risk
                "expected_categories": ["soil", "climate"]
            },
            {
                "name": "Livestock-focused farm",
                "context": {
                    "size_ha": 20.0,
                    "livestock_count": 50,
                    "livestock_type": "cattle"
                },
                "risk_scores": (0.6, 0.4, 0.5, 0.3),  # High technical risk
                "expected_categories": ["livestock"]
            },
            {
                "name": "Business-focused farm",
                "context": {
                    "size_ha": 25.0,
                    "annual_revenue": 80000.0,
                    "direct_marketing": True
                },
                "risk_scores": (0.3, 0.4, 0.7, 0.5),  # High economic risk
                "expected_categories": ["business"]
            }
        ]
        
        for test_case in test_cases:
            request = MatchmakingRequest(
                land_unit_id=f"test-{test_case['name']}",
                risk_scores=RiskScores(
                    land_unit_id=f"test-{test_case['name']}",
                    technical=test_case["risk_scores"][0],
                    environmental=test_case["risk_scores"][1],
                    economic=test_case["risk_scores"][2],
                    social=test_case["risk_scores"][3],
                    composite=sum(test_case["risk_scores"]) / 4.0,
                    weights={
                        "technical": 0.25,
                        "environmental": 0.25,
                        "economic": 0.25,
                        "social": 0.25
                    },
                    timestamp=datetime.now()
                ),
                context=test_case["context"],
                max_results=5
            )
            
            results = engine.match_advisory(request)
            
            # Verify that expected categories are matched
            if results:
                matched_categories = [result.scheme_id.split('-')[0] for result in results]
                for expected_category in test_case["expected_categories"]:
                    assert any(expected_category in category for category in matched_categories), \
                        f"Expected {expected_category} recommendations for {test_case['name']}"
    
    def test_priority_and_urgency_scoring(self):
        """Test that priority and urgency affect scoring."""
        engine = AdvisoryMatchingEngine()
        
        # Create request that should match multiple recommendations
        request = MatchmakingRequest(
            land_unit_id="priority-test-farm",
            risk_scores=RiskScores(
                land_unit_id="priority-test-farm",
                technical=0.4,
                environmental=0.6,
                economic=0.5,
                social=0.3,
                composite=0.45,
                weights={
                    "technical": 0.25,
                    "environmental": 0.25,
                    "economic": 0.25,
                    "social": 0.25
                },
                timestamp=datetime.now()
            ),
            context={
                "size_ha": 15.0,
                "annual_revenue": 50000.0,
                "soil_organic_matter": 1.8,
                "livestock_count": 20,
                "weather": {
                    "extreme_events_frequency": 3
                }
            },
            max_results=10
        )
        
        results = engine.match_advisory(request)
        
        # Verify that critical/urgent recommendations score higher
        if len(results) > 1:
            # Find climate adaptation (critical priority, critical urgency)
            climate_results = [r for r in results if "climate" in r.scheme_id]
            if climate_results:
                climate_score = climate_results[0].score
                # Climate should score higher than medium priority items
                medium_priority_results = [r for r in results if r.score < climate_score]
                assert len(medium_priority_results) > 0, "Priority scoring should differentiate recommendations"
