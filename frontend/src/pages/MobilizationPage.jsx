import { useState, useEffect } from 'react';
import {
  Activity,
  AlertTriangle,
  RefreshCw,
  TrendingUp,
  Info,
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts';
import { api } from '../api';
import MobilizationGauge from '../components/MobilizationGauge';

const SCORE_RANGES = [
  {
    range: '0 - 20',
    label: 'Minimal',
    color: 'bg-green-500',
    textColor: 'text-green-400',
    description: 'Low disaster activity. Routine monitoring only. Market conditions are stable with minimal contracting opportunities.',
  },
  {
    range: '21 - 40',
    label: 'Elevated',
    color: 'bg-yellow-500',
    textColor: 'text-yellow-400',
    description: 'Increased weather or seismic activity detected. Early-stage preparedness contracts may appear. Monitor closely.',
  },
  {
    range: '41 - 60',
    label: 'Moderate',
    color: 'bg-orange-400',
    textColor: 'text-orange-400',
    description: 'Active disaster events with growing federal response. Multiple contract opportunities emerging across affected regions.',
  },
  {
    range: '61 - 80',
    label: 'High',
    color: 'bg-orange-600',
    textColor: 'text-orange-500',
    description: 'Significant disaster response underway. High volume of emergency and expedited contracts. Competitive landscape intensifying.',
  },
  {
    range: '81 - 100',
    label: 'Critical',
    color: 'bg-red-600',
    textColor: 'text-red-400',
    description: 'Major disaster declaration(s) active. Maximum federal mobilization. Surge contracting and sole-source awards likely.',
  },
];

function SkeletonPulse({ className = '' }) {
  return (
    <div className={`animate-pulse bg-navy-700 rounded ${className}`} />
  );
}

function MobilizationSkeleton() {
  return (
    <div className="space-y-6">
      <div className="card flex justify-center py-12">
        <SkeletonPulse className="h-48 w-48 rounded-full" />
      </div>
      <div className="card">
        <SkeletonPulse className="h-4 w-48 mb-4" />
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => (
            <SkeletonPulse key={i} className="h-20 w-full" />
          ))}
        </div>
      </div>
      <div className="card">
        <SkeletonPulse className="h-4 w-40 mb-4" />
        <SkeletonPulse className="h-64 w-full" />
      </div>
    </div>
  );
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;

  return (
    <div className="bg-navy-800 border border-navy-600 rounded-lg px-4 py-3 shadow-xl">
      <p className="text-xs text-gray-400 mb-1">{label}</p>
      <p className="text-lg font-bold text-gray-100">
        {payload[0].value}
        <span className="text-xs text-gray-400 ml-1">/ 100</span>
      </p>
    </div>
  );
}

