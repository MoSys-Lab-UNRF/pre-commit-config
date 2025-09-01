# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Insurance Matching Demo for SRBM.
Demonstrates the insurance matching engine with various farm scenarios.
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
from matchmaking.insurance_engine import InsuranceMatchingEngine


def create_sample_risk_scores(land_unit_id: str, technical: float, environmental: float, 
                             economic: float, social: float) -> RiskScores:
    """Create sample risk scores."""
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
    """Create sample context based on farm type."""
    if farm_type == "crop":
        return {
            "size_ha": 15.0,
            "estimated_value": 80000.0,
            "crop_type": "wheat",
            "irrigation_available": True,
            "soil_organic_matter": 1.8,
            "weather": {
                "drought_index": 0.7,
                "temperature_trend": 0.025
            }
        }
    elif farm_type == "livestock":
        return {
            "size_ha": 25.0,
            "estimated_value": 120000.0,
            "livestock_count": 50,
            "livestock_type": "cattle",
            "veterinary_services": True,
            "biosecurity_measures": True,
            "weather": {
                "extreme_events_frequency": 3
            }
        }
    elif farm_type == "equipment":
        return {
            "size_ha": 8.0,
            "estimated_value": 150000.0,
            "equipment_value": 75000.0,
            "equipment_type": "tractor",
            "maintenance_contract": True,
            "gps_guidance": True,
            "equipment_age": 3
        }
    elif farm_type == "climate":
        return {
            "size_ha": 20.0,
            "estimated_value": 90000.0,
            "climate_adaptation_plan": True,
            "renewable_energy": True,
            "water_management": True,
            "weather": {
                "drought_index": 0.8,
                "extreme_events_frequency": 4,
                "temperature_trend": 0.03
            }
        }
    elif farm_type == "small":
        return {
            "size_ha": 5.0,
            "estimated_value": 30000.0,
            "annual_revenue": 25000.0,
            "organic_certification": True,
            "direct_marketing": True,
            "family_owned": True
        }
    else:
        return {
            "size_ha": 10.0,
            "estimated_value": 50000.0
        }


def print_results(results, title: str):
    """Print matching results in a formatted way."""
    print(f"\n{'='*60}")
    print(f"🔍 {title}")
    print(f"{'='*60}")
    
    if not results:
        print("❌ No matching insurance products found.")
        return
    
    for i, result in enumerate(results, 1):
        print(f"\n{i}. {result.scheme_name}")
        print(f"   📊 Score: {result.score:.3f}")
        print(f"   🏢 Insurer: {result.scheme_name.split(' from ')[-1] if ' from ' in result.scheme_name else 'N/A'}")
        print(f"   💰 Estimated Premium: €{result.estimated_amount:.2f}")
        print(f"   📝 Explanation: {result.explanation}")
        print(f"   ✅ Action Items:")
        for item in result.action_items:
            print(f"      {item}")


def demo_basic_insurance_matching():
    """Demonstrate basic insurance matching."""
    print("🚀 BASIC INSURANCE MATCHING DEMO")
    
    engine = InsuranceMatchingEngine()
    
    # Create sample request
    request = MatchmakingRequest(
        land_unit_id="demo-farm-001",
        risk_scores=create_sample_risk_scores("demo-farm-001", 0.3, 0.6, 0.4, 0.2),
        context=create_sample_context("crop"),
        max_results=5
    )
    
    # Perform matching
    results = engine.match_insurance(request)
    print_results(results, "Crop Farm Insurance Matching Results")


def demo_product_type_filtering():
    """Demonstrate filtering by product type."""
    print("🎯 PRODUCT TYPE FILTERING DEMO")
    
    engine = InsuranceMatchingEngine()
    
    # Test different farm types
    farm_types = ["crop", "livestock", "equipment", "climate", "small"]
    
    for farm_type in farm_types:
        request = MatchmakingRequest(
            land_unit_id=f"demo-{farm_type}-farm",
            risk_scores=create_sample_risk_scores(f"demo-{farm_type}-farm", 0.3, 0.5, 0.4, 0.2),
            context=create_sample_context(farm_type),
            max_results=3
        )
        
        results = engine.match_insurance(request)
        print_results(results, f"{farm_type.title()} Farm Insurance Matching")


