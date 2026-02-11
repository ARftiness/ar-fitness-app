import { useState, useEffect, useCallback } from 'react';
import {
  Search,
  Filter,
  Loader2,
  AlertTriangle,
  FileText,
  ChevronDown,
  X,
} from 'lucide-react';
import { api } from '../api';
import ContractCard from '../components/ContractCard';

const NAICS_OPTIONS = [
  { value: '561210', label: '561210 - Facilities Support Services' },
  { value: '722310', label: '722310 - Food Service Contractors' },
  { value: '562991', label: '562991 - Septic Tank & Related Services' },
  { value: '238210', label: '238210 - Electrical Contractors' },
  { value: '532490', label: '532490 - Other Commercial Equipment Rental' },
  { value: '561720', label: '561720 - Janitorial Services' },
  { value: '562119', label: '562119 - Other Waste Collection' },
  { value: '236220', label: '236220 - Commercial Building Construction' },
  { value: '488490', label: '488490 - Other Support for Transportation' },
];

const US_STATES = [
  'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA',
  'HI', 'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD',
  'MA', 'MI', 'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ',
  'NM', 'NY', 'NC', 'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC',
  'SD', 'TN', 'TX', 'UT', 'VT', 'VA', 'WA', 'WV', 'WI', 'WY',
];

const PAGE_SIZE = 20;

