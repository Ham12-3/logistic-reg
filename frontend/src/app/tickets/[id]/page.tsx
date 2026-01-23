'use client';

import { useEffect, useState, useCallback } from 'react';
import { useParams } from 'next/navigation';
import { getTicket, predict } from '@/lib/api';
import { TicketWithHistory, PredictionResponse, FeatureDriver } from '@/types';
import { PageHeader } from '@/components/layout';
import { Card, CardHeader, CardTitle, CardContent, Button, Badge, Skeleton, ErrorState } from '@/components/ui';
import { RiskBadge, RiskMeter, PriorityBadge, StatusBadge, TierBadge, CategoryBadge } from '@/components/tickets';
import { formatDate, formatRelativeTime, formatMinutes, cn } from '@/lib/utils';
import {
  Play,
  RefreshCw,
  Clock,
  User,
  Users,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  ArrowUpCircle,
  Target,
  TrendingUp,
  History,
  FileText,
  Zap,
} from 'lucide-react';

interface DriverBadgeProps {
  driver: FeatureDriver;
}

function DriverBadge({ driver }: DriverBadgeProps) {
  const isPositive = driver.coefficient > 0;
  return (
    <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
      <span className="text-sm font-medium text-gray-700 capitalize">
        {driver.feature_name.replace(/_/g, ' ')}
      </span>
      <span
        className={cn(
          'text-sm font-semibold',
          isPositive ? 'text-red-600' : 'text-green-600'
        )}
      >
        {driver.contribution}
      </span>
    </div>
  );
}

