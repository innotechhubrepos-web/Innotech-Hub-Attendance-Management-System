import { describe, it, expect } from 'vitest'
import {
  isValidLatitude,
  isValidLongitude,
  isValidCoordinate,
  areCornersEqual,
  hasDuplicateCorners,
  cornersToGeoJSON,
  geoJSONToCorners,
  isPolygonSelfIntersecting,
  validatePolygon,
  calculatePolygonArea,
  formatArea,
} from './geo-utils'
import type { Corner } from '@/types/geo'

describe('geo-utils', () => {
  describe('isValidLatitude', () => {
    it('should accept valid latitudes', () => {
      expect(isValidLatitude(0)).toBe(true)
      expect(isValidLatitude(45)).toBe(true)
      expect(isValidLatitude(-45)).toBe(true)
      expect(isValidLatitude(90)).toBe(true)
      expect(isValidLatitude(-90)).toBe(true)
    })

    it('should reject invalid latitudes', () => {
      expect(isValidLatitude(91)).toBe(false)
      expect(isValidLatitude(-91)).toBe(false)
      expect(isValidLatitude(NaN)).toBe(false)
    })
  })

  describe('isValidLongitude', () => {
    it('should accept valid longitudes', () => {
      expect(isValidLongitude(0)).toBe(true)
      expect(isValidLongitude(90)).toBe(true)
      expect(isValidLongitude(-90)).toBe(true)
      expect(isValidLongitude(180)).toBe(true)
      expect(isValidLongitude(-180)).toBe(true)
    })

    it('should reject invalid longitudes', () => {
      expect(isValidLongitude(181)).toBe(false)
      expect(isValidLongitude(-181)).toBe(false)
      expect(isValidLongitude(NaN)).toBe(false)
    })
  })

  describe('isValidCoordinate', () => {
    it('should validate correct coordinates', () => {
      const result = isValidCoordinate(12.9716, 77.5946)
      expect(result.valid).toBe(true)
    })

    it('should reject invalid latitude', () => {
      const result = isValidCoordinate(91, 77.5946)
      expect(result.valid).toBe(false)
      if (!result.valid) {
        expect(result.error).toContain('Latitude')
      }
    })

    it('should reject invalid longitude', () => {
      const result = isValidCoordinate(12.9716, 181)
      expect(result.valid).toBe(false)
      if (!result.valid) {
        expect(result.error).toContain('Longitude')
      }
    })
  })

  describe('areCornersEqual', () => {
    it('should detect equal corners', () => {
      const c1: Corner = { lat: 12.9716, lng: 77.5946 }
      const c2: Corner = { lat: 12.9716, lng: 77.5946 }
      expect(areCornersEqual(c1, c2)).toBe(true)
    })

    it('should detect different corners', () => {
      const c1: Corner = { lat: 12.9716, lng: 77.5946 }
      const c2: Corner = { lat: 12.9717, lng: 77.5947 }
      expect(areCornersEqual(c1, c2)).toBe(false)
    })

    it('should handle tolerance', () => {
      const c1: Corner = { lat: 12.9716, lng: 77.5946 }
      const c2: Corner = { lat: 12.9716001, lng: 77.5946001 }
      expect(areCornersEqual(c1, c2, 0.001)).toBe(true)
    })
  })

  describe('hasDuplicateCorners', () => {
    it('should detect duplicates', () => {
      const corners: Corner[] = [
        { lat: 12.9716, lng: 77.5946 },
        { lat: 12.9717, lng: 77.5947 },
        { lat: 12.9716, lng: 77.5946 }, // duplicate
      ]
      expect(hasDuplicateCorners(corners)).toBe(true)
    })

    it('should return false for unique corners', () => {
      const corners: Corner[] = [
        { lat: 12.9716, lng: 77.5946 },
        { lat: 12.9717, lng: 77.5947 },
        { lat: 12.9718, lng: 77.5948 },
      ]
      expect(hasDuplicateCorners(corners)).toBe(false)
    })
  })

  describe('cornersToGeoJSON', () => {
    it('should convert corners to valid GeoJSON Polygon', () => {
      const corners: Corner[] = [
        { lat: 12.9716, lng: 77.5946 },
        { lat: 12.9717, lng: 77.5947 },
        { lat: 12.9718, lng: 77.5946 },
      ]

      const geoJson = cornersToGeoJSON(corners)

      expect(geoJson.type).toBe('Polygon')
      expect(geoJson.coordinates).toHaveLength(1)
      expect(geoJson.coordinates[0]).toHaveLength(4) // 3 corners + closing point
      // First and last points should be identical
      expect(geoJson.coordinates[0][0]).toEqual(geoJson.coordinates[0][3])
    })

    it('should use [lng, lat] order', () => {
      const corners: Corner[] = [
        { lat: 12.9716, lng: 77.5946 },
        { lat: 12.9717, lng: 77.5947 },
        { lat: 12.9718, lng: 77.5946 },
      ]

      const geoJson = cornersToGeoJSON(corners)
      const firstCoord = geoJson.coordinates[0][0]

      expect(firstCoord[0]).toBe(77.5946) // lng first
      expect(firstCoord[1]).toBe(12.9716) // lat second
    })

    it('should throw error for less than 3 corners', () => {
      const corners: Corner[] = [
        { lat: 12.9716, lng: 77.5946 },
        { lat: 12.9717, lng: 77.5947 },
      ]

      expect(() => cornersToGeoJSON(corners)).toThrow('At least 3 corners')
    })
  })

  describe('geoJSONToCorners', () => {
    it('should convert GeoJSON back to corners', () => {
      const geoJson = {
        type: 'Polygon' as const,
        coordinates: [
          [
            [77.5946, 12.9716],
            [77.5947, 12.9717],
            [77.5946, 12.9718],
            [77.5946, 12.9716], // closing point
          ],
        ],
      }

      const corners = geoJSONToCorners(geoJson)

      expect(corners).toHaveLength(3) // closing point removed
      expect(corners[0]).toEqual({ lat: 12.9716, lng: 77.5946 })
      expect(corners[1]).toEqual({ lat: 12.9717, lng: 77.5947 })
      expect(corners[2]).toEqual({ lat: 12.9718, lng: 77.5946 })
    })

    it('should throw error for invalid GeoJSON', () => {
      const invalid = {
        type: 'Point' as const,
        coordinates: [77.5946, 12.9716],
      }

      // @ts-expect-error - testing invalid input
      expect(() => geoJSONToCorners(invalid)).toThrow('Invalid GeoJSON Polygon')
    })

    it('should throw error for insufficient coordinates', () => {
      const invalid = {
        type: 'Polygon' as const,
        coordinates: [
          [
            [77.5946, 12.9716],
            [77.5947, 12.9717],
            [77.5946, 12.9716], // only 3 points including closing
          ],
        ],
      }

      expect(() => geoJSONToCorners(invalid)).toThrow('at least 4 coordinates')
    })
  })

  describe('cornersToGeoJSON -> geoJSONToCorners round trip', () => {
    it('should preserve corner data through round trip', () => {
      const original: Corner[] = [
        { lat: 12.9716, lng: 77.5946 },
        { lat: 12.9717, lng: 77.5947 },
        { lat: 12.9718, lng: 77.5946 },
        { lat: 12.9719, lng: 77.5945 },
      ]

      const geoJson = cornersToGeoJSON(original)
      const restored = geoJSONToCorners(geoJson)

      expect(restored).toHaveLength(original.length)
      restored.forEach((corner, i) => {
        expect(corner.lat).toBeCloseTo(original[i].lat, 6)
        expect(corner.lng).toBeCloseTo(original[i].lng, 6)
      })
    })
  })

  describe('isPolygonSelfIntersecting', () => {
    it('should detect self-intersecting polygon', () => {
      // Figure-8 shape
      const corners: Corner[] = [
        { lat: 0, lng: 0 },
        { lat: 1, lng: 1 },
        { lat: 1, lng: 0 },
        { lat: 0, lng: 1 },
      ]

      expect(isPolygonSelfIntersecting(corners)).toBe(true)
    })

    it('should return false for simple polygon', () => {
      // Square
      const corners: Corner[] = [
        { lat: 0, lng: 0 },
        { lat: 1, lng: 0 },
        { lat: 1, lng: 1 },
        { lat: 0, lng: 1 },
      ]

      expect(isPolygonSelfIntersecting(corners)).toBe(false)
    })

    it('should return false for triangles', () => {
      const corners: Corner[] = [
        { lat: 0, lng: 0 },
        { lat: 1, lng: 0 },
        { lat: 0.5, lng: 1 },
      ]

      expect(isPolygonSelfIntersecting(corners)).toBe(false)
    })
  })

  describe('validatePolygon', () => {
    it('should validate correct polygon', () => {
      const corners: Corner[] = [
        { lat: 12.9716, lng: 77.5946 },
        { lat: 12.9717, lng: 77.5947 },
        { lat: 12.9718, lng: 77.5946 },
      ]

      const result = validatePolygon(corners)
      expect(result.valid).toBe(true)
    })

    it('should reject less than 3 corners', () => {
      const corners: Corner[] = [
        { lat: 12.9716, lng: 77.5946 },
        { lat: 12.9717, lng: 77.5947 },
      ]

      const result = validatePolygon(corners)
      expect(result.valid).toBe(false)
      if (!result.valid) {
        expect(result.error).toContain('At least 3')
      }
    })

    it('should reject more than 100 corners', () => {
      const corners: Corner[] = Array.from({ length: 101 }, (_, i) => ({
        lat: i * 0.01,
        lng: i * 0.01,
      }))

      const result = validatePolygon(corners)
      expect(result.valid).toBe(false)
      if (!result.valid) {
        expect(result.error).toContain('Maximum 100')
      }
    })

    it('should reject invalid coordinates', () => {
      const corners: Corner[] = [
        { lat: 91, lng: 77.5946 }, // invalid lat
        { lat: 12.9717, lng: 77.5947 },
        { lat: 12.9718, lng: 77.5946 },
      ]

      const result = validatePolygon(corners)
      expect(result.valid).toBe(false)
      if (!result.valid) {
        expect(result.error).toContain('Corner 1')
      }
    })

    it('should reject duplicate corners', () => {
      const corners: Corner[] = [
        { lat: 12.9716, lng: 77.5946 },
        { lat: 12.9717, lng: 77.5947 },
        { lat: 12.9716, lng: 77.5946 }, // duplicate
      ]

      const result = validatePolygon(corners)
      expect(result.valid).toBe(false)
      if (!result.valid) {
        expect(result.error).toContain('Duplicate')
      }
    })

    it('should auto-reorder self-intersecting polygon into a valid polygon', () => {
      const corners: Corner[] = [
        { lat: 0, lng: 0 },
        { lat: 1, lng: 1 },
        { lat: 1, lng: 0 },
        { lat: 0, lng: 1 },
      ]

      const result = validatePolygon(corners)
      expect(result.valid).toBe(true)
      if (result.valid) {
        expect(result.reordered).toBeDefined()
      }
    })
  })

  describe('calculatePolygonArea', () => {
    it('should calculate area for square', () => {
      // Approximately 1km x 1km square
      const corners: Corner[] = [
        { lat: 12.971, lng: 77.594 },
        { lat: 12.98, lng: 77.594 },
        { lat: 12.98, lng: 77.604 },
        { lat: 12.971, lng: 77.604 },
      ]

      const area = calculatePolygonArea(corners)
      expect(area).toBeGreaterThan(0)
      expect(area).toBeLessThan(2000000) // Should be roughly 1 million m² give or take
    })

    it('should return 0 for less than 3 corners', () => {
      const corners: Corner[] = [
        { lat: 12.9716, lng: 77.5946 },
        { lat: 12.9717, lng: 77.5947 },
      ]

      expect(calculatePolygonArea(corners)).toBe(0)
    })
  })

  describe('formatArea', () => {
    it('should format small areas in m²', () => {
      expect(formatArea(5000)).toBe('5000 m²')
    })

    it('should format medium areas in hectares', () => {
      expect(formatArea(50000)).toBe('5.00 hectares')
    })

    it('should format large areas in km²', () => {
      expect(formatArea(5000000)).toBe('5.00 km²')
    })
  })
})
