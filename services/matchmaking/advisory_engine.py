# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Advisory Matching Engine for SRBM.
Template-based recommendations for agricultural advisory services.
"""

import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Union

from .models import (
    MatchmakingRequest,
    MatchmakingResult,
    RiskScores,
)

logger = logging.getLogger(__name__)


class AdvisoryRecommendation:
    """Advisory recommendation with template-based content."""
    
    def __init__(self, recommendation_data: Dict[str, Any]):
        self.recommendation_id = recommendation_data["recommendation_id"]
        self.title = recommendation_data["title"]
        self.description = recommendation_data.get("description", "")
        self.category = recommendation_data["category"]  # soil, crop, livestock, climate, business
        self.priority = recommendation_data.get("priority", "medium")  # low, medium, high, critical
        self.urgency = recommendation_data.get("urgency", "normal")  # normal, urgent, critical
        self.estimated_impact = recommendation_data.get("estimated_impact", "medium")  # low, medium, high
        self.estimated_cost = recommendation_data.get("estimated_cost", 0.0)
        self.estimated_duration = recommendation_data.get("estimated_duration", "1-3 months")
        self.requirements = recommendation_data.get("requirements", [])
        self.benefits = recommendation_data.get("benefits", [])
        self.risks = recommendation_data.get("risks", [])
        self.template = recommendation_data.get("template", "")
        self.action_items = recommendation_data.get("action_items", [])
        self.resources = recommendation_data.get("resources", [])
        self.eligibility_conditions = recommendation_data.get("eligibility_conditions", [])
        
    def check_eligibility(self, context: Dict[str, Any]) -> bool:
        """Check eligibility for this recommendation."""
        for condition in self.eligibility_conditions:
            if not self._evaluate_condition(condition, context):
                return False
        return True
        
    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """Evaluate eligibility condition safely."""
        try:
            safe_dict = {
                'context': context,
                'risk': context.get('risk_scores', {}),
                'farm': context.get('farm_data', {}),
                'weather': context.get('weather_data', {}),
                'market': context.get('market_data', {}),
                'min': min, 'max': max, 'abs': abs,
                'len': len, 'sum': sum, 'round': round,
            }
            return eval(condition, {"__builtins__": {}}, safe_dict)
        except Exception as e:
            logger.warning(f"Condition evaluation failed: {e}")
            return False
            
    def calculate_relevance_score(self, context: Dict[str, Any]) -> float:
        """Calculate relevance score for this recommendation."""
        if not self.check_eligibility(context):
            return 0.0
            
        base_score = self._calculate_base_score(context)
        priority_multiplier = {"low": 0.7, "medium": 1.0, "high": 1.3, "critical": 1.5}.get(self.priority, 1.0)
        urgency_multiplier = {"normal": 1.0, "urgent": 1.2, "critical": 1.4}.get(self.urgency, 1.0)
        return min(1.0, base_score * priority_multiplier * urgency_multiplier)
        
    def _calculate_base_score(self, context: Dict[str, Any]) -> float:
        """Calculate base score based on category and risk alignment."""
        risk_scores = context.get("risk_scores", {})
        weights = {
            "soil": {"environmental": 0.5, "technical": 0.3, "economic": 0.1, "social": 0.1},
            "crop": {"environmental": 0.4, "technical": 0.3, "economic": 0.2, "social": 0.1},
            "livestock": {"technical": 0.4, "environmental": 0.3, "economic": 0.2, "social": 0.1},
            "climate": {"environmental": 0.6, "technical": 0.2, "economic": 0.1, "social": 0.1},
            "business": {"economic": 0.5, "social": 0.3, "technical": 0.1, "environmental": 0.1}
        }.get(self.category, {"technical": 0.25, "environmental": 0.25, "economic": 0.25, "social": 0.25})
        
        weighted_score = sum(weights.get(dimension, 0.25) * risk_scores.get(dimension, 0.5) 
                           for dimension in ["technical", "environmental", "economic", "social"])
        return min(1.0, weighted_score * 1.2)
        
    def generate_explanation(self, context: Dict[str, Any]) -> str:
        """Generate explanation for this recommendation."""
        if self.template:
            explanation = self.template
            explanation = explanation.replace("{{ category }}", self.category)
            explanation = explanation.replace("{{ priority }}", self.priority)
            explanation = explanation.replace("{{ urgency }}", self.urgency)
            return explanation
        return f"Advisory recommendation for {self.category} management with {self.priority} priority."
            
    def generate_action_items(self, context: Dict[str, Any]) -> List[str]:
        """Generate action items for this recommendation."""
        items = []
        if self.action_items:
            for item in self.action_items:
                action_item = item.replace("{{ category }}", self.category).replace("{{ priority }}", self.priority)
                items.append(action_item)
        category_items = {
            "soil": ["Schedule soil testing", "Review soil health plan", "Contact extension service"],
            "crop": ["Review crop rotation", "Assess irrigation", "Monitor crop performance"],
            "livestock": ["Schedule veterinary check", "Review nutrition program", "Assess biosecurity"],
            "climate": ["Monitor weather patterns", "Implement adaptation measures", "Assess renewable energy"],
            "business": ["Review financial performance", "Develop growth strategies", "Explore market opportunities"]
        }
        items.extend(category_items.get(self.category, []))
        return items


class AdvisoryMatchingEngine:
    """Engine for matching land units with advisory recommendations."""
    
    def __init__(self, recommendations_path: Optional[str] = None):
        self.recommendations: Dict[str, AdvisoryRecommendation] = {}
        self.recommendations_path = recommendations_path or "config/advisory_recommendations.yaml"
        self._load_recommendations()
        
    def _load_recommendations(self) -> None:
        """Load advisory recommendations from YAML file."""
        try:
            if Path(self.recommendations_path).exists():
                import yaml
                with open(self.recommendations_path, 'r') as f:
                    data = yaml.safe_load(f)
                    for rec_data in data.get("recommendations", []):
                        recommendation = AdvisoryRecommendation(rec_data)
                        self.recommendations[recommendation.recommendation_id] = recommendation
                logger.info(f"Loaded {len(self.recommendations)} advisory recommendations")
            else:
                logger.warning(f"Advisory recommendations file not found: {self.recommendations_path}")
                self._load_default_recommendations()
        except Exception as e:
            logger.error(f"Error loading advisory recommendations: {e}")
            self._load_default_recommendations()
            
    def _load_default_recommendations(self) -> None:
        """Load default advisory recommendations."""
        default_recommendations = [
            {
                "recommendation_id": "soil-health-improvement",
                "title": "Soil Health Improvement Program",
                "description": "Comprehensive soil health assessment and improvement recommendations",
                "category": "soil",
                "priority": "high",
                "urgency": "normal",
                "estimated_impact": "high",
                "estimated_cost": 500.0,
                "estimated_duration": "3-6 months",
                "requirements": ["Soil testing", "Farm visit", "Historical data"],
                "benefits": ["Improved crop yields", "Better water retention", "Reduced erosion"],
                "risks": ["Initial investment", "Time commitment"],
                "template": "Soil health improvement program for {{ category }} management with {{ priority }} priority.",
                "action_items": [
                    "📋 Complete soil health assessment",
                    "🌱 Develop soil improvement plan",
                    "📊 Monitor soil health indicators"
                ],
                "resources": ["Soil testing kit", "Extension service contact", "Best practices guide"],
                "eligibility_conditions": [
                    "farm_data.get('size_ha', 0) >= 2.0",
                    "risk_scores.get('environmental', 0) >= 0.3"
                ]
            },
            {
                "recommendation_id": "crop-optimization",
                "title": "Crop Production Optimization",
                "description": "Optimize crop production through improved management practices",
                "category": "crop",
                "priority": "medium",
                "urgency": "normal",
                "estimated_impact": "medium",
                "estimated_cost": 300.0,
                "estimated_duration": "2-4 months",
                "requirements": ["Crop history", "Yield data", "Field mapping"],
                "benefits": ["Increased yields", "Better resource efficiency", "Improved quality"],
                "risks": ["Weather dependency", "Market fluctuations"],
                "template": "Crop optimization advisory for {{ category }} management with {{ priority }} priority.",
                "action_items": [
                    "🌾 Analyze crop performance data",
                    "💧 Optimize irrigation schedule",
                    "📈 Implement precision agriculture techniques"
                ],
                "resources": ["Yield monitoring tools", "Irrigation guide", "Crop management software"],
                "eligibility_conditions": [
                    "farm_data.get('crop_type', '') != ''",
                    "risk_scores.get('technical', 0) >= 0.2"
                ]
            },
            {
                "recommendation_id": "livestock-health-management",
                "title": "Livestock Health and Management",
                "description": "Comprehensive livestock health and management advisory",
                "category": "livestock",
                "priority": "high",
                "urgency": "urgent",
                "estimated_impact": "high",
                "estimated_cost": 800.0,
                "estimated_duration": "4-6 months",
                "requirements": ["Veterinary records", "Herd inventory", "Health history"],
                "benefits": ["Improved animal health", "Reduced mortality", "Better productivity"],
                "risks": ["Disease outbreaks", "Veterinary costs"],
                "template": "Livestock health management advisory for {{ category }} with {{ urgency }} urgency.",
                "action_items": [
                    "🐄 Schedule comprehensive health check",
                    "🏥 Review vaccination program",
                    "🛡️ Implement biosecurity measures"
                ],
                "resources": ["Veterinary contact", "Health monitoring tools", "Biosecurity guide"],
                "eligibility_conditions": [
                    "farm_data.get('livestock_count', 0) >= 5",
                    "risk_scores.get('technical', 0) >= 0.3"
                ]
            },
            {
                "recommendation_id": "climate-adaptation",
                "title": "Climate Change Adaptation Strategy",
                "description": "Develop climate change adaptation and resilience strategies",
                "category": "climate",
                "priority": "critical",
                "urgency": "critical",
                "estimated_impact": "high",
                "estimated_cost": 1200.0,
                "estimated_duration": "6-12 months",
                "requirements": ["Climate data", "Risk assessment", "Adaptation plan"],
                "benefits": ["Climate resilience", "Risk reduction", "Future-proofing"],
                "risks": ["Climate uncertainty", "Implementation costs"],
                "template": "Climate adaptation strategy for {{ category }} management with {{ priority }} priority.",
                "action_items": [
                    "🌡️ Assess climate risks and vulnerabilities",
                    "🌿 Implement adaptation measures",
                    "📊 Monitor climate indicators"
                ],
                "resources": ["Climate data tools", "Adaptation guide", "Risk assessment framework"],
                "eligibility_conditions": [
                    "risk_scores.get('environmental', 0) >= 0.5",
                    "weather_data.get('extreme_events_frequency', 0) >= 2"
                ]
            },
            {
                "recommendation_id": "business-development",
                "title": "Agricultural Business Development",
                "description": "Strategic business development and market expansion advisory",
                "category": "business",
                "priority": "medium",
                "urgency": "normal",
                "estimated_impact": "medium",
                "estimated_cost": 600.0,
                "estimated_duration": "3-6 months",
                "requirements": ["Financial records", "Market analysis", "Business plan"],
                "benefits": ["Increased revenue", "Market expansion", "Better profitability"],
                "risks": ["Market competition", "Economic uncertainty"],
                "template": "Business development advisory for {{ category }} management with {{ priority }} priority.",
                "action_items": [
                    "📊 Analyze financial performance",
                    "📈 Develop growth strategies",
                    "🤝 Explore market opportunities"
                ],
                "resources": ["Business planning tools", "Market research", "Financial analysis"],
                "eligibility_conditions": [
                    "farm_data.get('annual_revenue', 0) >= 10000",
                    "risk_scores.get('economic', 0) >= 0.3"
                ]
            }
        ]
        
        for rec_data in default_recommendations:
            recommendation = AdvisoryRecommendation(rec_data)
            self.recommendations[recommendation.recommendation_id] = recommendation
            
        logger.info(f"Loaded {len(self.recommendations)} default advisory recommendations")
        
    def match_advisory(self, request: MatchmakingRequest) -> List[MatchmakingResult]:
        """Match land unit with advisory recommendations."""
        context = self._build_context(request)
        
        results = []
        for recommendation in self.recommendations.values():
            if not recommendation.check_eligibility(context):
                continue
                
            score = recommendation.calculate_relevance_score(context)
            if score <= 0.0:
                continue
                
            explanation = recommendation.generate_explanation(context)
            action_items = recommendation.generate_action_items(context)
            
            result = MatchmakingResult(
                id=f"advisory_{recommendation.recommendation_id}_{request.land_unit_id}",
                land_unit_id=request.land_unit_id,
                scheme_id=recommendation.recommendation_id,
                scheme_name=recommendation.title,
                score=score,
                eligible=True,
                explanation=explanation,
                action_items=action_items,
                deadline=None,
                estimated_amount=recommendation.estimated_cost
            )
            results.append(result)
            
        results.sort(key=lambda r: r.score, reverse=True)
        if request.max_results:
            results = results[:request.max_results]
        return results
        
    def _build_context(self, request: MatchmakingRequest) -> Dict[str, Any]:
        """Build evaluation context from request."""
        return {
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
        
    def get_recommendation(self, recommendation_id: str) -> Optional[AdvisoryRecommendation]:
        """Get a specific advisory recommendation."""
        return self.recommendations.get(recommendation_id)
        
    def list_recommendations(self, categories: Optional[List[str]] = None) -> List[AdvisoryRecommendation]:
        """List advisory recommendations, optionally filtered by category."""
        if categories is None:
            return list(self.recommendations.values())
        return [rec for rec in self.recommendations.values() if rec.category in categories]
        
    def reload_recommendations(self) -> None:
        """Reload advisory recommendations from configuration."""
        self.recommendations.clear()
        self._load_recommendations()