export default function TicketDetailPage() {
  const params = useParams();
  const ticketId = parseInt(params.id as string, 10);

  const [ticket, setTicket] = useState<TicketWithHistory | null>(null);
  const [prediction, setPrediction] = useState<PredictionResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [predicting, setPredicting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchTicket = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await getTicket(ticketId);
      setTicket(data);

      if (data.breach_probability !== null) {
        setPrediction({
          ticket_id: data.id,
          breach_probability: data.breach_probability,
          escalation_probability: data.escalation_probability || 0,
          recommended_priority: data.recommended_priority || 'P3',
          recommended_team: data.recommended_team || 'tier1_support',
          top_drivers: [],
          model_version: 'v1',
          timestamp: new Date().toISOString(),
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch ticket');
    } finally {
      setLoading(false);
    }
  }, [ticketId]);

  useEffect(() => {
    if (ticketId) {
      fetchTicket();
    }
  }, [fetchTicket, ticketId]);

  const runPrediction = async () => {
    if (!ticket) return;

    try {
      setPredicting(true);
      setError(null);
      const result = await predict({
        ticket_id: ticket.id,
        customer_id: ticket.customer_id,
        category: ticket.category,
        customer_tier: ticket.customer_tier,
        text: ticket.text,
      });
      setPrediction(result);
      await fetchTicket();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to run prediction');
    } finally {
      setPredicting(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-6">
            <Card className="p-6">
              <Skeleton className="h-6 w-32 mb-4" />
              <Skeleton className="h-24 w-full" />
            </Card>
          </div>
          <div>
            <Card className="p-6">
              <Skeleton className="h-6 w-24 mb-4" />
              <Skeleton className="h-32 w-full" />
            </Card>
          </div>
        </div>
      </div>
    );
  }

  if (error && !ticket) {
    return (
      <ErrorState
        title="Failed to load ticket"
        message={error}
        onRetry={fetchTicket}
      />
    );
  }

  if (!ticket) {
    return (
      <ErrorState
        title="Ticket not found"
        message="The requested ticket could not be found"
      />
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Ticket #${ticket.id}`}
        description={`Created ${formatRelativeTime(ticket.created_at)}`}
        backHref="/"
        backLabel="Back to tickets"
        badge={<RiskBadge probability={ticket.breach_probability} size="lg" />}
        actions={
          <Button
            onClick={runPrediction}
            loading={predicting}
            disabled={predicting}
          >
            {predicting ? (
              <>
                <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                Analyzing...
              </>
            ) : (
              <>
                <Zap className="w-4 h-4 mr-2" />
                Run Prediction
              </>
            )}
          </Button>
        }
      />

      {error && (
        <Card className="p-4 bg-red-50 border-red-200">
          <div className="flex items-center gap-2 text-red-800">
            <XCircle className="w-5 h-5" />
            <span>{error}</span>
          </div>
        </Card>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Ticket Details */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText className="w-5 h-5 text-gray-400" />
                Ticket Details
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              {/* Status Badges */}
              <div className="flex flex-wrap gap-2">
                <PriorityBadge priority={ticket.current_priority} />
                <StatusBadge status={ticket.status} />
                <TierBadge tier={ticket.customer_tier} />
                <CategoryBadge category={ticket.category} />
              </div>

              {/* Description */}
              <div>
                <h4 className="text-sm font-medium text-gray-700 mb-2 flex items-center gap-2">
                  <FileText className="w-4 h-4" />
                  Description
                </h4>
                <div className="bg-gray-50 rounded-lg p-4 border border-gray-100">
                  <p className="text-gray-900 whitespace-pre-wrap leading-relaxed">
                    {ticket.text}
                  </p>
                </div>
              </div>

              {/* Info Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                <div className="p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center gap-2 text-gray-500 mb-1">
                    <User className="w-4 h-4" />
                    <span className="text-xs font-medium uppercase">Customer</span>
                  </div>
                  <p className="font-semibold text-gray-900">{ticket.customer_id}</p>
                </div>
                <div className="p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center gap-2 text-gray-500 mb-1">
                    <Users className="w-4 h-4" />
                    <span className="text-xs font-medium uppercase">Team</span>
                  </div>
                  <p className="font-semibold text-gray-900 capitalize">
                    {(ticket.assigned_team || '--').replace(/_/g, ' ')}
                  </p>
                </div>
                <div className="p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center gap-2 text-gray-500 mb-1">
                    <Clock className="w-4 h-4" />
                    <span className="text-xs font-medium uppercase">Time Open</span>
                  </div>
                  <p className="font-semibold text-gray-900">
                    {formatMinutes(ticket.time_open_minutes)}
                  </p>
                </div>
                <div className="p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center gap-2 text-gray-500 mb-1">
                    <Target className="w-4 h-4" />
                    <span className="text-xs font-medium uppercase">SLA Target</span>
                  </div>
                  <p className="font-semibold text-gray-900">
                    {formatMinutes(ticket.sla_target_minutes)}
                  </p>
                </div>
                <div className="p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center gap-2 text-gray-500 mb-1">
                    {ticket.breach_sla ? (
                      <XCircle className="w-4 h-4 text-red-500" />
                    ) : (
                      <CheckCircle2 className="w-4 h-4 text-green-500" />
                    )}
                    <span className="text-xs font-medium uppercase">SLA Status</span>
                  </div>
                  <p className={cn(
                    'font-semibold',
                    ticket.breach_sla ? 'text-red-600' : 'text-green-600'
                  )}>
                    {ticket.breach_sla ? 'Breached' : 'On Track'}
                  </p>
                </div>
                <div className="p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center gap-2 text-gray-500 mb-1">
                    <ArrowUpCircle className={cn(
                      'w-4 h-4',
                      ticket.escalated ? 'text-amber-500' : 'text-gray-400'
                    )} />
                    <span className="text-xs font-medium uppercase">Escalation</span>
                  </div>
                  <p className={cn(
                    'font-semibold',
                    ticket.escalated ? 'text-amber-600' : 'text-gray-600'
                  )}>
                    {ticket.escalated ? 'Escalated' : 'Not Escalated'}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Customer History */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <History className="w-5 h-5 text-gray-400" />
                Customer History
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-3 gap-4">
                <div className="text-center p-4 bg-blue-50 rounded-lg">
                  <p className="text-3xl font-bold text-blue-600">
                    {ticket.customer_history.ticket_count_30d}
                  </p>
                  <p className="text-sm text-blue-700 mt-1">Tickets (30 days)</p>
                </div>
                <div className={cn(
                  'text-center p-4 rounded-lg',
                  ticket.customer_history.last_breach_flag
                    ? 'bg-red-50'
                    : 'bg-green-50'
                )}>
                  <div className="flex justify-center mb-1">
                    {ticket.customer_history.last_breach_flag ? (
                      <XCircle className="w-8 h-8 text-red-500" />
                    ) : (
                      <CheckCircle2 className="w-8 h-8 text-green-500" />
                    )}
                  </div>
                  <p className={cn(
                    'text-sm font-medium mt-1',
                    ticket.customer_history.last_breach_flag
                      ? 'text-red-700'
                      : 'text-green-700'
                  )}>
                    {ticket.customer_history.last_breach_flag ? 'Previous Breach' : 'No Breaches'}
                  </p>
                </div>
                <div className="text-center p-4 bg-gray-50 rounded-lg">
                  <p className="text-3xl font-bold text-gray-700">
                    {ticket.customer_history.avg_resolution_time_minutes
                      ? formatMinutes(Math.round(ticket.customer_history.avg_resolution_time_minutes))
                      : '--'}
                  </p>
                  <p className="text-sm text-gray-600 mt-1">Avg Resolution</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Prediction Sidebar */}
        <div className="space-y-6">
          {/* Risk Assessment */}
          <Card className="overflow-hidden">
            <div className={cn(
              'p-4',
              !prediction && 'bg-gray-50',
              prediction && (prediction.breach_probability >= 0.7 ? 'bg-red-50' :
                prediction.breach_probability >= 0.4 ? 'bg-amber-50' : 'bg-green-50')
            )}>
              <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
                <TrendingUp className="w-5 h-5" />
                Risk Assessment
              </h3>
            </div>
            <CardContent className="p-4 space-y-4">
              {prediction ? (
                <>
                  <RiskMeter probability={prediction.breach_probability} />

                  <div className="grid grid-cols-2 gap-3">
                    <div className="p-3 bg-gray-50 rounded-lg text-center">
                      <p className="text-xs text-gray-500 uppercase font-medium">Breach Risk</p>
                      <p className="text-2xl font-bold text-gray-900 mt-1">
                        {Math.round(prediction.breach_probability * 100)}%
                      </p>
                    </div>
                    <div className="p-3 bg-gray-50 rounded-lg text-center">
                      <p className="text-xs text-gray-500 uppercase font-medium">Escalation</p>
                      <p className="text-2xl font-bold text-gray-900 mt-1">
                        {Math.round(prediction.escalation_probability * 100)}%
                      </p>
                    </div>
                  </div>

                  <div className="pt-4 border-t border-gray-100 space-y-3">
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-gray-600">Recommended Priority</span>
                      <PriorityBadge priority={prediction.recommended_priority} />
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-gray-600">Recommended Team</span>
                      <span className="text-sm font-medium text-gray-900 capitalize">
                        {prediction.recommended_team.replace(/_/g, ' ')}
                      </span>
                    </div>
                  </div>

                  {prediction.top_drivers && prediction.top_drivers.length > 0 && (
                    <div className="pt-4 border-t border-gray-100">
                      <h4 className="text-sm font-medium text-gray-700 mb-3 flex items-center gap-2">
                        <AlertTriangle className="w-4 h-4 text-amber-500" />
                        Top Risk Drivers
                      </h4>
                      <div className="space-y-2">
                        {prediction.top_drivers.slice(0, 5).map((driver, index) => (
                          <DriverBadge key={index} driver={driver} />
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="pt-4 border-t border-gray-100 text-center">
                    <p className="text-xs text-gray-400">
                      Model v{prediction.model_version} • Updated {formatRelativeTime(prediction.timestamp)}
                    </p>
                  </div>
                </>
              ) : (
                <div className="text-center py-6">
                  <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
                    <Zap className="w-8 h-8 text-gray-400" />
                  </div>
                  <h4 className="font-medium text-gray-900 mb-2">No Prediction Available</h4>
                  <p className="text-sm text-gray-500 mb-4">
                    Run a prediction to see the risk assessment for this ticket.
                  </p>
                  <Button onClick={runPrediction} loading={predicting} size="sm">
                    <Play className="w-4 h-4 mr-2" />
                    Run Prediction
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Quick Actions */}
          <Card>
            <CardHeader>
              <CardTitle>Quick Actions</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              <Button variant="secondary" className="w-full justify-start" disabled>
                <Users className="w-4 h-4 mr-2" />
                Assign Team
              </Button>
              <Button variant="secondary" className="w-full justify-start" disabled>
                <ArrowUpCircle className="w-4 h-4 mr-2" />
                Escalate Ticket
              </Button>
              <Button variant="secondary" className="w-full justify-start" disabled>
                <CheckCircle2 className="w-4 h-4 mr-2" />
                Mark as Resolved
              </Button>
            </CardContent>
          </Card>

          {/* Timestamps */}
          <Card>
            <CardContent className="p-4">
              <dl className="space-y-3 text-sm">
                <div className="flex justify-between">
                  <dt className="text-gray-500">Created</dt>
                  <dd className="text-gray-900 font-medium">{formatDate(ticket.created_at)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-gray-500">Last Updated</dt>
                  <dd className="text-gray-900 font-medium">{formatDate(ticket.updated_at)}</dd>
                </div>
              </dl>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
