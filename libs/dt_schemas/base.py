# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Base schema classes for SRBM Digital Twin models.

Provides base classes with JSON-LD and SOSA/SSN semantic annotations
for interoperability within the GROWTH Digital Twin ecosystem.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, Optional, Union
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator
from pydantic.json import pydantic_encoder


class BaseSchema(BaseModel, ABC):
    """Base schema class with JSON-LD and SOSA/SSN support."""

    id: Optional[str] = Field(
        default_factory=lambda: f"urn:growth:srbm:{uuid4()}",
        description="Unique identifier for the entity",
    )
    type: str = Field(description="RDF type of the entity")
    context: str = Field(
        default="https://growth-project.eu/contexts/srbm.jsonld",
        description="JSON-LD context for semantic annotations",
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the entity was created",
    )
    updated_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when the entity was last updated",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional metadata for the entity",
    )

    class Config:
        """Pydantic configuration for JSON-LD compatibility."""

        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v),
        }
        schema_extra = {
            "example": {
                "id": "urn:growth:srbm:land-unit:12345",
                "type": "sosa:FeatureOfInterest",
                "context": "https://growth-project.eu/contexts/srbm.jsonld",
                "created_at": "2025-01-15T10:30:00Z",
                "updated_at": "2025-01-15T10:30:00Z",
                "metadata": {
                    "source": "manual-entry",
                    "confidence": 0.95,
                },
            }
        }

    @validator("id", pre=True, always=True)
    def ensure_id(cls, v: Optional[str]) -> str:
        """Ensure ID is always set."""
        if v is None:
            return f"urn:growth:srbm:{uuid4()}"
        return v

    @validator("updated_at", pre=True, always=True)
    def set_updated_at(cls, v: Optional[datetime], values: Dict[str, Any]) -> datetime:
        """Set updated_at to current time if not provided."""
        if v is None:
            return datetime.utcnow()
        return v

    def to_jsonld(self) -> Dict[str, Any]:
        """Convert to JSON-LD format."""
        data = self.dict()
        data["@context"] = data.pop("context")
        data["@type"] = data.pop("type")
        data["@id"] = data.pop("id")
        return data

    @classmethod
    def from_jsonld(cls, data: Dict[str, Any]) -> "BaseSchema":
        """Create from JSON-LD format."""
        if "@context" in data:
            data["context"] = data.pop("@context")
        if "@type" in data:
            data["type"] = data.pop("@type")
        if "@id" in data:
            data["id"] = data.pop("@id")
        return cls(**data)

    def to_sosa(self) -> Dict[str, Any]:
        """Convert to SOSA format."""
        return self.to_jsonld()

    @classmethod
    def from_sosa(cls, data: Dict[str, Any]) -> "BaseSchema":
        """Create from SOSA format."""
        return cls.from_jsonld(data)


class BaseModel(BaseModel):
    """Base model for internal data structures."""

    id: Optional[str] = Field(
        default_factory=lambda: f"urn:growth:srbm:{uuid4()}",
        description="Unique identifier",
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Creation timestamp",
    )
    updated_at: Optional[datetime] = Field(
        default=None,
        description="Last update timestamp",
    )

    class Config:
        """Pydantic configuration."""

        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v),
        }

    @validator("id", pre=True, always=True)
    def ensure_id(cls, v: Optional[str]) -> str:
        """Ensure ID is always set."""
        if v is None:
            return f"urn:growth:srbm:{uuid4()}"
        return v

    @validator("updated_at", pre=True, always=True)
    def set_updated_at(cls, v: Optional[datetime]) -> datetime:
        """Set updated_at to current time if not provided."""
        if v is None:
            return datetime.utcnow()
        return v


class SpatialEntity(BaseSchema):
    """Base class for spatial entities with geometry."""

    geometry: Optional[Dict[str, Any]] = Field(
        default=None,
        description="GeoJSON geometry object",
    )
    properties: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional properties",
    )

    class Config:
        """Pydantic configuration for spatial entities."""

        schema_extra = {
            "example": {
                "id": "urn:growth:srbm:land-unit:12345",
                "type": "sosa:FeatureOfInterest",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [0.0, 0.0],
                            [1.0, 0.0],
                            [1.0, 1.0],
                            [0.0, 1.0],
                            [0.0, 0.0],
                        ]
                    ],
                },
                "properties": {
                    "area_ha": 100.0,
                    "soil_type": "clay",
                },
            }
        }

    def to_geojson(self) -> Dict[str, Any]:
        """Convert to GeoJSON format."""
        return {
            "type": "Feature",
            "id": self.id,
            "geometry": self.geometry,
            "properties": {
                **(self.properties or {}),
                "type": self.type,
                "created_at": self.created_at.isoformat(),
                "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            },
        }

    @classmethod
    def from_geojson(cls, data: Dict[str, Any]) -> "SpatialEntity":
        """Create from GeoJSON format."""
        properties = data.get("properties", {})
        return cls(
            id=data.get("id"),
            type=properties.get("type"),
            geometry=data.get("geometry"),
            properties={k: v for k, v in properties.items() if k not in ["type", "created_at", "updated_at"]},
            created_at=datetime.fromisoformat(properties.get("created_at", datetime.utcnow().isoformat())),
            updated_at=datetime.fromisoformat(properties["updated_at"]) if properties.get("updated_at") else None,
        )


class TemporalEntity(BaseSchema):
    """Base class for temporal entities."""

    valid_from: datetime = Field(
        default_factory=datetime.utcnow,
        description="Start of validity period",
    )
    valid_until: Optional[datetime] = Field(
        default=None,
        description="End of validity period",
    )

    class Config:
        """Pydantic configuration for temporal entities."""

        schema_extra = {
            "example": {
                "id": "urn:growth:srbm:observation:12345",
                "type": "sosa:Observation",
                "valid_from": "2025-01-15T10:30:00Z",
                "valid_until": "2025-01-15T11:30:00Z",
            }
        }

    @property
    def is_valid(self) -> bool:
        """Check if the entity is currently valid."""
        now = datetime.utcnow()
        if self.valid_until is None:
            return now >= self.valid_from
        return self.valid_from <= now <= self.valid_until

    @property
    def duration(self) -> Optional[float]:
        """Get duration in seconds if valid_until is set."""
        if self.valid_until is None:
            return None
        return (self.valid_until - self.valid_from).total_seconds()
