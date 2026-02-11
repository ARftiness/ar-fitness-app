import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  AlertTriangle,
  Calendar,
  MapPin,
  Activity,
  RefreshCw,
  Clock,
} from 'lucide-react';
import { api } from '../api';
import EventMap from '../components/EventMap';
import PredictionPanel from '../components/PredictionPanel';

const SEVERITY_COLORS = {
  1: 'bg-green-500',
  2: 'bg-yellow-500',
  3: 'bg-orange-500',
  4: 'bg-red-500',
  5: 'bg-red-700',
};

const SEVERITY_LABELS = {
  1: 'Minor',
  2: 'Moderate',
  3: 'Significant',
  4: 'Severe',
  5: 'Catastrophic',
};

const TYPE_BADGE_CLASS = {
  hurricane: 'badge-hurricane',
  wildfire: 'badge-wildfire',
  earthquake: 'badge-earthquake',
  flood: 'badge-flood',
  winter_storm: 'badge-winter_storm',
  tornado: 'badge-tornado',
};

function SkeletonPulse({ className = '' }) {
  return (
    <div className={`animate-pulse bg-navy-700 rounded ${className}`} />
  );
}

function EventDetailSkeleton() {
  return (
    <div className="space-y-6">
      <div className="card space-y-4">
        <SkeletonPulse className="h-8 w-2/3" />
        <div className="flex gap-3">
          <SkeletonPulse className="h-6 w-24 rounded-full" />
          <SkeletonPulse className="h-6 w-20 rounded-full" />
          <SkeletonPulse className="h-6 w-28 rounded-full" />
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => (
            <SkeletonPulse key={i} className="h-16 w-full" />
          ))}
        </div>
      </div>
      <SkeletonPulse className="h-64 w-full rounded-lg" />
      <div className="card space-y-3">
        <SkeletonPulse className="h-4 w-32" />
        {[...Array(3)].map((_, i) => (
          <SkeletonPulse key={i} className="h-20 w-full" />
        ))}
      </div>
    </div>
  );
}

