import { useMemo } from 'react'
import { TrendingUp, Calendar, DollarSign, Target, Sparkles } from 'lucide-react'

/**
 * Format a number as compact USD currency (e.g., $1.2M, $450K).
 */
function formatCurrency(value) {
  if (value == null) return '--'
  if (value >= 1_000_000) return `$${(value / 1_000_000).toFixed(1)}M`
  if (value >= 1_000) return `$${(value / 1_000).toFixed(0)}K`
  return `$${value.toLocaleString()}`
}

/**
 * Format a date string to a short display format.
 */
function formatDate(dateStr) {
  if (!dateStr) return '--'
  const date = new Date(dateStr)
  return date.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

/**
 * Days until a given date from today.
 */
function daysUntil(dateStr) {
  if (!dateStr) return null
  const now = new Date()
  const target = new Date(dateStr)
  const diffMs = target - now
  return Math.ceil(diffMs / 86400000)
}

/**
 * Color for confidence level.
 */
function getConfidenceColor(confidence) {
  if (confidence >= 0.8) return { bar: 'bg-green-500', text: 'text-green-400' }
  if (confidence >= 0.6) return { bar: 'bg-yellow-500', text: 'text-yellow-400' }
  if (confidence >= 0.4) return { bar: 'bg-orange-500', text: 'text-orange-400' }
  return { bar: 'bg-red-500', text: 'text-red-400' }
}

function PredictionRow({ prediction }) {
  const confidence = prediction.confidence ?? 0
  const confidencePct = Math.round(confidence * 100)
  const colorInfo = getConfidenceColor(confidence)
  const days = daysUntil(prediction.predicted_post_date)

  return (
    <div className="bg-navy-900/50 border border-navy-600 rounded-lg p-4 hover:border-navy-600/80 transition-colors">
      {/* Header */}
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="min-w-0 flex-1">
          <h3 className="text-sm font-semibold text-gray-200 leading-snug truncate">
            {prediction.predicted_service || 'Unknown Service'}
          </h3>
          {prediction.predicted_naics && (
            <span className="inline-flex items-center mt-1 px-2 py-0.5 rounded text-xs font-mono bg-navy-700 text-gray-400 border border-navy-600">
              NAICS {prediction.predicted_naics}
            </span>
          )}
        </div>

        {/* Days indicator */}
        {days != null && (
          <div className={`flex-shrink-0 text-right ${days <= 7 ? 'text-orange-400' : 'text-gray-400'}`}>
            <span className="text-lg font-bold leading-none">{days > 0 ? days : 0}</span>
            <p className="text-xs mt-0.5">days out</p>
          </div>
        )}
      </div>

      {/* Confidence bar */}
      <div className="mb-3">
        <div className="flex items-center justify-between text-xs mb-1.5">
          <span className="flex items-center gap-1 text-gray-500">
            <Target className="w-3 h-3" />
            Confidence
          </span>
          <span className={`font-semibold ${colorInfo.text}`}>
            {confidencePct}%
          </span>
        </div>
        <div className="w-full h-2 bg-navy-600 rounded-full overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-500 ${colorInfo.bar}`}
            style={{ width: `${confidencePct}%` }}
          />
        </div>
      </div>

      {/* Value range and date */}
      <div className="grid grid-cols-2 gap-3">
        <div className="flex items-start gap-2">
          <DollarSign className="w-3.5 h-3.5 text-gray-500 mt-0.5 flex-shrink-0" />
          <div>
            <p className="text-xs text-gray-500">Est. Value</p>
            <p className="text-sm font-medium text-gray-200">
              {formatCurrency(prediction.predicted_value_low)}
              {prediction.predicted_value_high != null && (
                <span className="text-gray-500"> - {formatCurrency(prediction.predicted_value_high)}</span>
              )}
            </p>
          </div>
        </div>

        <div className="flex items-start gap-2">
          <Calendar className="w-3.5 h-3.5 text-gray-500 mt-0.5 flex-shrink-0" />
          <div>
            <p className="text-xs text-gray-500">Predicted Date</p>
            <p className="text-sm font-medium text-gray-200">
              {formatDate(prediction.predicted_post_date)}
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

export default function PredictionPanel({ predictions = [] }) {
  // Sort by confidence descending
  const sortedPredictions = useMemo(
    () => [...predictions].sort((a, b) => (b.confidence ?? 0) - (a.confidence ?? 0)),
    [predictions]
  )

  const avgConfidence = useMemo(() => {
    if (predictions.length === 0) return 0
    const sum = predictions.reduce((acc, p) => acc + (p.confidence ?? 0), 0)
    return sum / predictions.length
  }, [predictions])

  return (
    <div className="card flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-[#CC0000]" />
          <h2 className="card-header mb-0">Procurement Predictions</h2>
        </div>
        {predictions.length > 0 && (
          <span className="text-xs text-gray-500">
            Avg. confidence:{' '}
            <span className={`font-semibold ${getConfidenceColor(avgConfidence).text}`}>
              {Math.round(avgConfidence * 100)}%
            </span>
          </span>
        )}
      </div>

      {/* Summary stats */}
      {predictions.length > 0 && (
        <div className="grid grid-cols-3 gap-3 mb-4">
          <div className="bg-navy-900/40 rounded-lg p-2.5 text-center">
            <p className="text-lg font-bold text-gray-100">{predictions.length}</p>
            <p className="text-xs text-gray-500">Predictions</p>
          </div>
          <div className="bg-navy-900/40 rounded-lg p-2.5 text-center">
            <p className="text-lg font-bold text-green-400">
              {predictions.filter((p) => (p.confidence ?? 0) >= 0.7).length}
            </p>
            <p className="text-xs text-gray-500">High Conf.</p>
          </div>
          <div className="bg-navy-900/40 rounded-lg p-2.5 text-center">
            <p className="text-lg font-bold text-gray-100">
              {formatCurrency(
                predictions.reduce((sum, p) => sum + ((p.predicted_value_low ?? 0) + (p.predicted_value_high ?? 0)) / 2, 0)
              )}
            </p>
            <p className="text-xs text-gray-500">Total Est.</p>
          </div>
        </div>
      )}

      {/* Prediction list */}
      <div className="flex-1 overflow-y-auto space-y-3 min-h-0 -mx-1 px-1">
        {sortedPredictions.length === 0 && (
          <div className="flex flex-col items-center justify-center py-12 text-gray-500">
            <TrendingUp className="w-8 h-8 mb-2 opacity-40" />
            <p className="text-sm">No predictions available</p>
            <p className="text-xs mt-1">Predictions will appear as events develop</p>
          </div>
        )}

        {sortedPredictions.map((prediction) => (
          <PredictionRow key={prediction.id} prediction={prediction} />
        ))}
      </div>
    </div>
  )
}
