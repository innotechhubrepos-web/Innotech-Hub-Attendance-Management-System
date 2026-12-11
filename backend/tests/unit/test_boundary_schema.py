"""Unit tests for app/schemas/boundary.py - Pydantic schema validation."""

import pytest
from pydantic import ValidationError
from app.schemas.boundary import CapturedPoint, GeoJSONPolygon, CapturedPointsBoundary


# ============================================================================
# CapturedPoint Tests
# ============================================================================

class TestCapturedPoint:
    """Test CapturedPoint schema validation."""
    
    def test_captured_point_valid(self):
        """Test valid captured point."""
        point = CapturedPoint(latitude=40.7128, longitude=-74.0060)
        assert point.latitude == 40.7128
        assert point.longitude == -74.0060
    
    def test_captured_point_edge_latitude_min(self):
        """Test captured point at minimum latitude boundary."""
        point = CapturedPoint(latitude=-90.0, longitude=0.0)
        assert point.latitude == -90.0
    
    def test_captured_point_edge_latitude_max(self):
        """Test captured point at maximum latitude boundary."""
        point = CapturedPoint(latitude=90.0, longitude=0.0)
        assert point.latitude == 90.0
    
    def test_captured_point_edge_longitude_min(self):
        """Test captured point at minimum longitude boundary."""
        point = CapturedPoint(latitude=0.0, longitude=-180.0)
        assert point.longitude == -180.0
    
    def test_captured_point_edge_longitude_max(self):
        """Test captured point at maximum longitude boundary."""
        point = CapturedPoint(latitude=0.0, longitude=180.0)
        assert point.longitude == 180.0
    
    def test_captured_point_latitude_exceeds_max(self):
        """Test captured point with latitude exceeding max."""
        with pytest.raises(ValidationError):
            CapturedPoint(latitude=91.0, longitude=0.0)
    
    def test_captured_point_latitude_below_min(self):
        """Test captured point with latitude below minimum."""
        with pytest.raises(ValidationError):
            CapturedPoint(latitude=-91.0, longitude=0.0)
    
    def test_captured_point_longitude_exceeds_max(self):
        """Test captured point with longitude exceeding max."""
        with pytest.raises(ValidationError):
            CapturedPoint(latitude=0.0, longitude=181.0)
    
    def test_captured_point_longitude_below_min(self):
        """Test captured point with longitude below minimum."""
        with pytest.raises(ValidationError):
            CapturedPoint(latitude=0.0, longitude=-181.0)
    
    def test_captured_point_missing_latitude(self):
        """Test captured point missing latitude field."""
        with pytest.raises(ValidationError):
            CapturedPoint(longitude=0.0)
    
    def test_captured_point_missing_longitude(self):
        """Test captured point missing longitude field."""
        with pytest.raises(ValidationError):
            CapturedPoint(latitude=0.0)


# ============================================================================
# GeoJSONPolygon Tests
# ============================================================================

class TestGeoJSONPolygon:
    """Test GeoJSONPolygon schema validation."""
    
    def test_geojson_polygon_valid_simple(self):
        """Test valid simple GeoJSON polygon."""
        polygon = GeoJSONPolygon(
            type="Polygon",
            coordinates=[[
                [0.0, 0.0],
                [1.0, 0.0],
                [1.0, 1.0],
                [0.0, 0.0]
            ]]
        )
        assert polygon.type == "Polygon"
        assert len(polygon.coordinates) == 1
        assert len(polygon.coordinates[0]) == 4
    
    def test_geojson_polygon_valid_with_hole(self):
        """Test valid GeoJSON polygon with hole."""
        polygon = GeoJSONPolygon(
            type="Polygon",
            coordinates=[[
                [0.0, 0.0],
                [10.0, 0.0],
                [10.0, 10.0],
                [0.0, 0.0]
            ], [
                [2.0, 2.0],
                [4.0, 2.0],
                [4.0, 4.0],
                [2.0, 2.0]
            ]]
        )
        assert len(polygon.coordinates) == 2
    
    def test_geojson_polygon_empty_coordinates(self):
        """Test GeoJSON polygon with empty coordinates."""
        with pytest.raises(ValidationError):
            GeoJSONPolygon(type="Polygon", coordinates=[])
    
    def test_geojson_polygon_insufficient_points(self):
        """Test GeoJSON polygon with insufficient points in ring."""
        with pytest.raises(ValidationError):
            GeoJSONPolygon(
                type="Polygon",
                coordinates=[[
                    [0.0, 0.0],
                    [1.0, 0.0]
                ]]
            )
    
    def test_geojson_polygon_unclosed_ring(self):
        """Test GeoJSON polygon with unclosed ring."""
        with pytest.raises(ValidationError):
            GeoJSONPolygon(
                type="Polygon",
                coordinates=[[
                    [0.0, 0.0],
                    [1.0, 0.0],
                    [1.0, 1.0],
                    [0.0, 1.0]
                ]]
            )
    
    def test_geojson_polygon_invalid_type(self):
        """Test GeoJSON polygon with invalid type."""
        with pytest.raises(ValidationError):
            GeoJSONPolygon(
                type="LineString",
                coordinates=[[
                    [0.0, 0.0],
                    [1.0, 0.0],
                    [1.0, 1.0],
                    [0.0, 0.0]
                ]]
            )
    
    def test_geojson_polygon_longitude_out_of_range(self):
        """Test GeoJSON polygon with out-of-range longitude."""
        with pytest.raises(ValidationError):
            GeoJSONPolygon(
                type="Polygon",
                coordinates=[[
                    [181.0, 0.0],
                    [1.0, 0.0],
                    [1.0, 1.0],
                    [181.0, 0.0]
                ]]
            )
    
    def test_geojson_polygon_latitude_out_of_range(self):
        """Test GeoJSON polygon with out-of-range latitude."""
        with pytest.raises(ValidationError):
            GeoJSONPolygon(
                type="Polygon",
                coordinates=[[
                    [0.0, 91.0],
                    [1.0, 0.0],
                    [1.0, 1.0],
                    [0.0, 91.0]
                ]]
            )
    
    def test_geojson_polygon_incomplete_coordinate(self):
        """Test GeoJSON polygon with incomplete coordinate (closes ring)."""
        # A single [0.0] becomes first/last coordinate, ring is "closed" but validation fails on point count
        with pytest.raises(ValidationError):
            GeoJSONPolygon(
                type="Polygon",
                coordinates=[[
                    [0.0],
                    [1.0, 0.0],
                    [1.0, 1.0],
                    [0.0]
                ]]
            )
    
    def test_geojson_polygon_edge_coordinates(self):
        """Test GeoJSON polygon with edge case coordinates."""
        polygon = GeoJSONPolygon(
            type="Polygon",
            coordinates=[[
                [-180.0, -90.0],
                [180.0, -90.0],
                [180.0, 90.0],
                [-180.0, -90.0]
            ]]
        )
        assert polygon.coordinates[0][0] == [-180.0, -90.0]
        assert polygon.coordinates[0][2] == [180.0, 90.0]


