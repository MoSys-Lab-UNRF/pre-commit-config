# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Digital Twin Schemas for SRBM.

This package provides JSON-LD schemas and SOSA/SSN bindings for the
Smart Risk-Based Brokering Module, ensuring semantic interoperability
within the GROWTH Digital Twin ecosystem.
"""

from .base import BaseSchema, BaseModel
from .land_unit import LandUnit, LandUnitType
from .data_stream import DataStream, DataStreamType, DataPoint
from .risk_score import RiskScore, RiskCategory
from .recommendation import Recommendation, RecommendationType
from .context_feature import ContextFeature, FeatureType

__version__ = "1.0.0"
__all__ = [
    "BaseSchema",
    "BaseModel",
    "LandUnit",
    "LandUnitType",
    "DataStream",
    "DataStreamType",
    "DataPoint",
    "RiskScore",
    "RiskCategory",
    "Recommendation",
    "RecommendationType",
    "ContextFeature",
    "FeatureType",
]
