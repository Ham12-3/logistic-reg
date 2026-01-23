'use client';

import { useEffect, useState, useCallback } from 'react';
import {
  getCategoryStats,
  getBreachRiskDistribution,
  getTicketStats,
  getTeams,
} from '@/lib/api';
import { CategoryStats, BreachRiskBucket, TicketStats, TeamCapacity } from '@/types';
import { PageHeader } from '@/components/layout';
import { Card, CardHeader, CardTitle, CardContent, Button, EmptyState, ErrorState, Skeleton, SkeletonKPICards } from '@/components/ui';
import { cn } from '@/lib/utils';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
  AreaChart,
  Area,
} from 'recharts';
import {
  RefreshCw,
  Ticket,
  AlertTriangle,
  TrendingUp,
  Users,
  Activity,
  Target,
  PieChart as PieChartIcon,
  BarChart3,
  ArrowUp,
  ArrowDown,
} from 'lucide-react';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4', '#84cc16'];
const RISK_COLORS = {
  'Low (0-25%)': '#10b981',
  'Medium (25-50%)': '#f59e0b',
  'High (50-75%)': '#f97316',
  'Critical (75-100%)': '#ef4444',
};

interface KPICardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ReactNode;
  trend?: { value: number; positive: boolean };
  colorClass?: string;
}

function KPICard({ title, value, subtitle, icon, trend, colorClass = 'text-blue-600' }: KPICardProps) {
  return (
    <Card className="p-6">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-gray-500">{title}</p>
          <p className={cn('text-3xl font-bold mt-2', colorClass)}>{value}</p>
          {subtitle && <p className="text-sm text-gray-400 mt-1">{subtitle}</p>}
          {trend && (
            <div className={cn(
              'flex items-center gap-1 mt-2 text-sm font-medium',
              trend.positive ? 'text-green-600' : 'text-red-600'
            )}>
              {trend.positive ? <ArrowUp className="w-4 h-4" /> : <ArrowDown className="w-4 h-4" />}
              <span>{Math.abs(trend.value)}% from last week</span>
            </div>
          )}
        </div>
        <div className={cn('w-12 h-12 rounded-lg flex items-center justify-center',
          colorClass.replace('text-', 'bg-').replace('-600', '-100')
        )}>
          {icon}
        </div>
      </div>
    </Card>
  );
}

interface TeamProgressProps {
  team: TeamCapacity;
}

function TeamProgress({ team }: TeamProgressProps) {
  const utilization = team.utilization_percent;
  const statusColor = utilization >= 90 ? 'red' : utilization >= 70 ? 'amber' : 'green';

  return (
    <div className="p-4 bg-gray-50 rounded-lg">
      <div className="flex items-center justify-between mb-2">
        <span className="font-medium text-gray-900 capitalize">
          {team.team_name.replace(/_/g, ' ')}
        </span>
        <span className={cn(
          'text-sm font-semibold',
          statusColor === 'red' && 'text-red-600',
          statusColor === 'amber' && 'text-amber-600',
          statusColor === 'green' && 'text-green-600',
        )}>
          {utilization.toFixed(0)}%
        </span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2.5">
        <div
          className={cn(
            'h-2.5 rounded-full transition-all duration-500',
            statusColor === 'red' && 'bg-red-500',
            statusColor === 'amber' && 'bg-amber-500',
            statusColor === 'green' && 'bg-green-500',
          )}
          style={{ width: `${Math.min(utilization, 100)}%` }}
        />
      </div>
      <div className="flex items-center justify-between mt-2 text-sm text-gray-500">
        <span>{team.open_ticket_count} open tickets</span>
        <span>Max: {team.max_capacity}</span>
      </div>
    </div>
  );
}