# ============================================================================
# CapturedPointsBoundary Tests
# ============================================================================

class TestCapturedPointsBoundary:
    """Test CapturedPointsBoundary schema validation."""
    
    def test_captured_points_boundary_valid_minimum(self):
        """Test valid boundary with minimum required points."""
        boundary = CapturedPointsBoundary(points=[
            CapturedPoint(latitude=0.0, longitude=0.0),
            CapturedPoint(latitude=1.0, longitude=0.0),
            CapturedPoint(latitude=1.0, longitude=1.0)
        ])
        assert len(boundary.points) == 3
    
    def test_captured_points_boundary_valid_multiple(self):
        """Test valid boundary with multiple points."""
        boundary = CapturedPointsBoundary(points=[
            CapturedPoint(latitude=0.0, longitude=0.0),
            CapturedPoint(latitude=1.0, longitude=0.0),
            CapturedPoint(latitude=1.0, longitude=1.0),
            CapturedPoint(latitude=0.0, longitude=1.0),
            CapturedPoint(latitude=-1.0, longitude=-1.0)
        ])
        assert len(boundary.points) == 5
    
    def test_captured_points_boundary_insufficient_points(self):
        """Test boundary with insufficient points."""
        with pytest.raises(ValidationError):
            CapturedPointsBoundary(points=[
                CapturedPoint(latitude=0.0, longitude=0.0),
                CapturedPoint(latitude=1.0, longitude=0.0)
            ])
    
    def test_captured_points_boundary_empty_points(self):
        """Test boundary with empty points list."""
        with pytest.raises(ValidationError):
            CapturedPointsBoundary(points=[])
    
    def test_captured_points_boundary_dict_input(self):
        """Test boundary with dict input (auto-conversion)."""
        boundary = CapturedPointsBoundary(points=[
            {"latitude": 0.0, "longitude": 0.0},
            {"latitude": 1.0, "longitude": 0.0},
            {"latitude": 1.0, "longitude": 1.0}
        ])
        assert len(boundary.points) == 3
        assert isinstance(boundary.points[0], CapturedPoint)
    
    def test_captured_points_boundary_invalid_point_in_list(self):
        """Test boundary with invalid point in list."""
        with pytest.raises(ValidationError):
            CapturedPointsBoundary(points=[
                CapturedPoint(latitude=0.0, longitude=0.0),
                CapturedPoint(latitude=91.0, longitude=0.0),  # Invalid latitude
                CapturedPoint(latitude=1.0, longitude=1.0)
            ])


# ============================================================================
# Integration Tests
# ============================================================================

class TestBoundarySchemaIntegration:
    """Integration tests for boundary schemas together."""
    
    def test_polygon_and_captured_points_both_valid(self):
        """Test that both polygon and captured points can be used independently."""
        polygon = GeoJSONPolygon(
            type="Polygon",
            coordinates=[[
                [0.0, 0.0],
                [1.0, 0.0],
                [1.0, 1.0],
                [0.0, 0.0]
            ]]
        )
        
        boundary = CapturedPointsBoundary(points=[
            CapturedPoint(latitude=0.0, longitude=0.0),
            CapturedPoint(latitude=1.0, longitude=0.0),
            CapturedPoint(latitude=1.0, longitude=1.0)
        ])
        
        assert polygon is not None
        assert boundary is not None
    
    def test_geojson_polygon_with_extra_coordinates(self):
        """Test GeoJSON polygon accepts coordinate pairs beyond required minimum."""
        polygon = GeoJSONPolygon(
            type="Polygon",
            coordinates=[[
                [0.0, 0.0],
                [1.0, 0.0],
                [1.0, 1.0],
                [0.5, 0.5],  # Additional intermediate point
                [0.0, 0.0]
            ]]
        )
        assert len(polygon.coordinates[0]) == 5
    
    def test_geojson_polygon_z_coordinates_ignored(self):
        """Test GeoJSON polygon with 3D coordinates (Z axis ignored)."""
        polygon = GeoJSONPolygon(
            type="Polygon",
            coordinates=[[
                [0.0, 0.0, 100.0],  # Z coordinate should be ignored
                [1.0, 0.0, 100.0],
                [1.0, 1.0, 100.0],
                [0.0, 0.0, 100.0]
            ]]
        )
        # Validation passes as long as first two coordinates are valid
        assert len(polygon.coordinates[0][0]) >= 2
