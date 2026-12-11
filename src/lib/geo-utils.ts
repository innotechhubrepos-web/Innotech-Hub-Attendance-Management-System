                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    /**
 * Geographic utility functions for boundary capture and conversion
 */

import type { Corner, CoordinateValidationResult } from '@/types/geo'
import type { GeoJSONPolygon } from '@/types/event'

/**
 * Validate a latitude value
 */
export function isValidLatitude(lat: number): boolean {
  return typeof lat === 'number' && !isNaN(lat) && lat >= -90 && lat <= 90
}

/**
 * Validate a longitude value
 */
export function isValidLongitude(lng: number): boolean {
  return typeof lng === 'number' && !isNaN(lng) && lng >= -180 && lng <= 180
}

/**
 * Validate a complete coordinate pair
 */
export function isValidCoordinate(lat: number, lng: number): CoordinateValidationResult {
  if (!isValidLatitude(lat)) {
    return { valid: false, error: 'Latitude must be between -90 and 90' }
  }
  if (!isValidLongitude(lng)) {
    return { valid: false, error: 'Longitude must be between -180 and 180' }
  }
  return { valid: true }
}

/**
 * Check if two corners have the same coordinates (within tolerance)
 */
export function areCornersEqual(c1: Corner, c2: Corner, tolerance = 0.000001): boolean {
  return Math.abs(c1.lat - c2.lat) < tolerance && Math.abs(c1.lng - c2.lng) < tolerance
}

/**
 * Check for duplicate corners in an array
 */
export function hasDuplicateCorners(corners: Corner[]): boolean {
  for (let i = 0; i < corners.length; i++) {
    for (let j = i + 1; j < corners.length; j++) {
      if (areCornersEqual(corners[i], corners[j])) {
        return true
      }
    }
  }
  return false
}

/**
 * Convert corner points to GeoJSON Polygon format
 * GeoJSON uses [lng, lat] order (not [lat, lng])
 * The first and last coordinate must be identical to close the polygon
 */
export function cornersToGeoJSON(corners: Corner[]): GeoJSONPolygon {
  if (corners.length < 3) {
    throw new Error('At least 3 corners are required to form a polygon')
  }

  // Convert to GeoJSON coordinate format [lng, lat]
  const coordinates = corners.map((corner) => [corner.lng, corner.lat])

  // Close the polygon by adding the first point at the end
  const firstPoint = coordinates[0]
  coordinates.push([firstPoint[0], firstPoint[1]])

  return {
    type: 'Polygon' as const,
    coordinates: [coordinates],
  }
}

/**
 * Parse GeoJSON Polygon back to corner points for editing
 * Removes the duplicate closing point
 */
export function geoJSONToCorners(geoJson: GeoJSONPolygon): Corner[] {
  if (!geoJson || geoJson.type !== 'Polygon') {
    throw new Error('Invalid GeoJSON Polygon')
  }

  const coordinates = geoJson.coordinates[0]
  if (!Array.isArray(coordinates) || coordinates.length < 4) {
    throw new Error('GeoJSON Polygon must have at least 4 coordinates (including closing point)')
  }

  // Remove the last coordinate (closing point) and convert [lng, lat] to Corner objects
  return coordinates.slice(0, -1).map((coord) => ({
    lng: coord[0],
    lat: coord[1],
  }))
}

/**
 * Reorder polygon points by angle from centroid to form a valid non-self-intersecting polygon.
 * Uses centroid-based angular sorting to arrange points in counter-clockwise order.
 */
export function reorderPolygonPoints(corners: Corner[]): Corner[] {
  if (corners.length < 3) return corners

  // Calculate centroid
  const centroid = {
    lat: corners.reduce((sum, c) => sum + c.lat, 0) / corners.length,
    lng: corners.reduce((sum, c) => sum + c.lng, 0) / corners.length,
  }

  // Sort corners by angle from centroid
  const sorted = [...corners].sort((a, b) => {
    const angleA = Math.atan2(a.lat - centroid.lat, a.lng - centroid.lng)
    const angleB = Math.atan2(b.lat - centroid.lat, b.lng - centroid.lng)
    return angleA - angleB
  })

  return sorted
}

/**
 * Check if a polygon is self-intersecting using a simple algorithm
 * This is a basic check - more sophisticated algorithms exist for production
 */
