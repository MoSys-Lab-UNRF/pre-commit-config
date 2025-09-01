# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Insurance Matching Engine for SRBM.
Implements rule+score hybrid matching with declarative YAML DSL.
"""

import logging
import yaml
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Union

from .models import (
    MatchmakingRequest,
    MatchmakingResult,
    RiskScores,
)

logger = logging.getLogger(__name__)


class InsuranceRule:
    """Insurance eligibility rule with safe evaluation."""
    
    def __init__(self, rule_data: Dict[str, Any]):
        self.condition = rule_data.get("condition", "")
        self.description = rule_data.get("description", "")
        self.priority = rule_data.get("priority", 1)
        self.coverage_type = rule_data.get("coverage_type", "basic")
        self.exclusions = rule_data.get("exclusions", [])
        
    def evaluate(self, context: Dict[str, Any]) -> bool:
        """Safely evaluate rule condition."""
        try:
            # Create a safe evaluation environment
            safe_dict = {
                'context': context,
                'risk': context.get('risk_scores', {}),
                'farm': context.get('farm_data', {}),
                'weather': context.get('weather_data', {}),
                'market': context.get('market_data', {}),
            }
            
            # Add safe math functions
            safe_dict.update({
                'min': min, 'max': max, 'abs': abs,
                'len': len, 'sum': sum, 'round': round,
            })
            
            # Evaluate the condition
            return eval(self.condition, {"__builtins__": {}}, safe_dict)
        except Exception as e:
            logger.warning(f"Rule evaluation failed: {e}")
            return False


class CoverageModifier:
    """Coverage modifier for insurance scoring."""
    
    def __init__(self, modifier_data: Dict[str, Any]):
        self.condition = modifier_data.get("condition", "")
        self.modifier_type = modifier_data.get("type", "additive")  # additive, multiplicative, threshold
        self.value = modifier_data.get("value", 0.0)
        self.description = modifier_data.get("description", "")
        self.max_value = modifier_data.get("max_value", None)
        
    def apply(self, base_score: float, context: Dict[str, Any]) -> float:
        """Apply modifier to base score."""
        try:
            # Create safe evaluation environment
            safe_dict = {
                'context': context,
                'risk': context.get('risk_scores', {}),
                'farm': context.get('farm_data', {}),
                'weather': context.get('weather_data', {}),
                'market': context.get('market_data', {}),
                'base_score': base_score,
            }
            
            # Add safe math functions
            safe_dict.update({
                'min': min, 'max': max, 'abs': abs,
                'len': len, 'sum': sum, 'round': round,
            })
            
            # Check if condition is met
            if not eval(self.condition, {"__builtins__": {}}, safe_dict):
                return base_score
                
            # Apply modifier
            if self.modifier_type == "additive":
                result = base_score + self.value
            elif self.modifier_type == "multiplicative":
                result = base_score * self.value
            elif self.modifier_type == "threshold":
                result = self.value if base_score >= self.value else base_score
            else:
                return base_score
                
            # Apply max value constraint
            if self.max_value is not None:
                result = min(result, self.max_value)
                
            return max(0.0, min(1.0, result))  # Clamp to [0, 1]
            
        except Exception as e:
            logger.warning(f"Modifier application failed: {e}")
            return base_score


class InsuranceProduct:
    """Insurance product definition."""
    
    def __init__(self, product_data: Dict[str, Any]):
        self.product_id = product_data["product_id"]
        self.name = product_data["name"]
        self.description = product_data.get("description", "")
        self.insurer = product_data["insurer"]
        self.product_type = product_data["product_type"]  # crop, livestock, equipment, etc.
        self.coverage_period = product_data.get("coverage_period", "annual")
        
        # Eligibility rules
        self.eligibility_rules = [
            InsuranceRule(rule) for rule in product_data.get("eligibility", [])
        ]
        
        # Coverage modifiers
        self.coverage_modifiers = [
            CoverageModifier(mod) for mod in product_data.get("coverage_modifiers", [])
        ]
        
        # Pricing
        self.base_premium_rate = product_data.get("base_premium_rate", 0.05)
        self.min_premium = product_data.get("min_premium", 100.0)
        self.max_coverage = product_data.get("max_coverage", 100000.0)
        self.currency = product_data.get("currency", "EUR")
        
        # Deductibles and limits
        self.deductible_rate = product_data.get("deductible_rate", 0.1)
        self.coverage_limits = product_data.get("coverage_limits", {})
        
        # Explanation templates
        self.explanations = product_data.get("explanations", {})
        
    def check_eligibility(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Check eligibility for this insurance product."""
        eligible = True
        failed_rules = []
        
        for rule in sorted(self.eligibility_rules, key=lambda r: r.priority):
            if not rule.evaluate(context):
                eligible = False
                failed_rules.append({
                    "rule": rule.condition,
                    "description": rule.description,
                    "priority": rule.priority
                })
                
        return {
            "eligible": eligible,
            "failed_rules": failed_rules,
            "coverage_type": self._determine_coverage_type(context)
        }
        
    def calculate_score(self, context: Dict[str, Any]) -> float:
        """Calculate matching score for this product."""
        if not self.check_eligibility(context)["eligible"]:
            return 0.0
            
        # Start with base score based on risk alignment
        base_score = self._calculate_base_score(context)
        
        # Apply coverage modifiers
        final_score = base_score
        for modifier in self.coverage_modifiers:
            final_score = modifier.apply(final_score, context)
            
        return final_score
        
    def _calculate_base_score(self, context: Dict[str, Any]) -> float:
        """Calculate base score based on risk alignment."""
        risk_scores = context.get("risk_scores", {})
        
        # Product-specific risk weighting
        if self.product_type == "crop":
            weights = {
                "environmental": 0.4,
                "economic": 0.3,
                "technical": 0.2,
                "social": 0.1
            }
        elif self.product_type == "livestock":
            weights = {
                "technical": 0.4,
                "environmental": 0.3,
                "economic": 0.2,
                "social": 0.1
            }
        elif self.product_type == "equipment":
            weights = {
                "technical": 0.5,
                "economic": 0.3,
                "environmental": 0.1,
                "social": 0.1
            }
        else:
            weights = {
                "technical": 0.25,
                "environmental": 0.25,
                "economic": 0.25,
                "social": 0.25
            }
            
        # Calculate weighted risk score
        weighted_score = sum(
            weights.get(dimension, 0.25) * risk_scores.get(dimension, 0.5)
            for dimension in ["technical", "environmental", "economic", "social"]
        )
        
        # Invert score (higher risk = higher insurance need = higher score)
        return min(1.0, weighted_score * 1.5)
        
    def _determine_coverage_type(self, context: Dict[str, Any]) -> str:
        """Determine coverage type based on context."""
        risk_scores = context.get("risk_scores", {})
        
        if risk_scores.get("environmental", 0) > 0.7:
            return "comprehensive"
        elif risk_scores.get("economic", 0) > 0.6:
            return "enhanced"
        else:
            return "basic"
            
    def estimate_premium(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Estimate insurance premium."""
        farm_data = context.get("farm_data", {})
        farm_size = farm_data.get("size_ha", 10.0)
        farm_value = farm_data.get("estimated_value", 50000.0)
        
        # Base premium calculation
        base_premium = farm_value * self.base_premium_rate
        
        # Apply risk adjustments
        risk_scores = context.get("risk_scores", {})
        risk_multiplier = 1.0 + sum(risk_scores.values()) / 4.0
        
        adjusted_premium = base_premium * risk_multiplier
        
        # Apply minimum premium
        final_premium = max(self.min_premium, adjusted_premium)
        
        # Calculate deductible
        deductible = farm_value * self.deductible_rate
        
        return {
            "premium": round(final_premium, 2),
            "deductible": round(deductible, 2),
            "coverage_amount": min(farm_value, self.max_coverage),
            "currency": self.currency,
            "risk_multiplier": round(risk_multiplier, 2)
        }
        
    def generate_explanation(self, context: Dict[str, Any]) -> str:
        """Generate explanation for this product match."""
        template = self.explanations.get("template", 
            "Insurance product {{ product_name }} from {{ insurer }}.")
        
        # Simple template replacement
        explanation = template.replace("{{ product_name }}", self.name)
        explanation = explanation.replace("{{ insurer }}", self.insurer)
        
        # Add coverage type
        coverage_type = self._determine_coverage_type(context)
        explanation += f" Coverage type: {coverage_type}."
        
        return explanation


class InsuranceMatchingEngine:
    """Engine for matching land units with insurance products."""
    
    def __init__(self, products_path: Optional[str] = None):
        self.products: Dict[str, InsuranceProduct] = {}
        self.products_path = products_path or "config/insurance_products.yaml"
        self._load_products()
        
    def _load_products(self) -> None:
        """Load insurance products from YAML file."""
        try:
            if Path(self.products_path).exists():
                with open(self.products_path, 'r') as f:
                    data = yaml.safe_load(f)
                    for product_data in data.get("products", []):
                        product = InsuranceProduct(product_data)
                        self.products[product.product_id] = product
                logger.info(f"Loaded {len(self.products)} insurance products")
            else:
                logger.warning(f"Insurance products file not found: {self.products_path}")
                self._load_default_products()
        except Exception as e:
            logger.error(f"Error loading insurance products: {e}")
            self._load_default_products()
            
    def _load_default_products(self) -> None:
        """Load default insurance products."""
        default_products = [
            {
                "product_id": "crop-insurance-basic-2025",
                "name": "Basic Crop Insurance",
                "description": "Standard crop insurance covering weather-related losses",
                "insurer": "AgriInsure EU",
                "product_type": "crop",
                "coverage_period": "annual",
                "eligibility": [
                    {
                        "condition": "farm_data.get('size_ha', 0) >= 2.0",
                        "description": "Minimum farm size 2 hectares",
                        "priority": 1
                    },
                    {
                        "condition": "risk_scores.get('environmental', 0) <= 0.8",
                        "description": "Environmental risk must be manageable",
                        "priority": 2
                    }
                ],
                "coverage_modifiers": [
                    {
                        "condition": "risk_scores.get('environmental', 0) > 0.5",
                        "type": "additive",
                        "value": 0.2,
                        "description": "Bonus for high environmental risk",
                        "max_value": 0.9
                    },
                    {
                        "condition": "farm_data.get('irrigation_available', False) == True",
                        "type": "additive",
                        "value": 0.1,
                        "description": "Bonus for irrigation availability"
                    }
                ],
                "base_premium_rate": 0.04,
                "min_premium": 150.0,
                "max_coverage": 100000.0,
                "currency": "EUR",
                "deductible_rate": 0.15,
                "explanations": {
                    "template": "Basic crop insurance from {{ insurer }} covering weather-related losses."
                }
            },
            {
                "product_id": "livestock-insurance-premium-2025",
                "name": "Premium Livestock Insurance",
                "description": "Comprehensive livestock insurance with health coverage",
                "insurer": "FarmProtect Ltd",
                "product_type": "livestock",
                "coverage_period": "annual",
                "eligibility": [
                    {
                        "condition": "farm_data.get('livestock_count', 0) >= 10",
                        "description": "Minimum 10 livestock animals",
                        "priority": 1
                    },
                    {
                        "condition": "risk_scores.get('technical', 0) <= 0.7",
                        "description": "Technical risk must be acceptable",
                        "priority": 2
                    }
                ],
                "coverage_modifiers": [
                    {
                        "condition": "risk_scores.get('technical', 0) < 0.3",
                        "type": "additive",
                        "value": 0.3,
                        "description": "Bonus for low technical risk"
                    },
                    {
                        "condition": "farm_data.get('veterinary_services', False) == True",
                        "type": "additive",
                        "value": 0.15,
                        "description": "Bonus for veterinary services availability"
                    }
                ],
                "base_premium_rate": 0.06,
                "min_premium": 200.0,
                "max_coverage": 150000.0,
                "currency": "EUR",
                "deductible_rate": 0.1,
                "explanations": {
                    "template": "Premium livestock insurance from {{ insurer }} with comprehensive health coverage."
                }
            },
            {
                "product_id": "equipment-insurance-tech-2025",
                "name": "Technology Equipment Insurance",
                "description": "Specialized insurance for agricultural technology and equipment",
                "insurer": "TechAgri Insurance",
                "product_type": "equipment",
                "coverage_period": "annual",
                "eligibility": [
                    {
                        "condition": "farm_data.get('equipment_value', 0) >= 5000",
                        "description": "Minimum equipment value 5000 EUR",
                        "priority": 1
                    },
                    {
                        "condition": "risk_scores.get('technical', 0) <= 0.6",
                        "description": "Technical risk must be low",
                        "priority": 2
                    }
                ],
                "coverage_modifiers": [
                    {
                        "condition": "risk_scores.get('technical', 0) < 0.2",
                        "type": "additive",
                        "value": 0.4,
                        "description": "High bonus for very low technical risk"
                    },
                    {
                        "condition": "farm_data.get('maintenance_contract', False) == True",
                        "type": "additive",
                        "value": 0.2,
                        "description": "Bonus for maintenance contracts"
                    }
                ],
                "base_premium_rate": 0.08,
                "min_premium": 300.0,
                "max_coverage": 200000.0,
                "currency": "EUR",
                "deductible_rate": 0.05,
                "explanations": {
                    "template": "Technology equipment insurance from {{ insurer }} covering advanced agricultural technology."
                }
            }
        ]
        
        for product_data in default_products:
            product = InsuranceProduct(product_data)
            self.products[product.product_id] = product
            
        logger.info(f"Loaded {len(self.products)} default insurance products")
        
    def match_insurance(self, request: MatchmakingRequest) -> List[MatchmakingResult]:
        """Match land unit with insurance products."""
        context = self._build_context(request)
        
        results = []
        for product in self.products.values():
            # Check eligibility
            eligibility = product.check_eligibility(context)
            if not eligibility["eligible"]:
                continue
                
            # Calculate score
            score = product.calculate_score(context)
            if score <= 0.0:
                continue
                
            # Estimate premium
            premium_info = product.estimate_premium(context)
            
            # Generate explanation
            explanation = product.generate_explanation(context)
            
            # Create result
            result = MatchmakingResult(
                id=f"insurance_{product.product_id}_{request.land_unit_id}",
                land_unit_id=request.land_unit_id,
                scheme_id=product.product_id,
                scheme_name=product.name,
                score=score,
                eligible=True,
                explanation=explanation,
                action_items=self._generate_action_items(product, context),
                deadline=None,  # Insurance doesn't have deadlines like subsidies
                estimated_amount=premium_info["premium"]
            )
            
            results.append(result)
            
        # Sort by score (descending)
        results.sort(key=lambda r: r.score, reverse=True)
        
        # Apply max_results limit
        if request.max_results:
            results = results[:request.max_results]
            
        return results
        
    def _build_context(self, request: MatchmakingRequest) -> Dict[str, Any]:
        """Build evaluation context from request."""
        context = {
            "risk_scores": {
                "technical": request.risk_scores.technical,
                "environmental": request.risk_scores.environmental,
                "economic": request.risk_scores.economic,
                "social": request.risk_scores.social,
                "composite": request.risk_scores.composite
            },
            "farm_data": request.context,
            "weather_data": request.context.get("weather", {}),
            "market_data": request.context.get("market", {}),
            "timestamp": request.risk_scores.timestamp
        }
        
        return context
        
    def _generate_action_items(self, product: InsuranceProduct, context: Dict[str, Any]) -> List[str]:
        """Generate action items for insurance product."""
        items = [
            f"📋 Contact {product.insurer} for application",
            f"💰 Estimated premium: {product.currency} {product.estimate_premium(context)['premium']}",
            f"📊 Coverage type: {product._determine_coverage_type(context)}"
        ]
        
        # Add product-specific items
        if product.product_type == "crop":
            items.append("🌾 Prepare crop documentation and yield history")
        elif product.product_type == "livestock":
            items.append("🐄 Provide veterinary records and herd information")
        elif product.product_type == "equipment":
            items.append("🔧 Include equipment maintenance records")
            
        return items
        
    def get_product(self, product_id: str) -> Optional[InsuranceProduct]:
        """Get a specific insurance product."""
        return self.products.get(product_id)
        
    def list_products(self, product_types: Optional[List[str]] = None) -> List[InsuranceProduct]:
        """List insurance products, optionally filtered by type."""
        if product_types is None:
            return list(self.products.values())
            
        return [
            product for product in self.products.values()
            if product.product_type in product_types
        ]
        
    def reload_products(self) -> None:
        """Reload insurance products from configuration."""
        self.products.clear()
        self._load_products()