def demo_risk_based_scoring():
    """Demonstrate how risk scores affect matching."""
    print("📊 RISK-BASED SCORING DEMO")
    
    engine = InsuranceMatchingEngine()
    
    # Test different risk profiles
    risk_profiles = [
        ("Low Risk", 0.1, 0.2, 0.1, 0.1),
        ("Medium Risk", 0.4, 0.5, 0.4, 0.3),
        ("High Risk", 0.7, 0.8, 0.7, 0.6),
        ("Mixed Risk", 0.2, 0.8, 0.3, 0.6)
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
        
        results = engine.match_insurance(request)
        print_results(results, f"{profile_name} Profile Insurance Matching")


def demo_premium_estimation():
    """Demonstrate premium estimation across different scenarios."""
    print("💰 PREMIUM ESTIMATION DEMO")
    
    engine = InsuranceMatchingEngine()
    
    # Test different farm values
    farm_values = [25000, 50000, 100000, 200000]
    
    for value in farm_values:
        context = create_sample_context("crop")
        context["estimated_value"] = value
        
        request = MatchmakingRequest(
            land_unit_id=f"demo-value-{value}",
            risk_scores=create_sample_risk_scores(f"demo-value-{value}", 0.3, 0.6, 0.4, 0.2),
            context=context,
            max_results=2
        )
        
        results = engine.match_insurance(request)
        if results:
            print(f"\n🏠 Farm Value: €{value:,}")
            for result in results:
                print(f"   📋 {result.scheme_name}")
                print(f"   💰 Premium: €{result.estimated_amount:.2f}")
                print(f"   📊 Risk Multiplier: ~{result.estimated_amount / (value * 0.04):.2f}x")


def demo_rule_evaluation():
    """Demonstrate rule evaluation with different conditions."""
    print("⚖️ RULE EVALUATION DEMO")
    
    engine = InsuranceMatchingEngine()
    
    # Test eligibility rules
    test_scenarios = [
        {
            "name": "Eligible Crop Farm",
            "context": {
                "size_ha": 5.0,
                "crop_type": "wheat",
                "irrigation_available": True
            },
            "risk_scores": (0.3, 0.6, 0.4, 0.2)
        },
        {
            "name": "Ineligible Small Farm",
            "context": {
                "size_ha": 1.0,
                "crop_type": "wheat"
            },
            "risk_scores": (0.3, 0.6, 0.4, 0.2)
        },
        {
            "name": "High Risk Farm",
            "context": {
                "size_ha": 10.0,
                "crop_type": "wheat"
            },
            "risk_scores": (0.3, 0.9, 0.4, 0.2)  # High environmental risk
        }
    ]
    
    for scenario in test_scenarios:
        request = MatchmakingRequest(
            land_unit_id=f"demo-{scenario['name'].lower().replace(' ', '-')}",
            risk_scores=create_sample_risk_scores(
                f"demo-{scenario['name'].lower().replace(' ', '-')}", 
                *scenario["risk_scores"]
            ),
            context=scenario["context"],
            max_results=3
        )
        
        results = engine.match_insurance(request)
        print_results(results, f"{scenario['name']} - Insurance Matching")


def demo_coverage_modifiers():
    """Demonstrate coverage modifiers in action."""
    print("🎛️ COVERAGE MODIFIERS DEMO")
    
    engine = InsuranceMatchingEngine()
    
    # Test different modifier scenarios
    modifier_scenarios = [
        {
            "name": "With Irrigation",
            "context": {
                "size_ha": 10.0,
                "irrigation_available": True,
                "crop_type": "wheat"
            }
        },
        {
            "name": "Without Irrigation",
            "context": {
                "size_ha": 10.0,
                "irrigation_available": False,
                "crop_type": "wheat"
            }
        },
        {
            "name": "With Maintenance Contract",
            "context": {
                "equipment_value": 50000.0,
                "maintenance_contract": True,
                "equipment_type": "tractor"
            }
        },
        {
            "name": "Without Maintenance Contract",
            "context": {
                "equipment_value": 50000.0,
                "maintenance_contract": False,
                "equipment_type": "tractor"
            }
        }
    ]
    
    for scenario in modifier_scenarios:
        request = MatchmakingRequest(
            land_unit_id=f"demo-{scenario['name'].lower().replace(' ', '-')}",
            risk_scores=create_sample_risk_scores(
                f"demo-{scenario['name'].lower().replace(' ', '-')}", 
                0.3, 0.6, 0.4, 0.2
            ),
            context=scenario["context"],
            max_results=2
        )
        
        results = engine.match_insurance(request)
        print_results(results, f"{scenario['name']} - Insurance Matching")


def main():
    """Run all insurance matching demos."""
    print("🚀 SRBM INSURANCE MATCHING DEMO")
    print("=" * 60)
    
    try:
        # Run all demos
        demo_basic_insurance_matching()
        demo_product_type_filtering()
        demo_risk_based_scoring()
        demo_premium_estimation()
        demo_rule_evaluation()
        demo_coverage_modifiers()
        
        print("\n" + "=" * 60)
        print("🎉 INSURANCE MATCHING DEMO COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        
        # Print summary
        print("\n📋 DEMO SUMMARY:")
        print("✅ Basic insurance matching functionality")
        print("✅ Product type filtering (crop, livestock, equipment, climate, small)")
        print("✅ Risk-based scoring with different risk profiles")
        print("✅ Premium estimation across different farm values")
        print("✅ Rule evaluation with eligibility conditions")
        print("✅ Coverage modifiers (irrigation, maintenance contracts)")
        print("✅ Declarative YAML DSL for rules and modifiers")
        print("✅ Safe rule evaluation with error handling")
        print("✅ Action item generation for each match")
        
        return 0
        
    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = main()
    exit(exit_code)
