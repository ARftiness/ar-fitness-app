import { useState, useMemo } from 'react'
import { Clock, MapPin, Filter, ChevronRight } from 'lucide-react'

const EVENT_TYPES = [
  { key: 'hurricane', label: 'Hurricane', colorClass: 'badge-hurricane' },
  { key: 'wildfire', label: 'Wildfire', colorClass: 'badge-wildfire' },
  { key: 'earthquake', label: 'Earthquake', colorClass: 'badge-earthquake' },
  { key: 'flood', label: 'Flood', colorClass: 'badge-flood' },
  { key: 'winter_storm', label: 'Winter Storm', colorClass: 'badge-winter_storm' },
  { key: 'tornado', label: 'Tornado', colorClass: 'badge-tornado' },
]

const SEVERITY_COLORS = {
  low: '#22c55e',       // 1-3
  moderate: '#eab308',  // 4-5
  high: '#f97316',      // 6-7
  critical: '#ef4444',  // 8-10
}

function getSeverityColor(severity) {
  if (severity <= 3) return SEVERITY_COLORS.low
  if (severity <= 5) return SEVERITY_COLORS.moderate
  if (severity <= 7) return SEVERITY_COLORS.high
  return SEVERITY_COLORS.critical
}

function getSeverityLabel(severity) {
  if (severity <= 3) return 'Low'
  if (severity <= 5) return 'Moderate'
  if (severity <= 7) return 'High'
  return 'Critical'
}

/**
 * Format a timestamp to relative time (e.g., "2h ago", "3d ago").
 */
function formatRelativeTime(timestamp) {
  if (!timestamp) return ''
  const now = new Date()
  const then = new Date(timestamp)
  const diffMs = now - then
  const diffMins = Math.floor(diffMs / 60000)
  const diffHours = Math.floor(diffMs / 3600000)
  const diffDays = Math.floor(diffMs / 86400000)

  if (diffMins < 1) return 'Just now'
  if (diffMins < 60) return `${diffMins}m ago`
  if (diffHours < 24) return `${diffHours}h ago`
  if (diffDays < 30) return `${diffDays}d ago`
  return then.toLocaleDateString()
}

function getEventLabel(eventType) {
  const found = EVENT_TYPES.find((t) => t.key === eventType)
  return found ? found.label : eventType
}

function getEventBadgeClass(eventType) {
  const found = EVENT_TYPES.find((t) => t.key === eventType)
  return found ? found.colorClass : 'bg-gray-700 text-gray-300 border border-gray-600'
}

export default function EventFeed({ events = [], onEventClick }) {
  const [activeFilters, setActiveFilters] = useState(new Set())
  const [showFilters, setShowFilters] = useState(false)

  const toggleFilter = (type) => {
    setActiveFilters((prev) => {
      const next = new Set(prev)
      if (next.has(type)) {
        next.delete(type)
      } else {
        next.add(type)
      }
      return next
    })
  }

  const clearFilters = () => setActiveFilters(new Set())

  const filteredEvents = useMemo(() => {
    if (activeFilters.size === 0) return events
    return events.filter((e) => activeFilters.has(e.event_type))
  }, [events, activeFilters])

  return (
    <div className="card flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <h2 className="card-header mb-0">Active Events</h2>
        <div className="flex items-center gap-2">
          {activeFilters.size > 0 && (
            <button
              onClick={clearFilters}
              className="text-xs text-gray-500 hover:text-gray-300 transition-colors"
            >
              Clear
            </button>
          )}
          <button
            onClick={() => setShowFilters(!showFilters)}
            className={`
              p-1.5 rounded-lg transition-colors
              ${showFilters ? 'bg-accent/15 text-[#CC0000]' : 'text-gray-400 hover:text-gray-200 hover:bg-navy-700'}
            `}
            aria-label="Toggle filters"
          >
            <Filter className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Filter chips */}
      {showFilters && (
        <div className="flex flex-wrap gap-2 mb-3 pb-3 border-b border-navy-600">
          {EVENT_TYPES.map(({ key, label, colorClass }) => {
            const isActive = activeFilters.has(key)
            return (
              <button
                key={key}
                onClick={() => toggleFilter(key)}
                className={`
                  badge cursor-pointer transition-all text-xs
                  ${isActive ? colorClass : 'bg-navy-700 text-gray-400 border border-navy-600 hover:border-gray-500'}
                `}
              >
                {label}
              </button>
            )
          })}
        </div>
      )}

      {/* Event count */}
      <p className="text-xs text-gray-500 mb-2">
        {filteredEvents.length} event{filteredEvents.length !== 1 ? 's' : ''}
        {activeFilters.size > 0 && ` (filtered from ${events.length})`}
      </p>

      {/* Scrollable event list */}
      <div className="flex-1 overflow-y-auto space-y-2 min-h-0 -mx-1 px-1">
        {filteredEvents.length === 0 && (
          <div className="flex items-center justify-center py-12 text-gray-500 text-sm">
            No events match the current filters
          </div>
        )}

        {filteredEvents.map((event) => {
          const severity = event.severity ?? 0
          const severityColor = getSeverityColor(severity)
          const severityLabel = getSeverityLabel(severity)

          return (
            <button
              key={event.id}
              onClick={() => onEventClick?.(event)}
              className="w-full text-left bg-navy-900/50 hover:bg-navy-700/60 border border-navy-600 hover:border-navy-600/80 rounded-lg p-3 transition-all group"
            >
              <div className="flex items-start justify-between gap-2 mb-2">
                {/* Event type badge */}
                <span className={`badge ${getEventBadgeClass(event.event_type)}`}>
                  {getEventLabel(event.event_type)}
                </span>

                {/* Relative time */}
                <span className="flex items-center gap-1 text-xs text-gray-500 flex-shrink-0">
                  <Clock className="w-3 h-3" />
                  {formatRelativeTime(event.time || event.updated_at || event.created_at)}
                </span>
              </div>

              {/* Title */}
              <h3 className="text-sm font-medium text-gray-200 mb-2 leading-snug group-hover:text-gray-100 transition-colors">
                {event.title}
              </h3>

              {/* Severity bar */}
              <div className="mb-2">
                <div className="flex items-center justify-between text-xs mb-1">
                  <span className="text-gray-500">Severity</span>
                  <span className="font-medium" style={{ color: severityColor }}>
                    {severity}/10 - {severityLabel}
                  </span>
                </div>
                <div className="w-full h-2 bg-navy-600 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-500"
                    style={{
                      width: `${(severity / 10) * 100}%`,
                      backgroundColor: severityColor,
                    }}
                  />
                </div>
              </div>

              {/* Footer: state + arrow */}
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-1 text-xs text-gray-500">
                  <MapPin className="w-3 h-3" />
                  {event.state}
                </span>
                <ChevronRight className="w-4 h-4 text-gray-600 group-hover:text-gray-400 transition-colors" />
              </div>
            </button>
          )
        })}
      </div>
    </div>
  )
}
