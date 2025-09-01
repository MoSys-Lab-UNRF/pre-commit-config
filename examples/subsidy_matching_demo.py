# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Subsidy Matching Demo for SRBM.

This script demonstrates the subsidy matching functionality using the provided
YAML configuration and showcases the eligibility graph, deadline awareness,
and action checklists.
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

# Add the services directory to the path
sys.path.append(str(Path(__file__).parent.parent / "services"))

from matchmaking.models import (
    RiskScores,
    MatchmakingRequest,
    SubsidyType,
)
from matchmaking.subsidy_engine import SubsidyMatchingEngine


def create_sample_risk_scores(land_unit_id: str) -> RiskScores:
    """Create sample risk scores for demonstration.
    
    Args:
        land_unit_id: Land unit identifier
        
    Returns:
        RiskScores object with sample data
    """
    return RiskScores(
        land_unit_id=land_unit_id,
        technical=0.35,
        environmental=0.65,  # High environmental risk
        economic=0.45,
        social=0.25,
        composite=0.425,  # Weighted average
        weights={
            "technical": 0.25,
            "environmental": 0.25,
            "economic": 0.25,
            "social": 0.25
        },
        timestamp=datetime.utcnow()
    )


def create_sample_context() -> dict:
    """Create sample context data for demonstration.
    
    Returns:
        Dictionary with sample context data
    """
    return {
        "soil_organic_matter": 1.8,  # Eligible for soil health scheme (< 2.0)
        "farm_size_ha": 12.5,  # Large enough farm
        "slope_deg": 8.0,  # Gentle slope
        "willingness_to_adopt_practices": True,
        "drought_index": 0.75,  # High drought risk
        "has_irrigation_system": False,
        "crop_type": "olive",
        "region": "Mediterranean",
        "farmer_experience_years": 15,
        "previous_subsidies": ["CAP_BASIC_2024"]
    }


def print_results(results, land_unit_id: str):
    """Print matchmaking results in a formatted way.
    
    Args:
        results: List of MatchmakingResult objects
        land_unit_id: Land unit identifier
    """
    print(f"\n{'='*80}")
    print(f"SUBSIDY MATCHING RESULTS FOR {land_unit_id.upper()}")
    print(f"{'='*80}")
    
    if not results:
        print("❌ No matching subsidies found")
        return
    
    print(f"✅ Found {len(results)} matching subsidies\n")
    
    for i, result in enumerate(results, 1):
        print(f"{i}. {result.scheme_name}")
        print(f"   📊 Score: {result.score:.3f}")
        print(f"   💰 Estimated Amount: {result.estimated_amount:.2f} {result.currency if hasattr(result, 'currency') else 'EUR'}")
        print(f"   📅 Deadline: {result.deadline or 'TBD'}")
        print(f"   📝 Explanation: {result.explanation}")
        
        if result.action_items:
            print("   📋 Action Items:")
            for action in result.action_items:
                print(f"      • {action}")
        
        print()


def demo_basic_matching():
    """Demonstrate basic subsidy matching."""
    print("🌱 BASIC SUBSIDY MATCHING DEMO")
    print("="*50)
    
    # Initialize engine
    engine = SubsidyMatchingEngine()
    
    # Create sample data
    land_unit_id = "olive-farm-001"
    risk_scores = create_sample_risk_scores(land_unit_id)
    context = create_sample_context()
    
    # Create request
    request = MatchmakingRequest(
        land_unit_id=land_unit_id,
        risk_scores=risk_scores,
        context=context,
        max_results=5
    )
    
    # Run matching
    results = engine.match_subsidies(request)
    
    # Print results
    print_results(results, land_unit_id)


def demo_scheme_filtering():
    """Demonstrate scheme filtering by type."""
    print("\n🔍 SCHEME FILTERING DEMO")
    print("="*50)
    
    engine = SubsidyMatchingEngine()
    
    # Test different scheme types
    scheme_types = [
        SubsidyType.CAP_ECO_SCHEME,
        SubsidyType.NATIONAL_GRANT,
        SubsidyType.CLIMATE_ADAPTATION
    ]
    
    for scheme_type in scheme_types:
        schemes = engine.list_schemes([scheme_type])
        print(f"\n📋 {scheme_type.value.replace('_', ' ').title()} Schemes:")
        for scheme in schemes:
            print(f"   • {scheme.name} (ID: {scheme.scheme_id})")
            print(f"     Max Amount: {scheme.max_amount} {scheme.currency}")
            print(f"     Deadline: {scheme.application_close}")


