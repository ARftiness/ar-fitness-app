import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { RefreshCw, AlertTriangle, FileText, TrendingUp } from 'lucide-react';
import { api } from '../api';
import MobilizationGauge from '../components/MobilizationGauge';
import EventMap from '../components/EventMap';
import EventFeed from '../components/EventFeed';
import PredictionPanel from '../components/PredictionPanel';
import ContractCard from '../components/ContractCard';

const REFRESH_INTERVAL = 60000;

function SkeletonPulse({ className = '' }) {
  return (
    <div className={`animate-pulse bg-navy-700 rounded ${className}`} />
  );
}

function DashboardSkeleton() {
  return (
    <div className="space-y-6">
      {/* Gauge skeleton */}
      <div className="card flex items-center justify-center py-10">
        <SkeletonPulse className="h-40 w-40 rounded-full" />
      </div>

      {/* Map skeleton */}
      <SkeletonPulse className="h-80 w-full rounded-lg" />

      {/* Two-column skeleton */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card space-y-3">
          <SkeletonPulse className="h-4 w-32" />
          {[...Array(5)].map((_, i) => (
            <SkeletonPulse key={i} className="h-16 w-full" />
          ))}
        </div>
        <div className="space-y-6">
          <div className="card space-y-3">
            <SkeletonPulse className="h-4 w-32" />
            {[...Array(3)].map((_, i) => (
              <SkeletonPulse key={i} className="h-20 w-full" />
            ))}
          </div>
          <div className="card space-y-3">
            <SkeletonPulse className="h-4 w-36" />
            {[...Array(2)].map((_, i) => (
              <SkeletonPulse key={i} className="h-24 w-full" />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function Dashboard() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);

  const fetchDashboard = useCallback(async (showLoading = false) => {
    try {
      if (showLoading) setLoading(true);
      setError(null);
      const result = await api.getDashboard();
      setData(result);
      setLastUpdated(new Date());
    } catch (err) {
      setError(err.message || 'Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard(true);

    const interval = setInterval(() => {
      fetchDashboard(false);
    }, REFRESH_INTERVAL);

    return () => clearInterval(interval);
  }, [fetchDashboard]);

  const handleEventClick = (event) => {
    navigate(`/events/${event.id}`);
  };

  if (loading && !data) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold text-gray-100">RECON Dashboard</h1>
        </div>
        <DashboardSkeleton />
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="card text-center py-12">
          <AlertTriangle className="w-12 h-12 text-accent mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-100 mb-2">
            Failed to Load Dashboard
          </h2>
          <p className="text-gray-400 mb-6">{error}</p>
          <button
            onClick={() => fetchDashboard(true)}
            className="btn-primary inline-flex items-center gap-2"
          >
            <RefreshCw className="w-4 h-4" />
            Retry
          </button>
        </div>
      </div>
    );
  }

  const {
    mobilization_index,
    active_events,
    predictions,
    recent_contracts,
  } = data;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between mb-6 gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-100">RECON Dashboard</h1>
          <p className="text-sm text-gray-500 mt-1">
            Disaster response intelligence overview
          </p>
        </div>
        <div className="flex items-center gap-3">
          {lastUpdated && (
            <span className="text-xs text-gray-500">
              Updated {lastUpdated.toLocaleTimeString()}
            </span>
          )}
          <button
            onClick={() => fetchDashboard(false)}
            className="btn-secondary inline-flex items-center gap-2 text-sm"
            title="Refresh dashboard"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* Error banner for background refresh failures */}
      {error && data && (
        <div className="mb-4 bg-red-900/30 border border-red-700/50 rounded-lg px-4 py-3 flex items-center gap-3">
          <AlertTriangle className="w-4 h-4 text-red-400 flex-shrink-0" />
          <p className="text-sm text-red-300">
            Auto-refresh failed: {error}. Displaying last known data.
          </p>
        </div>
      )}

      {/* Mobilization Gauge */}
      <div className="card mb-6">
        <div className="card-header flex items-center gap-2">
          <TrendingUp className="w-4 h-4" />
          Mobilization Index
        </div>
        <div className="flex justify-center py-4">
          <MobilizationGauge
            score={mobilization_index?.score}
            label={mobilization_index?.label}
          />
        </div>
      </div>

      {/* Event Map */}
      <div className="card mb-6">
        <div className="card-header flex items-center gap-2">
          <AlertTriangle className="w-4 h-4" />
          Active Events ({active_events?.count || 0})
        </div>
        <div className="h-80 rounded-lg overflow-hidden">
          <EventMap events={active_events?.data || []} />
        </div>
      </div>

      {/* Two-column layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: Event Feed */}
        <div className="card">
          <div className="card-header flex items-center gap-2">
            <AlertTriangle className="w-4 h-4" />
            Live Event Feed
          </div>
          <EventFeed
            events={active_events?.data || []}
            onEventClick={handleEventClick}
          />
        </div>

        {/* Right: Predictions + Recent Contracts */}
        <div className="space-y-6">
          <div className="card">
            <div className="card-header flex items-center gap-2">
              <TrendingUp className="w-4 h-4" />
              Predictions
            </div>
            <PredictionPanel predictions={predictions || []} />
          </div>

          <div className="card">
            <div className="card-header flex items-center gap-2">
              <FileText className="w-4 h-4" />
              Recent Contracts
            </div>
            {recent_contracts && recent_contracts.length > 0 ? (
              <div className="space-y-3">
                {recent_contracts.map((contract) => (
                  <ContractCard key={contract.id} contract={contract} />
                ))}
              </div>
            ) : (
              <p className="text-gray-500 text-sm py-4 text-center">
                No recent contracts
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
