# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Advisory Matching Demo for SRBM.
Shows the advisory matching engine with different farm scenarios.
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent / "services"))

from matchmaking.models import (
    RiskScores,
    MatchmakingRequest,
)
from matchmaking.advisory_engine import AdvisoryMatchingEngine


def create_sample_risk_scores(land_unit_id: str, technical: float, environmental: float, 
                             economic: float, social: float) -> RiskScores:
    """Create sample risk scores for testing."""
    composite = (technical + environmental + economic + social) / 4.0
    return RiskScores(
        land_unit_id=land_unit_id,
        technical=technical,
        environmental=environmental,
        economic=economic,
        social=social,
        composite=composite,
        weights={
            "technical": 0.25,
            "environmental": 0.25,
            "economic": 0.25,
            "social": 0.25
        },
        timestamp=datetime.now()
    )


def create_sample_context(farm_type: str) -> dict:
    """Create sample context for different farm types."""
    if farm_type == "soil":
        return {
            "size_ha": 15.0,
            "estimated_value": 80000.0,
            "soil_organic_matter": 1.2,
            "crop_type": "wheat",
            "irrigation_available": False,
            "weather": {
                "drought_index": 0.8,
                "extreme_events_frequency": 2
            }
        }
    elif farm_type == "crop":
        return {
            "size_ha": 20.0,
            "estimated_value": 120000.0,
            "crop_type": "olive",
            "irrigation_available": True,
            "soil_organic_matter": 2.5,
            "weather": {
                "drought_index": 0.6,
                "temperature_trend": 0.025
            }
        }
    elif farm_type == "livestock":
        return {
            "size_ha": 25.0,
            "estimated_value": 150000.0,
            "livestock_count": 75,
            "livestock_type": "cattle",
            "veterinary_services": True,
            "biosecurity_measures": False,
            "weather": {
                "extreme_events_frequency": 3
            }
        }
    elif farm_type == "climate":
        return {
            "size_ha": 30.0,
            "estimated_value": 180000.0,
            "climate_adaptation_plan": False,
            "renewable_energy": False,
            "water_management": True,
            "weather": {
                "drought_index": 0.9,
                "extreme_events_frequency": 5,
                "temperature_trend": 0.04
            }
        }
    elif farm_type == "business":
        return {
            "size_ha": 18.0,
            "estimated_value": 200000.0,
            "annual_revenue": 120000.0,
            "direct_marketing": True,
            "organic_certification": False,
            "family_owned": True
        }
    elif farm_type == "water":
        return {
            "size_ha": 22.0,
            "estimated_value": 160000.0,
            "irrigation_available": True,
            "water_management": False,
            "crop_type": "corn",
            "weather": {
                "drought_index": 0.7,
                "extreme_events_frequency": 4
            }
        }
    elif farm_type == "pest":
        return {
            "size_ha": 12.0,
            "estimated_value": 90000.0,
            "crop_type": "soybeans",
            "pest_history": "moderate",
            "current_pest_control": "conventional",
            "weather": {
                "drought_index": 0.5,
                "extreme_events_frequency": 2
            }
        }
    elif farm_type == "energy":
        return {
            "size_ha": 35.0,
            "estimated_value": 250000.0,
            "annual_revenue": 180000.0,
            "renewable_energy": False,
            "energy_costs": 15000.0,
            "equipment_value": 100000.0
        }
    else:
        return {
            "size_ha": 10.0,
            "estimated_value": 50000.0
        }


def print_results(results, title: str):
    """Print matching results."""
    print(f"\n{'='*60}")
    print(f"{title}")
    print(f"{'='*60}")
    
    if not results:
        print("No matching advisory recommendations found.")
        return
    
    for i, result in enumerate(results, 1):
        print(f"\n{i}. {result.scheme_name}")
        print(f"   Score: {result.score:.3f}")
        print(f"   Cost: €{result.estimated_amount:.2f}")
        print(f"   Explanation: {result.explanation}")
        print(f"   Action Items:")
        for item in result.action_items:
            print(f"      {item}")


def demo_basic_advisory_matching():
    """Show basic advisory matching."""
    print("BASIC ADVISORY MATCHING DEMO")
    
    engine = AdvisoryMatchingEngine()
    
    # Create sample request
    request = MatchmakingRequest(
        land_unit_id="demo-farm-001",
        risk_scores=create_sample_risk_scores("demo-farm-001", 0.3, 0.6, 0.4, 0.2),
        context=create_sample_context("soil"),
        max_results=5
    )
    
    # Perform matching
    results = engine.match_advisory(request)
    print_results(results, "Soil Health Farm Advisory Matching Results")


