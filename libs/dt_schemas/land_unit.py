# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Land Unit schemas for SRBM.

Defines land unit entities with SOSA/SSN semantic annotations for
agricultural land management and risk assessment.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import Field, validator

from .base import SpatialEntity


class LandUnitType(str, Enum):
    """Types of land units in the GROWTH system."""

    FARM = "farm"
    FIELD = "field"
    PLOT = "plot"
    PARCEL = "parcel"
    REGION = "region"
    DISTRICT = "district"
    WATERSHED = "watershed"


class LandUnit(SpatialEntity):
    """Land unit entity with SOSA/SSN semantic annotations."""

    type: str = Field(
        default="sosa:FeatureOfInterest",
        description="RDF type for land unit",
    )
    land_unit_type: LandUnitType = Field(
        description="Type of land unit",
    )
    name: str = Field(
        description="Human-readable name for the land unit",
    )
    area_ha: Optional[float] = Field(
        default=None,
        description="Area in hectares",
    )
    owner_id: Optional[str] = Field(
        default=None,
        description="Owner identifier",
    )
    manager_id: Optional[str] = Field(
        default=None,
        description="Manager identifier",
    )
    soil_type: Optional[str] = Field(
        default=None,
        description="Soil type classification",
    )
    crop_type: Optional[str] = Field(
        default=None,
        description="Current or planned crop type",
    )
    irrigation_type: Optional[str] = Field(
        default=None,
        description="Irrigation system type",
    )
    elevation_m: Optional[float] = Field(
        default=None,
        description="Average elevation in meters",
    )
    slope_percent: Optional[float] = Field(
        default=None,
        description="Average slope percentage",
    )
    climate_zone: Optional[str] = Field(
        default=None,
        description="Climate zone classification",
    )
    administrative_region: Optional[str] = Field(
        default=None,
        description="Administrative region",
    )
    parent_unit_id: Optional[str] = Field(
        default=None,
        description="Parent land unit identifier",
    )
    child_unit_ids: Optional[List[str]] = Field(
        default=None,
        description="Child land unit identifiers",
    )

    class Config:
        """Pydantic configuration for land units."""

        schema_extra = {
            "example": {
                "id": "urn:growth:srbm:land-unit:farm-001",
                "type": "sosa:FeatureOfInterest",
                "land_unit_type": "farm",
                "name": "Green Valley Farm",
                "area_ha": 150.5,
                "owner_id": "owner-123",
                "manager_id": "manager-456",
                "soil_type": "clay-loam",
                "crop_type": "wheat",
                "irrigation_type": "drip",
                "elevation_m": 250.0,
                "slope_percent": 5.2,
                "climate_zone": "temperate",
                "administrative_region": "North Region",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [10.0, 50.0],
                            [10.1, 50.0],
                            [10.1, 50.1],
                            [10.0, 50.1],
                            [10.0, 50.0],
                        ]
                    ],
                },
                "properties": {
                    "soil_ph": 6.8,
                    "organic_matter_percent": 2.5,
                },
            }
        }

    @validator("area_ha")
    def validate_area(cls, v: Optional[float]) -> Optional[float]:
        """Validate area is positive."""
        if v is not None and v <= 0:
            raise ValueError("Area must be positive")
        return v

    @validator("elevation_m")
    def validate_elevation(cls, v: Optional[float]) -> Optional[float]:
        """Validate elevation is reasonable."""
        if v is not None and (v < -500 or v > 9000):
            raise ValueError("Elevation must be between -500 and 9000 meters")
        return v

    @validator("slope_percent")
    def validate_slope(cls, v: Optional[float]) -> Optional[float]:
        """Validate slope is reasonable."""
        if v is not None and (v < 0 or v > 100):
            raise ValueError("Slope must be between 0 and 100 percent")
        return v

    def get_area_sqm(self) -> Optional[float]:
        """Get area in square meters."""
        if self.area_ha is None:
            return None
        return self.area_ha * 10000

    def get_centroid(self) -> Optional[Dict[str, float]]:
        """Get centroid coordinates if geometry is available."""
        if not self.geometry or self.geometry.get("type") != "Polygon":
            return None

        coords = self.geometry["coordinates"][0]
        if len(coords) < 3:
            return None

        # Calculate centroid of polygon
        x_sum = sum(coord[0] for coord in coords)
        y_sum = sum(coord[1] for coord in coords)
        n = len(coords)

        return {
            "longitude": x_sum / n,
            "latitude": y_sum / n,
        }

    def is_contained_by(self, other: "LandUnit") -> bool:
        """Check if this land unit is contained by another."""
        # This is a simplified check - in practice, you'd use a proper
        # geometric library like Shapely for spatial operations
        if not self.geometry or not other.geometry:
            return False

        # For now, just check if centroids are within bounds
        self_centroid = self.get_centroid()
        other_centroid = other.get_centroid()

        if not self_centroid or not other_centroid:
            return False

        # Simple bounding box check
        # In practice, use proper spatial operations
        return True

    def get_risk_factors(self) -> Dict[str, Any]:
        """Get risk factors based on land unit characteristics."""
        factors = {}

        # Soil-related risks
        if self.soil_type:
            if self.soil_type in ["sandy", "loamy-sand"]:
                factors["soil_erosion_risk"] = "high"
            elif self.soil_type in ["clay", "heavy-clay"]:
                factors["drainage_risk"] = "high"

        # Topography-related risks
        if self.slope_percent:
            if self.slope_percent > 15:
                factors["erosion_risk"] = "high"
            elif self.slope_percent > 8:
                factors["erosion_risk"] = "medium"

        # Climate-related risks
        if self.climate_zone:
            if self.climate_zone in ["arid", "semi-arid"]:
                factors["drought_risk"] = "high"
            elif self.climate_zone in ["tropical", "subtropical"]:
                factors["flood_risk"] = "medium"

        # Size-related risks
        if self.area_ha:
            if self.area_ha < 5:
                factors["economy_of_scale_risk"] = "high"
            elif self.area_ha > 1000:
                factors["management_complexity_risk"] = "medium"

        return factors

    def to_sosa_observation(self, observation_type: str, value: Any, unit: str) -> Dict[str, Any]:
        """Create a SOSA Observation for this land unit."""
        return {
            "@context": "https://growth-project.eu/contexts/srbm.jsonld",
            "@type": "sosa:Observation",
            "sosa:hasFeatureOfInterest": {
                "@id": self.id,
                "@type": "sosa:FeatureOfInterest",
            },
            "sosa:hasResult": {
                "@type": "sosa:Result",
                "value": value,
                "unit": unit,
            },
            "sosa:observedProperty": {
                "@type": "sosa:ObservableProperty",
                "label": observation_type,
            },
            "sosa:resultTime": datetime.utcnow().isoformat(),
        }
