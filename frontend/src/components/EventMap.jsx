import { useEffect } from 'react'
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from 'react-leaflet'
import { useNavigate } from 'react-router-dom'
import { ExternalLink } from 'lucide-react'
import 'leaflet/dist/leaflet.css'

const EVENT_COLORS = {
  hurricane: '#ef4444',     // red
  wildfire: '#f97316',      // orange
  earthquake: '#f59e0b',    // amber
  flood: '#3b82f6',         // blue
  winter_storm: '#06b6d4',  // cyan
  tornado: '#a855f7',       // purple
}

const EVENT_LABELS = {
  hurricane: 'Hurricane',
  wildfire: 'Wildfire',
  earthquake: 'Earthquake',
  flood: 'Flood',
  winter_storm: 'Winter Storm',
  tornado: 'Tornado',
}

const DEFAULT_CENTER = [39.8283, -98.5795] // Center of continental US
const DEFAULT_ZOOM = 4

/**
 * Auto-fit the map bounds to the event markers when events change.
 */
function FitBounds({ events }) {
  const map = useMap()

  useEffect(() => {
    if (!events || events.length === 0) return

    const bounds = events
      .filter((e) => e.lat != null && e.lon != null)
      .map((e) => [e.lat, e.lon])

    if (bounds.length > 0) {
      map.fitBounds(bounds, { padding: [40, 40], maxZoom: 7 })
    }
  }, [events, map])

  return null
}

/**
 * Single event marker on the map.
 */
function EventMarker({ event }) {
  const navigate = useNavigate()
  const color = EVENT_COLORS[event.event_type] || '#9ca3af'
  const label = EVENT_LABELS[event.event_type] || event.event_type

  // Radius scales with severity (5-15 range)
  const radius = event.severity ? Math.max(5, Math.min(15, event.severity * 1.5)) : 8

  return (
    <CircleMarker
      center={[event.lat, event.lon]}
      radius={radius}
      pathOptions={{
        color: color,
        fillColor: color,
        fillOpacity: 0.35,
        weight: 2,
        opacity: 0.8,
      }}
    >
      <Popup className="recon-popup">
        <div className="min-w-[200px] bg-navy-800 text-gray-100 rounded-lg p-3 -m-[14px] -mt-[10px]">
          <div className="flex items-center gap-2 mb-2">
            <span
              className="w-3 h-3 rounded-full flex-shrink-0"
              style={{ backgroundColor: color }}
            />
            <span className="text-xs font-medium uppercase tracking-wide text-gray-400">
              {label}
            </span>
          </div>

          <h3 className="text-sm font-semibold text-gray-100 mb-1 leading-tight">
            {event.title}
          </h3>

          <div className="flex items-center justify-between text-xs text-gray-400 mb-3">
            <span>{event.state}</span>
            {event.severity != null && (
              <span>
                Severity:{' '}
                <span className="font-semibold text-gray-200">{event.severity}/10</span>
              </span>
            )}
          </div>

          {/* Severity bar */}
          {event.severity != null && (
            <div className="w-full h-1.5 bg-navy-600 rounded-full mb-3 overflow-hidden">
              <div
                className="h-full rounded-full transition-all duration-300"
                style={{
                  width: `${(event.severity / 10) * 100}%`,
                  backgroundColor: color,
                }}
              />
            </div>
          )}

          <button
            onClick={() => navigate(`/events/${event.id}`)}
            className="w-full flex items-center justify-center gap-1.5 text-xs font-medium text-[#CC0000] hover:text-red-300 transition-colors py-1"
          >
            View Details <ExternalLink className="w-3 h-3" />
          </button>
        </div>
      </Popup>
    </CircleMarker>
  )
}

export default function EventMap({ events = [] }) {
  return (
    <div className="card p-0 overflow-hidden relative">
      {/* Legend */}
      <div className="absolute top-3 right-3 z-[1000] bg-navy-800/90 backdrop-blur-sm border border-navy-600 rounded-lg p-3">
        <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
          Event Types
        </p>
        <div className="space-y-1.5">
          {Object.entries(EVENT_COLORS).map(([type, color]) => (
            <div key={type} className="flex items-center gap-2">
              <span
                className="w-2.5 h-2.5 rounded-full flex-shrink-0"
                style={{ backgroundColor: color }}
              />
              <span className="text-xs text-gray-300">
                {EVENT_LABELS[type] || type}
              </span>
            </div>
          ))}
        </div>
      </div>

      <MapContainer
        center={DEFAULT_CENTER}
        zoom={DEFAULT_ZOOM}
        className="w-full h-[400px] sm:h-[500px] lg:h-[600px] z-0"
        zoomControl={false}
        attributionControl={false}
      >
        <TileLayer
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>'
        />

        <FitBounds events={events} />

        {events
          .filter((e) => e.lat != null && e.lon != null)
          .map((event) => (
            <EventMarker key={event.id} event={event} />
          ))}
      </MapContainer>

      {/* Empty state */}
      {events.length === 0 && (
        <div className="absolute inset-0 flex items-center justify-center bg-navy-800/70 z-[500]">
          <p className="text-gray-500 text-sm">No active events to display</p>
        </div>
      )}
    </div>
  )
}