export function isPolygonSelfIntersecting(corners: Corner[]): boolean {
  if (corners.length < 4) return false

  // Check each edge against every other non-adjacent edge
  for (let i = 0; i < corners.length; i++) {
    const edge1Start = corners[i]
    const edge1End = corners[(i + 1) % corners.length]

    for (let j = i + 2; j < corners.length; j++) {
      // Skip adjacent edges and the closing edge
      if (j === corners.length - 1 && i === 0) continue

      const edge2Start = corners[j]
      const edge2End = corners[(j + 1) % corners.length]

      if (doEdgesIntersect(edge1Start, edge1End, edge2Start, edge2End)) {
        return true
      }
    }
  }

  return false
}

/**
 * Check if two line segments intersect
 */
function doEdgesIntersect(a1: Corner, a2: Corner, b1: Corner, b2: Corner): boolean {
  const ccw = (A: Corner, B: Corner, C: Corner) => {
    return (C.lat - A.lat) * (B.lng - A.lng) > (B.lat - A.lat) * (C.lng - A.lng)
  }

  return ccw(a1, b1, b2) !== ccw(a2, b1, b2) && ccw(a1, a2, b1) !== ccw(a1, a2, b2)
}

/**
 * Validate a complete polygon
 * Automatically reorders points if they appear to be in wrong order
 */
export function validatePolygon(
  corners: Corner[]
): { valid: true; reordered?: Corner[] } | { valid: false; error: string } {
  if (corners.length < 3) {
    return { valid: false, error: 'At least 3 corners are required' }
  }

  if (corners.length > 100) {
    return { valid: false, error: 'Maximum 100 corners allowed' }
  }

  // Validate each corner
  for (let i = 0; i < corners.length; i++) {
    const validation = isValidCoordinate(corners[i].lat, corners[i].lng)
    if (!validation.valid) {
      return { valid: false, error: `Corner ${i + 1}: ${validation.error}` }
    }
  }

  // Check for duplicates
  if (hasDuplicateCorners(corners)) {
    return { valid: false, error: 'Duplicate corners found. Each corner must be unique.' }
  }

  // Check for self-intersection with original order
  if (isPolygonSelfIntersecting(corners)) {
    // Try reordering points by angle from centroid
    const reordered = reorderPolygonPoints(corners)
    
    // Check if reordered points form a valid polygon
    if (!isPolygonSelfIntersecting(reordered)) {
      return { valid: true, reordered }
    }
    
    // If still intersecting after reordering, it's a genuinely invalid polygon
    return { valid: false, error: 'Polygon cannot intersect itself' }
  }

  return { valid: true }
}

/**
 * Calculate the area of a polygon (for validation/display)
 * Returns area in square meters (approximate)
 */
export function calculatePolygonArea(corners: Corner[]): number {
  if (corners.length < 3) return 0

  // Using the Shoelace formula with Earth radius approximation
  const EARTH_RADIUS = 6371000 // meters
  let area = 0

  for (let i = 0; i < corners.length; i++) {
    const j = (i + 1) % corners.length
    const lat1 = (corners[i].lat * Math.PI) / 180
    const lat2 = (corners[j].lat * Math.PI) / 180
    const lng1 = (corners[i].lng * Math.PI) / 180
    const lng2 = (corners[j].lng * Math.PI) / 180

    const contribution = (lng2 - lng1) * (2 + Math.sin(lat1) + Math.sin(lat2))
    area += contribution
  }

  area = Math.abs((area * EARTH_RADIUS * EARTH_RADIUS) / 2)

  return area
}

/**
 * Format area for display (converts to appropriate unit)
 */
export function formatArea(areaInSquareMeters: number): string {
  if (areaInSquareMeters < 10000) {
    return `${Math.round(areaInSquareMeters)} m²`
  }
  const areaInHectares = areaInSquareMeters / 10000
  if (areaInHectares < 100) {
    return `${areaInHectares.toFixed(2)} hectares`
  }
  const areaInSqKm = areaInSquareMeters / 1000000
  return `${areaInSqKm.toFixed(2)} km²`
}

/**
 * Determine whether a point lies inside a polygon using the ray-casting algorithm.
 * Expects polygon corners in order [{lat, lng}, ...].
 */
export function isPointInPolygon(lat: number, lng: number, corners: { lat: number; lng: number }[]): boolean {
  if (corners.length < 3) return false

  let inside = false
  for (let i = 0, j = corners.length - 1; i < corners.length; j = i++) {
    const xi = corners[i].lng
    const yi = corners[i].lat
    const xj = corners[j].lng
    const yj = corners[j].lat

    const intersect = ((yi > lat) !== (yj > lat)) && (lng < ((xj - xi) * (lat - yi)) / (yj - yi + 0.0) + xi)
    if (intersect) inside = !inside
  }

  return inside
}
