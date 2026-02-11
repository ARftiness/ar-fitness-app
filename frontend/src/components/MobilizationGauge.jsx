import { useMemo } from 'react'
import { AlertTriangle } from 'lucide-react'

/**
 * Get color for a given mobilization score (0-10).
 * 0-2 green, 3-4 yellow, 5-6 orange, 7-8 red, 9-10 dark red.
 */
function getScoreColor(score) {
  if (score <= 2) return { stroke: '#22c55e', text: 'text-green-400', bg: 'bg-green-500', label: 'Low' }
  if (score <= 4) return { stroke: '#eab308', text: 'text-yellow-400', bg: 'bg-yellow-500', label: 'Guarded' }
  if (score <= 6) return { stroke: '#f97316', text: 'text-orange-400', bg: 'bg-orange-500', label: 'Elevated' }
  if (score <= 8) return { stroke: '#ef4444', text: 'text-red-400', bg: 'bg-red-500', label: 'High' }
  return { stroke: '#991b1b', text: 'text-red-600', bg: 'bg-red-800', label: 'Severe' }
}

/**
 * Build the gradient stop array for the semi-circular arc background.
 */
const arcGradientStops = [
  { offset: '0%', color: '#22c55e' },
  { offset: '25%', color: '#eab308' },
  { offset: '50%', color: '#f97316' },
  { offset: '75%', color: '#ef4444' },
  { offset: '100%', color: '#991b1b' },
]

export default function MobilizationGauge({ score = 0, label = 'Mobilization Index' }) {
  const clampedScore = Math.max(0, Math.min(10, score))
  const colorInfo = getScoreColor(clampedScore)

  // SVG semi-circle geometry
  const size = 240
  const strokeWidth = 18
  const cx = size / 2
  const cy = size / 2 + 10
  const radius = (size - strokeWidth) / 2 - 10

  // Arc from 180deg to 0deg (left to right, bottom half is open)
  const startAngle = Math.PI        // 180 degrees (left)
  const endAngle = 0                // 0 degrees (right)
  const totalArc = Math.PI          // 180 degrees total sweep

  // Compute the arc path for the background track
  const trackPath = useMemo(() => {
    const x1 = cx + radius * Math.cos(startAngle)
    const y1 = cy - radius * Math.sin(startAngle)
    const x2 = cx + radius * Math.cos(endAngle)
    const y2 = cy - radius * Math.sin(endAngle)
    return `M ${x1} ${y1} A ${radius} ${radius} 0 0 1 ${x2} ${y2}`
  }, [cx, cy, radius])

  // Compute circumference of the semi-circle
  const arcLength = Math.PI * radius

  // Needle angle based on score
  const needleAngle = useMemo(() => {
    const fraction = clampedScore / 10
    // Rotate from 180deg (left, score=0) to 0deg (right, score=10)
    return startAngle - fraction * totalArc
  }, [clampedScore])

  const needleX = cx + (radius - 10) * Math.cos(needleAngle)
  const needleY = cy - (radius - 10) * Math.sin(needleAngle)

  // Score fill dash
  const fillFraction = clampedScore / 10
  const dashLength = fillFraction * arcLength
  const dashGap = arcLength - dashLength

  const gradientId = 'gaugeGradient'

  return (
    <div className="card flex flex-col items-center py-6">
      <div className="relative" style={{ width: size, height: size / 2 + 40 }}>
        <svg
          viewBox={`0 0 ${size} ${size / 2 + 50}`}
          width={size}
          height={size / 2 + 50}
          className="overflow-visible"
        >
          <defs>
            <linearGradient id={gradientId} x1="0%" y1="0%" x2="100%" y2="0%">
              {arcGradientStops.map((stop) => (
                <stop key={stop.offset} offset={stop.offset} stopColor={stop.color} />
              ))}
            </linearGradient>
          </defs>

          {/* Background track */}
          <path
            d={trackPath}
            fill="none"
            stroke="#243044"
            strokeWidth={strokeWidth}
            strokeLinecap="round"
          />

          {/* Colored fill arc */}
          <path
            d={trackPath}
            fill="none"
            stroke={`url(#${gradientId})`}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={`${dashLength} ${dashGap}`}
            className="transition-all duration-700 ease-out"
          />

          {/* Tick marks */}
          {Array.from({ length: 11 }).map((_, i) => {
            const angle = startAngle - (i / 10) * totalArc
            const innerR = radius + strokeWidth / 2 + 4
            const outerR = radius + strokeWidth / 2 + (i % 5 === 0 ? 14 : 8)
            const x1 = cx + innerR * Math.cos(angle)
            const y1 = cy - innerR * Math.sin(angle)
            const x2 = cx + outerR * Math.cos(angle)
            const y2 = cy - outerR * Math.sin(angle)
            return (
              <line
                key={i}
                x1={x1}
                y1={y1}
                x2={x2}
                y2={y2}
                stroke={i % 5 === 0 ? '#6b7280' : '#374151'}
                strokeWidth={i % 5 === 0 ? 2 : 1}
              />
            )
          })}

          {/* Tick labels at 0, 5, 10 */}
          {[0, 5, 10].map((val) => {
            const angle = startAngle - (val / 10) * totalArc
            const labelR = radius + strokeWidth / 2 + 26
            const x = cx + labelR * Math.cos(angle)
            const y = cy - labelR * Math.sin(angle)
            return (
              <text
                key={val}
                x={x}
                y={y}
                textAnchor="middle"
                dominantBaseline="middle"
                className="fill-gray-500 text-xs font-medium"
                fontSize="12"
              >
                {val}
              </text>
            )
          })}

          {/* Needle */}
          <line
            x1={cx}
            y1={cy}
            x2={needleX}
            y2={needleY}
            stroke={colorInfo.stroke}
            strokeWidth={3}
            strokeLinecap="round"
            className="transition-all duration-700 ease-out"
          />

          {/* Needle center dot */}
          <circle cx={cx} cy={cy} r={6} fill={colorInfo.stroke} className="transition-all duration-700 ease-out" />
          <circle cx={cx} cy={cy} r={3} fill="#0a0e1a" />

          {/* Score display */}
          <text
            x={cx}
            y={cy - 30}
            textAnchor="middle"
            dominantBaseline="middle"
            className="fill-gray-100 font-bold"
            fontSize="48"
          >
            {clampedScore.toFixed(1)}
          </text>
        </svg>
      </div>

      {/* Label and status */}
      <div className="flex flex-col items-center -mt-2 gap-1">
        <div className="flex items-center gap-2">
          <AlertTriangle className={`w-4 h-4 ${colorInfo.text}`} />
          <span className={`text-sm font-semibold uppercase tracking-wider ${colorInfo.text}`}>
            {colorInfo.label}
          </span>
        </div>
        <p className="text-gray-400 text-sm">{label}</p>
      </div>
    </div>
  )
}