export default function AnalyticsPage() {
  const [stats, setStats] = useState<TicketStats | null>(null);
  const [categoryData, setCategoryData] = useState<CategoryStats[]>([]);
  const [riskData, setRiskData] = useState<BreachRiskBucket[]>([]);
  const [teams, setTeams] = useState<TeamCapacity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const [statsData, categoryStats, riskDist, teamsData] = await Promise.all([
        getTicketStats(),
        getCategoryStats(),
        getBreachRiskDistribution(),
        getTeams(),
      ]);
      setStats(statsData);
      setCategoryData(categoryStats);
      setRiskData(riskDist);
      setTeams(teamsData);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch analytics');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex justify-between items-center">
          <Skeleton className="h-8 w-48" />
          <Skeleton className="h-10 w-24" />
        </div>
        <SkeletonKPICards />
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card className="p-6">
            <Skeleton className="h-6 w-40 mb-4" />
            <Skeleton className="h-72 w-full" />
          </Card>
          <Card className="p-6">
            <Skeleton className="h-6 w-40 mb-4" />
            <Skeleton className="h-72 w-full" />
          </Card>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <ErrorState
        title="Failed to load analytics"
        message={error}
        onRetry={fetchData}
      />
    );
  }

  const hasData = stats && (stats.total_tickets > 0 || categoryData.length > 0 || riskData.length > 0);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Analytics Dashboard"
        description="Overview of ticket metrics and predictions"
        actions={
          <Button
            variant="ghost"
            size="sm"
            onClick={fetchData}
            disabled={loading}
          >
            <RefreshCw className={cn('w-4 h-4 mr-2', loading && 'animate-spin')} />
            Refresh
          </Button>
        }
      />

      {!hasData ? (
        <EmptyState
          title="No analytics data available"
          description="Analytics will appear once you have tickets with predictions."
          icon={<BarChart3 className="w-12 h-12 text-gray-400" />}
        />
      ) : (
        <>
          {/* KPI Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <KPICard
              title="Total Tickets"
              value={stats?.total_tickets || 0}
              icon={<Ticket className="w-6 h-6 text-blue-600" />}
              colorClass="text-blue-600"
            />
            <KPICard
              title="Open Tickets"
              value={stats?.open_tickets || 0}
              icon={<Activity className="w-6 h-6 text-amber-600" />}
              colorClass="text-amber-600"
            />
            <KPICard
              title="High Risk Tickets"
              value={stats?.high_risk_tickets || 0}
              subtitle="Breach probability >= 60%"
              icon={<AlertTriangle className="w-6 h-6 text-red-600" />}
              colorClass="text-red-600"
            />
            <KPICard
              title="Avg Breach Probability"
              value={
                stats?.avg_breach_probability
                  ? `${(stats.avg_breach_probability * 100).toFixed(1)}%`
                  : '--'
              }
              icon={<TrendingUp className="w-6 h-6 text-purple-600" />}
              colorClass="text-purple-600"
            />
          </div>

          {/* Charts Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Tickets by Category */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BarChart3 className="w-5 h-5 text-gray-400" />
                  Tickets by Category
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="h-80">
                  {categoryData.length > 0 ? (
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={categoryData} layout="vertical" margin={{ left: 20 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                        <XAxis type="number" tick={{ fontSize: 12 }} />
                        <YAxis
                          dataKey="category"
                          type="category"
                          width={100}
                          tick={{ fontSize: 12 }}
                          tickFormatter={(value) => value.replace(/_/g, ' ')}
                        />
                        <Tooltip
                          contentStyle={{
                            borderRadius: '8px',
                            border: '1px solid #e5e7eb',
                            boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
                          }}
                          formatter={(value) => [value, 'Tickets']}
                          labelFormatter={(label) => label.replace(/_/g, ' ')}
                        />
                        <Bar
                          dataKey="count"
                          radius={[0, 4, 4, 0]}
                        >
                          {categoryData.map((_, index) => (
                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="h-full flex items-center justify-center">
                      <EmptyState
                        title="No category data"
                        description="Category statistics will appear once tickets are created."
                      />
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>

            {/* Breach Risk Distribution */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <PieChartIcon className="w-5 h-5 text-gray-400" />
                  Breach Risk Distribution
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="h-80">
                  {riskData.length > 0 ? (
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={riskData}
                          cx="50%"
                          cy="50%"
                          innerRadius={60}
                          outerRadius={100}
                          paddingAngle={2}
                          fill="#8884d8"
                          dataKey="count"
                          nameKey="bucket"
                          label={({ bucket, percent }) =>
                            `${(percent * 100).toFixed(0)}%`
                          }
                          labelLine={false}
                        >
                          {riskData.map((entry, index) => (
                            <Cell
                              key={`cell-${index}`}
                              fill={RISK_COLORS[entry.bucket as keyof typeof RISK_COLORS] || COLORS[index]}
                            />
                          ))}
                        </Pie>
                        <Tooltip
                          contentStyle={{
                            borderRadius: '8px',
                            border: '1px solid #e5e7eb',
                            boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
                          }}
                          formatter={(value, name) => [value, name]}
                        />
                        <Legend
                          verticalAlign="bottom"
                          height={36}
                          formatter={(value) => <span className="text-sm text-gray-600">{value}</span>}
                        />
                      </PieChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="h-full flex items-center justify-center">
                      <EmptyState
                        title="No risk data"
                        description="Run predictions on tickets to see risk distribution."
                      />
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Team Capacity */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Users className="w-5 h-5 text-gray-400" />
                Team Capacity & Workload
              </CardTitle>
            </CardHeader>
            <CardContent>
              {teams.length > 0 ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {teams.map((team) => (
                    <TeamProgress key={team.id} team={team} />
                  ))}
                </div>
              ) : (
                <EmptyState
                  title="No team data"
                  description="Team capacity information will appear once teams are configured."
                />
              )}
            </CardContent>
          </Card>

          {/* Summary Stats */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                  <Target className="w-5 h-5 text-green-600" />
                </div>
                <div>
                  <p className="text-sm text-gray-500">SLA Compliance</p>
                  <p className="text-xl font-bold text-green-600">
                    {stats?.total_tickets && stats.high_risk_tickets
                      ? `${(((stats.total_tickets - stats.high_risk_tickets) / stats.total_tickets) * 100).toFixed(1)}%`
                      : '--'}
                  </p>
                </div>
              </div>
            </Card>
            <Card className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <Activity className="w-5 h-5 text-blue-600" />
                </div>
                <div>
                  <p className="text-sm text-gray-500">Active Teams</p>
                  <p className="text-xl font-bold text-blue-600">
                    {teams.filter(t => t.open_ticket_count > 0).length} / {teams.length}
                  </p>
                </div>
              </div>
            </Card>
            <Card className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
                  <TrendingUp className="w-5 h-5 text-purple-600" />
                </div>
                <div>
                  <p className="text-sm text-gray-500">Predictions Made</p>
                  <p className="text-xl font-bold text-purple-600">
                    {riskData.reduce((acc, r) => acc + r.count, 0)}
                  </p>
                </div>
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
