'use client';

import { Badge } from '@/components/ui';
import { getPriorityColors, getStatusColors, cn } from '@/lib/utils';

interface PriorityBadgeProps {
  priority: string;
  className?: string;
}

export function PriorityBadge({ priority, className }: PriorityBadgeProps) {
  const colors = getPriorityColors(priority);
  return (
    <span
      className={cn(
        'inline-flex items-center px-2 py-0.5 text-xs font-semibold rounded-full',
        colors.bg,
        colors.text,
        className
      )}
    >
      {priority}
    </span>
  );
}

interface StatusBadgeProps {
  status: string;
  className?: string;
}

export function StatusBadge({ status, className }: StatusBadgeProps) {
  const colors = getStatusColors(status);
  const displayStatus = status.replace(/_/g, ' ');
  return (
    <span
      className={cn(
        'inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-full capitalize',
        colors.bg,
        colors.text,
        className
      )}
    >
      {displayStatus}
    </span>
  );
}

interface TierBadgeProps {
  tier: string;
  className?: string;
}

export function TierBadge({ tier, className }: TierBadgeProps) {
  const colors: Record<string, { bg: string; text: string }> = {
    platinum: { bg: 'bg-indigo-100', text: 'text-indigo-700' },
    gold: { bg: 'bg-amber-100', text: 'text-amber-700' },
    silver: { bg: 'bg-slate-100', text: 'text-slate-700' },
    bronze: { bg: 'bg-orange-100', text: 'text-orange-700' },
  };

  const tierColors = colors[tier.toLowerCase()] || { bg: 'bg-gray-100', text: 'text-gray-700' };

  return (
    <span
      className={cn(
        'inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-full capitalize',
        tierColors.bg,
        tierColors.text,
        className
      )}
    >
      {tier}
    </span>
  );
}

interface CategoryBadgeProps {
  category: string;
  className?: string;
}

export function CategoryBadge({ category, className }: CategoryBadgeProps) {
  const displayCategory = category.replace(/_/g, ' ');
  return (
    <span
      className={cn(
        'inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-full capitalize',
        'bg-gray-100 text-gray-700',
        className
      )}
    >
      {displayCategory}
    </span>
  );
}