export default function MobilizationPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);
      const result = await api.getMobilizationIndex();
      setData(result);
    } catch (err) {
      setError(err.message || 'Failed to load mobilization data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-100">
            Mobilization Index
          </h1>
        </div>
        <MobilizationSkeleton />
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="card text-center py-12">
          <AlertTriangle className="w-12 h-12 text-accent mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-100 mb-2">
            Failed to Load Mobilization Data
          </h2>
          <p className="text-gray-400 mb-6">{error}</p>
          <button
            onClick={fetchData}
            className="btn-primary inline-flex items-center gap-2"
          >
            <RefreshCw className="w-4 h-4" />
            Retry
          </button>
        </div>
      </div>
    );
  }

  const { current, history } = data;

  // Prepare chart data with formatted dates
  const chartData = (history || []).map((entry) => ({
    ...entry,
    date: entry.date
      ? new Date(entry.date).toLocaleDateString('en-US', {
          month: 'short',
          day: 'numeric',
        })
      : entry.label || '',
  }));

  // Extract component inputs from current data
  const components = current?.components || current?.inputs || {};
  const componentEntries = Object.entries(components);

  // Determine which score range is active
  const currentScore = current?.score || 0;
  const activeRangeIndex = SCORE_RANGES.findIndex((r) => {
    const [min, max] = r.range.split(' - ').map(Number);
    return currentScore >= min && currentScore <= max;
  });

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between mb-6 gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-100 flex items-center gap-2">
            <Activity className="w-6 h-6 text-accent" />
            Mobilization Index
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Composite score reflecting disaster response activity and contracting climate
          </p>
        </div>
        <button
          onClick={fetchData}
          className="btn-secondary inline-flex items-center gap-2 text-sm"
        >
          <RefreshCw className="w-4 h-4" />
          Refresh
        </button>
      </div>

      {/* Large Gauge */}
      <div className="card mb-6">
        <div className="flex justify-center py-8">
          <MobilizationGauge
            score={current?.score}
            label={current?.label}
          />
        </div>
        {current?.updated_at && (
          <p className="text-center text-xs text-gray-500 pb-2">
            Last calculated:{' '}
            {new Date(current.updated_at).toLocaleString('en-US', {
              month: 'short',
              day: 'numeric',
              year: 'numeric',
              hour: '2-digit',
              minute: '2-digit',
            })}
          </p>
        )}
      </div>

      {/* Component Breakdown */}
      {componentEntries.length > 0 && (
        <div className="card mb-6">
          <div className="card-header flex items-center gap-2">
            <TrendingUp className="w-4 h-4" />
            Component Breakdown
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {componentEntries.map(([key, value]) => {
              const numericValue = typeof value === 'object' ? value.score || value.value : value;
              const componentLabel = typeof value === 'object' ? value.label : null;
              const displayValue = typeof numericValue === 'number' ? numericValue : 0;

              return (
                <div
                  key={key}
                  className="bg-navy-900/50 rounded-lg p-4 border border-navy-700/50"
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm text-gray-400 capitalize">
                      {key.replace(/_/g, ' ')}
                    </span>
                    <span className="text-lg font-bold text-gray-100">
                      {typeof numericValue === 'number'
                        ? numericValue.toFixed(1)
                        : numericValue}
                    </span>
                  </div>
                  {componentLabel && (
                    <span className="text-xs text-gray-500">{componentLabel}</span>
                  )}
                  {typeof displayValue === 'number' && (
                    <div className="w-full bg-navy-700 rounded-full h-1.5 mt-2">
                      <div
                        className="h-1.5 rounded-full bg-accent transition-all duration-500"
                        style={{ width: `${Math.min(Math.max(displayValue, 0), 100)}%` }}
                      />
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Historical Trend Chart */}
      {chartData.length > 0 && (
        <div className="card mb-6">
          <div className="card-header flex items-center gap-2">
            <TrendingUp className="w-4 h-4" />
            Historical Trend
          </div>
          <div className="h-72 sm:h-80">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={chartData}
                margin={{ top: 10, right: 10, left: 0, bottom: 0 }}
              >
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#243044"
                  vertical={false}
                />
                <XAxis
                  dataKey="date"
                  tick={{ fill: '#9ca3af', fontSize: 12 }}
                  axisLine={{ stroke: '#243044' }}
                  tickLine={{ stroke: '#243044' }}
                />
                <YAxis
                  domain={[0, 100]}
                  tick={{ fill: '#9ca3af', fontSize: 12 }}
                  axisLine={{ stroke: '#243044' }}
                  tickLine={{ stroke: '#243044' }}
                  width={40}
                />
                <Tooltip content={<CustomTooltip />} />
                <ReferenceLine
                  y={20}
                  stroke="#22c55e"
                  strokeDasharray="3 3"
                  strokeOpacity={0.3}
                />
                <ReferenceLine
                  y={40}
                  stroke="#eab308"
                  strokeDasharray="3 3"
                  strokeOpacity={0.3}
                />
                <ReferenceLine
                  y={60}
                  stroke="#f97316"
                  strokeDasharray="3 3"
                  strokeOpacity={0.3}
                />
                <ReferenceLine
                  y={80}
                  stroke="#ef4444"
                  strokeDasharray="3 3"
                  strokeOpacity={0.3}
                />
                <Line
                  type="monotone"
                  dataKey="score"
                  stroke="#CC0000"
                  strokeWidth={2.5}
                  dot={{ fill: '#CC0000', r: 3, strokeWidth: 0 }}
                  activeDot={{ fill: '#CC0000', r: 5, stroke: '#fff', strokeWidth: 2 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Score Ranges Table */}
      <div className="card">
        <div className="card-header flex items-center gap-2">
          <Info className="w-4 h-4" />
          Score Range Reference
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-navy-600">
                <th className="px-4 py-3 text-xs font-semibold text-gray-400 uppercase tracking-wider">
                  Range
                </th>
                <th className="px-4 py-3 text-xs font-semibold text-gray-400 uppercase tracking-wider">
                  Level
                </th>
                <th className="px-4 py-3 text-xs font-semibold text-gray-400 uppercase tracking-wider hidden sm:table-cell">
                  Description
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-700">
              {SCORE_RANGES.map((range, index) => (
                <tr
                  key={range.label}
                  className={`transition-colors ${
                    index === activeRangeIndex
                      ? 'bg-navy-700/50 ring-1 ring-accent/30'
                      : 'hover:bg-navy-800/50'
                  }`}
                >
                  <td className="px-4 py-3">
                    <span className="text-sm font-mono text-gray-300">
                      {range.range}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <span className={`w-2.5 h-2.5 rounded-full ${range.color}`} />
                      <span className={`text-sm font-medium ${range.textColor}`}>
                        {range.label}
                      </span>
                      {index === activeRangeIndex && (
                        <span className="badge bg-accent/20 text-accent text-xs border border-accent/30">
                          Current
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="px-4 py-3 hidden sm:table-cell">
                    <p className="text-sm text-gray-400 leading-relaxed max-w-lg">
                      {range.description}
                    </p>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Mobile description cards (visible on small screens only) */}
        <div className="sm:hidden mt-4 space-y-3 border-t border-navy-700 pt-4">
          {SCORE_RANGES.map((range, index) => (
            <div
              key={`mobile-${range.label}`}
              className={`p-3 rounded-lg ${
                index === activeRangeIndex
                  ? 'bg-navy-700/50 border border-accent/30'
                  : 'bg-navy-900/30'
              }`}
            >
              <div className="flex items-center gap-2 mb-1">
                <span className={`w-2 h-2 rounded-full ${range.color}`} />
                <span className={`text-sm font-medium ${range.textColor}`}>
                  {range.label}
                </span>
                <span className="text-xs text-gray-500 font-mono">
                  ({range.range})
                </span>
              </div>
              <p className="text-xs text-gray-400 leading-relaxed">
                {range.description}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