function formatDate(dateStr) {
  if (!dateStr) return 'N/A';
  return new Date(dateStr).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function EventDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [event, setEvent] = useState(null);
  const [predictions, setPredictions] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function fetchEventData() {
      try {
        setLoading(true);
        setError(null);
        const [eventData, predictionData] = await Promise.all([
          api.getEvent(id),
          api.getEventPredictions(id),
        ]);
        setEvent(eventData);
        setPredictions(predictionData?.predictions || []);
      } catch (err) {
        setError(err.message || 'Failed to load event details');
      } finally {
        setLoading(false);
      }
    }

    fetchEventData();
  }, [id]);

  const severityLevel = event?.severity || 1;
  const severityColor = SEVERITY_COLORS[severityLevel] || SEVERITY_COLORS[1];
  const severityLabel = SEVERITY_LABELS[severityLevel] || 'Unknown';
  const typeBadge = TYPE_BADGE_CLASS[event?.type] || 'bg-gray-700 text-gray-300 border border-gray-600';

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
      {/* Back button */}
      <button
        onClick={() => navigate('/')}
        className="inline-flex items-center gap-2 text-gray-400 hover:text-gray-200 transition-colors mb-6 group"
      >
        <ArrowLeft className="w-4 h-4 group-hover:-translate-x-1 transition-transform" />
        <span className="text-sm">Back to Dashboard</span>
      </button>

      {loading && <EventDetailSkeleton />}

      {error && !event && (
        <div className="card text-center py-12">
          <AlertTriangle className="w-12 h-12 text-accent mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-100 mb-2">
            Failed to Load Event
          </h2>
          <p className="text-gray-400 mb-6">{error}</p>
          <div className="flex items-center justify-center gap-3">
            <button
              onClick={() => navigate('/')}
              className="btn-secondary inline-flex items-center gap-2"
            >
              <ArrowLeft className="w-4 h-4" />
              Dashboard
            </button>
            <button
              onClick={() => window.location.reload()}
              className="btn-primary inline-flex items-center gap-2"
            >
              <RefreshCw className="w-4 h-4" />
              Retry
            </button>
          </div>
        </div>
      )}

      {!loading && event && (
        <div className="space-y-6">
          {/* Event Header */}
          <div className="card">
            <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4 mb-4">
              <div>
                <h1 className="text-2xl font-bold text-gray-100 mb-3">
                  {event.title || event.name || `Event #${event.id}`}
                </h1>
                <div className="flex flex-wrap items-center gap-2">
                  {/* Type badge */}
                  <span className={`badge ${typeBadge}`}>
                    {(event.type || 'unknown').replace('_', ' ')}
                  </span>

                  {/* Severity badge */}
                  <span className="badge bg-navy-700 text-gray-300 border border-navy-600">
                    <span className={`w-2 h-2 rounded-full ${severityColor} mr-1.5`} />
                    Severity: {severityLabel}
                  </span>

                  {/* State badge */}
                  {event.state && (
                    <span className="badge bg-navy-700 text-gray-300 border border-navy-600">
                      <MapPin className="w-3 h-3 mr-1" />
                      {event.state}
                    </span>
                  )}
                </div>
              </div>

              {/* Status indicator */}
              {event.status && (
                <span
                  className={`badge flex-shrink-0 ${
                    event.status === 'active'
                      ? 'bg-green-900/50 text-green-300 border border-green-700/50'
                      : 'bg-gray-700/50 text-gray-400 border border-gray-600/50'
                  }`}
                >
                  <span
                    className={`w-2 h-2 rounded-full mr-1.5 ${
                      event.status === 'active' ? 'bg-green-400 animate-pulse' : 'bg-gray-500'
                    }`}
                  />
                  {event.status.charAt(0).toUpperCase() + event.status.slice(1)}
                </span>
              )}
            </div>

            {/* Severity bar */}
            <div className="mb-6">
              <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
                <span>Severity</span>
                <span>{severityLevel}/5</span>
              </div>
              <div className="w-full bg-navy-700 rounded-full h-2">
                <div
                  className={`severity-bar ${severityColor}`}
                  style={{ width: `${(severityLevel / 5) * 100}%` }}
                />
              </div>
            </div>

            {/* Info grid */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div className="bg-navy-900/50 rounded-lg p-3">
                <div className="flex items-center gap-1.5 text-xs text-gray-500 mb-1">
                  <Calendar className="w-3 h-3" />
                  Start Date
                </div>
                <p className="text-sm text-gray-200 font-medium">
                  {formatDate(event.start_date || event.started_at)}
                </p>
              </div>
              <div className="bg-navy-900/50 rounded-lg p-3">
                <div className="flex items-center gap-1.5 text-xs text-gray-500 mb-1">
                  <Clock className="w-3 h-3" />
                  Last Updated
                </div>
                <p className="text-sm text-gray-200 font-medium">
                  {formatDate(event.updated_at || event.last_updated)}
                </p>
              </div>
              <div className="bg-navy-900/50 rounded-lg p-3">
                <div className="flex items-center gap-1.5 text-xs text-gray-500 mb-1">
                  <MapPin className="w-3 h-3" />
                  Location
                </div>
                <p className="text-sm text-gray-200 font-medium">
                  {event.location || event.state || 'N/A'}
                </p>
              </div>
              <div className="bg-navy-900/50 rounded-lg p-3">
                <div className="flex items-center gap-1.5 text-xs text-gray-500 mb-1">
                  <Activity className="w-3 h-3" />
                  Impact
                </div>
                <p className="text-sm text-gray-200 font-medium">
                  {event.impact || event.affected_population || 'Assessing'}
                </p>
              </div>
            </div>

            {/* Description */}
            {event.description && (
              <div className="mt-4 pt-4 border-t border-navy-600">
                <p className="text-sm text-gray-400 leading-relaxed">
                  {event.description}
                </p>
              </div>
            )}
          </div>

          {/* Map centered on event */}
          <div className="card">
            <div className="card-header flex items-center gap-2">
              <MapPin className="w-4 h-4" />
              Event Location
            </div>
            <div className="h-64 rounded-lg overflow-hidden">
              <EventMap events={[event]} />
            </div>
          </div>

          {/* Predictions */}
          <div className="card">
            <div className="card-header flex items-center gap-2">
              <Activity className="w-4 h-4" />
              Predictions for This Event
            </div>
            {predictions && predictions.length > 0 ? (
              <PredictionPanel predictions={predictions} />
            ) : (
              <p className="text-gray-500 text-sm py-6 text-center">
                No predictions available for this event
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
