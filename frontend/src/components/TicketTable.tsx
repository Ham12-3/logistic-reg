'use client';

import Link from 'next/link';
import { Ticket } from '@/types';
import clsx from 'clsx';

interface TicketTableProps {
  tickets: Ticket[];
  loading?: boolean;
}

function PriorityBadge({ priority }: { priority: string }) {
  const colors: Record<string, string> = {
    P1: 'bg-red-100 text-red-800',
    P2: 'bg-orange-100 text-orange-800',
    P3: 'bg-yellow-100 text-yellow-800',
    P4: 'bg-green-100 text-green-800',
  };

  return (
    <span className={clsx('px-2 py-1 text-xs font-medium rounded-full', colors[priority] || 'bg-gray-100 text-gray-800')}>
      {priority}
    </span>
  );
}

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    open: 'bg-blue-100 text-blue-800',
    in_progress: 'bg-purple-100 text-purple-800',
    resolved: 'bg-green-100 text-green-800',
    closed: 'bg-gray-100 text-gray-800',
  };

  return (
    <span className={clsx('px-2 py-1 text-xs font-medium rounded-full', colors[status] || 'bg-gray-100 text-gray-800')}>
      {status.replace('_', ' ')}
    </span>
  );
}

function TierBadge({ tier }: { tier: string }) {
  const colors: Record<string, string> = {
    platinum: 'bg-indigo-100 text-indigo-800',
    gold: 'bg-amber-100 text-amber-800',
    silver: 'bg-slate-100 text-slate-800',
    bronze: 'bg-orange-100 text-orange-800',
  };

  return (
    <span className={clsx('px-2 py-1 text-xs font-medium rounded-full capitalize', colors[tier] || 'bg-gray-100 text-gray-800')}>
      {tier}
    </span>
  );
}

function RiskIndicator({ probability }: { probability: number | null }) {
  if (probability === null) {
    return <span className="text-gray-400 text-sm">--</span>;
  }

  const percent = Math.round(probability * 100);
  let colorClass = 'text-green-600 bg-green-100';
  if (percent >= 80) colorClass = 'text-red-600 bg-red-100';
  else if (percent >= 60) colorClass = 'text-orange-600 bg-orange-100';
  else if (percent >= 40) colorClass = 'text-yellow-600 bg-yellow-100';

  return (
    <span className={clsx('px-2 py-1 text-xs font-medium rounded', colorClass)}>
      {percent}%
    </span>
  );
}

export default function TicketTable({ tickets, loading }: TicketTableProps) {
  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow overflow-hidden">
        <div className="animate-pulse">
          <div className="h-12 bg-gray-100"></div>
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-16 bg-gray-50 border-t border-gray-100"></div>
          ))}
        </div>
      </div>
    );
  }

  if (tickets.length === 0) {
    return (
      <div className="bg-white rounded-lg shadow p-8 text-center">
        <p className="text-gray-500">No tickets found</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow overflow-hidden">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                ID
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Customer
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Category
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Tier
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Priority
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Status
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Breach Risk
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Team
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {tickets.map((ticket) => (
              <tr key={ticket.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-6 py-4 whitespace-nowrap">
                  <Link
                    href={`/tickets/${ticket.id}`}
                    className="text-primary-600 hover:text-primary-800 font-medium"
                  >
                    #{ticket.id}
                  </Link>
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {ticket.customer_id}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600 capitalize">
                  {ticket.category.replace('_', ' ')}
                </td>
                <td className="px-6 py-4 whitespace-nowrap">
                  <TierBadge tier={ticket.customer_tier} />
                </td>
                <td className="px-6 py-4 whitespace-nowrap">
                  <PriorityBadge priority={ticket.current_priority} />
                </td>
                <td className="px-6 py-4 whitespace-nowrap">
                  <StatusBadge status={ticket.status} />
                </td>
                <td className="px-6 py-4 whitespace-nowrap">
                  <RiskIndicator probability={ticket.breach_probability} />
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                  {ticket.assigned_team || ticket.recommended_team || '--'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
