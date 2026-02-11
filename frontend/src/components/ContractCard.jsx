import { useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Clock,
  Building2,
  MapPin,
  DollarSign,
  Hash,
  CalendarClock,
  AlertCircle,
  CheckCircle2,
  FileText,
  ChevronRight,
} from 'lucide-react'

/**
 * Format a number as compact USD currency.
 */
function formatCurrency(value) {
  if (value == null) return '--'
  if (value >= 1_000_000) return `$${(value / 1_000_000).toFixed(1)}M`
  if (value >= 1_000) return `$${(value / 1_000).toFixed(0)}K`
  return `$${value.toLocaleString()}`
}

/**
 * Compute countdown information from now until the given deadline.
 */
function getCountdown(deadline) {
  if (!deadline) return null

  const now = new Date()
  const target = new Date(deadline)
  const diffMs = target - now

  if (diffMs <= 0) {
    return { expired: true, label: 'Expired', days: 0, hours: 0, urgency: 'expired' }
  }

  const totalHours = Math.floor(diffMs / 3600000)
  const days = Math.floor(totalHours / 24)
  const hours = totalHours % 24

  let urgency = 'normal'
  if (days <= 1) urgency = 'critical'
  else if (days <= 3) urgency = 'warning'
  else if (days <= 7) urgency = 'soon'

  let label
  if (days > 0) {
    label = `${days}d ${hours}h remaining`
  } else {
    label = `${hours}h remaining`
  }

  return { expired: false, label, days, hours, urgency }
}

/**
 * Get status badge styling.
 */
function getStatusInfo(status) {
  switch (status?.toLowerCase()) {
    case 'open':
    case 'active':
      return { color: 'bg-green-900/50 text-green-300 border-green-700/50', icon: CheckCircle2 }
    case 'closed':
    case 'awarded':
      return { color: 'bg-gray-700/50 text-gray-400 border-gray-600/50', icon: CheckCircle2 }
    case 'cancelled':
      return { color: 'bg-red-900/50 text-red-400 border-red-700/50', icon: AlertCircle }
    case 'forecasted':
    case 'predicted':
      return { color: 'bg-purple-900/50 text-purple-300 border-purple-700/50', icon: CalendarClock }
    default:
      return { color: 'bg-navy-600/50 text-gray-400 border-navy-600', icon: FileText }
  }
}

/**
 * Get urgency colors for the countdown display.
 */
function getUrgencyStyle(urgency) {
  switch (urgency) {
    case 'critical':
      return { bg: 'bg-red-900/40', text: 'text-red-400', border: 'border-red-700/50', pulse: true }
    case 'warning':
      return { bg: 'bg-orange-900/30', text: 'text-orange-400', border: 'border-orange-700/40', pulse: false }
    case 'soon':
      return { bg: 'bg-yellow-900/20', text: 'text-yellow-400', border: 'border-yellow-700/30', pulse: false }
    case 'expired':
      return { bg: 'bg-gray-800/50', text: 'text-gray-500', border: 'border-gray-700/30', pulse: false }
    default:
      return { bg: 'bg-navy-700/30', text: 'text-gray-400', border: 'border-navy-600/50', pulse: false }
  }
}

export default function ContractCard({ contract }) {
  const navigate = useNavigate()

  const countdown = useMemo(
    () => getCountdown(contract.response_deadline),
    [contract.response_deadline]
  )

  const statusInfo = getStatusInfo(contract.status)
  const StatusIcon = statusInfo.icon
  const urgencyStyle = countdown ? getUrgencyStyle(countdown.urgency) : null

  return (
    <div
      onClick={() => navigate(`/contracts/${contract.id}`)}
      className="card hover:border-navy-600/80 hover:bg-navy-800/80 transition-all cursor-pointer group"
    >
      {/* Top row: status + deadline countdown */}
      <div className="flex items-center justify-between gap-3 mb-3">
        {/* Status badge */}
        <span className={`badge border ${statusInfo.color}`}>
          <StatusIcon className="w-3 h-3 mr-1" />
          {contract.status || 'Unknown'}
        </span>

        {/* Countdown */}
        {countdown && (
          <div
            className={`
              flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium border
              ${urgencyStyle.bg} ${urgencyStyle.text} ${urgencyStyle.border}
              ${urgencyStyle.pulse ? 'animate-pulse' : ''}
            `}
          >
            <Clock className="w-3 h-3" />
            {countdown.label}
          </div>
        )}
      </div>

      {/* Title */}
      <h3 className="text-sm font-semibold text-gray-200 leading-snug mb-3 group-hover:text-gray-100 transition-colors line-clamp-2">
        {contract.title || 'Untitled Contract'}
      </h3>

      {/* NAICS badge + Agency */}
      <div className="flex items-center flex-wrap gap-2 mb-3">
        {contract.naics_code && (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-mono bg-accent/10 text-[#CC0000] border border-accent/20">
            <Hash className="w-3 h-3" />
            {contract.naics_code}
          </span>
        )}
        {contract.agency && (
          <span className="flex items-center gap-1 text-xs text-gray-400 truncate">
            <Building2 className="w-3 h-3 flex-shrink-0" />
            {contract.agency}
          </span>
        )}
      </div>

      {/* Details grid */}
      <div className="grid grid-cols-2 gap-x-4 gap-y-2 mb-3">
        {/* Estimated value */}
        <div className="flex items-center gap-1.5">
          <DollarSign className="w-3.5 h-3.5 text-gray-500 flex-shrink-0" />
          <div>
            <p className="text-xs text-gray-500">Est. Value</p>
            <p className="text-sm font-medium text-gray-200">
              {formatCurrency(contract.estimated_value)}
            </p>
          </div>
        </div>

        {/* State */}
        {contract.state && (
          <div className="flex items-center gap-1.5">
            <MapPin className="w-3.5 h-3.5 text-gray-500 flex-shrink-0" />
            <div>
              <p className="text-xs text-gray-500">Location</p>
              <p className="text-sm font-medium text-gray-200">{contract.state}</p>
            </div>
          </div>
        )}
      </div>

      {/* Footer: posted date + view link */}
      <div className="flex items-center justify-between pt-2 border-t border-navy-600">
        <span className="text-xs text-gray-500">
          {contract.posted_at
            ? `Posted ${new Date(contract.posted_at).toLocaleDateString('en-US', {
                month: 'short',
                day: 'numeric',
              })}`
            : ''}
        </span>
        <span className="flex items-center gap-1 text-xs font-medium text-[#CC0000] group-hover:text-red-300 transition-colors">
          View Details
          <ChevronRight className="w-3.5 h-3.5" />
        </span>
      </div>
    </div>
  )
}
