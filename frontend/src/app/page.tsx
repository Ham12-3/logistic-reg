'use client';

import { useEffect, useState, useCallback, useMemo } from 'react';
import { useRouter } from 'next/navigation';
import { getTickets, getHealth } from '@/lib/api';
import { Ticket, TicketFilters, HealthResponse } from '@/types';
import { PageHeader } from '@/components/layout';
import { Card, SearchInput, Select, Button, Badge, EmptyState, ErrorState, Skeleton } from '@/components/ui';
import {
  DataTable,
  Column,
  SortDirection,
  Pagination,
  RiskBadge,
  PriorityBadge,
  StatusBadge,
  TierBadge,
  ViewButton,
  QuickActions,
} from '@/components/tickets';
import { formatRelativeTime } from '@/lib/utils';
import { RefreshCw, AlertTriangle, CheckCircle2, Filter, X } from 'lucide-react';

export default function TicketsPage() {
  const router = useRouter();
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [filters, setFilters] = useState<TicketFilters>({
    page: 1,
    page_size: 20,
  });
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);

  // Local filter state
  const [searchQuery, setSearchQuery] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [sortKey, setSortKey] = useState<string>('');
  const [sortDirection, setSortDirection] = useState<SortDirection>(null);
  const [showFilters, setShowFilters] = useState(false);

  const fetchTickets = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const response = await getTickets(filters);
      setTickets(response.tickets);
      setTotalPages(response.total_pages);
      setTotal(response.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch tickets');
    } finally {
      setLoading(false);
    }
  }, [filters]);

  const fetchHealth = useCallback(async () => {
    try {
      const response = await getHealth();
      setHealth(response);
    } catch (err) {
      console.error('Failed to fetch health:', err);
    }
  }, []);

  useEffect(() => {
    fetchTickets();
  }, [fetchTickets]);

  useEffect(() => {
    fetchHealth();
  }, [fetchHealth]);

  const handleFilterChange = (key: keyof TicketFilters, value: string) => {
    const newFilters = { ...filters, page: 1 };
    if (value) {
      (newFilters as Record<string, unknown>)[key] = value;
    } else {
      delete (newFilters as Record<string, unknown>)[key];
    }
    setFilters(newFilters);
  };

  const handlePageChange = (page: number) => {
    setFilters({ ...filters, page });
  };

  const handleSort = (key: string, direction: SortDirection) => {
    setSortKey(key);
    setSortDirection(direction);
  };

  const clearFilters = () => {
    setSearchQuery('');
    setPriorityFilter('');
    setStatusFilter('');
    setFilters({ page: 1, page_size: 20 });
  };

  const hasActiveFilters = searchQuery || priorityFilter || statusFilter;

  // Apply search/priority/status filters
  useEffect(() => {
    const timeout = setTimeout(() => {
      const newFilters: TicketFilters = { page: 1, page_size: 20 };
      if (searchQuery) newFilters.search = searchQuery;
      if (priorityFilter) newFilters.priority = priorityFilter;
      if (statusFilter) newFilters.status = statusFilter;
      setFilters(newFilters);
    }, 300);
    return () => clearTimeout(timeout);
  }, [searchQuery, priorityFilter, statusFilter]);

  // Sort tickets client-side
  const sortedTickets = useMemo(() => {
    if (!sortKey || !sortDirection) return tickets;
    return [...tickets].sort((a, b) => {
      const aVal = (a as unknown as Record<string, unknown>)[sortKey];
      const bVal = (b as unknown as Record<string, unknown>)[sortKey];
      if (aVal === null || aVal === undefined) return 1;
      if (bVal === null || bVal === undefined) return -1;
      if (aVal < bVal) return sortDirection === 'asc' ? -1 : 1;
      if (aVal > bVal) return sortDirection === 'asc' ? 1 : -1;
      return 0;
    });
  }, [tickets, sortKey, sortDirection]);

  const columns: Column<Ticket>[] = [
    {
      key: 'id',
      header: 'ID',
      sortable: true,
      render: (ticket) => (
        <span className="font-medium text-blue-600">#{ticket.id}</span>
      ),
    },
    {
      key: 'customer_id',
      header: 'Customer',
      sortable: true,
      render: (ticket) => (
        <span className="text-gray-900">{ticket.customer_id}</span>
      ),
    },
    {
      key: 'category',
      header: 'Category',
      render: (ticket) => (
        <span className="text-gray-600 capitalize">
          {ticket.category.replace(/_/g, ' ')}
        </span>
      ),
    },
    {
      key: 'customer_tier',
      header: 'Tier',
      sortable: true,
      render: (ticket) => <TierBadge tier={ticket.customer_tier} />,
    },
    {
      key: 'current_priority',
      header: 'Priority',
      sortable: true,
      render: (ticket) => <PriorityBadge priority={ticket.current_priority} />,
    },
    {
      key: 'status',
      header: 'Status',
      sortable: true,
      render: (ticket) => <StatusBadge status={ticket.status} />,
    },
    {
      key: 'breach_probability',
      header: 'Breach Risk',
      sortable: true,
      render: (ticket) => (
        <RiskBadge probability={ticket.breach_probability} size="sm" />
      ),
    },
    {
      key: 'assigned_team',
      header: 'Team',
      render: (ticket) => (
        <span className="text-gray-600 capitalize">
          {(ticket.assigned_team || ticket.recommended_team || '--').replace(/_/g, ' ')}
        </span>
      ),
    },
    {
      key: 'created_at',
      header: 'Created',
      sortable: true,
      render: (ticket) => (
        <span className="text-gray-500 text-sm">
          {formatRelativeTime(ticket.created_at)}
        </span>
      ),
    },
    {
      key: 'actions',
      header: '',
      className: 'w-20',
      render: (ticket) => (
        <div className="flex items-center gap-1">
          <ViewButton ticketId={ticket.id} />
        </div>
      ),
    },
  ];

  // Stats cards
  const stats = useMemo(() => {
    const highRisk = tickets.filter(t => (t.breach_probability || 0) >= 0.7).length;
    const openTickets = tickets.filter(t => t.status === 'open').length;
    const p1Tickets = tickets.filter(t => t.current_priority === 'P1').length;
    return { highRisk, openTickets, p1Tickets };
  }, [tickets]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Support Tickets"
        description={`${total} total tickets`}
        badge={
          health && (
            <Badge variant={health.status === 'healthy' ? 'success' : 'warning'}>
              {health.status === 'healthy' ? (
                <CheckCircle2 className="w-3 h-3 mr-1" />
              ) : (
                <AlertTriangle className="w-3 h-3 mr-1" />
              )}
              {health.status}
            </Badge>
          )
        }
        actions={
          <Button
            variant="ghost"
            size="sm"
            onClick={fetchTickets}
            disabled={loading}
          >
            <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
        }
      />

      {/* Quick Stats */}
      {!loading && tickets.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <Card className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">High Risk Tickets</p>
                <p className="text-2xl font-bold text-red-600">{stats.highRisk}</p>
              </div>
              <div className="w-10 h-10 bg-red-100 rounded-lg flex items-center justify-center">
                <AlertTriangle className="w-5 h-5 text-red-600" />
              </div>
            </div>
          </Card>
          <Card className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">Open Tickets</p>
                <p className="text-2xl font-bold text-blue-600">{stats.openTickets}</p>
              </div>
              <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                <CheckCircle2 className="w-5 h-5 text-blue-600" />
              </div>
            </div>
          </Card>
          <Card className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">P1 Critical</p>
                <p className="text-2xl font-bold text-orange-600">{stats.p1Tickets}</p>
              </div>
              <div className="w-10 h-10 bg-orange-100 rounded-lg flex items-center justify-center">
                <AlertTriangle className="w-5 h-5 text-orange-600" />
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Search and Filters */}
      <Card className="p-4">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="flex-1">
            <SearchInput
              placeholder="Search tickets by ID, customer, or content..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
          <div className="flex gap-2">
            <Button
              variant={showFilters ? 'secondary' : 'ghost'}
              size="sm"
              onClick={() => setShowFilters(!showFilters)}
            >
              <Filter className="w-4 h-4 mr-2" />
              Filters
              {hasActiveFilters && (
                <span className="ml-2 w-5 h-5 bg-blue-600 text-white rounded-full text-xs flex items-center justify-center">
                  !
                </span>
              )}
            </Button>
            {hasActiveFilters && (
              <Button variant="ghost" size="sm" onClick={clearFilters}>
                <X className="w-4 h-4 mr-1" />
                Clear
              </Button>
            )}
          </div>
        </div>

        {showFilters && (
          <div className="mt-4 pt-4 border-t border-gray-200 grid grid-cols-1 sm:grid-cols-3 gap-4">
            <Select
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value)}
            >
              <option value="">All Priorities</option>
              <option value="P1">P1 - Critical</option>
              <option value="P2">P2 - High</option>
              <option value="P3">P3 - Medium</option>
              <option value="P4">P4 - Low</option>
            </Select>
            <Select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All Statuses</option>
              <option value="open">Open</option>
              <option value="in_progress">In Progress</option>
              <option value="resolved">Resolved</option>
              <option value="closed">Closed</option>
            </Select>
          </div>
        )}
      </Card>

      {/* Error State */}
      {error && (
        <ErrorState
          title="Failed to load tickets"
          message={error}
          onRetry={fetchTickets}
        />
      )}

      {/* Loading State */}
      {loading && tickets.length === 0 ? (
        <Card className="p-0 overflow-hidden">
          <div className="animate-pulse">
            <div className="h-12 bg-gray-100" />
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-16 bg-gray-50 border-t border-gray-100" />
            ))}
          </div>
        </Card>
      ) : tickets.length === 0 ? (
        <EmptyState
          title="No tickets found"
          description={hasActiveFilters ? 'Try adjusting your filters' : 'Tickets will appear here once created'}
          action={hasActiveFilters ? { label: 'Clear filters', onClick: clearFilters } : undefined}
        />
      ) : (
        <>
          <DataTable
            data={sortedTickets}
            columns={columns}
            keyExtractor={(ticket) => ticket.id}
            onRowClick={(ticket) => router.push(`/tickets/${ticket.id}`)}
            sortKey={sortKey}
            sortDirection={sortDirection}
            onSort={handleSort}
            loading={loading}
          />

          <Pagination
            currentPage={filters.page || 1}
            totalPages={totalPages}
            totalItems={total}
            pageSize={filters.page_size}
            onPageChange={handlePageChange}
          />
        </>
      )}

      {/* Model Warning */}
      {health && !health.models_loaded && (
        <Card className="p-4 bg-amber-50 border-amber-200">
          <div className="flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="font-medium text-amber-800">ML Models Not Loaded</p>
              <p className="text-sm text-amber-700 mt-1">
                Breach predictions are unavailable. Run the training pipeline to enable predictions.
              </p>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
