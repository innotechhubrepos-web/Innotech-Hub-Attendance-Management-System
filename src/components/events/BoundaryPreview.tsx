import { useMemo } from 'react'
import { MapContainer, Polygon, TileLayer } from 'react-leaflet'
import { MapPin } from 'lucide-react'
import 'leaflet/dist/leaflet.css'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { describeBoundary } from '@/lib/event-detail-utils'
import { formatArea } from '@/lib/geo-utils'
import type { BoundaryType, EventBoundary } from '@/types/event'

/**
 * Read-only visualisation of a stored event boundary.
 *
 * The create form renders an editable map (BoundaryCapture); this is its
 * display-only counterpart for the detail page, where the boundary was
 * previously reduced to the single word "GEOJSON". Seeing the actual polygon is
 * what lets an administrator confirm the venue was captured correctly — every
 * check-in is validated against it.
 */
export interface BoundaryPreviewProps {
  boundary: EventBoundary | undefined
  boundaryType: BoundaryType
}

/** Fallback map centre when the boundary cannot be interpreted. */
const FALLBACK_CENTER: [number, number] = [12.9716, 77.5946]

export function BoundaryPreview({ boundary, boundaryType }: BoundaryPreviewProps) {
  const { corners, cornerCount, areaSquareMeters, canRender } = useMemo(
    () => describeBoundary(boundary),
    [boundary],
  )

  const center: [number, number] = corners.length > 0
    ? [corners[0].lat, corners[0].lng]
    : FALLBACK_CENTER

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          <MapPin className="h-5 w-5" aria-hidden="true" />
          Attendance boundary
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <dl className="grid grid-cols-3 gap-3">
          <div>
            <dt className="text-xs text-muted-foreground">Type</dt>
            <dd className="font-medium">{boundaryType}</dd>
          </div>
          <div>
            <dt className="text-xs text-muted-foreground">Corners</dt>
            <dd className="font-medium">{cornerCount || '—'}</dd>
          </div>
          <div>
            <dt className="text-xs text-muted-foreground">Approx. area</dt>
            <dd className="font-medium">
              {areaSquareMeters > 0 ? formatArea(areaSquareMeters) : '—'}
            </dd>
          </div>
        </dl>

        {canRender ? (
          <div className="h-64 overflow-hidden rounded-lg border">
            <MapContainer
              center={center}
              zoom={16}
              style={{ height: '100%', width: '100%' }}
              // Read-only: the contract exposes no update endpoint, so scroll
              // hijacking would cost more than it gives.
              scrollWheelZoom={false}
              doubleClickZoom={false}
            >
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              <Polygon
                positions={corners.map((c) => [c.lat, c.lng])}
                pathOptions={{ color: '#3b82f6', fillColor: '#3b82f6', fillOpacity: 0.2 }}
              />
            </MapContainer>
          </div>
        ) : (
          <p className="rounded-lg border border-dashed p-4 text-center text-xs text-muted-foreground">
            {cornerCount === 0
              ? 'The stored boundary could not be displayed as a map.'
              : 'At least three corners are needed to draw the boundary.'}
          </p>
        )}

        <p className="text-xs text-muted-foreground">
          Check-ins are validated against this boundary by the backend.
        </p>
      </CardContent>
    </Card>
  )
}
