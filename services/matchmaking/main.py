# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Main Matchmaking Service for SRBM.

Provides API endpoints for subsidy, insurance, and advisory matching.
"""

import logging
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import structlog

from .models import (
    MatchmakingRequest,
    MatchmakingResult,
    RiskScores,
    SubsidyType,
)
from .subsidy_engine import SubsidyMatchingEngine
from .insurance_engine import InsuranceMatchingEngine
from .advisory_engine import AdvisoryMatchingEngine

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Create FastAPI app
app = FastAPI(
    title="SRBM Matchmaking Service",
    description="Smart Risk-Based Brokering Module - Matchmaking Service",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Initialize engines
subsidy_engine = SubsidyMatchingEngine()
insurance_engine = InsuranceMatchingEngine()
advisory_engine = AdvisoryMatchingEngine()


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("Starting SRBM Matchmaking Service")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down SRBM Matchmaking Service")


@app.get("/health", tags=["health"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "srbm-matchmaking",
        "version": "1.0.0",
        "engines": {
            "subsidy": "active",
            "insurance": "active",
            "advisory": "active"
        }
    }


@app.post("/api/v1/matchmaking/subsidies", response_model=List[MatchmakingResult], tags=["matchmaking"])
async def match_subsidies(request: MatchmakingRequest):
    """Match land unit with available subsidy schemes."""
    try:
        logger.info(
            "Processing subsidy matchmaking request",
            land_unit_id=request.land_unit_id,
            scheme_types=request.scheme_types,
            max_results=request.max_results
        )
        
        # Validate risk scores
        if not _validate_risk_scores(request.risk_scores):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid risk scores provided"
            )
        
        # Match subsidies
        results = subsidy_engine.match_subsidies(request)
        
        logger.info(
            "Subsidy matchmaking completed",
            land_unit_id=request.land_unit_id,
            matches_found=len(results)
        )
        
        return results
        
    except Exception as e:
        logger.error(
            "Error in subsidy matchmaking",
            land_unit_id=request.land_unit_id,
            error=str(e),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Matchmaking failed: {str(e)}"
        )


@app.post("/api/v1/matchmaking/insurance", response_model=List[MatchmakingResult], tags=["matchmaking"])
async def match_insurance(request: MatchmakingRequest):
    """Match land unit with available insurance products."""
    try:
        logger.info(
            "Processing insurance matchmaking request",
            land_unit_id=request.land_unit_id,
            max_results=request.max_results
        )
        
        # Validate risk scores
        if not _validate_risk_scores(request.risk_scores):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid risk scores provided"
            )
        
        # Match insurance products
        results = insurance_engine.match_insurance(request)
        
        logger.info(
            "Insurance matchmaking completed",
            land_unit_id=request.land_unit_id,
            matches_found=len(results)
        )
        
        return results
        
    except Exception as e:
        logger.error(
            "Error in insurance matchmaking",
            land_unit_id=request.land_unit_id,
            error=str(e),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Insurance matchmaking failed: {str(e)}"
        )


@app.post("/api/v1/matchmaking/advisory", response_model=List[MatchmakingResult], tags=["matchmaking"])
async def match_advisory(request: MatchmakingRequest):
    """Match land unit with available advisory recommendations."""
    try:
        logger.info(
            "Processing advisory matchmaking request",
            land_unit_id=request.land_unit_id,
            max_results=request.max_results
        )
        
        # Validate risk scores
        if not _validate_risk_scores(request.risk_scores):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid risk scores provided"
            )
        
        # Match advisory recommendations
        results = advisory_engine.match_advisory(request)
        
        logger.info(
            "Advisory matchmaking completed",
            land_unit_id=request.land_unit_id,
            matches_found=len(results)
        )
        
        return results
        
    except Exception as e:
        logger.error(
            "Error in advisory matchmaking",
            land_unit_id=request.land_unit_id,
            error=str(e),
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Advisory matchmaking failed: {str(e)}"
        )


@app.get("/api/v1/matchmaking/schemes", tags=["matchmaking"])
async def list_schemes(scheme_types: Optional[str] = None):
    """List available subsidy schemes."""
    try:
        # Parse scheme types filter
        types_filter = None
        if scheme_types:
            type_names = [t.strip() for t in scheme_types.split(",")]
            types_filter = [SubsidyType(t) for t in type_names if t in SubsidyType.__members__]
        
        schemes = subsidy_engine.list_schemes(types_filter)
        
        # Convert to response format
        response = []
        for scheme in schemes:
            response.append({
                "scheme_id": scheme.scheme_id,
                "name": scheme.name,
                "description": scheme.description,
                "subsidy_type": scheme.subsidy_type.value,
                "max_amount": scheme.max_amount,
                "currency": scheme.currency,
                "deadlines": scheme.deadlines,
                "eligibility_rules": [
                    {
                        "rule": rule.rule,
                        "description": rule.description,
                        "priority": rule.priority
                    }
                    for rule in scheme.eligibility
                ]
            })
        
        return {
            "schemes": response,
            "total": len(response)
        }
        
    except Exception as e:
        logger.error("Error listing schemes", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list schemes: {str(e)}"
        )


@app.get("/api/v1/matchmaking/insurance/products", tags=["matchmaking"])
async def list_insurance_products(product_types: Optional[str] = None):
    """List available insurance products."""
    try:
        # Parse product types filter
        types_filter = None
        if product_types:
            type_names = [t.strip() for t in product_types.split(",")]
            types_filter = type_names
        
        products = insurance_engine.list_products(types_filter)
        
        # Convert to response format
        response = []
        for product in products:
            response.append({
                "product_id": product.product_id,
                "name": product.name,
                "description": product.description,
                "insurer": product.insurer,
                "product_type": product.product_type,
                "coverage_period": product.coverage_period,
                "base_premium_rate": product.base_premium_rate,
                "min_premium": product.min_premium,
                "max_coverage": product.max_coverage,
                "currency": product.currency,
                "deductible_rate": product.deductible_rate,
                "eligibility_rules": [
                    {
                        "condition": rule.condition,
                        "description": rule.description,
                        "priority": rule.priority
                    }
                    for rule in product.eligibility_rules
                ]
            })
        
        return {
            "products": response,
            "total": len(response)
        }
        
    except Exception as e:
        logger.error("Error listing insurance products", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list insurance products: {str(e)}"
        )


@app.get("/api/v1/matchmaking/advisory/recommendations", tags=["matchmaking"])
async def list_advisory_recommendations(categories: Optional[str] = None):
    """List available advisory recommendations."""
    try:
        # Parse categories filter
        categories_filter = None
        if categories:
            category_names = [c.strip() for c in categories.split(",")]
            categories_filter = category_names
        
        recommendations = advisory_engine.list_recommendations(categories_filter)
        
        # Convert to response format
        response = []
        for rec in recommendations:
            response.append({
                "recommendation_id": rec.recommendation_id,
                "title": rec.title,
                "description": rec.description,
                "category": rec.category,
                "priority": rec.priority,
                "urgency": rec.urgency,
                "estimated_impact": rec.estimated_impact,
                "estimated_cost": rec.estimated_cost,
                "estimated_duration": rec.estimated_duration,
                "requirements": rec.requirements,
                "benefits": rec.benefits,
                "risks": rec.risks,
                "eligibility_conditions": rec.eligibility_conditions
            })
        
        return {
            "recommendations": response,
            "total": len(response)
        }
        
    except Exception as e:
        logger.error("Error listing advisory recommendations", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list advisory recommendations: {str(e)}"
        )


@app.get("/api/v1/matchmaking/schemes/{scheme_id}", tags=["matchmaking"])
async def get_scheme(scheme_id: str):
    """Get details of a specific subsidy scheme."""
    try:
        scheme = subsidy_engine.get_scheme(scheme_id)
        if not scheme:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Scheme not found: {scheme_id}"
            )
        
        return {
            "scheme_id": scheme.scheme_id,
            "name": scheme.name,
            "description": scheme.description,
            "subsidy_type": scheme.subsidy_type.value,
            "version": scheme.version,
            "max_amount": scheme.max_amount,
            "currency": scheme.currency,
            "region": scheme.region,
            "deadlines": scheme.deadlines,
            "eligibility": [
                {
                    "rule": rule.rule,
                    "description": rule.description,
                    "priority": rule.priority
                }
                for rule in scheme.eligibility
            ],
            "ranking": {
                "base_score": scheme.base_score,
                "modifiers": [
                    {
                        "when": modifier.when,
                        "add": modifier.add,
                        "multiply": modifier.multiply,
                        "description": modifier.description
                    }
                    for modifier in scheme.modifiers
                ]
            },
            "explanation": scheme.explanation
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting scheme", scheme_id=scheme_id, error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get scheme: {str(e)}"
        )


@app.get("/api/v1/matchmaking/insurance/products/{product_id}", tags=["matchmaking"])
async def get_insurance_product(product_id: str):
    """Get details of a specific insurance product."""
    try:
        product = insurance_engine.get_product(product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Insurance product not found: {product_id}"
            )
        
        return {
            "product_id": product.product_id,
            "name": product.name,
            "description": product.description,
            "insurer": product.insurer,
            "product_type": product.product_type,
            "coverage_period": product.coverage_period,
            "base_premium_rate": product.base_premium_rate,
            "min_premium": product.min_premium,
            "max_coverage": product.max_coverage,
            "currency": product.currency,
            "deductible_rate": product.deductible_rate,
            "coverage_limits": product.coverage_limits,
            "eligibility_rules": [
                {
                    "condition": rule.condition,
                    "description": rule.description,
                    "priority": rule.priority,
                    "coverage_type": rule.coverage_type
                }
                for rule in product.eligibility_rules
            ],
            "coverage_modifiers": [
                {
                    "condition": modifier.condition,
                    "type": modifier.modifier_type,
                    "value": modifier.value,
                    "description": modifier.description,
                    "max_value": modifier.max_value
                }
                for modifier in product.coverage_modifiers
            ],
            "explanations": product.explanations
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting insurance product", product_id=product_id, error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get insurance product: {str(e)}"
        )


@app.get("/api/v1/matchmaking/advisory/recommendations/{recommendation_id}", tags=["matchmaking"])
async def get_advisory_recommendation(recommendation_id: str):
    """Get details of a specific advisory recommendation."""
    try:
        recommendation = advisory_engine.get_recommendation(recommendation_id)
        if not recommendation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Advisory recommendation not found: {recommendation_id}"
            )
        
        return {
            "recommendation_id": recommendation.recommendation_id,
            "title": recommendation.title,
            "description": recommendation.description,
            "category": recommendation.category,
            "priority": recommendation.priority,
            "urgency": recommendation.urgency,
            "estimated_impact": recommendation.estimated_impact,
            "estimated_cost": recommendation.estimated_cost,
            "estimated_duration": recommendation.estimated_duration,
            "requirements": recommendation.requirements,
            "benefits": recommendation.benefits,
            "risks": recommendation.risks,
            "template": recommendation.template,
            "action_items": recommendation.action_items,
            "resources": recommendation.resources,
            "eligibility_conditions": recommendation.eligibility_conditions
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting advisory recommendation", recommendation_id=recommendation_id, error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get advisory recommendation: {str(e)}"
        )


@app.post("/api/v1/matchmaking/reload", tags=["admin"])
async def reload_schemes():
    """Reload subsidy schemes from configuration."""
    try:
        subsidy_engine.reload_schemes()
        return {
            "message": "Schemes reloaded successfully",
            "schemes_loaded": len(subsidy_engine.schemes)
        }
        
    except Exception as e:
        logger.error("Error reloading schemes", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reload schemes: {str(e)}"
        )


@app.post("/api/v1/matchmaking/evaluate", tags=["matchmaking"])
async def evaluate_eligibility(
    scheme_id: str,
    context: Dict[str, Any]
):
    """Evaluate eligibility for a specific scheme."""
    try:
        scheme = subsidy_engine.get_scheme(scheme_id)
        if not scheme:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Scheme not found: {scheme_id}"
            )
        
        # Check eligibility
        eligible = scheme.check_eligibility(context)
        
        # Calculate score if eligible
        score = scheme.calculate_score(context) if eligible else 0.0
        
        # Generate explanation
        explanation = scheme.generate_explanation(context)
        
        # Check deadline
        deadline_info = subsidy_engine._check_deadline(scheme)
        
        return {
            "scheme_id": scheme_id,
            "scheme_name": scheme.name,
            "eligible": eligible,
            "score": score,
            "explanation": explanation,
            "deadline_info": deadline_info,
            "evaluation_context": context
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error evaluating eligibility", scheme_id=scheme_id, error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to evaluate eligibility: {str(e)}"
        )


def _validate_risk_scores(risk_scores: RiskScores) -> bool:
    """Validate risk scores are within expected bounds."""
    try:
        # Check individual scores are in [0, 1]
        for score_name in ['technical', 'environmental', 'economic', 'social']:
            score_value = getattr(risk_scores, score_name)
            if not 0 <= score_value <= 1:
                logger.warning(f"Invalid {score_name} score: {score_value}")
                return False
        
        # Check composite score
        if not 0 <= risk_scores.composite <= 1:
            logger.warning(f"Invalid composite score: {risk_scores.composite}")
            return False
        
        # Check weights sum to 1 (approximately)
        if risk_scores.weights:
            weight_sum = sum(risk_scores.weights.values())
            if not abs(weight_sum - 1.0) < 0.01:
                logger.warning(f"Weights don't sum to 1: {weight_sum}")
                return False
        
        return True
        
    except Exception as e:
        logger.error("Error validating risk scores", error=str(e))
        return False


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error("Unhandled exception", exc_info=exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "type": "internal_error"
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
