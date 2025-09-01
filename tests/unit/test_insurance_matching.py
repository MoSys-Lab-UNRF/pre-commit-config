# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Unit tests for SRBM Insurance Matching Engine.
"""

import pytest
from datetime import datetime
from unittest.mock import patch, MagicMock

from services.matchmaking.models import (
    RiskScores,
    MatchmakingRequest,
)
from services.matchmaking.insurance_engine import (
    InsuranceRule,
    CoverageModifier,
    InsuranceProduct,
    InsuranceMatchingEngine,
)


class TestInsuranceRule:
    """Test insurance eligibility rules."""
    
    def test_simple_rule_evaluation(self):
        """Test simple rule evaluation."""
        rule_data = {
            "condition": "farm_data.get('size_ha', 0) >= 2.0",
            "description": "Minimum farm size 2 hectares",
            "priority": 1
        }
        rule = InsuranceRule(rule_data)
        
        context = {
            "farm_data": {"size_ha": 5.0},
            "risk_scores": {},
            "weather_data": {},
            "market_data": {}
        }
        
        assert rule.evaluate(context) is True
        
        context["farm_data"]["size_ha"] = 1.0
        assert rule.evaluate(context) is False
    
    def test_complex_rule_evaluation(self):
        """Test complex rule evaluation with multiple conditions."""
        rule_data = {
            "condition": "risk_scores.get('environmental', 0) <= 0.8 and farm_data.get('irrigation_available', False) == True",
            "description": "Environmental risk and irrigation check",
            "priority": 2
        }
        rule = InsuranceRule(rule_data)
        
        context = {
            "farm_data": {"irrigation_available": True},
            "risk_scores": {"environmental": 0.6},
            "weather_data": {},
            "market_data": {}
        }
        
        assert rule.evaluate(context) is True
        
        context["risk_scores"]["environmental"] = 0.9
        assert rule.evaluate(context) is False
    
    def test_rule_with_missing_variables(self):
        """Test rule evaluation with missing variables."""
        rule_data = {
            "condition": "farm_data.get('unknown_field', 0) > 10",
            "description": "Test with missing field",
            "priority": 1
        }
        rule = InsuranceRule(rule_data)
        
        context = {
            "farm_data": {},
            "risk_scores": {},
            "weather_data": {},
            "market_data": {}
        }
        
        # Should return False for missing field
        assert rule.evaluate(context) is False
    
    def test_invalid_rule_expression(self):
        """Test rule evaluation with invalid expression."""
        rule_data = {
            "condition": "invalid syntax here",
            "description": "Invalid rule",
            "priority": 1
        }
        rule = InsuranceRule(rule_data)
        
        context = {
            "farm_data": {},
            "risk_scores": {},
            "weather_data": {},
            "market_data": {}
        }
        
        # Should return False for invalid expression
        assert rule.evaluate(context) is False


class TestCoverageModifier:
    """Test coverage modifiers."""
    
    def test_additive_modifier(self):
        """Test additive modifier."""
        modifier_data = {
            "condition": "risk_scores.get('environmental', 0) > 0.5",
            "type": "additive",
            "value": 0.2,
            "description": "Bonus for high environmental risk"
        }
        modifier = CoverageModifier(modifier_data)
        
        context = {
            "risk_scores": {"environmental": 0.7},
            "farm_data": {},
            "weather_data": {},
            "market_data": {}
        }
        
        result = modifier.apply(0.5, context)
        assert result == 0.7  # 0.5 + 0.2
        
        # Test condition not met
        context["risk_scores"]["environmental"] = 0.3
        result = modifier.apply(0.5, context)
        assert result == 0.5  # No change
    
    def test_multiplicative_modifier(self):
        """Test multiplicative modifier."""
        modifier_data = {
            "condition": "farm_data.get('maintenance_contract', False) == True",
            "type": "multiplicative",
            "value": 1.5,
            "description": "Bonus for maintenance contract"
        }
        modifier = CoverageModifier(modifier_data)
        
        context = {
            "farm_data": {"maintenance_contract": True},
            "risk_scores": {},
            "weather_data": {},
            "market_data": {}
        }
        
        result = modifier.apply(0.4, context)
        assert result == 0.6  # 0.4 * 1.5
    
    def test_threshold_modifier(self):
        """Test threshold modifier."""
        modifier_data = {
            "condition": "base_score >= 0.3",
            "type": "threshold",
            "value": 0.8,
            "description": "Set minimum score"
        }
        modifier = CoverageModifier(modifier_data)
        
        context = {
            "farm_data": {},
            "risk_scores": {},
            "weather_data": {},
            "market_data": {}
        }
        
        result = modifier.apply(0.5, context)
        assert result == 0.8  # Threshold value
        
        result = modifier.apply(0.2, context)
        assert result == 0.2  # Below threshold, no change
    
    def test_max_value_constraint(self):
        """Test max value constraint."""
        modifier_data = {
            "condition": "True",
            "type": "additive",
            "value": 0.5,
            "max_value": 0.8,
            "description": "Additive with max constraint"
        }
        modifier = CoverageModifier(modifier_data)
        
        context = {
            "farm_data": {},
            "risk_scores": {},
            "weather_data": {},
            "market_data": {}
        }
        
        result = modifier.apply(0.4, context)
        assert result == 0.8  # Capped at max_value
        
        result = modifier.apply(0.2, context)
        assert result == 0.7  # 0.2 + 0.5 = 0.7, within limit


class TestInsuranceProduct:
    """Test insurance product functionality."""
    
    @pytest.fixture
    def sample_product(self):
        """Create a sample insurance product."""
        product_data = {
            "product_id": "test-crop-insurance",
            "name": "Test Crop Insurance",
            "description": "Test crop insurance product",
            "insurer": "Test Insurer",
            "product_type": "crop",
            "coverage_period": "annual",
            "eligibility": [
                {
                    "condition": "farm_data.get('size_ha', 0) >= 2.0",
                    "description": "Minimum farm size",
                    "priority": 1
                },
                {
                    "condition": "risk_scores.get('environmental', 0) <= 0.8",
                    "description": "Environmental risk check",
                    "priority": 2
                }
            ],
            "coverage_modifiers": [
                {
                    "condition": "risk_scores.get('environmental', 0) > 0.5",
                    "type": "additive",
                    "value": 0.2,
                    "description": "Environmental risk bonus"
                }
            ],
            "base_premium_rate": 0.04,
            "min_premium": 150.0,
            "max_coverage": 100000.0,
            "currency": "EUR",
            "deductible_rate": 0.15,
            "explanations": {
                "template": "Test insurance from {{ insurer }}."
            }
        }
        return InsuranceProduct(product_data)
    
    def test_eligibility_check(self, sample_product):
        """Test eligibility checking."""
        context = {
            "farm_data": {"size_ha": 5.0},
            "risk_scores": {"environmental": 0.6},
            "weather_data": {},
            "market_data": {}
        }
        
        result = sample_product.check_eligibility(context)
        assert result["eligible"] is True
        assert len(result["failed_rules"]) == 0
        
        # Test failed eligibility
        context["farm_data"]["size_ha"] = 1.0
        result = sample_product.check_eligibility(context)
        assert result["eligible"] is False
        assert len(result["failed_rules"]) == 1
    
    def test_score_calculation(self, sample_product):
        """Test score calculation."""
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
        
        score = sample_product.calculate_score(context)
        assert 0.0 <= score <= 1.0
        assert score > 0.0  # Should be eligible and have positive score
    
    def test_premium_estimation(self, sample_product):
        """Test premium estimation."""
        context = {
            "farm_data": {
                "size_ha": 10.0,
                "estimated_value": 50000.0
            },
            "risk_scores": {
                "technical": 0.3,
                "environmental": 0.6,
                "economic": 0.4,
                "social": 0.2
            },
            "weather_data": {},
            "market_data": {}
        }
        
        premium_info = sample_product.estimate_premium(context)
        
        assert "premium" in premium_info
        assert "deductible" in premium_info
        assert "coverage_amount" in premium_info
        assert "currency" in premium_info
        assert "risk_multiplier" in premium_info
        
        assert premium_info["premium"] >= sample_product.min_premium
        assert premium_info["currency"] == "EUR"
    
    def test_coverage_type_determination(self, sample_product):
        """Test coverage type determination."""
        context = {
            "farm_data": {},
            "risk_scores": {"environmental": 0.8},  # High environmental risk
            "weather_data": {},
            "market_data": {}
        }
        
        coverage_type = sample_product._determine_coverage_type(context)
        assert coverage_type == "comprehensive"
        
        context["risk_scores"]["environmental"] = 0.5
        coverage_type = sample_product._determine_coverage_type(context)
        assert coverage_type == "basic"
    
    def test_explanation_generation(self, sample_product):
        """Test explanation generation."""
        context = {
            "farm_data": {},
            "risk_scores": {"environmental": 0.6},
            "weather_data": {},
            "market_data": {}
        }
        
        explanation = sample_product.generate_explanation(context)
        assert "Test insurance from Test Insurer" in explanation
        assert "Coverage type:" in explanation


class TestInsuranceMatchingEngine:
    """Test insurance matching engine."""
    
    @pytest.fixture
    def engine(self):
        """Create insurance matching engine."""
        return InsuranceMatchingEngine()
    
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
                "irrigation_available": True,
                "soil_organic_matter": 1.8,
                "livestock_count": 15,
                "equipment_value": 25000.0,
                "maintenance_contract": True
            },
            max_results=5
        )
    
    def test_engine_initialization(self, engine):
        """Test engine initialization."""
        assert len(engine.products) > 0
        assert "crop-insurance-basic-2025" in engine.products
        assert "livestock-insurance-premium-2025" in engine.products
        assert "equipment-insurance-tech-2025" in engine.products
    
    def test_match_insurance(self, engine, sample_request):
        """Test insurance matching."""
        results = engine.match_insurance(sample_request)
        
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
    
    def test_action_items_generation(self, engine, sample_request):
        """Test action items generation."""
        context = engine._build_context(sample_request)
        product = engine.products["crop-insurance-basic-2025"]
        
        action_items = engine._generate_action_items(product, context)
        
        assert len(action_items) > 0
        assert any("Contact" in item for item in action_items)
        assert any("premium" in item for item in action_items)
        assert any("Coverage type" in item for item in action_items)
    
    def test_product_filtering(self, engine):
        """Test product filtering by type."""
        crop_products = engine.list_products(["crop"])
        assert all(product.product_type == "crop" for product in crop_products)
        
        livestock_products = engine.list_products(["livestock"])
        assert all(product.product_type == "livestock" for product in livestock_products)
        
        all_products = engine.list_products()
        assert len(all_products) == len(engine.products)
    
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
        results = engine.match_insurance(invalid_request)
        assert len(results) == 0


class TestIntegration:
    """Integration tests for insurance matching."""
    
    def test_complete_insurance_matching_flow(self):
        """Test complete insurance matching flow."""
        engine = InsuranceMatchingEngine()
        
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
                "irrigation_available": True,
                "soil_organic_matter": 1.5,
                "livestock_count": 25,
                "equipment_value": 35000.0,
                "maintenance_contract": True,
                "veterinary_services": True,
                "climate_adaptation_plan": True,
                "renewable_energy": True
            },
            max_results=10
        )
        
        # Perform matching
        results = engine.match_insurance(request)
        
        # Verify results
        assert len(results) > 0
        
        # Check that different product types are matched
        product_types = [result.scheme_id.split('-')[0] for result in results]
        assert "crop" in product_types or "livestock" in product_types or "equipment" in product_types
        
        # Verify premium estimates are reasonable
        for result in results:
            assert result.estimated_amount > 0
            assert result.estimated_amount <= 10000  # Reasonable upper bound
    
    def test_rule_dsl_functionality(self):
        """Test declarative rule DSL functionality."""
        engine = InsuranceMatchingEngine()
        
        # Test with different farm characteristics
        test_cases = [
            {
                "name": "Small crop farm",
                "context": {
                    "size_ha": 3.0,
                    "crop_type": "wheat",
                    "irrigation_available": False
                },
                "expected_products": ["crop"]
            },
            {
                "name": "Large livestock farm",
                "context": {
                    "size_ha": 50.0,
                    "livestock_count": 100,
                    "veterinary_services": True
                },
                "expected_products": ["livestock"]
            },
            {
                "name": "Technology farm",
                "context": {
                    "equipment_value": 75000.0,
                    "maintenance_contract": True,
                    "gps_guidance": True
                },
                "expected_products": ["equipment"]
            }
        ]
        
        for test_case in test_cases:
            request = MatchmakingRequest(
                land_unit_id=f"test-{test_case['name']}",
                risk_scores=RiskScores(
                    land_unit_id=f"test-{test_case['name']}",
                    technical=0.3,
                    environmental=0.4,
                    economic=0.5,
                    social=0.2,
                    composite=0.35,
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
            
            results = engine.match_insurance(request)
            
            # Verify that expected product types are matched
            if results:
                matched_types = [result.scheme_id.split('-')[0] for result in results]
                for expected_type in test_case["expected_products"]:
                    assert any(expected_type in matched_type for matched_type in matched_types), \
                        f"Expected {expected_type} products for {test_case['name']}"