def demo_category_specific_matching():
    """Show category-specific matching."""
    print("CATEGORY-SPECIFIC MATCHING DEMO")
    
    engine = AdvisoryMatchingEngine()
    
    # Test different farm types
    farm_types = ["soil", "crop", "livestock", "climate", "business", "water", "pest", "energy"]
    
    for farm_type in farm_types:
        request = MatchmakingRequest(
            land_unit_id=f"demo-{farm_type}-farm",
            risk_scores=create_sample_risk_scores(f"demo-{farm_type}-farm", 0.3, 0.5, 0.4, 0.2),
            context=create_sample_context(farm_type),
            max_results=3
        )
        
        results = engine.match_advisory(request)
        print_results(results, f"{farm_type.title()} Farm Advisory Matching")


def demo_risk_based_scoring():
    """Show how risk scores affect matching."""
    print("RISK-BASED SCORING DEMO")
    
    engine = AdvisoryMatchingEngine()
    
    # Test different risk profiles
    risk_profiles = [
        ("Low Risk", 0.1, 0.2, 0.1, 0.1),
        ("Medium Risk", 0.4, 0.5, 0.4, 0.3),
        ("High Risk", 0.7, 0.8, 0.7, 0.6),
        ("Environmental Focus", 0.2, 0.9, 0.3, 0.2),
        ("Technical Focus", 0.8, 0.3, 0.4, 0.2),
        ("Economic Focus", 0.3, 0.4, 0.8, 0.3)
    ]
    
    for profile_name, tech, env, econ, social in risk_profiles:
        request = MatchmakingRequest(
            land_unit_id=f"demo-{profile_name.lower().replace(' ', '-')}",
            risk_scores=create_sample_risk_scores(
                f"demo-{profile_name.lower().replace(' ', '-')}", 
                tech, env, econ, social
            ),
            context=create_sample_context("crop"),
            max_results=3
        )
        
        results = engine.match_advisory(request)
        print_results(results, f"{profile_name} Profile Advisory Matching")


def demo_priority_and_urgency():
    """Show priority and urgency effects."""
    print("PRIORITY AND URGENCY DEMO")
    
    engine = AdvisoryMatchingEngine()
    
    # Test scenarios that should trigger different priority levels
    priority_scenarios = [
        {
            "name": "Critical Climate Risk",
            "context": {
                "size_ha": 20.0,
                "climate_adaptation_plan": False,
                "weather": {
                    "extreme_events_frequency": 5,
                    "drought_index": 0.9,
                    "temperature_trend": 0.05
                }
            },
            "risk_scores": (0.3, 0.9, 0.4, 0.2)  # Very high environmental risk
        },
        {
            "name": "High Livestock Risk",
            "context": {
                "size_ha": 15.0,
                "livestock_count": 100,
                "livestock_type": "cattle",
                "veterinary_services": False,
                "biosecurity_measures": False
            },
            "risk_scores": (0.8, 0.4, 0.5, 0.3)  # High technical risk
        },
        {
            "name": "Medium Business Risk",
            "context": {
                "size_ha": 12.0,
                "annual_revenue": 80000.0,
                "direct_marketing": False
            },
            "risk_scores": (0.3, 0.4, 0.6, 0.4)  # Medium economic risk
        }
    ]
    
    for scenario in priority_scenarios:
        request = MatchmakingRequest(
            land_unit_id=f"demo-{scenario['name'].lower().replace(' ', '-')}",
            risk_scores=create_sample_risk_scores(
                f"demo-{scenario['name'].lower().replace(' ', '-')}", 
                *scenario["risk_scores"]
            ),
            context=scenario["context"],
            max_results=3
        )
        
        results = engine.match_advisory(request)
        print_results(results, f"{scenario['name']} - Advisory Matching")