export default function ContractFeed() {
  const [contracts, setContracts] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState(null);
  const [offset, setOffset] = useState(0);

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [naicsFilter, setNaicsFilter] = useState('');
  const [stateFilter, setStateFilter] = useState('');
  const [isSearchMode, setIsSearchMode] = useState(false);

  const fetchContracts = useCallback(async (reset = false) => {
    try {
      if (reset) {
        setLoading(true);
        setOffset(0);
      } else {
        setLoadingMore(true);
      }
      setError(null);

      const currentOffset = reset ? 0 : offset;

      if (isSearchMode && searchQuery) {
        const result = await api.searchContracts(searchQuery);
        let filtered = result.data || [];

        if (naicsFilter) {
          filtered = filtered.filter((c) => c.naics_code === naicsFilter);
        }
        if (stateFilter) {
          filtered = filtered.filter(
            (c) => c.state === stateFilter || c.place_of_performance_state === stateFilter
          );
        }

        setContracts(filtered);
        setTotal(filtered.length);
      } else {
        const params = {
          limit: PAGE_SIZE,
          offset: currentOffset,
        };
        if (naicsFilter) params.naics_code = naicsFilter;
        if (stateFilter) params.state = stateFilter;

        const result = await api.getContracts(params);

        if (reset) {
          setContracts(result.data || []);
        } else {
          setContracts((prev) => [...prev, ...(result.data || [])]);
        }
        setTotal(result.total || 0);
        setOffset(currentOffset + PAGE_SIZE);
      }
    } catch (err) {
      setError(err.message || 'Failed to load contracts');
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  }, [offset, naicsFilter, stateFilter, isSearchMode, searchQuery]);

  // Initial fetch and refetch when filters change
  useEffect(() => {
    fetchContracts(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [naicsFilter, stateFilter, isSearchMode, searchQuery]);

  const handleSearch = (e) => {
    e.preventDefault();
    const trimmed = searchInput.trim();
    if (trimmed) {
      setSearchQuery(trimmed);
      setIsSearchMode(true);
    } else {
      setSearchQuery('');
      setIsSearchMode(false);
    }
  };

  const clearSearch = () => {
    setSearchInput('');
    setSearchQuery('');
    setIsSearchMode(false);
  };

  const clearFilters = () => {
    setNaicsFilter('');
    setStateFilter('');
    setSearchInput('');
    setSearchQuery('');
    setIsSearchMode(false);
  };

  const hasFilters = naicsFilter || stateFilter || searchQuery;
  const hasMore = !isSearchMode && contracts.length < total;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
      {/* Page header */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-100 flex items-center gap-2">
          <FileText className="w-6 h-6 text-accent" />
          Contract Feed
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Browse and search disaster-related federal contracts
        </p>
      </div>

      {/* Search bar */}
      <form onSubmit={handleSearch} className="mb-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
          <input
            type="text"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Search contracts by keyword, agency, description..."
            className="w-full bg-navy-800 border border-navy-600 rounded-lg pl-10 pr-20 py-3 text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-accent/50 focus:border-accent transition-colors"
          />
          <div className="absolute right-2 top-1/2 -translate-y-1/2 flex items-center gap-1">
            {searchInput && (
              <button
                type="button"
                onClick={clearSearch}
                className="p-1.5 text-gray-500 hover:text-gray-300 transition-colors"
                title="Clear search"
              >
                <X className="w-4 h-4" />
              </button>
            )}
            <button
              type="submit"
              className="btn-primary text-sm px-3 py-1.5"
            >
              Search
            </button>
          </div>
        </div>
      </form>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center gap-3 mb-6">
        <div className="flex items-center gap-2 text-sm text-gray-400">
          <Filter className="w-4 h-4" />
          Filters:
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* NAICS dropdown */}
          <div className="relative">
            <select
              value={naicsFilter}
              onChange={(e) => setNaicsFilter(e.target.value)}
              className="appearance-none bg-navy-800 border border-navy-600 rounded-lg px-3 py-2 pr-8 text-sm text-gray-300 focus:outline-none focus:ring-2 focus:ring-accent/50 focus:border-accent cursor-pointer"
            >
              <option value="">All NAICS Codes</option>
              {NAICS_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
            <ChevronDown className="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" />
          </div>

          {/* State dropdown */}
          <div className="relative">
            <select
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              className="appearance-none bg-navy-800 border border-navy-600 rounded-lg px-3 py-2 pr-8 text-sm text-gray-300 focus:outline-none focus:ring-2 focus:ring-accent/50 focus:border-accent cursor-pointer"
            >
              <option value="">All States</option>
              {US_STATES.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
            <ChevronDown className="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" />
          </div>

          {/* Clear filters */}
          {hasFilters && (
            <button
              onClick={clearFilters}
              className="text-sm text-accent hover:text-accent-light transition-colors flex items-center gap-1"
            >
              <X className="w-3 h-3" />
              Clear all
            </button>
          )}
        </div>

        {/* Results count */}
        {!loading && (
          <span className="text-sm text-gray-500 sm:ml-auto">
            {isSearchMode
              ? `${contracts.length} result${contracts.length !== 1 ? 's' : ''} for "${searchQuery}"`
              : `${total} contract${total !== 1 ? 's' : ''}`}
          </span>
        )}
      </div>

      {/* Loading state */}
      {loading && (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="card animate-pulse space-y-3">
              <div className="bg-navy-700 rounded h-4 w-3/4" />
              <div className="bg-navy-700 rounded h-3 w-1/2" />
              <div className="bg-navy-700 rounded h-3 w-full" />
              <div className="bg-navy-700 rounded h-3 w-2/3" />
              <div className="flex gap-2 pt-2">
                <div className="bg-navy-700 rounded-full h-5 w-16" />
                <div className="bg-navy-700 rounded-full h-5 w-12" />
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Error state */}
      {error && !loading && (
        <div className="card text-center py-12">
          <AlertTriangle className="w-12 h-12 text-accent mx-auto mb-4" />
          <h2 className="text-lg font-semibold text-gray-100 mb-2">
            Failed to Load Contracts
          </h2>
          <p className="text-gray-400 mb-4">{error}</p>
          <button
            onClick={() => fetchContracts(true)}
            className="btn-primary"
          >
            Retry
          </button>
        </div>
      )}

      {/* Empty state */}
      {!loading && !error && contracts.length === 0 && (
        <div className="card text-center py-12">
          <FileText className="w-12 h-12 text-gray-600 mx-auto mb-4" />
          <h2 className="text-lg font-semibold text-gray-300 mb-2">
            No Contracts Found
          </h2>
          <p className="text-gray-500 mb-4">
            {hasFilters
              ? 'Try adjusting your filters or search terms.'
              : 'No contracts are currently available.'}
          </p>
          {hasFilters && (
            <button onClick={clearFilters} className="btn-secondary">
              Clear Filters
            </button>
          )}
        </div>
      )}

      {/* Contract grid */}
      {!loading && !error && contracts.length > 0 && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {contracts.map((contract) => (
              <ContractCard key={contract.id} contract={contract} />
            ))}
          </div>

          {/* Load More */}
          {hasMore && (
            <div className="flex justify-center mt-8">
              <button
                onClick={() => fetchContracts(false)}
                disabled={loadingMore}
                className="btn-secondary inline-flex items-center gap-2 px-6"
              >
                {loadingMore ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Loading...
                  </>
                ) : (
                  <>
                    Load More
                    <span className="text-xs text-gray-500">
                      ({contracts.length} of {total})
                    </span>
                  </>
                )}
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
