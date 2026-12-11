"""
Boundary validation and point-in-polygon detection service.
Supports GEOJSON and CAPTURED_POINTS boundary types.
NO RADIUS support - radius has been removed from the system.
"""

from typing import List, Dict, Any
from shapely.geometry import shape, Point, Polygon
from fastapi import HTTPException


def validate_geojson(geojson_data: dict) -> bool:
    """
    Validate GeoJSON Polygon structure.
    
    Args:
        geojson_data: GeoJSON object with type and coordinates
        
    Returns:
        True if valid
        
    Raises:
        HTTPException: If validation fails
    """
    try:
        # Check type
        if geojson_data.get("type") != "Polygon":
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "INVALID_BOUNDARY",
                    "message": "GeoJSON type must be 'Polygon'"
                }
            )
        
        # Check coordinates exist
        coordinates = geojson_data.get("coordinates")
        if not coordinates or not isinstance(coordinates, list):
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "INVALID_BOUNDARY",
                    "message": "GeoJSON must have coordinates array"
                }
            )
        
        # Validate with shapely (will raise if invalid)
        polygon = shape(geojson_data)
        
        # Check if valid polygon
        if not polygon.is_valid:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "INVALID_BOUNDARY",
                    "message": f"Invalid GeoJSON polygon: {polygon.is_valid}"
                }
            )
        
        return True
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_BOUNDARY",
                "message": f"GeoJSON validation error: {str(e)}"
            }
        )


def validate_captured_points(points: List[Dict[str, float]]) -> bool:
    """
    Validate captured GPS points.
    
    Args:
        points: List of point dicts with latitude/longitude
        
    Returns:
        True if valid
        
    Raises:
        HTTPException: If validation fails
    """
    if not points or len(points) < 3:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_BOUNDARY",
                "message": "At least 3 GPS points required to form a boundary"
            }
        )
    
    # Validate each point
    for i, point in enumerate(points):
        if "latitude" not in point or "longitude" not in point:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "INVALID_BOUNDARY",
                    "message": f"Point {i} missing latitude or longitude"
                }
            )
        
        lat = point["latitude"]
        lng = point["longitude"]
        
        if not (-90 <= lat <= 90):
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "INVALID_BOUNDARY",
                    "message": f"Point {i} latitude must be between -90 and 90, got {lat}"
                }
            )
        
        if not (-180 <= lng <= 180):
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "INVALID_BOUNDARY",
                    "message": f"Point {i} longitude must be between -180 and 180, got {lng}"
                }
            )
    
    return True


def convert_captured_points_to_geojson(points: List[Dict[str, float]]) -> dict:
    """
    Convert captured GPS points to GeoJSON Polygon.
    
    Args:
        points: List of point dicts with latitude/longitude
        
    Returns:
        GeoJSON Polygon object
    """
    # Convert to GeoJSON coordinates (lng, lat order)
    coordinates = [[p["longitude"], p["latitude"]] for p in points]
    
    # Close the ring (first point = last point)
    if coordinates[0] != coordinates[-1]:
        coordinates.append(coordinates[0])
    
    return {
        "type": "Polygon",
        "coordinates": [coordinates]  # Exterior ring
    }


def point_in_geojson(lat: float, lng: float, geojson_data: dict) -> bool:
    """
    Check if a point is inside a GeoJSON polygon using shapely.
    
    Args:
        lat: Latitude in decimal degrees
        lng: Longitude in decimal degrees
        geojson_data: GeoJSON Polygon object
        
    Returns:
        True if point is inside polygon, False otherwise
    """
    try:
        # Create shapely polygon from GeoJSON
        polygon = shape(geojson_data)
        
        # Create point (shapely uses lng, lat order)
        point = Point(lng, lat)
        
        # Check if point is inside polygon
        return polygon.contains(point)
        
    except Exception as e:
        # If any error occurs, treat as outside for safety
        print(f"Error in point_in_geojson: {e}")
        return False


def point_in_captured_points(lat: float, lng: float, points: List[Dict[str, float]]) -> bool:
    """
    Check if a point is inside a polygon formed by captured GPS points.
    
    Args:
        lat: Latitude in decimal degrees
        lng: Longitude in decimal degrees
        points: List of point dicts with latitude/longitude
        
    Returns:
        True if point is inside polygon, False otherwise
    """
    try:
        # Convert points to coordinates (lng, lat order for shapely)
        coordinates = [(p["longitude"], p["latitude"]) for p in points]
        
        # Create polygon
        polygon = Polygon(coordinates)
        
        # Create point
        point = Point(lng, lat)
        
        # Check if point is inside polygon
        return polygon.contains(point)
        
    except Exception as e:
        # If any error occurs, treat as outside for safety
        print(f"Error in point_in_captured_points: {e}")
        return False


def calculate_distance_to_boundary(lat: float, lng: float, geojson_data: dict) -> float:
    """
    Calculate distance from a point to the nearest point on the boundary polygon.
    Uses geodesic distance (Haversine) for accurate geographic distance.
    
    Args:
        lat: Latitude in decimal degrees
        lng: Longitude in decimal degrees
        geojson_data: GeoJSON Polygon object
        
    Returns:
        Distance in meters to the nearest point on the boundary
    """
    from math import radians, sin, cos, sqrt, atan2
    
    def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """Calculate Haversine distance between two points in meters."""
        R = 6371000  # Earth radius in meters
        
        phi1 = radians(lat1)
        phi2 = radians(lat2)
        delta_phi = radians(lat2 - lat1)
        delta_lambda = radians(lng2 - lng1)
        
        a = sin(delta_phi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(delta_lambda / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))
        
        return R * c
    
    try:
        # Create shapely polygon from GeoJSON
        polygon = shape(geojson_data)
        
        # Create point (shapely uses lng, lat order)
        point = Point(lng, lat)
        
        # If point is inside, distance to boundary is from point to exterior
        # If point is outside, distance is also from point to exterior
        # Get the exterior boundary
        boundary = polygon.exterior
        
        # Find nearest point on boundary
        nearest_point = boundary.interpolate(boundary.project(point))
        
        # Calculate haversine distance
        distance = haversine(lat, lng, nearest_point.y, nearest_point.x)
        
        return distance
        
    except Exception as e:
        print(f"Error calculating distance to boundary: {e}")
        # Return 0 if calculation fails (point assumed at boundary)
        return 0.0