def demo_cost_estimation():
    """Show cost estimation across different scenarios."""
    print("COST ESTIMATION DEMO")
    
    engine = AdvisoryMatchingEngine()
    
    # Test different farm sizes and values
    farm_scenarios = [
        {
            "name": "Small Farm",
            "context": {
                "size_ha": 5.0,
                "estimated_value": 30000.0,
                "annual_revenue": 20000.0,
                "soil_organic_matter": 1.5
            }
        },
        {
            "name": "Medium Farm",
            "context": {
                "size_ha": 15.0,
                "estimated_value": 100000.0,
                "annual_revenue": 75000.0,
                "soil_organic_matter": 2.0
            }
        },
        {
            "name": "Large Farm",
            "context": {
                "size_ha": 50.0,
                "estimated_value": 500000.0,
                "annual_revenue": 300000.0,
                "soil_organic_matter": 2.5
            }
        }
    ]
    
    for scenario in farm_scenarios:
        request = MatchmakingRequest(
            land_unit_id=f"demo-{scenario['name'].lower().replace(' ', '-')}",
            risk_scores=create_sample_risk_scores(
                f"demo-{scenario['name'].lower().replace(' ', '-')}", 
                0.3, 0.6, 0.4, 0.2
            ),
            context=scenario["context"],
            max_results=3
        )
        
        results = engine.match_advisory(request)
        if results:
            print(f"\n{scenario['name']} (€{scenario['context']['estimated_value']:,} value)")
            for result in results:
                print(f"   {result.scheme_name}")
                print(f"   Cost: €{result.estimated_amount:.2f}")
                print(f"   Score: {result.score:.3f}")


def demo_eligibility_conditions():
    """Show eligibility condition evaluation."""
    print("ELIGIBILITY CONDITIONS DEMO")
    
    engine = AdvisoryMatchingEngine()
    
    # Test eligibility scenarios
    eligibility_scenarios = [
        {
            "name": "Eligible Soil Farm",
            "context": {
                "size_ha": 5.0,
                "soil_organic_matter": 1.5,
                "crop_type": "wheat"
            },
            "risk_scores": (0.3, 0.6, 0.4, 0.2)
        },
        {
            "name": "Ineligible Small Farm",
            "context": {
                "size_ha": 1.0,
                "soil_organic_matter": 1.5
            },
            "risk_scores": (0.3, 0.6, 0.4, 0.2)
        },
        {
            "name": "Eligible Livestock Farm",
            "context": {
                "size_ha": 10.0,
                "livestock_count": 25,
                "livestock_type": "cattle"
            },
            "risk_scores": (0.5, 0.4, 0.5, 0.3)
        },
        {
            "name": "Ineligible Small Livestock",
            "context": {
                "size_ha": 10.0,
                "livestock_count": 3,
                "livestock_type": "cattle"
            },
            "risk_scores": (0.5, 0.4, 0.5, 0.3)
        }
    ]
    
    for scenario in eligibility_scenarios:
        request = MatchmakingRequest(
            land_unit_id=f"demo-{scenario['name'].lower().replace(' ', '-')}",
            risk_scores=create_sample_risk_scores(
                f"demo-{scenario['name'].lower().replace(' ', '-')}", 
                *scenario["risk_scores"]
            ),
            context=scenario["context"],
            max_results=3
        )
        
        results = engine.match_advisory(request)
        print_results(results, f"{scenario['name']} - Advisory Matching")


def demo_template_system():
    """Show template-based explanation system."""
    print("TEMPLATE SYSTEM DEMO")
    
    engine = AdvisoryMatchingEngine()
    
    # Test different categories to see template variations
    categories = ["soil", "crop", "livestock", "climate", "business"]
    
    for category in categories:
        context = create_sample_context(category)
        request = MatchmakingRequest(
            land_unit_id=f"demo-template-{category}",
            risk_scores=create_sample_risk_scores(f"demo-template-{category}", 0.3, 0.6, 0.4, 0.2),
            context=context,
            max_results=2
        )
        
        results = engine.match_advisory(request)
        if results:
            print(f"\n{category.title()} Category Templates:")
            for result in results:
                print(f"   {result.scheme_name}")
                print(f"   {result.explanation}")


def main():
    """Run all advisory matching demos."""
    print("SRBM ADVISORY MATCHING DEMO")
    print("=" * 60)
    
    try:
        demo_basic_advisory_matching()
        demo_category_specific_matching()
        demo_risk_based_scoring()
        demo_priority_and_urgency()
        demo_cost_estimation()
        demo_eligibility_conditions()
        demo_template_system()
        
        print("\n" + "=" * 60)
        print("ADVISORY MATCHING DEMO COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        
        print("\nDEMO SUMMARY:")
        print("- Basic advisory matching functionality")
        print("- Category-specific matching (soil, crop, livestock, climate, business, water, pest, energy)")
        print("- Risk-based scoring with different risk profiles")
        print("- Priority and urgency effects on scoring")
        print("- Cost estimation across different farm scenarios")
        print("- Eligibility condition evaluation")
        print("- Template-based explanation system")
        print("- Safe condition evaluation with error handling")
        print("- Action item generation for each recommendation")
        print("- Comprehensive advisory service coverage")
        
        return 0
        
    except Exception as e:
        print(f"\nDemo failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = main()
    exit(exit_code)
