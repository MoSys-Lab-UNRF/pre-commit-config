# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Subsidy Matching Engine for SRBM.

This module implements the subsidy matching engine with:
- Eligibility graph (CAP/national schemes)
- Deadline awareness
- Action checklists
- Rule-based evaluation
"""

import logging
import yaml
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from .models import (
    EligibilityRule,
    MatchmakingRequest,
    MatchmakingResult,
    ScoreModifier,
    SubsidyScheme,
    SubsidyType,
)

logger = logging.getLogger(__name__)


class SubsidyMatchingEngine:
    """Engine for matching land units with subsidy schemes."""
    
    def __init__(self, schemes_path: Optional[str] = None):
        """Initialize the subsidy matching engine.
        
        Args:
            schemes_path: Path to YAML file containing subsidy schemes
        """
        self.schemes: Dict[str, SubsidyScheme] = {}
        self.schemes_path = schemes_path or "config/subsidy_schemes.yaml"
        self._load_schemes()
    
    def _load_schemes(self) -> None:
        """Load subsidy schemes from YAML configuration."""
        try:
            schemes_file = Path(self.schemes_path)
            if schemes_file.exists():
                with open(schemes_file, 'r', encoding='utf-8') as f:
                    schemes_data = yaml.safe_load(f)
                
                for scheme_data in schemes_data.get('schemes', []):
                    scheme = self._parse_scheme(scheme_data)
                    self.schemes[scheme.scheme_id] = scheme
                
                logger.info(f"Loaded {len(self.schemes)} subsidy schemes")
            else:
                logger.warning(f"Schemes file not found: {self.schemes_path}")
                self._load_default_schemes()
                
        except Exception as e:
            logger.error(f"Error loading subsidy schemes: {e}")
            self._load_default_schemes()
    
    def _load_default_schemes(self) -> None:
        """Load default subsidy schemes."""
        default_schemes = [
            {
                "version": "1",
                "scheme_id": "cap-eco-scheme-soil-health-2025",
                "name": "CAP Eco-Scheme: Soil Health Improvement",
                "description": "EU CAP eco-scheme for soil health improvement",
                "subsidy_type": "cap_eco_scheme",
                "eligibility": [
                    {"rule": "soil_organic_matter < 2.0"},
                    {"rule": "farm_size_ha >= 2"},
                    {"rule": "slope_deg <= 15"}
                ],
                "ranking": {
                    "base_score": 0.4,
                    "modifiers": [
                        {
                            "when": "risk.environmental.soil_degradation >= 0.5",
                            "add": 0.3
                        },
                        {
                            "when": "willingness_to_adopt_practices == True",
                            "add": 0.2
                        }
                    ]
                },
                "deadlines": {
                    "application_open": "2025-10-01",
                    "application_close": "2026-01-15"
                },
                "explanation": {
                    "template": "Eligible eco-scheme: soil health improvement (deadline {{ deadlines.application_close }})."
                },
                "max_amount": 5000.0,
                "currency": "EUR"
            },
            {
                "version": "1",
                "scheme_id": "national-climate-adaptation-2025",
                "name": "National Climate Adaptation Grant",
                "description": "National grant for climate adaptation measures",
                "subsidy_type": "national_grant",
                "eligibility": [
                    {"rule": "drought_index > 0.6"},
                    {"rule": "farm_size_ha >= 5"},
                    {"rule": "risk.environmental >= 0.4"}
                ],
                "ranking": {
                    "base_score": 0.5,
                    "modifiers": [
                        {
                            "when": "drought_index > 0.8",
                            "add": 0.3
                        },
                        {
                            "when": "has_irrigation_system == False",
                            "add": 0.2
                        }
                    ]
                },
                "deadlines": {
                    "application_open": "2025-03-01",
                    "application_close": "2025-06-30"
                },
                "explanation": {
                    "template": "Eligible for climate adaptation grant (deadline {{ deadlines.application_close }})."
                },
                "max_amount": 10000.0,
                "currency": "EUR"
            }
        ]
        
        for scheme_data in default_schemes:
            scheme = self._parse_scheme(scheme_data)
            self.schemes[scheme.scheme_id] = scheme
        
        logger.info(f"Loaded {len(self.schemes)} default subsidy schemes")
    
    def _parse_scheme(self, scheme_data: Dict[str, Any]) -> SubsidyScheme:
        """Parse scheme data into SubsidyScheme object.
        
        Args:
            scheme_data: Raw scheme data from YAML
            
        Returns:
            Parsed SubsidyScheme object
        """
        # Parse eligibility rules
        eligibility = []
        for rule_data in scheme_data.get('eligibility', []):
            if isinstance(rule_data, dict):
                eligibility.append(EligibilityRule(**rule_data))
            elif isinstance(rule_data, str):
                eligibility.append(EligibilityRule(rule=rule_data))
        
        # Parse score modifiers
        modifiers = []
        ranking = scheme_data.get('ranking', {})
        for modifier_data in ranking.get('modifiers', []):
            modifiers.append(ScoreModifier(**modifier_data))
        
        # Create scheme object
        return SubsidyScheme(
            version=scheme_data.get('version', '1'),
            scheme_id=scheme_data['scheme_id'],
            name=scheme_data['name'],
            description=scheme_data.get('description'),
            subsidy_type=SubsidyType(scheme_data['subsidy_type']),
            eligibility=eligibility,
            ranking=ranking,
            base_score=ranking.get('base_score', 0.0),
            modifiers=modifiers,
            deadlines=scheme_data.get('deadlines', {}),
            application_open=scheme_data.get('deadlines', {}).get('application_open'),
            application_close=scheme_data.get('deadlines', {}).get('application_close'),
            explanation=scheme_data.get('explanation', {}),
            template=scheme_data.get('explanation', {}).get('template'),
            max_amount=scheme_data.get('max_amount'),
            currency=scheme_data.get('currency', 'EUR'),
            region=scheme_data.get('region')
        )
    
    def match_subsidies(self, request: MatchmakingRequest) -> List[MatchmakingResult]:
        """Match land unit with available subsidy schemes.
        
        Args:
            request: Matchmaking request with land unit data
            
        Returns:
            List of matchmaking results
        """
        logger.info(f"Matching subsidies for land unit: {request.land_unit_id}")
        
        # Build context for evaluation
        context = self._build_context(request)
        
        # Filter schemes by type if specified
        available_schemes = self._filter_schemes(request.scheme_types)
        
        # Evaluate each scheme
        results = []
        for scheme in available_schemes.values():
            try:
                result = self._evaluate_scheme(scheme, context, request)
                if result:
                    results.append(result)
            except Exception as e:
                logger.error(f"Error evaluating scheme {scheme.scheme_id}: {e}")
        
        # Sort by score and limit results
        results.sort(key=lambda x: x.score, reverse=True)
        results = results[:request.max_results]
        
        logger.info(f"Found {len(results)} matching subsidies")
        return results
    
    def _build_context(self, request: MatchmakingRequest) -> Dict[str, Any]:
        """Build evaluation context from request.
        
        Args:
            request: Matchmaking request
            
        Returns:
            Context dictionary for rule evaluation
        """
        context = {
            'land_unit_id': request.land_unit_id,
            'risk': {
                'technical': request.risk_scores.technical,
                'environmental': request.risk_scores.environmental,
                'economic': request.risk_scores.economic,
                'social': request.risk_scores.social,
                'composite': request.risk_scores.composite
            }
        }
        
        # Add additional context data
        context.update(request.context)
        
        return context
    
    def _filter_schemes(self, scheme_types: Optional[List[SubsidyType]]) -> Dict[str, SubsidyScheme]:
        """Filter schemes by type.
        
        Args:
            scheme_types: List of scheme types to include
            
        Returns:
            Filtered schemes dictionary
        """
        if not scheme_types:
            return self.schemes
        
        filtered = {}
        for scheme_id, scheme in self.schemes.items():
            if scheme.subsidy_type in scheme_types:
                filtered[scheme_id] = scheme
        
        return filtered
    
    def _evaluate_scheme(self, scheme: SubsidyScheme, context: Dict[str, Any], request: MatchmakingRequest) -> Optional[MatchmakingResult]:
        """Evaluate a single subsidy scheme.
        
        Args:
            scheme: Subsidy scheme to evaluate
            context: Evaluation context
            request: Original matchmaking request
            
        Returns:
            Matchmaking result if eligible, None otherwise
        """
        # Check eligibility
        eligible = scheme.check_eligibility(context)
        if not eligible:
            return None
        
        # Calculate score
        score = scheme.calculate_score(context)
        
        # Generate explanation
        explanation = scheme.generate_explanation(context)
        
        # Generate action items
        action_items = self._generate_action_items(scheme, context)
        
        # Check deadline urgency
        deadline_info = self._check_deadline(scheme)
        
        # Estimate amount
        estimated_amount = self._estimate_amount(scheme, context)
        
        return MatchmakingResult(
            land_unit_id=request.land_unit_id,
            scheme_id=scheme.scheme_id,
            scheme_name=scheme.name,
            score=score,
            eligible=eligible,
            explanation=explanation,
            action_items=action_items,
            deadline=deadline_info.get('deadline'),
            estimated_amount=estimated_amount
        )
    
    def _generate_action_items(self, scheme: SubsidyScheme, context: Dict[str, Any]) -> List[str]:
        """Generate action items for the scheme.
        
        Args:
            scheme: Subsidy scheme
            context: Evaluation context
            
        Returns:
            List of action items
        """
        actions = []
        
        # Check deadline urgency
        deadline_info = self._check_deadline(scheme)
        if deadline_info['is_urgent']:
            actions.append(f"⚠️ URGENT: Application deadline in {deadline_info['days_remaining']} days")
        elif deadline_info['is_open']:
            actions.append(f"📅 Application open until {deadline_info['deadline']}")
        else:
            actions.append("⏰ Application period closed")
        
        # Add scheme-specific actions
        if scheme.subsidy_type == SubsidyType.CAP_ECO_SCHEME:
            actions.append("📋 Complete CAP application form")
            actions.append("🌱 Prepare soil health improvement plan")
        elif scheme.subsidy_type == SubsidyType.CLIMATE_ADAPTATION:
            actions.append("🌍 Prepare climate adaptation strategy")
            actions.append("💧 Plan irrigation system improvements")
        
        # Add general actions
        actions.append("📊 Gather supporting documentation")
        actions.append("👥 Contact agricultural advisor")
        
        return actions
    
    def _check_deadline(self, scheme: SubsidyScheme) -> Dict[str, Any]:
        """Check deadline information for a scheme.
        
        Args:
            scheme: Subsidy scheme
            
        Returns:
            Deadline information dictionary
        """
        now = datetime.now()
        
        # Parse application close date
        close_date_str = scheme.application_close
        if not close_date_str:
            return {
                'is_open': False,
                'is_urgent': False,
                'deadline': None,
                'days_remaining': None
            }
        
        try:
            close_date = datetime.strptime(close_date_str, "%Y-%m-%d")
            days_remaining = (close_date - now).days
            
            return {
                'is_open': days_remaining > 0,
                'is_urgent': 0 < days_remaining <= 30,
                'deadline': close_date_str,
                'days_remaining': days_remaining
            }
        except ValueError:
            logger.warning(f"Invalid deadline format: {close_date_str}")
            return {
                'is_open': False,
                'is_urgent': False,
                'deadline': close_date_str,
                'days_remaining': None
            }
    
    def _estimate_amount(self, scheme: SubsidyScheme, context: Dict[str, Any]) -> Optional[float]:
        """Estimate subsidy amount for a scheme.
        
        Args:
            scheme: Subsidy scheme
            context: Evaluation context
            
        Returns:
            Estimated amount or None
        """
        if not scheme.max_amount:
            return None
        
        # Base amount
        base_amount = scheme.max_amount
        
        # Apply modifiers based on context
        if 'risk' in context:
            risk_score = context['risk'].get('composite', 0.5)
            # Higher risk might get higher subsidy
            risk_multiplier = 0.8 + (risk_score * 0.4)  # 0.8 to 1.2
            base_amount *= risk_multiplier
        
        # Apply scheme-specific logic
        if scheme.subsidy_type == SubsidyType.CAP_ECO_SCHEME:
            # CAP schemes often have fixed amounts
            return min(base_amount, scheme.max_amount)
        elif scheme.subsidy_type == SubsidyType.CLIMATE_ADAPTATION:
            # Climate adaptation might scale with farm size
            farm_size = context.get('farm_size_ha', 10)
            size_multiplier = min(farm_size / 10, 2.0)  # Cap at 2x
            return min(base_amount * size_multiplier, scheme.max_amount)
        
        return base_amount
    
    def get_scheme(self, scheme_id: str) -> Optional[SubsidyScheme]:
        """Get a specific subsidy scheme.
        
        Args:
            scheme_id: Scheme identifier
            
        Returns:
            SubsidyScheme object or None
        """
        return self.schemes.get(scheme_id)
    
    def list_schemes(self, scheme_types: Optional[List[SubsidyType]] = None) -> List[SubsidyScheme]:
        """List available subsidy schemes.
        
        Args:
            scheme_types: Filter by scheme types
            
        Returns:
            List of subsidy schemes
        """
        schemes = self._filter_schemes(scheme_types)
        return list(schemes.values())
    
    def reload_schemes(self) -> None:
        """Reload subsidy schemes from configuration."""
        self.schemes.clear()
        self._load_schemes()
        logger.info("Reloaded subsidy schemes")
