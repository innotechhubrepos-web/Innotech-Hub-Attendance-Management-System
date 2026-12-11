from pydantic import BaseModel, Field, field_validator
from typing import List, Literal


class CapturedPoint(BaseModel):
    """Single GPS point for captured boundary."""
    latitude: float = Field(..., ge=-90, le=90, description="Latitude in decimal degrees")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude in decimal degrees")


class GeoJSONCoordinate(BaseModel):
    """GeoJSON coordinate pair [longitude, latitude]."""
    pass  # Will be validated as List[List[List[float]]]


class GeoJSONPolygon(BaseModel):
    """GeoJSON Polygon structure."""
    type: Literal["Polygon"] = Field(..., description="Must be 'Polygon'")
    coordinates: List[List[List[float]]] = Field(..., description="Array of linear rings")
    
    @field_validator("coordinates", mode="after")
    @classmethod
    def validate_coordinates(cls, v):
        """Validate GeoJSON polygon coordinates."""
        if not v or len(v) == 0:
            raise ValueError("Polygon must have at least one ring")
        
        # First ring is exterior, rest are holes
        exterior_ring = v[0]
        if len(exterior_ring) < 4:
            raise ValueError("Polygon ring must have at least 4 coordinates")
        
        # First and last coordinates must be identical (closed ring)
        if exterior_ring[0] != exterior_ring[-1]:
            raise ValueError("Polygon ring must be closed (first and last coordinates must match)")
        
        # Validate each coordinate
        for ring in v:
            for coord in ring:
                if len(coord) < 2:
                    raise ValueError("Each coordinate must have at least [longitude, latitude]")
                lng, lat = coord[0], coord[1]
                if not (-180 <= lng <= 180):
                    raise ValueError(f"Longitude must be between -180 and 180, got {lng}")
                if not (-90 <= lat <= 90):
                    raise ValueError(f"Latitude must be between -90 and 90, got {lat}")
        
        return v


class CapturedPointsBoundary(BaseModel):
    """Captured GPS points boundary."""
    points: List[CapturedPoint] = Field(..., min_length=3, description="At least 3 GPS points required")
    
    @field_validator("points", mode="after")
    @classmethod
    def validate_points(cls, v):
        """Validate captured points."""
        if len(v) < 3:
            raise ValueError("At least 3 points required to form a boundary")
        return v