def demo_eligibility_evaluation():
    """Demonstrate eligibility evaluation."""
    print("\n✅ ELIGIBILITY EVALUATION DEMO")
    print("="*50)
    
    engine = SubsidyMatchingEngine()
    
    # Get the soil health scheme
    scheme = engine.get_scheme("cap-eco-scheme-soil-health-2025")
    if not scheme:
        print("❌ Soil health scheme not found")
        return
    
    # Test different contexts
    test_contexts = [
        {
            "name": "Eligible Farm",
            "context": {
                "soil_organic_matter": 1.5,
                "farm_size_ha": 10.0,
                "slope_deg": 8.0
            }
        },
        {
            "name": "Ineligible - High Soil Organic Matter",
            "context": {
                "soil_organic_matter": 2.5,
                "farm_size_ha": 10.0,
                "slope_deg": 8.0
            }
        },
        {
            "name": "Ineligible - Small Farm",
            "context": {
                "soil_organic_matter": 1.5,
                "farm_size_ha": 1.0,
                "slope_deg": 8.0
            }
        },
        {
            "name": "Ineligible - Steep Slope",
            "context": {
                "soil_organic_matter": 1.5,
                "farm_size_ha": 10.0,
                "slope_deg": 20.0
            }
        }
    ]
    
    for test_case in test_contexts:
        print(f"\n🏁 Testing: {test_case['name']}")
        context = test_case['context']
        
        eligible = scheme.check_eligibility(context)
        score = scheme.calculate_score(context) if eligible else 0.0
        explanation = scheme.generate_explanation(context)
        
        status = "✅ ELIGIBLE" if eligible else "❌ NOT ELIGIBLE"
        print(f"   Status: {status}")
        print(f"   Score: {score:.3f}")
        print(f"   Explanation: {explanation}")
        
        # Show which rules passed/failed
        print("   Rule Evaluation:")
        for rule in scheme.eligibility:
            rule_result = rule.evaluate(context)
            status_icon = "✅" if rule_result else "❌"
            print(f"     {status_icon} {rule.rule}")


def demo_deadline_awareness():
    """Demonstrate deadline awareness."""
    print("\n⏰ DEADLINE AWARENESS DEMO")
    print("="*50)
    
    engine = SubsidyMatchingEngine()
    
    # Get all schemes and check their deadlines
    schemes = engine.list_schemes()
    
    for scheme in schemes:
        deadline_info = engine._check_deadline(scheme)
        
        print(f"\n📅 {scheme.name}")
        print(f"   Application Close: {deadline_info['deadline']}")
        print(f"   Days Remaining: {deadline_info['days_remaining']}")
        print(f"   Status: {'🟢 OPEN' if deadline_info['is_open'] else '🔴 CLOSED'}")
        
        if deadline_info['is_urgent']:
            print(f"   ⚠️  URGENT: Only {deadline_info['days_remaining']} days left!")
        
        # Show action items
        context = create_sample_context()
        action_items = engine._generate_action_items(scheme, context)
        print("   📋 Action Items:")
        for action in action_items[:3]:  # Show first 3
            print(f"      • {action}")


def demo_amount_estimation():
    """Demonstrate amount estimation."""
    print("\n💰 AMOUNT ESTIMATION DEMO")
    print("="*50)
    
    engine = SubsidyMatchingEngine()
    
    # Test different contexts and their impact on amount
    test_contexts = [
        {
            "name": "Low Risk Farm",
            "context": {
                "risk": {"composite": 0.2},
                "farm_size_ha": 5.0
            }
        },
        {
            "name": "Medium Risk Farm",
            "context": {
                "risk": {"composite": 0.5},
                "farm_size_ha": 10.0
            }
        },
        {
            "name": "High Risk Farm",
            "context": {
                "risk": {"composite": 0.8},
                "farm_size_ha": 20.0
            }
        }
    ]
    
    for test_case in test_contexts:
        print(f"\n🏁 Testing: {test_case['name']}")
        context = test_case['context']
        
        # Test with soil health scheme
        scheme = engine.get_scheme("cap-eco-scheme-soil-health-2025")
        if scheme:
            amount = engine._estimate_amount(scheme, context)
            print(f"   Scheme: {scheme.name}")
            print(f"   Risk Score: {context['risk']['composite']}")
            print(f"   Farm Size: {context['farm_size_ha']} ha")
            print(f"   Estimated Amount: {amount:.2f} {scheme.currency}")
        
        # Test with climate adaptation scheme
        scheme = engine.get_scheme("national-climate-adaptation-2025")
        if scheme:
            amount = engine._estimate_amount(scheme, context)
            print(f"   Scheme: {scheme.name}")
            print(f"   Estimated Amount: {amount:.2f} {scheme.currency}")


def main():
    """Run all demos."""
    print("🚀 SRBM SUBSIDY MATCHING DEMO")
    print("="*80)
    print("This demo showcases the subsidy matching functionality including:")
    print("• Eligibility rule evaluation")
    print("• Score calculation with modifiers")
    print("• Deadline awareness")
    print("• Action item generation")
    print("• Amount estimation")
    print("="*80)
    
    try:
        # Run demos
        demo_basic_matching()
        demo_scheme_filtering()
        demo_eligibility_evaluation()
        demo_deadline_awareness()
        demo_amount_estimation()
        
        print("\n🎉 DEMO COMPLETED SUCCESSFULLY!")
        print("="*80)
        print("The subsidy matching engine successfully:")
        print("✅ Loaded default subsidy schemes")
        print("✅ Evaluated eligibility rules")
        print("✅ Calculated match scores")
        print("✅ Generated action checklists")
        print("✅ Checked deadline awareness")
        print("✅ Estimated subsidy amounts")
        print("="*80)
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = main()
    exit(exit_code)
